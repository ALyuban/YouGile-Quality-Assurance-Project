@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist ".env.local" (
    copy /Y ".env.example" ".env.local" >nul
    if errorlevel 1 goto failed
    echo Создан файл .env.local. Заполните его в Блокноте и сохраните.
    echo Затем снова откройте start.cmd.
    notepad.exe ".env.local"
    exit /b 0
)
if not exist ".venv\Scripts\python.exe" (
    echo Создаю окружение Python в папке проекта...
    where py.exe >nul 2>nul
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3 -m venv .venv
    )
    if errorlevel 1 goto failed
)
echo Проверяю зависимости...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed
echo.
echo 1. Все тесты
echo 2. Только UI
echo 3. Только API
echo 4. Выйти
choice /C 1234 /N /M "Выберите номер: "
if errorlevel 4 exit /b 0
if errorlevel 3 (
    set "suite=api"
) else if errorlevel 2 (
    set "suite=ui"
) else if errorlevel 1 (
    set "suite=all"
) else (
    exit /b 1
)
".venv\Scripts\python.exe" run.py %suite% --open
set "rc=%errorlevel%"
echo.
if not "%rc%"=="0" echo Есть ошибки. Прочитайте сообщения выше и раздел README.md.
pause
exit /b %rc%
:failed
echo Проверьте установку Python и доступ к сети. См. README.md.
pause
exit /b 1
