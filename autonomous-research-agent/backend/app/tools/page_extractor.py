"""Fetch a public web page safely and turn it into plain text.

Safety rules (every one is applied again on each redirect):
  * only http/https on ports 80/443, no username in the URL
  * every IP address of the host must be public (blocks localhost, private
    networks, link-local and cloud metadata addresses)
  * we connect to the exact IP we checked, so DNS cannot change in between
  * robots.txt is respected
  * time and size are limited
"""

import ipaddress
import socket
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from urllib.parse import quote, urljoin, urlsplit

import certifi
import urllib3
from bs4 import BeautifulSoup
from protego import Protego

from backend.app.schemas import ExtractionStatus, Source

USER_AGENT = "ResearchAgent/1.0 (student research project)"
ROBOTS_AGENT = "ResearchAgent"
CONNECT_TIMEOUT = 5.0
READ_TIMEOUT = 10.0
PAGE_DEADLINE = 20.0
MAX_PAGE_BYTES = 2_000_000
MAX_ROBOTS_BYTES = 500_000
MAX_REDIRECTS = 5
MIN_TEXT_CHARS = 200
PARALLEL_FETCHES = 5

REDIRECT_CODES = {301, 302, 303, 307, 308}
TEXT_TYPES = ("text/html", "application/xhtml+xml", "text/plain")
# Addresses that look public but belong to a hosting platform or tunnel into IPv4.
BLOCKED_ADDRESSES = {"168.63.129.16"}
BLOCKED_NETWORKS = [ipaddress.ip_network("64:ff9b::/96"), ipaddress.ip_network("64:ff9b:1::/48")]


class FetchError(Exception):
    def __init__(self, status: ExtractionStatus, note: str):
        super().__init__(note)
        self.status = status
        self.note = note


@dataclass
class Page:
    status: int
    headers: dict
    body: bytes
    url: str


def is_public_ip(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address.split("%")[0])
    except ValueError:
        return False
    if ip.version == 6:
        if ip.ipv4_mapped:  # ::ffff:127.0.0.1 is really 127.0.0.1
            ip = ip.ipv4_mapped
        elif ip.sixtofour or ip.teredo or any(ip in net for net in BLOCKED_NETWORKS):
            return False
    if str(ip) in BLOCKED_ADDRESSES:
        return False
    return ip.is_global and not ip.is_multicast and not ip.is_reserved


class PageExtractor:
    def __init__(self, resolver=socket.getaddrinfo, transport=None):
        # resolver and transport can be replaced in tests.
        self.resolver = resolver
        self.transport = transport or self._send
        self._robots: dict[str, Protego | None] = {}

    # ---- safety checks -------------------------------------------------

    def check_url(self, url: str) -> tuple[str, str, int, str]:
        """Return (scheme, host, port, ip) if the URL is safe to fetch."""
        try:
            parts = urlsplit(url)
            scheme = parts.scheme.lower()
            host = (parts.hostname or "").rstrip(".")
            port = parts.port or (443 if scheme == "https" else 80)
            if host and not host.isascii():
                host = host.encode("idna").decode("ascii")
        except (ValueError, UnicodeError):
            raise FetchError("blocked", "Malformed URL")
        if scheme not in ("http", "https"):
            raise FetchError("blocked", "Only http and https URLs are allowed")
        if not host or parts.username or parts.password:
            raise FetchError("blocked", "URL has no host or contains credentials")
        if port not in (80, 443):
            raise FetchError("blocked", "Only ports 80 and 443 are allowed")
        try:
            addresses = [info[4][0] for info in self.resolver(host, port, type=socket.SOCK_STREAM)]
        except (OSError, UnicodeError):
            raise FetchError("failed", "Host name could not be resolved")
        if not addresses or not all(is_public_ip(a) for a in addresses):
            raise FetchError("blocked", "URL points to a non-public network address")
        return scheme, host, port, addresses[0]

    def _allowed_by_robots(self, url: str, deadline: float) -> bool:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}".lower()
        if origin not in self._robots:
            try:
                page = self._follow(f"{origin}/robots.txt", MAX_ROBOTS_BYTES, deadline, robots=False)
                if page.status == 200:
                    rules = Protego.parse(page.body.decode("utf-8", errors="replace"))
                elif page.status in (401, 403) or page.status >= 500:
                    rules = None  # unknown rules: do not fetch
                else:
                    rules = Protego.parse("")  # no robots.txt: everything allowed
            except FetchError:
                rules = None
            self._robots[origin] = rules
        rules = self._robots[origin]
        return rules is not None and rules.can_fetch(url, ROBOTS_AGENT)

    # ---- network -------------------------------------------------------

    def _send(self, scheme: str, host: str, port: int, ip: str, target: str):
        """Open one request to the checked IP while still verifying the real host name."""
        timeout = urllib3.Timeout(connect=CONNECT_TIMEOUT, read=READ_TIMEOUT)
        if scheme == "https":
            pool = urllib3.HTTPSConnectionPool(
                ip,
                port,
                timeout=timeout,
                server_hostname=host,
                assert_hostname=host,
                cert_reqs="CERT_REQUIRED",
                ca_certs=certifi.where(),
            )
        else:
            pool = urllib3.HTTPConnectionPool(ip, port, timeout=timeout)
        headers = {
            "Host": f"[{host}]" if ":" in host else host,
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,text/plain",
            "Accept-Encoding": "identity",
        }
        return pool.urlopen(
            "GET", target, headers=headers, redirect=False, retries=False, preload_content=False
        )

    def _follow(self, url: str, max_bytes: int, deadline: float, robots: bool = True) -> Page:
        """GET a URL, following redirects by hand so each hop is checked."""
        for _ in range(MAX_REDIRECTS + 1):
            scheme, host, port, ip = self.check_url(url)
            if robots and not self._allowed_by_robots(url, deadline):
                raise FetchError("blocked", "Disallowed by robots.txt (or robots.txt unreadable)")
            if time.monotonic() > deadline:
                raise FetchError("timeout", "Page took too long")

            parts = urlsplit(url)
            target = quote(parts.path or "/", safe="/%:@&=+$,;-._~!*'()")
            if parts.query:
                target += "?" + quote(parts.query, safe="/%:@&=+$,;-._~!*'()?")

            response = None
            try:
                response = self.transport(scheme, host, port, ip, target)
                headers = {k.lower(): v for k, v in response.headers.items()}
                if response.status in REDIRECT_CODES and headers.get("location"):
                    url = urljoin(url, headers["location"])
                    continue
                body = bytearray()
                while chunk := response.read1(65536, decode_content=True):
                    body += chunk
                    if len(body) > max_bytes:
                        raise FetchError("failed", "Page is larger than the size limit")
                    if time.monotonic() > deadline:
                        raise FetchError("timeout", "Page took too long")
                return Page(response.status, headers, bytes(body), url)
            except urllib3.exceptions.NewConnectionError:  # must come before TimeoutError
                raise FetchError("failed", "Could not connect to the site")
            except urllib3.exceptions.TimeoutError:
                raise FetchError("timeout", "Request timed out")
            except (urllib3.exceptions.HTTPError, OSError):
                raise FetchError("failed", "Network or certificate error")
            finally:
                if response is not None:
                    response.close()
        raise FetchError("failed", "Too many redirects")

    # ---- public API ----------------------------------------------------

    def fetch_text(self, url: str) -> str:
        page = self._follow(url, MAX_PAGE_BYTES, time.monotonic() + PAGE_DEADLINE)
        if page.status in (401, 402, 403, 429, 451):
            raise FetchError("blocked", f"Site refused access (HTTP {page.status})")
        if page.status != 200:
            raise FetchError("failed", f"HTTP {page.status}")
        content_type = page.headers.get("content-type", "").lower()
        if not content_type.startswith(TEXT_TYPES):
            raise FetchError("failed", "Not an HTML or text page")
        text = extract_text(page.body, content_type)
        if len(text) < MIN_TEXT_CHARS:
            raise FetchError("failed", "No readable text found")
        return text

    def extract(self, source: Source) -> Source:
        """Never raises: one bad page must not stop the run."""
        try:
            text = self.fetch_text(source.url)
            return source.model_copy(update={"extraction_status": "success", "content": text})
        except FetchError as exc:
            update = {"extraction_status": exc.status, "extraction_note": exc.note}
        except Exception:  # unexpected parser or library problem
            update = {"extraction_status": "failed", "extraction_note": "Could not process page"}
        return source.model_copy(update=update)

    def extract_all(self, sources: list[Source]) -> list[Source]:
        with ThreadPoolExecutor(max_workers=PARALLEL_FETCHES) as pool:
            return list(pool.map(self.extract, sources))


def extract_text(body: bytes, content_type: str) -> str:
    charset = None
    if "charset=" in content_type:
        charset = content_type.split("charset=")[1].split(";")[0].strip(" \"'")
    if content_type.startswith("text/plain"):
        try:
            text = body.decode(charset or "utf-8", errors="replace")
        except LookupError:
            text = body.decode("utf-8", errors="replace")
    else:
        soup = BeautifulSoup(body, "lxml", from_encoding=charset)
        junk = (
            "script, style, noscript, template, svg, iframe, nav, header, footer, aside, "
            "button, select, [hidden], [aria-hidden=true], "
            '[style*="display:none"], [style*="display: none"]'
        )
        for tag in soup.select(junk):
            tag.extract()
        for tag in soup.find_all(
            ["p", "div", "li", "br", "tr", "section", "h1", "h2", "h3", "h4", "h5", "h6"]
        ):
            tag.append("\n")
        main = max(soup.find_all(["article", "main"]), key=lambda t: len(t.get_text()), default=None)
        if main is None or len(main.get_text().strip()) < 500:
            main = soup.body or soup
        text = main.get_text()
    lines = (" ".join(line.split()) for line in text.splitlines())
    text = "\n".join(line for line in lines if line)
    # Page text must not be able to imitate the delimiters we wrap it in.
    return text.replace("<<<", "<").replace(">>>", ">")
