@echo off
cd /d "%~dp0"
echo Instalando dependencias necessarias...
pip install -r requirements.txt
echo Iniciando Dashboard ABAESE Sergipe...
streamlit run app.py
pause
