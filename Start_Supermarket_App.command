#!/bin/bash

cd "$(dirname "$0")" || exit 1

if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3 was not found. Install Python 3.11.3 from python.org or Python 3.11 from Homebrew."
    read -r -p "Press Return to close this window. "
    exit 1
fi

if ! python3 -c "import tkinter" >/dev/null 2>&1; then
    echo "Tkinter is not available in this Python installation."
    echo "For Homebrew Python 3.11, try: brew install python-tk@3.11"
    echo "Alternatively, install Python 3.11 from python.org."
    read -r -p "Press Return to close this window. "
    exit 1
fi

exec python3 main.py
