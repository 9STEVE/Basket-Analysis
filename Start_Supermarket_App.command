#!/bin/bash

cd "$(dirname "$0")" || exit 1

if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3 was not found. Install Python 3.13 from python.org or Homebrew."
    read -r -p "Press Return to close this window. "
    exit 1
fi

if ! python3 -c "import tkinter" >/dev/null 2>&1; then
    echo "Tkinter is not available in this Python installation."
    echo "For Homebrew Python 3.13, try: brew install python-tk@3.13"
    echo "Alternatively, install Python 3.13 from python.org."
    read -r -p "Press Return to close this window. "
    exit 1
fi

exec python3 main.py
