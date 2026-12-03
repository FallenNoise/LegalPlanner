@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

rem Версия читается автоматически из database.py (APP_VERSION) - править вручную больше не нужно
set "APP_VERSION="
for /f "usebackq tokens=3 delims== " %%a in (`findstr /C:"APP_VERSION: str = " database.py`) do set "APP_VERSION=%%~a"
if not defined APP_VERSION set "APP_VERSION=2.8"
set "TAG_NAME=v%APP_VERSION%"
set "DEFAULT_REPO=https://github.com/FallenNoise/LegalPlanner.git"
set "DEFAULT_MSG=feat: release v%APP_VERSION% - printable individual task card for management reporting with stages, comments, attachments and full work journal"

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

echo [1/6] Инициализация Git в текущей папке и привязка к репозиторию...
git init -b main
if errorlevel 1 goto :err_git

set "REPO_URL="
set /p "REPO_URL=Вставьте HTTPS-ссылку репозитория или нажмите Enter для %DEFAULT_REPO%: "
if not defined REPO_URL set "REPO_URL=%DEFAULT_REPO%"

git remote add origin "%REPO_URL%"
if errorlevel 1 goto :err_git
goto :sync_remote_history

:git_ready
echo [1/6] Найден существующий Git-репозиторий.
git remote get-url origin >nul 2>&1
if not errorlevel 1 goto :sync_remote_history

set "REPO_URL="
set /p "REPO_URL=Remote origin не задан. Вставьте ссылку репозитория или нажмите Enter для %DEFAULT_REPO%: "
if not defined REPO_URL set "REPO_URL=%DEFAULT_REPO%"
git remote add origin "%REPO_URL%"
if errorlevel 1 goto :err_git

:sync_remote_history
echo [2/6] Синхронизация истории с GitHub origin/main...
git fetch origin main >nul 2>&1
if errorlevel 1 goto :stage_files
git rev-parse --verify origin/main >nul 2>&1
if errorlevel 1 goto :stage_files
echo Подтягиваем базу коммитов origin/main с сохранением всех новых локальных файлов...
git reset --soft origin/main
if errorlevel 1 goto :stage_files

:stage_files
echo [3/6] Подготовка файлов к коммиту с учетом .gitignore...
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
echo [4/6] Создание коммита...
git diff --cached --quiet
if errorlevel 1 goto :do_commit
echo Изменений для нового коммита нет - переходим к тегу и отправке.
goto :do_tag

:do_commit
git commit -m "%COMMIT_MSG%"
if errorlevel 1 goto :err_git

:do_tag
echo [5/6] Установка тега %TAG_NAME%...
git tag -f -a "%TAG_NAME%" -m "Release %TAG_NAME%"
if errorlevel 1 goto :err_git

echo [6/6] Отправка ветки main и тега %TAG_NAME% на GitHub...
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

gh release view "%TAG_NAME%" >nul 2>&1
if not errorlevel 1 goto :gh_upload_existing
if exist "dist\LegalPlanner_Guide.html" goto :gh_with_guide
gh release create "%TAG_NAME%" "dist\LegalPlanner.exe" --title "LegalPlanner %TAG_NAME%" --notes "Релиз LegalPlanner %TAG_NAME%: печать карточки отдельной задачи для доклада руководству (полная карточка: реквизиты, этапы с комментариями, вложения, полный журнал хода работы). Подробности в CHANGELOG.md"
if errorlevel 1 goto :open_release_web
goto :done

:gh_with_guide
gh release create "%TAG_NAME%" "dist\LegalPlanner.exe" "dist\LegalPlanner_Guide.html" --title "LegalPlanner %TAG_NAME%" --notes "Релиз LegalPlanner %TAG_NAME%: печать карточки отдельной задачи для доклада руководству (полная карточка: реквизиты, этапы с комментариями, вложения, полный журнал хода работы). Подробности в CHANGELOG.md"
if errorlevel 1 goto :open_release_web
goto :done

:gh_upload_existing
echo Релиз %TAG_NAME% уже существует на GitHub - обновляем прикрепленные файлы...
if exist "dist\LegalPlanner_Guide.html" goto :gh_upload_both
gh release upload "%TAG_NAME%" "dist\LegalPlanner.exe" --clobber
if errorlevel 1 goto :open_release_web
goto :done

:gh_upload_both
gh release upload "%TAG_NAME%" "dist\LegalPlanner.exe" "dist\LegalPlanner_Guide.html" --clobber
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
echo.
pause
exit /b 1

:err_git
echo.
echo [ОШИБКА] Сбой при выполнении команды Git.
echo.
pause
exit /b 1
