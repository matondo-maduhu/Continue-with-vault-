import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import app  # noqa: E402,F401  (Vercel inatafuta "app")
