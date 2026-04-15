@echo off
cd /d "%~dp0"
where python >nul 2>nul
if %errorlevel%==0 goto run_python
where py >nul 2>nul
if %errorlevel%==0 goto run_py
echo Python no esta instalado o no esta disponible en PATH.
echo Instala Python 3.11+ y luego ejecuta:
echo pip install -r requirements.txt
echo uvicorn app.main:app --reload
pause
exit /b 1

:run_python
python -m uvicorn app.main:app --reload
pause
exit /b %errorlevel%

:run_py
py -m uvicorn app.main:app --reload
pause
exit /b %errorlevel%
