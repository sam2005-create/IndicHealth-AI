"""Runs before the app is imported, so tests never touch the real database or call Gemini."""
import os
import tempfile

_db_dir = tempfile.mkdtemp(prefix="indichealth_tests_")
os.environ["DATABASE_URL"] = f"sqlite:///{_db_dir.replace(os.sep, '/')}/test.db"
os.environ["GEMINI_API_KEY"] = ""
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
