# CLAUDE.md — Контекст разработки проекта «Юридический планер» (LegalPlanner)

Этот файл предназначен для быстрого и точного продолжения разработки проекта в Claude (Claude Projects, Claude Code или обычный чат).

---

## 1. Общие сведения о проекте

* **Название:** «Юридический планер / Задачник юрисконсульта» (`LegalPlanner`)
* **Текущая версия:** `2.7`
* **Следующая версия:** `2.8`
* **Платформа:** Windows 10 / 11 (64-bit), разрешение 1920×1080 (стартовый размер окна `1360×820`, `minsize(1100, 680)`)
* **Автор / Копирайт:** `Бойбородов Илья Олегович (FallenNoise), e-mail: fflash08@mail.ru`
* **Назначение:** полностью автономное портативное десктопное приложение (режим флешки / локальной папки) для ведения юридических задач, процессуальных сроков, чек-листов этапов, вложенных документов, журнала хода работы, выгрузки отчётов (Excel CSV / печатный HTML), бэкапов и двустороннего переноса на внешний носитель в 1 клик.

---

## 2. Строгий технический стек и запреты

* **Язык:** Python 3.10+
* **GUI:** `customtkinter` + стандартный `tkinter.ttk.Treeview` (стилизованный через `ttk.Style` с темой `clam` под цвета Dark/Light).
* **БД:** встроенный `sqlite3` (`PRAGMA foreign_keys = ON`, `PRAGMA journal_mode = WAL`, `ON DELETE CASCADE`, пользовательская SQL-функция `PY_LOWER` на базе `str.casefold()` для регистронезависимого поиска по кириллице).
* **Сборка:** `PyInstaller` (`--onefile --windowed --collect-all customtkinter --icon="app_icon.ico" --add-data "app_icon.ico;."`).
* **СТРОГО ЗАПРЕЩЕНО:** добавлять `tkcalendar`, `babel` или тяжёлые внешние зависимости, ломающие сборку `PyInstaller`. Использовать только `customtkinter` и стандартную библиотеку Python (`sqlite3`, `os`, `sys`, `shutil`, `json`, `datetime`, `calendar`, `csv`, `html`, `zipfile`, `tempfile`, `subprocess`, `ctypes`, `tkinter`).

---

## 3. Обязательные правила версионности, релизов и выдачи кода

1. **Схема версионности:** `2.X` — с версии `2.0` при каждом новом релизе увеличивается **второй номер версии** (`2.0` → `2.1` → `2.2` и т. д.), пока пользователь не даст особое распоряжение изменить мажорную версию.
2. **Синхронное обновление версии и документации:** при выпуске новой версии необходимо обновлять:
   * `APP_VERSION` в `database.py` (единый источник истины для `main.py` и HTML-отчёта);
   * `set "APP_VERSION=..."` в `build_exe.bat`;
   * `LegalPlanner_Guide.html` (шапка, блок «История изменений», при необходимости описание функций и развёртывания, футер с копирайтом);
   * `CHANGELOG.md` и `README.md` (для GitHub).
3. **Копирайт:** везде сохранять точную строку `Бойбородов Илья Олегович (FallenNoise), e-mail: fflash08@mail.ru` (статус-бар, HTML-отчёт, `LegalPlanner_Guide.html`, `README.md`, `CHANGELOG.md`).
4. **Обратная совместимость БД:** любые изменения схемы SQLite обязаны мягко применяться к уже существующей пользовательской базе `legal_planner.db` (`CREATE TABLE IF NOT EXISTS` / безопасные миграции) без потери задач, этапов, журнала и вложений.
5. **Полнота кода:** никогда не сокращать код комментариями вроде `# остальной код без изменений`, `...`, `pass`, `TODO`. Пользователь собирает программу на Windows без IDE через `build_exe.bat`, поэтому отдавать готовые цельные файлы (`database.py`, `main.py`, `build_exe.bat`, `LegalPlanner_Guide.html`).

---

## 4. Критические архитектурные инварианты (не сломать при доработках!)

За версии `v1.0 – v2.7` был решён ряд специфичных проблем Windows / Tkinter / CustomTkinter. При внесении изменений обязательно сохранять эти механизмы:

1. **Полная портативность:**
   * `get_base_dir()` возвращает папку рядом с `sys.executable` (при `sys.frozen`) или с `.py`.
   * `get_resource_path()` ищет встроенные ресурсы сначала в `sys._MEIPASS`, затем в `get_base_dir()`.
   * В таблице `attachments` хранятся **только относительные пути** (`attachments/task_<id>/<filename>`), абсолютный путь собирается динамически через `resolve_attachment_path()`.
   * Файл `planner_config.json` лежит рядом с `.exe`; для пути БД по умолчанию `db_path` хранится как `""` (чтобы папка оставалась портативной при смене буквы флешки).
2. **Горячие клавиши на русской раскладке Windows:**
   * Глобальный биндинг `<Control-KeyPress>` проверяет физический Windows `event.keycode` (`65` → Select All, `67` → `<<Copy>>`, `86` → `<<Paste>>`, `88` → `<<Cut>>`) без дублирования на английской раскладке и с игнорированием `AltGr` (`event.state & 0x20000`).
   * Все `CTkEntry` и `CTkTextbox` (включая модальные окна) привязаны к контекстному меню ПКМ (`_bind_context_menu`).
3. **Баг светлой темы в `CustomTkinter`:**
   * `CTkLabel` внутри `CTkScrollableFrame` при переключении `Dark → Light` сохраняет тёмный фон, если не перекрашивать явно.
   * Поэтому используются `SCROLL_BG`, реестры `_card_labels`, `_card_row_frames`, `_card_bg_widgets` и явное обновление `_parent_canvas.configure(bg=scroll_bg)` в `_apply_theme_styles()`.
4. **Надёжное сохранение темы оформления:**
   * Тема хранится в таблице `settings` (`key = 'appearance_mode'`), сбрасывается на диск через `PRAGMA wal_checkpoint(TRUNCATE)`.
   * Читается и применяется **до** `super().__init__()`, повторно синхронизируется через `_ensure_theme_synced()` (`after(80, ...)`) и сохраняется в обработчике `WM_DELETE_WINDOW` (`_on_close`).
5. **Фирменная иконка (`app_icon.ico`):**
   * Многоразмерный ICO (16–256px, золотые Весы правосудия на тёмно-синем щите).
   * Устанавливается `SetCurrentProcessExplicitAppUserModelID` (Windows taskbar) и `apply_window_icon()` с повторным вызовом через 250 мс и 550 мс, чтобы перекрыть отложенный сброс иконки в `CustomTkinter`.
6. **Синтаксис `build_exe.bat`:**
   * **НЕ использовать круглые скобки `(` `)` внутри блоков `IF`** (использовать плоские метки `GOTO`), иначе `cmd.exe` мгновенно закрывается с ошибкой при наличии скобок в тексте `echo`.
   * Перед сборкой очищаются `build/`, `__pycache__/`, `LegalPlanner.spec`, `dist/LegalPlanner.exe`, используется `--clean`. После сборки `LegalPlanner_Guide.html` копируется в `dist/`.
7. **Нумерация задач и сортировка по умолчанию:**
   * При запуске (и после смены/восстановления БД) таблица всегда отсортирована по `ID` по возрастанию (`self.sort_column = "id"`, `self.sort_reverse = False`, SQL `ORDER BY t.id ASC`).
   * Новые задачи получают минимальный свободный ID (`get_next_free_task_id()`).
   * Смена ID (`change_task_id`, включая обмен местами) и массовая перенумерация (`renumber_tasks_sequentially`) атомарно обновляют `tasks`, `subtasks`, `logs`, `attachments.rel_path` и переименовывают папки `attachments/task_<id>/`.
8. **Многострочные этапы:**
   * Каждая строка этапа — отдельный `CTkCheckBox` + многострочный `CTkLabel` с динамическим `wraplength` по `<Configure>` канваса + кнопка `Ред.` / клик по тексту для открытия `SubtaskDetailDialog`.
9. **Безопасные бэкапы, восстановление и 1-клик перенос:**
   * Все копирования БД выполняются через `sqlite3.Connection.backup()`.
   * Восстановление из `.zip` проверяет пути на Zip Slip (`_is_safe_zip_member`) и валидирует SQLite.
   * Перед заменой БД/вложений (при восстановлении или синхронизации) автоматически создаётся страховочный бэкап `backups/pre_restore_safety_*.zip` или `backups/pre_sync_safety_*.zip`, а замена `attachments/` поддерживает откат при блокировке файлов Windows.
10. **Прокрутка списков (v2.7):**
   * На Windows `CustomTkinter` задаёт `yscrollincrement = 1`, поэтому **нельзя** использовать `canvas.yview_scroll(±1, "units")` — это всего 1 пиксель (именно так прокрутка этапов была «очень медленной» до v2.7). Колесо мыши и автопрокрутка работают только в пикселях через `smooth_wheel_scroll()`, `canvas_scroll_pixels()`, `canvas_scroll_offset()`, `canvas_scroll_to_offset()` (константы `WHEEL_STEP_PX`, `WHEEL_COALESCE_MS`, `DRAG_AUTOSCROLL_MS`).
   * Все прокручиваемые списки правой панели (`form_scroll`, `scroll_subtasks`, `scroll_docs`, `scroll_logs`) — `SmoothScrollableFrame` (переопределяет `_mouse_wheel_all`); `RichTextDisplay` пересылает колесо через `smooth_wheel_scroll()` и возвращает `"break"`.
   * `RichTextDisplay.update_height()` пересчитывает высоту только при смене ширины и пропускает виджеты шириной менее 30 px (скрытая вкладка), иначе число строк и высота получаются огромными.
   * `_render_subtasks(task_id, keep_scroll=True)` сохраняет позицию списка при действиях над этапом (чекбокс, `▲▼`, комментарий, правка, удаление); при открытии другой задачи (`keep_scroll=False`) список начинается сверху. Позиция возвращается поэтапно (`_restore_subtask_scroll` с номером поколения), т.к. высоты длинных текстов устаканиваются за несколько проходов.
   * Автопрокрутка при Drag & Drop этапов идёт по таймеру (`_drag_autoscroll_tick`), подсветка рамок меняется только при смене целевой позиции (`_refresh_drag_target`).

---

## 5. Структура файлов проекта (v2.7)

| Файл | Назначение |
| --- | --- |
| `database.py` | Константы (`APP_VERSION`, `CATEGORIES`, `PRIORITIES`, `STATUSES`), утилиты портативности/дат/конфига/дисков и класс `DatabaseManager`. |
| `main.py` | GUI-приложение `LegalPlannerApp` + диалоги `DatePickerDialog`, `SubtaskDetailDialog`, `DatabaseSettingsDialog`, `PortableSyncDialog`, виджет `DashboardCard`. |
| `app_icon.ico` | Многоразмерная юридическая иконка «Весы правосудия». |
| `build_exe.bat` | Автоматический сборщик `dist/LegalPlanner.exe` + копирование `dist/LegalPlanner_Guide.html`. |
| `LegalPlanner_Guide.html` | Автономное руководство пользователя, инструкция по развёртыванию (ПК / флешка / HDD) и полная история версий `v1.0 – v2.7`. |
| `README.md` | Главная страница репозитория GitHub. |
| `CHANGELOG.md` | История версий в формате Markdown. |
| `requirements.txt` | `customtkinter>=5.2.0`, `pyinstaller>=6.0.0`. |
| `.gitignore` | Исключает `*.db*`, `attachments/`, `backups/`, `planner_config.json`, `.venv/`, `build/`, `dist/`, `*.exe`, `*.spec`. |

---

## 6. Схема базы данных SQLite (`legal_planner.db`)

* `tasks`: `id` (PK AUTOINCREMENT), `title`, `description`, `category`, `priority`, `status`, `entity_ref`, `created_at` (`ДД.ММ.ГГГГ ЧЧ:ММ`), `deadline` (ISO `YYYY-MM-DD`), `updated_at`.
* `subtasks`: `id`, `task_id` (FK → `tasks.id` ON DELETE CASCADE), `title`, `is_done` (0/1), `position`, `comment` (с автомиграцией существующих БД).
* `attachments`: `id`, `task_id` (FK → `tasks.id` ON DELETE CASCADE), `filename`, `rel_path`, `added_at`.
* `logs`: `id`, `task_id` (FK → `tasks.id` ON DELETE CASCADE), `note`, `created_at`.
* `settings`: `key` (PK), `value` (хранит `appearance_mode`, `backup_auto_cleanup_enabled`, `backup_keep_count`, `backup_max_age_days`).

---

## 7. Ключевые классы и методы

### `database.py`
* Функции: `get_base_dir`, `get_resource_path`, `parse_date_to_iso`, `format_iso_to_ru`, `calculate_days_left`, `load_configured_db_path`, `save_configured_db_path`, `load_sync_target_dir`, `save_sync_target_dir`, `list_available_drives`, `find_db_file_in_folder`, `inspect_planner_folder`, `validate_sqlite_file`.
* `DatabaseManager`:
  * Настройки: `get_setting`, `set_setting`, `checkpoint`.
  * Задачи и ID: `get_next_free_task_id`, `has_id_gaps`, `create_task`, `update_task`, `delete_task`, `change_task_id`, `renumber_tasks_sequentially`, `get_task_by_id`, `get_tasks`, `get_dashboard_stats`.
  * Этапы: `get_subtasks`, `add_subtask`, `move_subtask`, `move_subtask_to_position`, `update_subtask`, `update_subtask_comment`, `toggle_subtask`, `delete_subtask`, `get_subtasks_progress`.
  * Вложения: `get_task_attachments_dir`, `resolve_attachment_path`, `get_attachments`, `add_attachment`, `delete_attachment`.
  * Журнал: `get_logs`, `add_log`, `delete_log`.
  * Отчёты, бэкапы, очистка и синхронизация: `export_to_csv`, `export_to_html`, `create_backup`, `get_backup_cleanup_settings`, `save_backup_cleanup_settings`, `list_backups`, `get_backups_summary`, `delete_backup_files`, `cleanup_old_backups`, `run_auto_backup_cleanup`, `migrate_database_to`, `inspect_backup`, `restore_from_backup`, `export_portable_to_folder`, `import_data_from_folder`.

### `main.py`
* Утилиты прокрутки (`smooth_wheel_scroll`, `canvas_scroll_pixels`, `canvas_scroll_offset`, `canvas_scroll_to_offset`) и `SmoothScrollableFrame` — быстрая пиксельная прокрутка списков колесом мыши.
* `DatePickerDialog` — встроенный календарь на базе stdlib `calendar`.
* `SubtaskDetailDialog` — просмотр, форматирование, редактирование текста, комментария и точной позиции этапа.
* `SubtaskCommentDialog` — быстрый ввод и редактирование комментария к выполнению этапа.
* `BackupManagerDialog` — менеджер резервных копий с ручной и автоматической очисткой `backups/` (с поддержкой вложенного открытия поверх других диалогов через `owner`).
* `DatabaseSettingsDialog` — подключение/перенос/создание/сброс БД + восстановление из `.zip`.
* `PortableSyncDialog` — 1-клик двусторонний перенос программы и данных между ПК и внешним носителем с автопоиском дисков и сравнением актуальности.
* `DashboardCard` — кликабельная карточка-фильтр дашборда.
* `LegalPlannerApp` — главное окно Master-Detail (левая таблица 60%, правая карточка на 4 вкладках 40%).

---

## 8. Краткая история версий (`v1.0 – v2.7`)

* **v1.0:** базовый релиз (SQLite, Master-Detail UI, дашборд, календарь, RU-хоткеи, CSV/HTML, `.zip`-бэкапы, `build_exe.bat`).
* **v1.1:** исправление тёмного фона подписей в светлой теме `CustomTkinter`.
* **v1.2:** сохранение выбранной темы в таблице `settings`.
* **v1.3:** WAL-чекпоинт темы, исправление скобок в `build_exe.bat`, чистка кеша PyInstaller, копирайт в статус-баре.
* **v1.4:** перенос длинного текста этапов, окно редактирования этапа, отображение версии.
* **v1.5:** окно «База данных» — смена и перенос пути к рабочей БД, `planner_config.json`.
* **v1.6:** редактирование `ID`, обмен номерами, автонумерация без пробелов, кнопка «Нумерация 1..N», версионность `1.X`.
* **v1.7:** восстановление БД и `attachments/` из `.zip`-бэкапа с проверкой и страховочным бэкапом.
* **v1.8:** автосортировка реестра по `ID` по возрастанию при запуске + руководство `LegalPlanner_Guide.html` + клик по справке.
* **v1.9:** фирменная иконка `app_icon.ico` (Весы правосудия) для `.exe`, окна и панели задач Windows.
* **v1.10:** кнопка «Перенос / Носитель» — двусторонний перенос программы и актуальных данных (ПК ⇄ флешка/HDD) в 1 клик.
* **v1.11:** карточка-счётчик «Выполнено» на дашборде и в HTML-отчёте, авторасширяемое многострочное поле ввода промежуточных этапов (`txt_new_subtask`) и скрипт публикации на GitHub (`publish_github.bat`).
* **v2.0:** форматирование текста (жирный, курсив, подчёркивание, 5 цветных маркеров) в модальных окнах и inline-панелях (`RichTextToolbar`, `RichTextModalDialog`), прямое отображение выделенного текста в планере (`RichTextDisplay`) и HTML-отчёте, `update_log`, умный `publish_github.bat`, старт ветки версий `2.X`.
* **v2.1:** фоновый побайтовый прогресс-бар переноса на внешний носитель и обратно (`threading` + `progress_callback` без зависания UI), колонка «Создана» в реестре (`PY_DATE_ISO`), независимые фильтры по дате создания «с» и «по» с календарём и пресетами.
* **v2.2:** запуск в развёрнутом оконном режиме (`state('zoomed')`), мгновенное открытие печатной HTML-формы в браузере по умолчанию через `%TEMP%\LegalPlanner_PrintReports` без диалога сохранения, переработанный современный дизайн (Executive Legal Dark/Light, elevated-карточки, акцентные KPI-полосы, тональная иерархия кнопок, обновлённый HTML-макет).
* **v2.3:** встроенная HD-эмблема «Весы правосудия» (`CTkImage` HiDPI + `tk.PhotoImage` fallback), обновлённая `app_icon.ico`, разноцветные акцентные кнопки верхней панели действий (`pillow` добавлен в `requirements.txt` и `build_exe.bat`).
* **v2.4:** исправление огрехов светлой темы: `create_bordered_option_menu` с 1px рамкой и белым фоном для всех выпадающих списков, контрастные неактивные вкладки (`#475569`), явные границы для чекбоксов, свитча, полей ввода и вспомогательных кнопок (плюс фикс кортежа `'transparent'`).
* **v2.5:** изменение порядка этапов (`move_subtask`, `move_subtask_to_position`, нормализация позиций в `database.py`): сквозная нумерация и Drag & Drop за ручку `⋮ №`, кнопки `▲`/`▼`, выбор точной позиции в `SubtaskDetailDialog`, нумерация этапов в HTML-отчёте.
* **v2.6:** менеджер резервных копий с ручной и автоматической очисткой `backups/` (`BackupManagerDialog`, `list_backups`, `delete_backup_files`, `cleanup_old_backups`, `run_auto_backup_cleanup`, настройки в `settings`, доступ с верхней панели, из `DatabaseSettingsDialog` и `PortableSyncDialog`); комментарии к выполнению этапов (`subtasks.comment` с автомиграцией, `update_subtask_comment`, `SubtaskCommentDialog`, полноширинные карточки этапов с янтарным блоком комментария, поиск и вывод в HTML-отчёте).
* **v2.7:** быстрая пиксельная прокрутка списков (`SmoothScrollableFrame`, `smooth_wheel_scroll`, `canvas_scroll_pixels`; устранён шаг в 1 пиксель из-за `yscrollincrement = 1`), сохранение позиции списка этапов после действий над этапом (`_render_subtasks(..., keep_scroll=True)`), плавная таймерная автопрокрутка при Drag & Drop этапов, кеш ширины в `RichTextDisplay.update_height()`.
