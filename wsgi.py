"""
wsgi.py - Entry point for PythonAnywhere (or any WSGI server).

PythonAnywhere's own WSGI file (/var/www/<username>_pythonanywhere_com_wsgi.py)
only needs to add this folder to sys.path and import `application` from here.
See DEPLOY.md.

This file:
  1. loads secrets from the .env file next to it (SECRET_KEY=...)
  2. switches VLF into production mode (debug off, secure cookies,
     refuses to start without a real SECRET_KEY)
  3. creates the Flask app as `application`
"""
import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

# 1. Load SECRET_KEY (and anything else) from PROJECT_DIR/.env
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(PROJECT_DIR, ".env"))

# 2. Production mode, unless .env says otherwise
os.environ.setdefault("VLF_ENV", "production")

# 3. The Flask app. WSGI servers look for the name `application`.
from app import app as application  # noqa: E402,F401
