#!/usr/bin/env python3
"""Manual/scheduled backup: python scripts/backup.py /mnt/backup/memoryvault"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import create_app, create_backup, prune_backups
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); raise SystemExit(2)
    app = create_app()
    result = create_backup(app, sys.argv[1], kind="cli")
    removed = prune_backups(sys.argv[1])
    print(f"OK {result['snapshot']} files={result['files']} verified={result['verified_files']} pruned={len(removed)}")
