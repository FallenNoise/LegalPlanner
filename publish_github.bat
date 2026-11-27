@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "APP_VERSION=1.11"
set "TAG_NAME=v%APP_VERSION%"
set "DEFAULT_REPO=https://github.com/FallenNoise/LegalPlanner.git"
set "DEFAULT_MSG=feat: release v%APP_VERSION% - completed KPI counter, auto-expanding subtask input, GitHub publish script"

echo ========================================================
echo   Публикация LegalPlanner %TAG_NAME% на GitHub
echo ========================================================
echo.

where git >nul 2>&1
if errorlevel 1 goto :no_git

if not exist ".gitignore" goto :no_gitignore
if not exist "main.py" goto :no_sources
if not exist "database.py" goto :no_sources

git config --global core.quotepath false >nul 2>&1

if exist ".git" goto :git_ready

echo [1/5] Инициализация нового Git-репозитория в текущей папке...
git init -b main
if errorlevel 1 goto :err_git

set "REPO_URL="
set /p "REPO_URL=Вставьте HTTPS-ссылку репозитория или нажмите Enter для %DEFAULT_REPO%: "
if not defined REPO_URL set "REPO_URL=%DEFAULT_REPO%"

git remote add origin "%REPO_URL%"
if errorlevel 1 goto :err_git
goto :check_remote

:git_ready
echo [1/5] Найден существующий Git-репозиторий.

:check_remote
git remote get-url origin >nul 2>&1
if not errorlevel 1 goto :stage_files

set "REPO_URL="
set /p "REPO_URL=Remote origin не задан. Вставьте ссылку репозитория или нажмите Enter для %DEFAULT_REPO%: "
if not defined REPO_URL set "REPO_URL=%DEFAULT_REPO%"
git remote add origin "%REPO_URL%"
if errorlevel 1 goto :err_git

:stage_files
echo [2/5] Подготовка файлов к коммиту с учетом .gitignore...
git add .
echo.
echo Список файлов к отправке:
git status -s
echo.
echo ПРОВЕРЬТЕ: среди файлов НЕ должно быть .db, attachments, backups и .exe.
set "CONFIRM="
set /p "CONFIRM=Продолжить публикацию %TAG_NAME% на GitHub? [Y/n]: "
if /i "%CONFIRM%"=="n" goto :cancelled
if /i "%CONFIRM%"=="no" goto :cancelled
if /i "%CONFIRM%"=="н" goto :cancelled
if /i "%CONFIRM%"=="нет" goto :cancelled

set "COMMIT_MSG="
set /p "COMMIT_MSG=Текст коммита или Enter для стандартного: "
if not defined COMMIT_MSG set "COMMIT_MSG=%DEFAULT_MSG%"

echo.
echo [3/5] Создание коммита...
git diff --cached --quiet
if errorlevel 1 goto :do_commit
echo Изменений для нового коммита нет - переходим к тегу и отправке.
goto :do_tag

:do_commit
git commit -m "%COMMIT_MSG%"
if errorlevel 1 goto :err_git

:do_tag
echo [4/5] Установка тега %TAG_NAME%...
git tag -f -a "%TAG_NAME%" -m "Release %TAG_NAME%"
if errorlevel 1 goto :err_git

echo [5/5] Отправка ветки main и тегов на GitHub...
git push -u origin main
if errorlevel 1 goto :err_push
git push origin "%TAG_NAME%" --force
if errorlevel 1 goto :err_push

echo.
echo ========================================================
echo   ГОТОВО! Версия %TAG_NAME% опубликована на GitHub.
echo ========================================================
echo.

where gh >nul 2>&1
if errorlevel 1 goto :open_release_web
if not exist "dist\LegalPlanner.exe" goto :open_release_web

set "DO_GH_REL="
set /p "DO_GH_REL=Найден GitHub CLI и dist\LegalPlanner.exe. Опубликовать Release с .exe сейчас? [Y/n]: "
if /i "%DO_GH_REL%"=="n" goto :done
if /i "%DO_GH_REL%"=="н" goto :done

if exist "dist\LegalPlanner_Guide.html" goto :gh_with_guide
gh release create "%TAG_NAME%" "dist\LegalPlanner.exe" --title "LegalPlanner %TAG_NAME%" --notes "Релиз LegalPlanner %TAG_NAME%"
if errorlevel 1 goto :open_release_web
goto :done

:gh_with_guide
gh release create "%TAG_NAME%" "dist\LegalPlanner.exe" "dist\LegalPlanner_Guide.html" --title "LegalPlanner %TAG_NAME%" --notes "Релиз LegalPlanner %TAG_NAME%"
if errorlevel 1 goto :open_release_web
goto :done

:open_release_web
echo Чтобы прикрепить готовый dist\LegalPlanner.exe к релизу %TAG_NAME%,
echo откройте страницу создания релиза на GitHub в браузере.
set "OPEN_WEB="
set /p "OPEN_WEB=Открыть страницу нового релиза %TAG_NAME% в браузере? [Y/n]: "
if /i "%OPEN_WEB%"=="n" goto :done
if /i "%OPEN_WEB%"=="н" goto :done
start "" "https://github.com/FallenNoise/LegalPlanner/releases/new?tag=%TAG_NAME%"

:done
echo.
pause
exit /b 0

:no_git
echo [ОШИБКА] Git не найден в системе!
echo Установите Git с https://git-scm.com/downloads/win и повторите запуск.
echo.
pause
exit /b 1

:no_gitignore
echo [ОШИБКА] В папке отсутствует файл .gitignore!
echo Для защиты рабочих баз .db и вложений публикация без .gitignore заблокирована.
echo.
pause
exit /b 1

:no_sources
echo [ОШИБКА] В папке не найдены main.py или database.py!
echo.
pause
exit /b 1

:cancelled
echo Публикация отменена пользователем.
echo.
pause
exit /b 0

:err_push
echo.
echo [ОШИБКА] Не удалось отправить изменения на GitHub.
echo Проверьте интернет, авторизацию в окне Git Credential Manager и адрес origin.
echo Если на GitHub уже есть удаленные коммиты, выполните: git pull --rebase origin main
echo.
pause
exit /b 1

:err_git
echo.
echo [ОШИБКА] Сбой при выполнении команды Git.
echo.
pause
exit /b 1
