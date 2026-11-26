#!/bin/bash
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "Instale o Python em python.org/downloads e abra de novo."; read; exit; }
echo "Preparando (so demora na primeira vez)..."
python3 -m pip install -q -U -r requirements.txt
python3 app.py
