@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

rem Версия читается автоматически из database.py (APP_VERSION) - править вручную больше не нужно
set "APP_VERSION="
for /f "usebackq tokens=3 delims== " %%a in (`findstr /C:"APP_VERSION: str = " database.py`) do set "APP_VERSION=%%~a"
if not defined APP_VERSION set "APP_VERSION=6.1"

echo ========================================================
echo   Сборка LegalPlanner v%APP_VERSION% - Юридический планер
echo ========================================================
echo.

if not exist "main.py" goto :no_main
if not exist "database.py" goto :no_db
if not exist "app_icon.ico" goto :no_icon

set "PY_CMD="
where python >nul 2>&1
if %errorlevel%==0 set "PY_CMD=python"
if defined PY_CMD goto :py_ok

where py >nul 2>&1
if %errorlevel%==0 set "PY_CMD=py -3"
if defined PY_CMD goto :py_ok

echo [ОШИБКА] Python не найден в системе!
echo Установите Python с сайта https://www.python.org/downloads/
echo и ОБЯЗАТЕЛЬНО поставьте галочку "Add python.exe to PATH".
echo.
pause
exit /b 1

:no_main
echo [ОШИБКА] В папке не найден файл main.py!
echo Убедитесь, что архив распакован в обычную папку и файл называется строго main.py.
echo.
pause
exit /b 1

:no_db
echo [ОШИБКА] В папке не найден файл database.py!
echo Убедитесь, что архив распакован в обычную папку и файл называется строго database.py.
echo.
pause
exit /b 1

:no_icon
echo [ОШИБКА] В папке не найден файл иконки app_icon.ico!
echo Распакуйте все файлы из архива сборки в эту папку и повторите запуск.
echo.
pause
exit /b 1

:py_ok
echo [1/5] Очистка кеша предыдущей сборки...
if exist "build" rmdir /s /q "build"
if exist "__pycache__" rmdir /s /q "__pycache__"
if exist "LegalPlanner.spec" del /f /q "LegalPlanner.spec"
if exist "dist\LegalPlanner.exe" del /f /q "dist\LegalPlanner.exe"

echo [2/5] Проверка виртуального окружения...
if exist ".venv\Scripts\python.exe" goto :venv_ok
%PY_CMD% -m venv .venv
if errorlevel 1 goto :err_venv

:venv_ok
echo [3/5] Обновление pip и установка customtkinter + pillow + openpyxl + pypdf + pypdfium2 + pyinstaller...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install customtkinter pillow openpyxl pypdf pypdfium2 pyinstaller
if errorlevel 1 goto :err_pip

echo [4/5] Чистая сборка LegalPlanner v%APP_VERSION% с фирменной иконкой...
".venv\Scripts\pyinstaller.exe" --noconfirm --clean --onefile --windowed --name "LegalPlanner" --icon="app_icon.ico" --add-data "app_icon.ico;." --collect-all customtkinter --collect-all openpyxl --collect-all pypdf --collect-all pypdfium2 main.py
if errorlevel 1 goto :err_build

if exist "LegalPlanner_Guide.html" copy /y "LegalPlanner_Guide.html" "dist\LegalPlanner_Guide.html" >nul

echo.
echo [5/5] ГОТОВО! Собрана версия v%APP_VERSION%.
echo Готовые файлы находятся здесь: %~dp0dist\
echo   - LegalPlanner.exe
echo   - LegalPlanner_Guide.html
echo Скопируйте их в рабочую папку с заменой старых файлов.
echo.
explorer "%~dp0dist"
pause
exit /b 0

:err_venv
echo [ОШИБКА] Не удалось создать виртуальное окружение.
echo.
pause
exit /b 1

:err_pip
echo [ОШИБКА] Ошибка при установке библиотек. Проверьте подключение к интернету.
echo.
pause
exit /b 1

:err_build
echo [ОШИБКА] Ошибка при сборке .exe через PyInstaller.
echo.
pause
exit /b 1
