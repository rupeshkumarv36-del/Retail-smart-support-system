# RetailSense Backend (frontend/backend)

Quick start (Windows PowerShell):

1. (Optional) Create and activate a virtual environment in project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies (from project root or this folder):

```powershell
pip install -r frontend\backend\requirements.txt
```

3. Start the backend (from project root):

```powershell
# recommended: use the helper script
frontend\backend\start-backend.ps1

# OR run directly
cd frontend\backend
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Notes
- The backend reads `products.json` and `faq.json` relative to `frontend/backend` so start the server from that folder or use the helper script.
- To enable Gemini LLM responses, install the `google-generative-ai` package and set the `GEMINI_API_KEY` environment variable (do not hard-code the key in code):

```powershell
pip install google-generative-ai
setx GEMINI_API_KEY "YOUR_REAL_API_KEY_HERE"
# restart terminal after setx
```

- Alternatively, for testing in the current PowerShell session without persisting the variable:

```powershell
$env:GEMINI_API_KEY = "YOUR_REAL_API_KEY_HERE"
# then run the helper or uvicorn in the same session
```

- On POSIX shells (macOS / Linux), use:

```bash
export GEMINI_API_KEY="YOUR_REAL_API_KEY_HERE"
# then start the server in the same shell
```

- Security note: Do not commit API keys to source control. If you have a hardcoded key in `main.py` or other files, remove it and rotate the key immediately.

- CORS is enabled for all origins in development. Change `allow_origins` in `main.py` before deploying.
