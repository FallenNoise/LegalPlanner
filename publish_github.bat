@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

rem Версия читается автоматически из database.py (APP_VERSION) - править вручную не нужно
set "APP_VERSION="
for /f "usebackq tokens=3 delims== " %%a in (`findstr /C:"APP_VERSION: str = " database.py`) do set "APP_VERSION=%%~a"
if not defined APP_VERSION set "APP_VERSION=7.1"

set "REPO_URL=https://github.com/FallenNoise/LegalPlanner.git"
set "REPO_WEB=https://github.com/FallenNoise/LegalPlanner"
set "TAG_NAME=v%APP_VERSION%"
set "TAG_EXISTED=0"
set "COMMIT_MSG_FILE=%TEMP%\lp_commit_msg_%RANDOM%.txt"
set "TAG_MSG_FILE=%TEMP%\lp_tag_msg_%RANDOM%.txt"

echo ======================================================================
echo   Публикация / обновление релиза LegalPlanner %TAG_NAME% на GitHub
echo ======================================================================
echo.

echo [1/6] Проверка Git и ключевых файлов проекта...
where git >nul 2>&1
if errorlevel 1 goto :no_git
if not exist "main.py" goto :no_files
if not exist "database.py" goto :no_files
if not exist ".gitignore" goto :no_gitignore
if exist "dist\LegalPlanner.exe" goto :step2
echo [ВНИМАНИЕ] Файл dist\LegalPlanner.exe не найден.
echo Если нужно заменить .exe в релизе, сначала запустите build_exe.bat.
echo.

:step2
echo [2/6] Синхронизация репозитория с origin/main и тегами...
if exist ".git" goto :git_exists
echo Локальная папка .git не найдена - привязываем папку поверх истории origin/main...
git init
if errorlevel 1 goto :err_git
git branch -M main
git remote add origin "%REPO_URL%"
git fetch origin --tags --force
if errorlevel 1 goto :err_fetch
git reset --soft origin/main
if errorlevel 1 goto :err_git
goto :git_ready

:git_exists
git remote get-url origin >nul 2>&1
if errorlevel 1 git remote add origin "%REPO_URL%"
git fetch origin --tags --force
if errorlevel 1 goto :err_fetch

:git_ready
rem Страховка: убираем из индекса пользовательские и временные файлы, если попадали ранее
git rm -r --cached --ignore-unmatch legal_planner.db legal_planner.db-wal legal_planner.db-shm attachments backups planner_config.json dist build .venv LegalPlanner.spec "*.xlsx" "*.zip" "LegalPlanner_Templates_*.json" "LegalPlanner_EmailTemplates_*.json" "LegalPlanner_Directories_*.json" "legal_email_templates_*.json" "legal_templates_*.json" "legal_directories_*.json" >nul 2>&1

echo.
echo [3/6] Подготовка изменений и проверка безопасности коммита...
git add -A
if errorlevel 1 goto :err_git
echo.
echo --- Файлы в коммите (git status --short) ---
git status --short
echo --------------------------------------------
echo ПРОВЕРЬТЕ: в списке НЕ должно быть *.db, attachments/, backups/, planner_config.json, *.exe, *.xlsx, *.zip, *.json!
echo.

git rev-parse -q --verify "refs/tags/%TAG_NAME%" >nul 2>&1
if not errorlevel 1 set "TAG_EXISTED=1"
if "%TAG_EXISTED%"=="1" goto :tag_replace_notice
echo [РЕЖИМ] Будет создан новый тег и релиз %TAG_NAME%.
goto :ask_confirm

:tag_replace_notice
echo [РЕЖИМ ЗАМЕНЫ РЕЛИЗА] Тег %TAG_NAME% уже существует на GitHub.
echo Он будет перенесён на свежий коммит со всеми исправлениями (--force).

:ask_confirm
echo.
set "CONFIRM="
set /p "CONFIRM=Продолжить публикацию %TAG_NAME% на GitHub? (Y/N): "
if /i not "%CONFIRM%"=="Y" goto :cancelled

echo.
echo [4/6] Формирование коммита со всеми изменениями и исправлениями...
git diff --cached --quiet
if not errorlevel 1 goto :no_new_changes

if "%APP_VERSION%"=="7.1" goto :write_v71_msg
if "%APP_VERSION%"=="7.0" goto :write_v70_msg
if "%APP_VERSION%"=="6.9" goto :write_v69_msg
if "%APP_VERSION%"=="6.8" goto :write_v68_msg
if "%APP_VERSION%"=="6.7" goto :write_v67_msg
if "%APP_VERSION%"=="6.6" goto :write_v66_msg
if "%APP_VERSION%"=="6.5" goto :write_v65_msg
if "%APP_VERSION%"=="6.4" goto :write_v64_msg
if "%APP_VERSION%"=="6.3" goto :write_v63_msg
if "%APP_VERSION%"=="6.2" goto :write_v62_msg
if "%APP_VERSION%"=="6.1" goto :write_v61_msg
if "%APP_VERSION%"=="6.0" goto :write_v60_msg
if "%APP_VERSION%"=="5.9" goto :write_v59_msg
if "%APP_VERSION%"=="5.8" goto :write_v58_msg
if "%APP_VERSION%"=="5.7" goto :write_v57_msg
if "%APP_VERSION%"=="5.6" goto :write_v56_msg
if "%APP_VERSION%"=="5.5" goto :write_v55_msg
if "%APP_VERSION%"=="5.4" goto :write_v54_msg
if "%APP_VERSION%"=="5.3" goto :write_v53_msg
if "%APP_VERSION%"=="5.2" goto :write_v52_msg
if "%APP_VERSION%"=="5.1" goto :write_v51_msg
if "%APP_VERSION%"=="5.0" goto :write_v50_msg
if "%APP_VERSION%"=="4.9" goto :write_v49_msg
if "%APP_VERSION%"=="4.8" goto :write_v48_msg
if "%APP_VERSION%"=="4.7" goto :write_v47_msg
if "%APP_VERSION%"=="4.6" goto :write_v46_msg
if "%APP_VERSION%"=="4.5" goto :write_v45_msg
if "%APP_VERSION%"=="4.4" goto :write_v44_msg
if "%APP_VERSION%"=="4.3" goto :write_v43_msg
if "%APP_VERSION%"=="4.2" goto :write_v42_msg
if "%APP_VERSION%"=="4.1" goto :write_v41_msg
if "%APP_VERSION%"=="4.0" goto :write_v40_msg
if "%APP_VERSION%"=="3.5" goto :write_v35_msg
if "%APP_VERSION%"=="3.4" goto :write_v34_msg
if "%APP_VERSION%"=="3.3" goto :write_v33_msg
if "%APP_VERSION%"=="3.2" goto :write_v32_msg
if "%APP_VERSION%"=="3.1" goto :write_v31_msg
if "%APP_VERSION%"=="3.0" goto :write_v30_msg
echo Release %TAG_NAME%: LegalPlanner v%APP_VERSION%> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v71_msg
echo Release v7.1: Universal Year-Round Statistics — arbitrary date range, year picker, category and general-task slices, click-to-filter registry, adaptive business/festive view and strict A4 HTML report> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v7.1:>> "%COMMIT_MSG_FILE%"
echo - feat(db,stats): upgrade get_period_wrapped_stats() with get_available_stats_years(), arbitrary custom date ranges (date_from/date_to with adaptive weekly or monthly chart buckets), category_filter and group_id_filter slices>> "%COMMIT_MSG_FILE%"
echo - feat(db,reports): upgrade export_wrapped_to_html() to generate a clean business A4 executive report by default (festive_mode=False) and an optional festive postcard with snow (festive_mode=True)>> "%COMMIT_MSG_FILE%"
echo - feat(ui,stats): evolve PeriodSummaryDialog into universal "Статистика работы" with year dropdown, custom date range inputs, Category and General Task filters, clickable top categories/counterparties/groups to filter main registry, adaptive business/festive header (zero CPU in business mode) and 1-click "Праздничный вид" toggle>> "%COMMIT_MSG_FILE%"
echo - feat(ui,nav): rename filter-bar and Morning Briefing buttons to "Статистика" while keeping the festive holiday banner pill opening year-end festive view>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 7.1, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v70_msg
echo Release v7.0: Jubilee New Year Edition — LegalPlanner Wrapped (Year/Period Summary with persistent-pool animated snow/garland/fireworks hero, HiDPI PIL activity chart, printable HTML/A4 card) and Festive Animated Documentation> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения юбилейного релиза v7.0:>> "%COMMIT_MSG_FILE%"
echo - feat(db,wrapped): add get_period_wrapped_stats() (Year/PrevYear/Quarter/Month/All-time KPIs, monthly/weekly activity buckets, peak period, active days streak, top categories/counterparties/groups, earned period title) and offline printable export_wrapped_to_html() with SVG chart and toggleable canvas snow>> "%COMMIT_MSG_FILE%"
echo - feat(ui,wrapped): add PeriodSummaryDialog ("Итоги года / Итоги периода") with persistent Canvas object pool hero (snow, twinkling garland, fireworks burst at sub-millisecond frame cost), period switcher, 6 pastel KPI tiles, 2x HiDPI PIL bar chart, clipboard summary copy and A4 HTML card export>> "%COMMIT_MSG_FILE%"
echo - feat(ui,entry): add always-accessible "Итоги" button in filter bar, festive "Итоги года" golden pill in holiday banner and quick trigger in MorningBriefingDialog>> "%COMMIT_MSG_FILE%"
echo - docs(festive): overhaul LegalPlanner_Guide.html into New Year 2027 Jubilee Edition with full-page canvas snowfall, twinkling CSS garland bulbs, interactive fireworks button, snow/garland toggles, frosted winter backdrop and clean A4 print mode>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 7.0, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v69_msg
echo Release v6.9: Many-to-Many General Tasks (Arrays) — checkbox builder, large PIL banner icons, Title(N) card badges, clear standalone distinction, composable filters and Windows modal minimize fix> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v6.9:>> "%COMMIT_MSG_FILE%"
echo - feat(db,groups): add many-to-many task_group_members table, task_link_groups.color_idx, one-time automatic migration of legacy task_links, composable SQL link_group_id filter (-1 standalone, -2 grouped, positive group_id) and renumber/swap support>> "%COMMIT_MSG_FILE%"
echo - feat(ui,banners): render colored group banners with crisp 15px icons and large 24px PIL rounded Filter/Edit buttons, replace #ID pair badges on cards with General Task Title (N) pills and add multi-lane offset connectors + dashed pass-through on left rail>> "%COMMIT_MSG_FILE%"
echo - feat(ui,standalone): visually highlight standalone (ungrouped) cards with crisp border and "Отдельная" pill plus quick Standalone/Grouped filters in LinkGroupsManagerDialog>> "%COMMIT_MSG_FILE%"
echo - feat(ui,dialogs): add LinkGroupsManagerDialog ("Связки" button in registry header), checkbox-driven LinkGroupEditDialog (title, auto-expanding basis, 16 diverse PIL color swatches in 2x8 grid, task checklist) and TaskGroupsPickerDialog ("В связки" in card right panel)>> "%COMMIT_MSG_FILE%"
echo - fix(ui,windows): globally release Tk grab and withdraw transient modal dialogs on root minimize (_hide_modals_for_minimize/_restore_modals_after_minimize) so Windows always restores the app from taskbar>> "%COMMIT_MSG_FILE%"
echo - feat(search,reports): index General Tasks in registry search, Ctrl+K global search, HTML reports and Excel Sheet 2 (column O)>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 6.9, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v68_msg
echo Release v6.8: Clean Zero-Scroll Card UX — flush right edge, inline compact formatting toolbar in Description header, 1-click and click-in-text expand, responsive compaction (1240-1920px) and S2 collapsed summary> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v6.8:>> "%COMMIT_MSG_FILE%"
echo - refactor(ui,card): remove external scroll_card_body and duplicate "На всю панель" button to restore flush right-edge alignment and crisp closed border on txt_description>> "%COMMIT_MSG_FILE%"
echo - feat(ui,toolbar): add ultra_compact mode to RichTextToolbar and embed formatting controls directly into the Description header row alongside "Редактор">> "%COMMIT_MSG_FILE%"
echo - feat(ui,card): add clean 1-click collapse/expand and temporary click-in-text auto-expand preserving cursor position without breaking mouse drag selection, with Esc/button/task-switch restore under Win32 WM_SETREDRAW>> "%COMMIT_MSG_FILE%"
echo - fix(ui,responsive): tighten top chrome and card metadata heights (25px inputs, 20px quick dates, 26px entity, 34px start title, adaptive title cap for 768p/860p/1080p, minsize 1240x720 and right pane minsize=520) so all header buttons, Description and action buttons remain fully visible>> "%COMMIT_MSG_FILE%"
echo - fix(ui,s2): make _refresh_card_collapsed_summary fully S2-aware for Frozen and Postponed deadline pills>> "%COMMIT_MSG_FILE%"
echo - perf(ui,card): cut per-click CTk.configure() calls ~3.5x while preserving pastel right-panel tinting — convert 14 fixed card buttons to themed cached PIL rounded buttons, make ultra_compact RichTextToolbar a constant-bg pill capsule, merge bg_color+border_color updates and skip hidden collapsed summary and redundant state/color/progress reconfigures>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 6.8, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v67_msg
echo Release v6.7: Smart Hybrid UI, async Library preview, S2 Paused Deadlines (Заморожена / Отложена) and overhauled 8-KPI Excel report> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v6.7:>> "%COMMIT_MSG_FILE%"
echo - perf(ui,d1): add Win32 WM_SETREDRAW (suspend_widget_redraw), 2x/4x supersampled cached PIL rounded buttons (make_pil_rounded_btn) and checkboxes (make_pil_rounded_checkbox), keeping 1 rounded CTkFrame per card and native tk internals across tasks, subtasks, attachments, logs and Library>> "%COMMIT_MSG_FILE%"
echo - perf(ui,detail): restore pastel right-panel color syncing to selected task card by converting 15 invisible card layout containers and labels to native tk widgets (-27 canvases) wrapped in atomic WM_SETREDRAW>> "%COMMIT_MSG_FILE%"
echo - perf(library): convert shelf catalog to native buttons, cache 5 OptionMenu values in _select_doc(), and move heavy indexing, Pillow/PDF rendering and rich-block parsing to cancellable background threads via thread-safe queue.Queue>> "%COMMIT_MSG_FILE%"
echo - feat(statuses,s2): freeze deadlines and subtasks for "Заморожена" (exclude from Burning/Overdue/Briefing, icy badge) and defer "Отложена" until deadline date X with gentle "Пора вернуться" reminder in Morning Briefing, Calendar and HTML/Excel reports>> "%COMMIT_MSG_FILE%"
echo - fix(excel,reports): overhaul Excel (.xlsx) management report — 8-KPI 2x4 vivid dashboard ("Всего" + "В работе" + S2 statuses), auto-include completed tasks in full exports, fix category "В работе" formula, add S2 row colors/statuses on Sheets 2-3, fix left-to-right BarChart axes, suppress overlapping/zero chart labels, size charts flush under tables (15.7cm) and move Doughnut legend to bottom>> "%COMMIT_MSG_FILE%"
echo - fix(ui,kpi): default created-date period to "Все" on startup/DB reload and auto-clear date filter when clicking any KPI tile so task count always matches KPI counters 1:1>> "%COMMIT_MSG_FILE%"
echo - feat(ui,card): make Description field auto-expanding up to 1400px (~65 lines) inside scrollable card body (scroll_card_body) with sticky bottom links/actions bar, auto-hidden inner scrollbar, smooth wheel forwarding and quick "На всю панель" toggle>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 6.7, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v66_msg
echo Release v6.6: Updated KPI Dashboard ("Всего" and "В работе" first), vivid 8-tile palette and high-contrast dropdown/context menu selection across all 24 themes> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v6.6:>> "%COMMIT_MSG_FILE%"
echo - feat(dashboard,db): add in_progress counter to get_dashboard_stats() and case-insensitive PY_LOWER dashboard_filter="in_progress" to get_tasks(), preserving overdue metric for Morning Briefing and Excel>> "%COMMIT_MSG_FILE%"
echo - feat(ui,dashboard): rename first KPI card to "Всего" (all non-completed tasks), replace "Просрочено" card with "В работе" (tasks with status "В работе") placed directly after "Всего", and synchronize slice labels and HTML report KPI strip>> "%COMMIT_MSG_FILE%"
echo - style(dashboard,themes): give all 8 KPI tiles distinct high-contrast hues (slate/blue/crimson/purple/gold/cyan/bronze/emerald) preserved across all 24 themes including festive ones, with 6px accent bar and 2px/3px borders>> "%COMMIT_MSG_FILE%"
echo - fix(ui,menus): enforce high-contrast hover/selection colors (#1d4ed8/#2563eb bg + #ffffff activeforeground) on all CTkOptionMenu dropdowns (apply_option_menu_dropdown_style + pre-open sync) and tk.Menu context menus across all 24 light and dark themes>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 6.6, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v65_msg
echo Release v6.5: Expanded 8-card KPI Dashboard (add Ожидание ответа, Заморожена, Отложена), built-in Заморожена status and synchronized HTML/Excel reports> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v6.5:>> "%COMMIT_MSG_FILE%"
echo - feat(dashboard,db): add STATUS_WAITING, STATUS_FROZEN and STATUS_POSTPONED constants, seed protected "Заморожена" status automatically into existing and new DBs, extend get_dashboard_stats() and get_tasks() with case-insensitive PY_LOWER status filters>> "%COMMIT_MSG_FILE%"
echo - feat(ui,dashboard): expand top KPI dashboard to 8 balanced single-row cards (Все в работе, Горит, Просрочено, Процессуальный срок, Ожидание ответа, Заморожена, Отложена, Выполнено) with auto-clearing conflicting status/focus filters on card click>> "%COMMIT_MSG_FILE%"
echo - feat(reports): synchronize printable HTML registry KPI strip and Excel status badge palette with Ожидание ответа, Заморожена and Отложена>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 6.5, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v64_msg
echo Release v6.4: Fix hidden Priority/Deadline row in Task Card, Library fullscreen + auto-fit columns, Legal Deadline Calculator RF and clean showcase README> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v6.4:>> "%COMMIT_MSG_FILE%"
echo - fix(card,layout): move quick_dates strip from row 7 to row 8 in card_meta_frame so Priority dropdown and Deadline input/calendar/clear controls in row 7 are never overlapped>> "%COMMIT_MSG_FILE%"
echo - feat(library,ui): open LibraryDialog maximized by default, add content-based auto-fit for all 3 columns (_autofit_columns, _compute_autofit_sash_positions), toolbar "Автоширина" button, 46-char shelf labels and dynamic card wraplengths>> "%COMMIT_MSG_FILE%"
echo - feat(deadlines,legal): add RF Legal/Procedural Deadline Calculator (calculate_legal_deadline_ru, 12 APK/GPK/GK/59-FZ presets, art. 193 GK RF holiday rollover, DeadlineCalculatorDialog accessible from top toolbar button and Calendar)>> "%COMMIT_MSG_FILE%"
echo - docs(readme,release): rewrite README.md into clean structured project showcase (removing version changelog walls), bump APP_VERSION to 6.4, update build_exe.bat, publish_github.bat, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v63_msg
echo Release v6.3: Auto-expanding Task Title field (up to 7 lines without scrollbar) and Win32 native CF_UNICODETEXT clipboard fix> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v6.3:>> "%COMMIT_MSG_FILE%"
echo - fix(ui,card): make Task Title field (txt_title) auto-expand smoothly from 46px to 168px (~7 lines) using displaylines + ypixels DPI scaling on typing, paste, cut, task load, tab switch, meta uncollapse and window/splitter resize without showing an unwanted vertical scrollbar>> "%COMMIT_MSG_FILE%"
echo - fix(clipboard,win32): replace Tk cached clipboard with direct Win32 CF_UNICODETEXT API (with OpenClipboard retry loop) across all Entry/Text widgets and dialog copy buttons to prevent stale previous clipboard paste on Windows>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 6.3, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html (New Year festive edition)>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v62_msg
echo Release v6.2: All 24 interactive themes, eternal holiday calendar, UI rendering performance optimization and New Year styled docs> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v6.2:>> "%COMMIT_MSG_FILE%"
echo - feat(themes,dates): add eternal get_holiday_dynamic_info(group_id, today) for all 11 festive groups with auto-calculated Victory (1945) and Constitution (1993) anniversaries, annual countdowns and full-width header badges>> "%COMMIT_MSG_FILE%"
echo - feat(effects,interactive): add unified interactive layer for all 10 remaining theme groups, 4-mode cursor-reactive garland, clean sweep reset, themed celebration bursts, adaptive status-bar controls (FESTIVE_THEME_CONTROLS) and remove dashed top lines in New Year Dark>> "%COMMIT_MSG_FILE%"
echo - perf(ui,db): lazy per-tab detail palette sync, visual signature caching on tabs/buttons/KPI/toolbars, cached SmoothScrollableFrame inner window, chunked rendering for logs and attachments, native tk.Label on flat texts, cached directory names and logs_count in get_tasks>> "%COMMIT_MSG_FILE%"
echo - docs(release): New Year festive styling for LegalPlanner_Guide.html (with toggleable CSS snow and live countdown), README.md and CHANGELOG.md for v6.2>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v61_msg
echo Release v6.1: Maximum Holiday New Year Themes (Light/Dark), Eternal Year Countdown Badge, Accumulating Snowdrift, Growing Snowman, Live Garland and Fireworks> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v6.1:>> "%COMMIT_MSG_FILE%"
echo - feat(themes,new_year): redesign New Year Light ("Зимняя сказка и пряничное золото") and Dark ("Рождественская ночь и северное сияние") palettes, festive card pastels, crimson/emerald/gold accents and 4-color frost_garland header stripe>> "%COMMIT_MSG_FILE%"
echo - feat(themes,new_year): add eternal get_new_year_info(today) header countdown and holiday greeting badge working automatically for every future year (leap years included)>> "%COMMIT_MSG_FILE%"
echo - feat(effects,new_year): implement accumulating sculpted 2-layer snowdrift (higher at edges, status-bar safe center), cursor snow digging with splash particles, snow-dusted mini Christmas tree and 3-stage growing snowman in right corner>> "%COMMIT_MSG_FILE%"
echo - feat(effects,interactive): add live cursor-reactive garland with 4 switchable modes (wave/twinkle/rainbow/calm), snowflake swirl wind, 36-spark fireworks pool on task/subtask completion and New Year mini-controls in status bar (Салют / Гирлянда / Смести снег)>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 6.1, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v60_msg
echo Release v6.0: Combo Mail Module (SMTP/EML/Outlook/Webmail), Windows SSL/IMAP UTF-7, editable Email Templates and Counterparty E-mail> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v6.0:>> "%COMMIT_MSG_FILE%"
echo - feat(email,core): add Combo Mail module (SMTP SSL/STARTTLS Mail.ru/Yandex/Gmail/custom, Windows ROOT/CA SSL + skip-verify option, IMAP Sent Modified UTF-7, .eml X-Unsent and Outlook COM drafts, Webmail helper, .zip packing, auto log_email_sent)>> "%COMMIT_MSG_FILE%"
echo - feat(email,templates): add editable email_templates table in SQLite with safe placeholder rendering, subject templates, reorder, duplicate, restore defaults, JSON export/import, EmailTemplatesManagerFrame tab in TemplatesDialog and quick "Шаблоны..." button in EmailComposeDialog>> "%COMMIT_MSG_FILE%"
echo - feat(directories,email): add contact_email field to Counterparties/Objects directory with auto-migration, JSON export/import and automatic recipient resolution for multi-counterparty tasks and Library docs>> "%COMMIT_MSG_FILE%"
echo - fix(ui,email): adaptive EmailComposeDialog layout (guaranteed body minsize, hidden empty SMTP mode bar, capped scrollable attachments list), 67th HiDPI icon "mail", buttons in Task Card, Documents tab and Library>> "%COMMIT_MSG_FILE%"
echo - chore(release): update v6.0 build_exe.bat, publish_github.bat (in-place published release update flow), README.md, CHANGELOG.md, .gitignore and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v59_msg
echo Release v5.9: Multi-counterparty sync in Library, 2-column Theme Selector, unclipped Birthday badge and unified Counterparties/Objects label> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v5.9:>> "%COMMIT_MSG_FILE%"
echo - fix(library,counterparty): split multi-value addressees in facets and filters, auto-sync task attachments on entity_ref update and inherit newly added task counterparties immediately>> "%COMMIT_MSG_FILE%"
echo - feat(library,counterparty): enable multi-select counterparty picker in Library metadata and bulk edit, propagate directory rename/delete to attachments and library_documents, raise addressee shelf limit to 30>> "%COMMIT_MSG_FILE%"
echo - feat(ui,themes): redesign ThemeSelectorDialog into 2-column resizable split layout (full-height unobstructed theme list on left, compact active-theme and effects sidebar on right) with scroll preservation>> "%COMMIT_MSG_FILE%"
echo - fix(ui,header,card): move festive header badge (Birthday age counter, Halloween, Constitution) to full-width bar in header_card with anchor=w so icon and text never clip, and unify field label to "Контрагенты / Объекты">> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 5.9, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v58_msg
echo Release v5.8: Multi-counterparty picker in Task Card, original Halloween (Oct 31) and Birthday (Jul 9, 1987) themes with live age counter> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v5.8:>> "%COMMIT_MSG_FILE%"
echo - feat(card,counterparty): support selecting and entering multiple counterparties/objects via "; " with checkboxes, quick add from search, removable chips and multi-token directory counts/rename/delete>> "%COMMIT_MSG_FILE%"
echo - feat(themes,halloween): add original Halloween Dark/Light themes (Oct 31) with spiderwebs, jack-o-lantern festoons, animated flying bats, pumpkin icon/medallion and Oct 28-Nov 1 auto-suggest>> "%COMMIT_MSG_FILE%"
echo - feat(themes,birthday): add personal Birthday Dark/Light themes (Jul 9, 1987) with live age counter (current age, upcoming age and countdown), bunting/balloons/confetti engine, cake icon/medallion and Jul 7-11 auto-suggest>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 5.8 (24 themes, 11 effect engines, 66 HiDPI icons), update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v57_msg
echo Release v5.7: Strict Charter Fund auto-classify (+EGRN), context menu, batch shelf move, saved collections and edition auto-archive> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v5.7:>> "%COMMIT_MSG_FILE%"
echo - feat(library,charter): add 7th subsection "ЕГРН", strict non-charter stop-list and one-click reset_charter cleanup in Auto-classify>> "%COMMIT_MSG_FILE%"
echo - feat(library,ux): add right-click context menu, Shift+click range selection, batch shelf/status bar, drag-to-shelf, "Мои подборки", quick meta bar with citation copy and keyboard navigation>> "%COMMIT_MSG_FILE%"
echo - feat(library,diff): add automatic previous-edition lookup (Diff) and one-click auto-archiving prompt for old Charter editions>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 5.7, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v56_msg
echo Release v5.6: Charter Fund ("Уставной фонд") in Library, document lifecycle statuses and smart contextual upload> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v5.6:>> "%COMMIT_MSG_FILE%"
echo - feat(library,charter): dedicated "Уставные и приказы" shelf and "Уставной фонд" catalog section with 6 subsections (Устав и редакции, Приказы Минобрнауки / Учредителя, Внутренние приказы и ЛНА, ЕГРЮЛ / Регистрация / ИНН, Доверенности и полномочия, Прочие уставные)>> "%COMMIT_MSG_FILE%"
echo - feat(library,status): document validity status (Действующий / Архивный / Проект) with color badges on cards, quick relevance filter bar and bulk editing support>> "%COMMIT_MSG_FILE%"
echo - feat(library,ux): smart contextual Add and Drag-and-Drop directly into active charter subsection (attachments/library/charter/), auto-classification of charter documents and SQLite auto-migration>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 5.6, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v55_msg
echo Release v5.5: Library Rich Preview, Legacy .doc support and exclusive/Ctrl+click Catalog filters> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v5.5:>> "%COMMIT_MSG_FILE%"
echo - feat(library,doc): pure-Python legacy .doc support (OLE2/CFBF PieceTable CP1251/UTF-16LE, RTF/DOCX/HTML auto-detect), full-text search, auto-requisites and Diff>> "%COMMIT_MSG_FILE%"
echo - feat(library,preview): universal rich formatter for DOCX/DOC/PDF/RTF/ODT/XLSX, visual PDF default, printable A4 HTML and async hardened Windows "Как в Word" 1:1 render>> "%COMMIT_MSG_FILE%"
echo - fix(library,filters): exclusive single-click switching across catalog sections, Ctrl+click multi-filter stacking, removable active-filter chips bar and wraplength empty state>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 5.5, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v54_msg
echo Release v5.4: Library Pro — visual PDF scan preview (pypdfium2), F3 match navigation, merge PDF/scans in Dossier, 50-card pagination + PanedWindow memory, quality filters, file relink and Duplicates Cleanup Wizard> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v5.4:>> "%COMMIT_MSG_FILE%"
echo - feat(library,preview): add Prev/Next match navigation with live counter ("3 из 14") and F3 / Shift+F3 hotkeys in text preview, highlighting active match in vivid orange>> "%COMMIT_MSG_FILE%"
echo - feat(library,pdf): add visual PDF scan page preview via pypdfium2 (render_pdf_page_image, get_pdf_page_count) with page flipper ("Стр. 1 / N") and "Вид: Скан / Текст" mode switch>> "%COMMIT_MSG_FILE%"
echo - feat(library,dossier): add merge_documents_to_pdf() using pypdf + Pillow to combine PDFs and image scans (PNG/JPG/TIFF/WEBP) into a single "Досье_объединённое.pdf" inside ZIP/folder Dossiers or standalone PDF export>> "%COMMIT_MSG_FILE%"
echo - feat(library,perf): add 50-card paginated batch loading ("Показать ещё" / "Все") and persistent PanedWindow column ratios saved in SQLite settings (library_sash_ratios)>> "%COMMIT_MSG_FILE%"
echo - feat(library,quality): add quick catalog quality filter chips ("Без реквизитов", "Сканы без текста"), in-place file relinking (relink_library_document) preserving tags/summary/requisites, and _LibraryDuplicatesWizardDialog (SHA-256 grouped cleanup wizard)>> "%COMMIT_MSG_FILE%"
echo - chore(build,release): add pypdfium2^>=4.0.0 to requirements.txt and build_exe.bat (--collect-all pypdfium2), bump APP_VERSION to 5.4, update publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v53_msg
echo Release v5.3: Smart Library upgrade (auto-extraction of document numbers, dates, cadastral and court case numbers, side-by-side Diff comparison HTML report, in-place file rename with task log and Win32 Drag and Drop)> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v5.3:>> "%COMMIT_MSG_FILE%"
echo - feat(library,db): add extract_legal_requisites() parser for document numbers (No. 1861/51, 4A-2026), dates (numeric and Russian verbal dates), cadastral numbers (XX:XX:XXXXXXX:XXX incl. underscore filenames) and court case numbers (A32-..., civil/admin cases), integrated into add_attachment(), add_attachment_bytes(), add_library_document() and auto_classify_library_documents()>> "%COMMIT_MSG_FILE%"
echo - feat(library,diff): add compare_library_documents() using stdlib difflib with word-level inline diff and interactive printable HTML report (Side-by-Side / Unified / Only differences toggle) + header "Сравнить" button in LibraryDialog>> "%COMMIT_MSG_FILE%"
echo - feat(library,rename): add rename_library_document() and _LibraryRenameDialog to rename files on disk and in SQLite while preserving metadata/tags/index and automatically logging renames in the linked task journal>> "%COMMIT_MSG_FILE%"
echo - feat(library,dnd): enable Win32 Explorer Drag and Drop directly into LibraryDialog (_install_win32_file_drop) for instant import to attachments/library/ with auto-indexing and auto-requisites>> "%COMMIT_MSG_FILE%"
echo - feat(icons): add crisp HiDPI Duotone "diff" icon (64 vector icons total)>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 5.3, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v52_msg
echo Release v5.2: New "Библиотека документов" section (unified archive, full-text search across DOCX/PDF/XLSX/RTF/ODT/TXT, inline preview, standalone documents, Dossier export and duplicate detection)> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v5.2:>> "%COMMIT_MSG_FILE%"
echo - feat(library,db): add unified Library backend (library_documents table in attachments/library/, safe auto-migration of attachments metadata and full-text index columns, SHA-256 duplicate detection, doc_type directory integration, full-text extraction for DOCX/PDF via pypdf/XLSX/ODT/RTF/TXT/HTML, smart auto-classification, bulk metadata edit, copy-to-task and Dossier export to .zip/folder with HTML + Excel inventory)>> "%COMMIT_MSG_FILE%"
echo - feat(library,ui): add full-featured 3-column LibraryDialog window with fullscreen toggle, live catalog shelves (doc type, addressee, category, format, tags, year, favorites, duplicates, missing), scoped full-text search with snippets, inline image (Pillow) and highlighted text/PDF preview, bulk meta editor, copy-to-task picker, Dossier builder and 5th "Виды документов" tab in DirectoriesDialog>> "%COMMIT_MSG_FILE%"
echo - feat(icons): add crisp HiDPI Duotone "library" icon (63 vector icons total)>> "%COMMIT_MSG_FILE%"
echo - chore(build,release): add pypdf to requirements.txt and build_exe.bat (--collect-all pypdf), bump APP_VERSION to 5.2, update publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v51_msg
echo Release v5.1: Overhauled "Torzhestvennaya Yuridicheskaya Klassika" and "Constitution Day RF" themes (delicate state/paper card shades, olive branch and tricolor-gold perimeter frames, header holiday badge)> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v5.1:>> "%COMMIT_MSG_FILE%"
echo - feat(themes): redesign official theme into "Торжественная юридическая классика" — Dark Mode (#121824 midnight blue, #1C2536 panels, #D4AF37 matte gold primary accent with #121824 high-contrast text/icons, #8C6D1F bronze borders, #F3F4F6/#9CA3AF text) and Light Mode (#F8F6F0 ivory, #FFFFFF surfaces, #6B1D2F deep wine accent, #C59B27 antique gold badges, #1F2937 anthracite text, #E2DCD0 warm sand borders)>> "%COMMIT_MSG_FILE%"
echo - feat(themes): add 8 delicate paper-classical card shades (ivory, light parchment, pale olive, dusty wine, warm pearl, cream gold, soft sage, powder sand) and 8 midnight-classical dark card shades>> "%COMMIT_MSG_FILE%"
echo - feat(effects,icons): replace official frame with graceful olive branch garland along top and left/right edges with softly glowing golden olives and drifting narrow olive leaf particles, plus new midnight-gold olive branch emblem and HiDPI medallion>> "%COMMIT_MSG_FILE%"
echo - feat(themes,effects): redesign Constitution Day RF theme ("Торжественная государственная классика") with royal blue, Kremlin burgundy/crimson and matte leaf gold, 8 low-saturation official-state card shades, neat tricolor + matte gold framing along top and left/right edges, and celebratory header badge "12 декабря — День Конституции РФ" with vector scales icon>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 5.1, update build_exe.bat, publish_github.bat, README.md, CHANGELOG.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v50_msg
echo Release v5.0 (Jubilee): Full-Skin Theme Design Systems (20 themes), 9 unique holiday garlands and particles, vivid HiDPI holiday medallions and smooth lag-free Win32 click-through overlay> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения юбилейного релиза v5.0:>> "%COMMIT_MSG_FILE%"
echo - feat(themes): introduce Full-Skin Theme Design Systems across all 20 themes (THEME_SKIN_PROFILES) with dynamic corner_radius (6-15px), primary CTA/tab/toggle accents, KPI dashboard tinting and sleek 5px decorative header ribbons>> "%COMMIT_MSG_FILE%"
echo - feat(effects): implement 9 visually distinct thematic perimeter garlands and particle types (pine/ornaments/snowflakes, laurel/stars/shields, floral vine/mimosa/petals, wavy Georgian ribbon/fireworks, tricolor pennant bunting/flags, autumn branch/rowan berries/maple and oak leaves, golden filigree/scales, state laurel medallions/crests, executive architectural frame/diamonds)>> "%COMMIT_MSG_FILE%"
echo - feat(icons): add vivid 4x-supersampled HiDPI holiday medallions (get_holiday_badge_icon, get_theme_version_icon) across ThemeSelectorDialog, version badge v5.0, header subtitle, toolbar button, status pill and unique themed emblems next to the Scales of Justice>> "%COMMIT_MSG_FILE%"
echo - fix(overlay,perf): fix overlay startup visibility on saved festive themes (remove transient() on overrideredirect, defer creation until after maximize, enforce IsWindow/ShowWindow SW_SHOWNOACTIVATE, persist festive_effect_scope) and eliminate list scroll/navigation freezes via scroll-active hover/tooltip/overlay yielding, fast-path border-only card hover, 52ms GDI cadence with dt_scale and cached Win32 handles>> "%COMMIT_MSG_FILE%"
echo - feat(ui): replace all remaining tiny Unicode checkmarks and pictograms across ThemeSelectorDialog, Calendar, Morning Briefing, PIN Lock, Templates, Directories, RichTextToolbar, search/sort/subtask controls with 62 crisp HiDPI Duotone icons (incl. check_circle, no_highlight, alert, dot)>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 5.0, add Jubilee v5.0 showcase banners in README.md and LegalPlanner_Guide.html, update build_exe.bat, publish_github.bat and CHANGELOG.md>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v49_msg
echo Release v4.9: 20 themes (Dark/Light + 9 festive/seasonal in Dark/Light), dedicated Themes button, stable full-window overlay, particle density slider and holiday date auto-suggestion> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v4.9:>> "%COMMIT_MSG_FILE%"
echo - feat(themes): add 18 ready festive and seasonal themes in Dark and Light editions (New Year, Feb 23, Mar 8, May 9, Jun 12, Golden Autumn, Dec 3 Lawyer Day, Dec 12 Constitution Day, Official/Departmental), dedicated Themes toolbar button and remove placeholder list from UI>> "%COMMIT_MSG_FILE%"
echo - fix(overlay,ui): fix UI freeze and disappearing garlands on live theme switch via non-modal ThemeSelectorDialog (deferred button click, no grab_set deadlock), two-phase Dark/Light switch, isolated ctypes.WinDLL, GetAncestor(GA_ROOT) + GW_HWNDPREV Win32 Z-order and resilient animation tick>> "%COMMIT_MSG_FILE%"
echo - fix(perf): rewrite all 9 festive renderers to persistent Canvas object pools (canvas.move and targeted itemconfigure, zero delete-all per frame) with defer_tick during card/tab/view switches and skip redundant ctk.set_appearance_mode calls>> "%COMMIT_MSG_FILE%"
echo - fix(layout): switch top_container and header_card to strict top-to-bottom pack layout with 125-150 percent DPI compact button widths so header bar, 6 KPI cards and filter bar never shift or disappear>> "%COMMIT_MSG_FILE%"
echo - feat(ux): add particle density slider (20-150 percent) in ThemeSelectorDialog, calendar date holiday auto-suggestion bar on startup, DB reload sync for new settings and 10 new Duotone HiDPI icons>> "%COMMIT_MSG_FILE%"
echo - docs(release): update README.md, LegalPlanner_Guide.html, CHANGELOG.md, build_exe.bat and publish_github.bat for v4.9>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v48_msg
echo Release v4.8: Subtask modal validation safety, SQL LIKE escaping, Trash count consistency, link Trash guard and Windows filename sanitization> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v4.8:>> "%COMMIT_MSG_FILE%"
echo - fix(ui): keep SubtaskDetailDialog open and preserve edits when intermediate deadline validation fails (RichTextModalDialog respects False from on_save)>> "%COMMIT_MSG_FILE%"
echo - fix(search): escape SQL LIKE wildcards (percent, underscore, backslash) with ESCAPE in get_tasks and global_search>> "%COMMIT_MSG_FILE%"
echo - fix(trash): align active task and subtask counts across inspect_planner_folder, inspect_backup, import_from_yandex_disk and dashboard stats via _count_db_tasks>> "%COMMIT_MSG_FILE%"
echo - fix(links): reject linking active tasks to tasks currently in Trash in add_task_link>> "%COMMIT_MSG_FILE%"
echo - fix(storage,ui): sanitize Windows-illegal filename characters in add_attachment_bytes and replace runtime assert in _save_current_task with explicit ValueError>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 4.8, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v47_msg
echo Release v4.7: Excel Word/PDF control-char sanitization, resilient JSON imports, 64-bit Win32 Drag-and-Drop and dialog focus hardening> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v4.7:>> "%COMMIT_MSG_FILE%"
echo - fix(excel): sanitize XML-illegal control characters from Word/PDF pastes (0x00-0x1F, 0x7F) across all cells and sheet banners in export_to_xlsx to eliminate IllegalCharacterError>> "%COMMIT_MSG_FILE%"
echo - fix(import): safely parse non-numeric default_days in import_templates_from_json and skip reserved "Все" or invalid entries per-item in import_directories_from_json without aborting import>> "%COMMIT_MSG_FILE%"
echo - fix(win32): declare explicit 64-bit ctypes argtypes/restype for user32.GetParent and shell32.DragAcceptFiles in _install_win32_file_drop>> "%COMMIT_MSG_FILE%"
echo - fix(ui): guard all delayed modal dialog focus timers via _safe_focus_dialog (winfo_exists + TclError protection) and clarify Trash status when manual task ID collides with a trashed task>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 4.7, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v46_msg
echo Release v4.6: Bugfixes for directories/templates UX, Excel safe text export, navigation sync and Git masks> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v4.6:>> "%COMMIT_MSG_FILE%"
echo - fix(directories): load full directory list from DB when choosing replacement on delete even with active search filter; preserve unsaved card edits on quick-add/reorder via sync_opened_task flag>> "%COMMIT_MSG_FILE%"
echo - fix(templates): refresh TemplatesDialog and main app directory dropdowns immediately after JSON template import; abort template save if pending stage validation fails>> "%COMMIT_MSG_FILE%"
echo - fix(navigation): use silent search clear and sync KPI dashboard card highlights in _navigate_to_task>> "%COMMIT_MSG_FILE%"
echo - fix(excel): enforce literal string data_type for all user-entered text cells in export_to_xlsx to prevent accidental Excel formula errors (#NAME?)>> "%COMMIT_MSG_FILE%"
echo - chore(release,git): bump APP_VERSION to 4.6, align .gitignore and publish_github.bat masks with LegalPlanner_Templates_*.json / LegalPlanner_Directories_*.json / legal_report_*.csv, update CHANGELOG, README and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v45_msg
echo Release v4.5: Stability, custom directories in Excel/templates, multi-monitor tooltips and dialog polish> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v4.5:>> "%COMMIT_MSG_FILE%"
echo - fix(directories): re-sync opened task card fields (category, status, priority, entity_ref) from DB on directory rename/transfer and split active vs trash task counters in DirectoriesDialog>> "%COMMIT_MSG_FILE%"
echo - fix(excel,templates): build Excel Dashboard tables, badge colors and charts dynamically from live directories; preserve and auto-register custom categories/priorities on JSON template import; dynamic priority sort weights>> "%COMMIT_MSG_FILE%"
echo - fix(tooltips): prevent stuck topmost tooltips on modal Esc/Alt+Tab/FocusOut via pointer hit-testing and global hooks; add multi-monitor geometry formatting; 100%% tooltip coverage on icon buttons and task card chips>> "%COMMIT_MSG_FILE%"
echo - fix(dialogs,search): fix DatabaseSettingsDialog window height (640x660), restore parent modal grab on nested DatePickerDialog/_DirectoryReplacementDialog close, eliminate double registry refresh on search clear/reset, add clear button and RU Ctrl+C/V/X/A hotkeys across all dialogs>> "%COMMIT_MSG_FILE%"
echo - chore(release,git): bump APP_VERSION to 4.5, ignore *.xlsx/*.zip/json exports in .gitignore, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v44_msg
echo Release v4.4: Hover Tooltips for all buttons across the interface and Search bar clear button> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v4.4:>> "%COMMIT_MSG_FILE%"
echo - feat(ui): add global theme-aware hover tooltip system (ButtonTooltipManager, attach_tooltip) with flicker-free child widget tracking and descriptive hints for all buttons, tabs, KPI cards and dialogs>> "%COMMIT_MSG_FILE%"
echo - feat(search): add quick clear/reset button ("X" and Esc key) directly next to the Search input bar with active state highlight>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 4.4, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v43_msg
echo Release v4.3: Editable Directories Manager (Categories, Statuses, Priorities, Counterparties/Objects) with pastel badge colors, cascade rename/transfer, quick-add buttons in task card and JSON import/export> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v4.3:>> "%COMMIT_MSG_FILE%"
echo - feat(directories): add SQLite directories table with auto-migration and full CRUD for Categories, Statuses, Priorities and Counterparties/Objects (including 9 pastel badge colors, reordering, system item protection and JSON export/import)>> "%COMMIT_MSG_FILE%"
echo - feat(directories): add cascade rename across existing tasks and templates, safe replacement transfer when deleting used items, and restore built-in defaults>> "%COMMIT_MSG_FILE%"
echo - feat(ui): add DirectoriesDialog (top toolbar and Database settings), inline quick-add "+" buttons next to Category/Status/Priority/Counterparty fields in task card and CounterpartyPickerDialog>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 4.3, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v42_msg
echo Release v4.2: Unified Pastel Duotone HiDPI Icon System across all panels, tabs, badges, cards and dialogs (Backup, Sync/Cloud, Database, PIN Lock, Templates, Calendar, Trash and Modals)> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v4.2:>> "%COMMIT_MSG_FILE%"
echo - feat(ui,icons): build unified Pastel Duotone HiDPI vector icon engine (50 semantic icons, 4x supersampling, automatic Light/Dark theme adaptation via CTkImage and global icon cache)>> "%COMMIT_MSG_FILE%"
echo - feat(ui): apply Pastel Duotone icons across the entire main window (all 10 top toolbar buttons with live Moon/Sun theme icon, filters, Active/Completed and Cards/Table toggle groups, task card pin and link badges, right panel tabs, editor, links and card actions, subtasks, documents and work log)>> "%COMMIT_MSG_FILE%"
echo - feat(ui,dialogs): apply consistent Pastel Duotone icons across all secondary dialogs (BackupManagerDialog, DatabaseSettingsDialog with live lock/unlock icon, PortableSyncDialog with drive/cloud tabs, TemplatesDialog, AppLockSettingsDialog, PinUnlockDialog, TrashDialog, CalendarOverviewDialog, DuplicateTaskDialog and RichText modals)>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 4.2, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v41_msg
echo Release v4.1: Full-featured Legal Templates Manager and Editor (create, edit, duplicate, delete, relative RF working-day deadlines, rich formatting, JSON export/import and apply checklist to existing task)> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v4.1:>> "%COMMIT_MSG_FILE%"
echo - feat(templates): upgrade TemplatesDialog into a full-featured 2-mode Legal Templates Library and Editor (Create from scratch, Edit, Duplicate, Delete, Search and Category Filter, restore built-in defaults)>> "%COMMIT_MSG_FILE%"
echo - feat(templates): add relative deadlines for templates and individual subtasks (+N Russian working days per Art. 112 LC RF or calendar days) with automatic deadline calculation on task creation, formatted RichText description editor, interactive stage list builder (add/edit/reorder/comment/delete)>> "%COMMIT_MSG_FILE%"
echo - feat(templates): add 1-click apply template stages to the currently open task and portable JSON export/import of template libraries>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 4.1, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v40_msg
echo Release v4.0: Major consolidated release (Excel .xlsx Dashboard, redesigned Calendar of Affairs, Subtask Deadlines, Morning Briefing, Templates, Pinning, Clipboard/DnD Attachments, Linked Affairs, Ctrl+K Search, 30-day Trash Bin and USB PIN Lock)> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения мажорного релиза v4.0 (объединяет все доработки после v3.5):>> "%COMMIT_MSG_FILE%"
echo - feat(export): full 3-sheet Microsoft Excel (.xlsx) Management Report in pastel planner design (Summary Dashboard with 6 live-formula KPI cards and 2 native charts, 8-color pastel Task Registry, Subtasks and Work Log) plus fixed "X из Y" text format for stages in .xlsx and .csv>> "%COMMIT_MSG_FILE%"
echo - feat(calendar): completely redesigned Calendar of Affairs (CalendarOverviewDialog) in pastel planner theme with guaranteed 62/38 two-column split, monthly KPI pills, color-coded day cells, Today pill, Russian holidays, color legend and interactive Day Events panel with full titles, task description previews, quick date jumps and fixed rendering for completed, overdue and burning tasks>> "%COMMIT_MSG_FILE%"
echo - feat(deadlines): intermediate deadlines per subtask (subtasks.deadline migration) with urgent badges on registry cards, Morning Briefing summary dialog and Russian working-days calculator (Art. 112 LC RF)>> "%COMMIT_MSG_FILE%"
echo - feat(productivity): built-in Legal Templates library (task_templates), task pinning (tasks.is_pinned), task cloning dialog, bidirectional Linked Affairs (task_links) with graphical connector brackets, color-coded link badges and partner card highlighting in the Task Registry, Ctrl+V clipboard screenshots and native Win32 Drag-and-Drop file attachment>> "%COMMIT_MSG_FILE%"
echo - feat(search,safety): Global Search (Ctrl+K on RU/EN layouts across cards, subtasks, full logs and attachment filenames), 30-day soft-delete Trash Bin (tasks.deleted_at) with 1-click restore, and optional PBKDF2-HMAC-SHA256 PIN/password launch lock for USB flash drives with 1-click toggle to disable PIN prompt, free login without PIN and complete PIN removal>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 4.0, update build_exe.bat (openpyxl), publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit


:write_v39_msg
echo Release v3.9: Global search (Ctrl+K), 30-day Trash Bin (soft delete) and optional PIN/password lock for USB flash drive> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v3.9:>> "%COMMIT_MSG_FILE%"
echo - feat(search): add GlobalSearchDialog (Ctrl+K on RU/EN layouts) searching simultaneously across cards, subtasks, subtask comments, full work-log history and attachment filenames with direct jump to matching tab>> "%COMMIT_MSG_FILE%"
echo - feat(trash): add 30-day soft-delete Trash Bin (tasks.deleted_at migration, TrashDialog with 1-click restore, permanent delete, empty trash and silent 30-day auto-purge on startup)>> "%COMMIT_MSG_FILE%"
echo - feat(security): add optional PIN/password launch protection (PBKDF2-HMAC-SHA256 with random salt, PinUnlockDialog on startup and AppLockSettingsDialog in Database settings)>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 3.9, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v38_msg
echo Release v3.8: Task templates, pinned priority tasks, clipboard screenshots and Drag-and-Drop attachments, task cloning and Linked Affairs> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v3.8:>> "%COMMIT_MSG_FILE%"
echo - feat(templates): add task_templates table with 4 built-in legal templates (lease approval, litigation, audit remediation, procurement 44-FZ/223-FZ), TemplatesDialog for 1-click task creation and saving any task as a template>> "%COMMIT_MSG_FILE%"
echo - feat(pin): add tasks.is_pinned migration and clickable pin button on cards and detail header keeping key cases permanently at the top of the registry>> "%COMMIT_MSG_FILE%"
echo - feat(docs): add Ctrl+V clipboard screenshot/file pasting (PIL.ImageGrab) and native Win32 Drag-and-Drop file attachment directly onto the application window>> "%COMMIT_MSG_FILE%"
echo - feat(tasks): add task cloning dialog (DuplicateTaskDialog) with options to copy stages, reset completion flags and clear deadline>> "%COMMIT_MSG_FILE%"
echo - feat(links): add bidirectional Linked Affairs (task_links table, clickable chips in card, LinkTaskDialog search, ID-change preservation and HTML card export)>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 3.8, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v37_msg
echo Release v3.7: Smart deadline control (subtask deadlines, Calendar of Affairs, Morning Briefing and Russian business-days calculator)> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v3.7:>> "%COMMIT_MSG_FILE%"
echo - feat(subtasks): add intermediate deadlines per subtask (subtasks.deadline migration), quick picker in add/edit dialogs, clickable deadline badges on stage cards and urgent stage alerts on registry cards and HTML/Excel reports>> "%COMMIT_MSG_FILE%"
echo - feat(ui): add interactive visual Calendar of Affairs (CalendarOverviewDialog) displaying task and subtask deadlines by month with direct one-click jump to tasks>> "%COMMIT_MSG_FILE%"
echo - feat(ui): add Morning Briefing dialog (overdue tasks, burning tasks, urgent intermediate stages and awaiting-response counter) with live badge and optional startup popup>> "%COMMIT_MSG_FILE%"
echo - feat(dates): add Russian federal holidays and working-days calculator (Art. 112 LC RF) to DatePickerDialog and quick deadline buttons (+3, +5, +10 working days)>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 3.7, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v36_msg
echo Release v3.6: Executive Excel (.xlsx) management report with dashboard, charts, 8-color pastel palette and fixed stages progress format> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v3.6:>> "%COMMIT_MSG_FILE%"
echo - fix(export): format stages progress as "X из Y" with explicit text format in both .xlsx and .csv so Excel never converts stage fractions like 5/6 into calendar dates>> "%COMMIT_MSG_FILE%"
echo - feat(export): add full native Excel (.xlsx) Management Report (3 sheets: Dashboard with 6 live-formula pastel KPI cards, category/status summaries and 2 native charts; 8-color pastel Task Registry with badges, progress percent, autofilter and A4 print layout; Subtasks with comments and recent Work Log)>> "%COMMIT_MSG_FILE%"
echo - feat(ui): upgrade top toolbar button to "Excel (.xlsx)" with .xlsx as default export format and fixed .csv as optional second format>> "%COMMIT_MSG_FILE%"
echo - chore(build,release): add openpyxl to requirements.txt and build_exe.bat, bump APP_VERSION to 3.6, update publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v35_msg
echo Release v3.5: Sort by last modified by default (newest first), unified neutral-pastel UI, distinct tactile buttons and instant task switching> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v3.5 (включая доработки v3.4):>> "%COMMIT_MSG_FILE%"
echo - feat(registry): add "Последнее изменение" (updated_at) sorting and make it default on app startup and DB reload so the most recently edited task always appears first>> "%COMMIT_MSG_FILE%"
echo - feat(db,ui): store second-precision timestamps in tasks.updated_at (with clean HH:MM display), update updated_at on every task/subtask/attachment/log change (including delete_log), and auto-promote modified tasks to top in real time>> "%COMMIT_MSG_FILE%"
echo - feat(registry): show last-modified timestamp ("Изм.") on cards, add "Изменена" column in Table view and show updated time in hover tooltip; add smart "Сначала свежие / Сначала старые" direction toggle>> "%COMMIT_MSG_FILE%"
echo - feat(ui): unified neutral-pastel design system across the app (8-color task cards, dynamic pastel-synced right detail panel, pastel KPI cards, tonal action buttons, and distinct separated tactile buttons/tabs with borders and HiDPI icons)>> "%COMMIT_MSG_FILE%"
echo - perf(ui): lazy on-demand rendering for Subtasks, Documents and Work Log tabs plus SmoothScrollableFrame.sync_layout and RichTextDisplay forced recalculation to eliminate blank tab rendering>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 3.5, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v34_msg
echo Release v3.4: Unified neutral-pastel UI (registry, synced detail panel, KPI and toolbar), instant task switching and reliable tab rendering fix> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v3.4:>> "%COMMIT_MSG_FILE%"
echo - feat(ui): introduce unified neutral-pastel design system across the entire app (8-color task cards, dynamic pastel-synced right detail panel, pastel KPI cards, tonal action buttons, and distinct separated tactile buttons with individual borders/accents for tabs and view switches in Light and Dark themes)>> "%COMMIT_MSG_FILE%"
echo - perf(ui): switch Subtasks, Documents and Work Log tabs to lazy on-demand rendering with indexed logs_count in get_task_by_id so switching tasks is instant>> "%COMMIT_MSG_FILE%"
echo - fix(tabs): add SmoothScrollableFrame.sync_layout and forced RichTextDisplay recalculation on tab switch to eliminate blank/clipped rendering when switching from Card to Subtasks>> "%COMMIT_MSG_FILE%"
echo - perf(ui): optimize card selection highlight to O(1), reuse shared CTkFont cache and replace unrounded inner layout wrappers with lightweight tk.Frame>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 3.4, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v33_msg
echo Release v3.3: Zero-Scroll Task Card, collapsible requisites block, wrapped inputs and live tab counters> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v3.3:>> "%COMMIT_MSG_FILE%"
echo - feat(card): redesign Task Card into compact Zero-Scroll layout where all fields fit on one screen without vertical outer scrolling>> "%COMMIT_MSG_FILE%"
echo - feat(card): upgrade Title and Counterparty/Case fields to 2-line word-wrapped inputs so text stays visible inside borders>> "%COMMIT_MSG_FILE%"
echo - feat(card): add 1-click collapsible Requisites block with color-coded summary strip (saved in SQLite settings) to give up to 85%% height to Description>> "%COMMIT_MSG_FILE%"
echo - feat(ui): add live badge counters on right-panel tabs (Subtasks, Documents, Work Log) and tighten spacing across all tabs>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 3.3, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v32_msg
echo Release v3.2: hybrid Cards/Table task registry, multiline wrapping and draggable splitter> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v3.2:>> "%COMMIT_MSG_FILE%"
echo - feat(registry): add hybrid Cards/Table view switcher (Cards by default, saved in SQLite settings)>> "%COMMIT_MSG_FILE%"
echo - feat(registry): Card view with full wrapped text for every field (ID, priority, status, deadline, category, title, counterparty/case, stages, files, created date), semantic color strips and sort bar>> "%COMMIT_MSG_FILE%"
echo - feat(registry): Table view 2.0 with multiline wrapped cells (dynamic DPI rowheight), proportional auto-resizing columns and full-details hover tooltip>> "%COMMIT_MSG_FILE%"
echo - feat(ui): draggable horizontal splitter between Task Registry and Detail Panel (ratio saved in SQLite settings)>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 3.2, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v31_msg
echo Release v3.1: fix subtask input auto-expand and enlarge header version badge> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Изменения релиза v3.1:>> "%COMMIT_MSG_FILE%"
echo - fix(subtasks): fix auto-expanding new-subtask input height (count 1.0..end displaylines + ypixels DPI scaling, min 56px up to 210px, prevent top line clipping)>> "%COMMIT_MSG_FILE%"
echo - feat(ui): enlarge and restyle header version badge to match main title and brand emblem proportions, make clickable to open guide>> "%COMMIT_MSG_FILE%"
echo - chore(release): bump APP_VERSION to 3.1, update build_exe.bat, publish_github.bat, CHANGELOG.md, README.md and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"
goto :do_commit

:write_v30_msg
echo Release v3.0: cloud sync, focus mode, date presets and all Yandex Disk fixes> "%COMMIT_MSG_FILE%"
echo.>> "%COMMIT_MSG_FILE%"
echo Включены все изменения и прошедшие коммиты исправлений релиза v3.0:>> "%COMMIT_MSG_FILE%"
echo - feat(cloud): auto-detect cloud folders (Yandex Disk, Mail.ru, OneDrive, Google Drive, Dropbox) and direct Yandex Disk REST API sync>> "%COMMIT_MSG_FILE%"
echo - feat(ui): Concentration mode ("В работе"), 1/3/6/12m created-date presets (1m default), Completed section, rounded HiDPI tabs>> "%COMMIT_MSG_FILE%"
echo - perf(sync): incremental SHA-256 manifest sync, 2-thread parallel transfer, ZIP_STORED for precompressed files>> "%COMMIT_MSG_FILE%"
echo - fix(ui): thread-safe Lock+Queue polling and modal grab release to fix Windows minimize/restore deadlock during sync>> "%COMMIT_MSG_FILE%"
echo - fix(yandex-sync): preserve Windows TCP Auto-Tuning, support system proxy/redirects, verify remote file on lost HTTP 201, instant socket abort via abort_sync_cancel>> "%COMMIT_MSG_FILE%"
echo - fix(yandex-sync): split attachments over 2MB into .part chunks with automatic 512KB adaptive fallback, SHA-256 verification, deduplication and chunk-level resume>> "%COMMIT_MSG_FILE%"
echo - chore(build,docs): python -m pip in build_exe.bat, force tag update in publish_github.bat, updated CHANGELOG, README and LegalPlanner_Guide.html>> "%COMMIT_MSG_FILE%"

:do_commit
git commit -F "%COMMIT_MSG_FILE%"
if errorlevel 1 goto :err_commit
if exist "%COMMIT_MSG_FILE%" del /f /q "%COMMIT_MSG_FILE%" >nul 2>&1
goto :step5

:no_new_changes
echo [ИНФО] Новых незакоммиченных файлов нет - используем текущий коммит HEAD.

:step5
echo.
echo [5/6] Отправка ветки main и обновление тега %TAG_NAME% на GitHub...
git push -u origin main
if errorlevel 1 goto :err_push

echo LegalPlanner %TAG_NAME% - Юридический планер (сборный релиз со всеми исправлениями)> "%TAG_MSG_FILE%"
git tag -f -a "%TAG_NAME%" -F "%TAG_MSG_FILE%"
if errorlevel 1 goto :err_tag
if exist "%TAG_MSG_FILE%" del /f /q "%TAG_MSG_FILE%" >nul 2>&1

git push origin "%TAG_NAME%" --force
if errorlevel 1 goto :err_tag_push

echo.
echo [6/6] ГОТОВО! Код и тег %TAG_NAME% обновлены на GitHub.
if "%TAG_EXISTED%"=="1" goto :open_edit_release
echo Открываю страницу создания релиза %TAG_NAME%...
start "" "%REPO_WEB%/releases/new?tag=%TAG_NAME%&title=LegalPlanner+%TAG_NAME%"
goto :open_dist

:open_edit_release
echo [ОБНОВЛЕНИЕ ОПУБЛИКОВАННОГО РЕЛИЗА %TAG_NAME%]
echo Тег %TAG_NAME% перенесён на новый коммит, открываю страницу редактирования релиза...
where gh >nul 2>&1
if not errorlevel 1 echo Совет: при установленном GitHub CLI можно также обновить файлы командой: gh release upload %TAG_NAME% dist\LegalPlanner.exe LegalPlanner_Guide.html --clobber
echo В браузере (GitHub Releases):
echo   1. Удалите старый LegalPlanner.exe и старый LegalPlanner_Guide.html (крестик справа).
echo   2. Перетащите обновлённые dist\LegalPlanner.exe и LegalPlanner_Guide.html (и .zip при публикации исходников).
echo   3. При необходимости обновите текст описания и нажмите кнопку "Update release".
start "" "%REPO_WEB%/releases/edit/%TAG_NAME%"

:open_dist
if exist "dist" explorer "%~dp0dist"
echo.
pause
exit /b 0

:cancelled
echo Публикация отменена пользователем.
pause
exit /b 0

:no_git
echo [ОШИБКА] Git не найден в системе! Установите Git for Windows: https://git-scm.com/
pause
exit /b 1

:no_files
echo [ОШИБКА] В текущей папке не найдены main.py или database.py!
pause
exit /b 1

:no_gitignore
echo [ОШИБКА] Не найден файл .gitignore! Публикация остановлена ради безопасности вашей базы данных.
pause
exit /b 1

:err_fetch
echo [ОШИБКА] Не удалось связаться с GitHub (git fetch). Проверьте интернет и авторизацию Git.
pause
exit /b 1

:err_git
echo [ОШИБКА] Ошибка выполнения команды Git.
pause
exit /b 1

:err_commit
if exist "%COMMIT_MSG_FILE%" del /f /q "%COMMIT_MSG_FILE%" >nul 2>&1
echo [ОШИБКА] Не удалось создать коммит. Проверьте user.name и user.email в настройках Git.
pause
exit /b 1

:err_push
echo [ОШИБКА] Не удалось отправить ветку main на GitHub (git push).
echo Если на GitHub есть коммиты, которых нет локально, выполните: git pull --rebase origin main
pause
exit /b 1

:err_tag
if exist "%TAG_MSG_FILE%" del /f /q "%TAG_MSG_FILE%" >nul 2>&1
echo [ОШИБКА] Не удалось создать или обновить тег %TAG_NAME%.
pause
exit /b 1

:err_tag_push
echo [ОШИБКА] Не удалось отправить тег %TAG_NAME% на GitHub.
pause
exit /b 1
