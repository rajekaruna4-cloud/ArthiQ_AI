# ArthiQ AI
VS Code-la folder-a open panni, Terminal (PowerShell):

    python -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements.txt
    Copy-Item .env.example .env
    .\.venv\Scripts\python -m streamlit run app.py

`.env`-la unga Gemini API key podunga (Google AI Studio: aistudio.google.com).
Tests: `.\.venv\Scripts\python -m pytest`

- Database: arthiq.db (pudhusu). Unga pazhaya database-a idhu thodadhu.
- Mic: browser permission Allow pannunga. Speech-to-text Gemini moolama, so key venum.
- Voice reply (gTTS) internet venum.
- CSV columns: date (YYYY-MM-DD), description, amount, type, category, method
