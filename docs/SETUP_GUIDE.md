# Local Setup Guide

These instructions assume Windows, VS Code, and PowerShell. Adapt commands for another operating system if needed.

## 1. Prerequisites
- Python 3.11 or later
- VS Code
- Git
- Internet connection
- Gemini API key
- Tavily API key

Create provider keys using the providers' official dashboards:
- Google AI Studio: https://aistudio.google.com/apikey
- Tavily: https://app.tavily.com/

Check Python:
```powershell
python --version
```

## 2. Create the project
```powershell
mkdir autonomous-research-agent
cd autonomous-research-agent
code .
```

## 3. Create and activate virtual environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation for this terminal session:
```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\venv\Scripts\Activate.ps1
```

## 4. Install dependencies
Create `requirements.txt` in the project root. Start with:
```text
fastapi
uvicorn[standard]
streamlit
requests
python-dotenv
pydantic
google-genai
langchain
langgraph
langchain-google-genai
tavily-python
beautifulsoup4
lxml
pytest
httpx
```

Install:
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Pin tested dependency versions before publishing a reproducible release.

## 5. Configure environment variables
Create `.env`:
```text
GOOGLE_API_KEY=replace_with_your_key
TAVILY_API_KEY=replace_with_your_key
LLM_MODEL=your_supported_gemini_model
BACKEND_URL=http://127.0.0.1:8000
```

Use the provider's current model documentation to select a supported model ID. Do not commit `.env`.

Create `.env.example` with placeholder values only.

## 6. Recommended package structure
Create the directories shown in the root README. Add empty `__init__.py` files to `backend`, `backend/app`, `backend/app/api`, and any Python package directories.

## 7. Start the backend
From the project root:
```powershell
uvicorn backend.app.main:app --reload
```

Open:
- Health check: http://127.0.0.1:8000/health
- API documentation: http://127.0.0.1:8000/docs

## 8. Start the frontend
Open a second terminal, activate the same virtual environment, then run:
```powershell
streamlit run frontend/streamlit_app.py
```

## 9. Git setup
Suggested `.gitignore`:
```text
venv/
__pycache__/
.env
.pytest_cache/
*.pyc
.streamlit/secrets.toml
```

Then:
```powershell
git init
git add .
git status
```

Check that `.env` is not staged before committing.

## 10. Common issues
- **Module import error:** run Uvicorn from the project root and check package files/import paths.
- **Missing environment variable:** check `.env` spelling and ensure configuration loads it.
- **Provider authentication error:** verify the key, provider account, and API access.
- **Rate limit/quota error:** reduce source count or request frequency and show a friendly message.
- **Page extraction failure:** retain the search-result metadata and continue with available evidence.
