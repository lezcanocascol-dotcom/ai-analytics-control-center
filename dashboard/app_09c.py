"""Launch the premium dark design using the existing dashboard and services."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from dashboard.app_09b import main

if __name__=='__main__':main(premium=True)
