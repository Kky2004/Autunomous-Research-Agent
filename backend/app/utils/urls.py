"""URL cleaning, used to spot duplicate search results."""

from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

TRACKING_PARAMS = {"fbclid", "gclid", "mc_cid", "mc_eid"}
DEFAULT_PORTS = {"http": 80, "https": 443}


def normalize_url(url: str) -> str | None:
    """Return a canonical form of an http(s) URL, or None if it is not usable."""
    try:
        parts = urlsplit(url.strip())
        scheme = parts.scheme.lower()
        host = (parts.hostname or "").lower().rstrip(".")
        port = parts.port
    except ValueError:
        return None
    if scheme not in DEFAULT_PORTS or not host:
        return None
    if ":" in host:  # IPv6 literal
        host = f"[{host}]"
    if port and port != DEFAULT_PORTS[scheme]:
        host = f"{host}:{port}"
    query = urlencode(
        [
            (k, v)
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS
        ]
    )
    return urlunsplit((scheme, host, parts.path.rstrip("/"), query, ""))


def dedupe_key(url: str) -> str | None:
    """Same page over http/https or with/without www counts as one."""
    normalized = normalize_url(url)
    if normalized is None:
        return None
    return normalized.split("://", 1)[1].removeprefix("www.")


def markdown_url(url: str) -> str:
    """Encode characters that would break a Markdown link."""
    return quote(url, safe=":/?#@&=+,;%-._~!$'*[]")
