"""Launcher used by PyInstaller and for running from source on Windows (pythonw VeilCast.pyw)."""
import sys

from veilcast.app import main

if __name__ == "__main__":
    sys.exit(main())
