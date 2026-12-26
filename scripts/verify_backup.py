#!/usr/bin/env python3
"""Verify a backup snapshot: python scripts/verify_backup.py <snapshot-folder>"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import verify_backup
if __name__ == "__main__":
    ok, checked, errors = verify_backup(sys.argv[1])
    print(f"{'OK' if ok else 'FAILED'} checked={checked} errors={errors}")
    raise SystemExit(0 if ok else 1)
