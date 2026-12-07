#!/usr/bin/env python3
"""Run Deepbound: python play.py"""
import sys

if sys.version_info < (3, 11):
    sys.exit("Deepbound needs Python 3.11 or newer (this is %d.%d)." % sys.version_info[:2])

from deepbound.main import main  # noqa: E402

if __name__ == "__main__":
    main()
