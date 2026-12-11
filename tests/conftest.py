import sys
from pathlib import Path

# Permet aux tests d'importer les modules de src/ (extract, load, config)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))