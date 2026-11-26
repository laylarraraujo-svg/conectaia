@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul || (echo Python nao encontrado. Instale em python.org/downloads marcando "Add python.exe to PATH" e abra este arquivo de novo. & pause & exit /b)
echo Preparando (so demora na primeira vez)...
python -m pip install -q -U -r requirements.txt
python app.py
pause
