#!/usr/bin/env python3
"""Restore drill / restore to a NEW data folder (never overwrites silently):
python scripts/restore.py <snapshot-folder> <new-data-folder>"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import restore_backup
if __name__ == "__main__":
    target = Path(sys.argv[2])
    if (target / "memoryvault.db").exists():
        print("Target already has a database. Stop the app and move it aside first."); raise SystemExit(2)
    checked = restore_backup(sys.argv[1], target)
    print(f"Restored and verified {checked} files into {target}. Start the app with MEMORYVAULT_DATA={target}")
