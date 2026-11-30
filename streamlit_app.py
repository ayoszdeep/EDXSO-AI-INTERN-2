"""
Streamlit Cloud Entry Point.
Delegates to dashboard/app.py.
"""
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Execute main dashboard app
import dashboard.app
