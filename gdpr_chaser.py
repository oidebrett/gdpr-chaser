#!/usr/bin/env python3
"""Run GDPR Chaser straight from this folder:

    python3 gdpr_chaser.py            the menu
    python3 gdpr_chaser.py --help     every command
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))
sys.modules.pop('gdpr_chaser', None)

if __name__ == '__main__':
    from gdpr_chaser.cli import main
    sys.exit(main() or 0)
