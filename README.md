# RAGSystem

A Django-based Retrieval-Augmented Generation (RAG) chat application powered by Google Gemini (`google-genai`), ChromaDB, and `sentence-transformers`.

## Tech Stack

- **Backend:** Django 5 (`config/`, `chat/`)
- **LLM:** Google Gemini via `google-genai` (default model: `gemini-3.5-flash-lite`)
- **Vector Store:** ChromaDB
- **Embeddings:** `sentence-transformers`
- **PDF Parsing:** `pypdf`
- **Database:** SQLite (default Django setup)

## Setup

1. **Create and activate a virtual environment:**

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. **Install dependencies:**

   Make sure `.venv` is activated and install the required packages before running any `manage.py` commands (otherwise you will see `ModuleNotFoundError: No module named 'django'`):

   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**

   Create a `.env` file in the project root:

   ```env
   DJANGO_SECRET_KEY=put-a-long-random-string-here
   DJANGO_DEBUG=True
   GEMINI_API_KEY=your-gemini-api-key
   LLM_MODEL=gemini-3.5-flash-lite
   ```

4. **Run database migrations:**

   ```powershell
   python manage.py makemigrations
   python manage.py migrate
   ```

5. **Start the development server:**

   ```powershell
   python manage.py runserver
   ```

   Open `http://127.0.0.1:8000/` in your browser.


   

## Linting

Run `pylint` with `pylint-django`:

```powershell
python -m pylint --load-plugins=pylint_django --django-settings-module=config.settings chat config manage.py
```

# RAGSystem

A Django-based Retrieval-Augmented Generation (RAG) chat application powered by Google Gemini (`google-genai`), ChromaDB, and `sentence-transformers`.

## Tech Stack

- **Backend:** Django 5 (`config/`, `chat/`)
- **LLM:** Google Gemini via `google-genai` (default model: `gemini-3.5-flash-lite`)
- **Vector Store:** ChromaDB
- **Embeddings:** `sentence-transformers`
- **PDF Parsing:** `pypdf`
- **Database:** SQLite (default Django setup)

## Setup

1. **Create and activate a virtual environment:**

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. **Install dependencies:**

   Make sure `.venv` is activated and install the required packages before running any `manage.py` commands (otherwise you will see `ModuleNotFoundError: No module named 'django'`):

   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**

   Create a `.env` file in the project root:

   ```env
   DJANGO_SECRET_KEY=put-a-long-random-string-here
   DJANGO_DEBUG=True
   GEMINI_API_KEY=your-gemini-api-key
   LLM_MODEL=gemini-3.5-flash-lite
   ```

4. **Run database migrations:**

   ```powershell
   python manage.py makemigrations
   python manage.py migrate
   ```

5. **Start the development server:**

   ```powershell
   python manage.py runserver
   ```

   Open `http://127.0.0.1:8000/` in your browser.


   ## Troubleshooting

> **Note:** Even if everything is set up correctly, the assistant may sometimes be slow or fail to reply. This is usually caused by Gemini rate limits, temporary outages or network timeouts. Wait a moment and try again. If the problem continues, check the Django server logs for the exact error.

### The assistant is slow on the first run

`sentence-transformers` may need to download the embedding model, so the first request or startup can take longer.

### The assistant replies "I'm unable to answer right now. Please try again shortly."

Check the Django server logs for `AI reply unavailable: <reason>`, then check the following:

- **API key:** Make sure `GEMINI_API_KEY` in `.env` is set and valid.
- **Model name:** Check `LLM_MODEL` for typos. The default is `gemini-3.5-flash-lite`.
- **Restart the server:** After editing `.env`, stop `runserver` (`Ctrl+C`) and start it again.
- **Quota:** A rate limit or quota error means you need to wait or check your Gemini API limits.

### Setup errors

- **`ModuleNotFoundError: No module named 'django'`:** Activate `.venv`, then run `pip install -r requirements.txt`.
- **PowerShell blocks `Activate.ps1`:** Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`, then activate again.
- **`no such table` error:** Run `python manage.py migrate`.
- **Port 8000 already in use:** Run `python manage.py runserver 8001` and open `http://127.0.0.1:8001/`.

## Linting

Run `pylint` with `pylint-django`:

```powershell
python -m pylint --load-plugins=pylint_django --django-settings-module=config.settings chat config manage.py
```
