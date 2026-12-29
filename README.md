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
