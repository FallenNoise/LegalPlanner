# -*- coding: utf-8 -*-
"""
Модуль работы с локальной базой данных, вложениями, настройками, отчетами и резервными копиями
для приложения «Юридический планер / Задачник юрисконсульта».
"""

from __future__ import annotations

import base64
import calendar
import concurrent.futures
import csv
import difflib
import hashlib
import hmac
import secrets
import html
import imaplib
import io
import http.client
import mimetypes
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
import json
import os
import re
import shutil
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from typing import Any, Callable, Iterator, Optional


# =============================================================================
# Версия и справочники приложения (единый источник истины для database.py и main.py)
# =============================================================================

APP_VERSION: str = "7.1"
LINK_GROUP_COLOR_COUNT: int = 16
DEVELOPER_COPYRIGHT: str = "Бойбородов Илья Олегович (FallenNoise), e-mail: fflash08@mail.ru"
GUIDE_FILENAME: str = "LegalPlanner_Guide.html"
APP_ICON_FILENAME: str = "app_icon.ico"

CATEGORIES: tuple[str, ...] = (
    "Договорная работа",
    "Суды и претензии",
    "Закупки (44-ФЗ / 223-ФЗ)",
    "Недвижимость и реестры",
    "Аренда и контроль оплат",
    "Запросы органов / Прочее",
)

PRIORITIES: tuple[str, ...] = (
    "Низкий",
    "Средний",
    "Высокий",
    "Критический (Процессуальный срок)",
)

PRIORITY_WEIGHTS: dict[str, int] = {
    "Низкий": 1,
    "Средний": 2,
    "Высокий": 3,
    "Критический (Процессуальный срок)": 4,
}

STATUSES: tuple[str, ...] = (
    "Новая",
    "В работе",
    "На согласовании",
    "Ожидание ответа",
    "Заморожена",
    "Отложена",
    "Выполнена",
)

STATUS_IN_PROGRESS = "В работе"
STATUS_COMPLETED = "Выполнена"
STATUS_APPROVAL = "На согласовании"
STATUS_WAITING = "Ожидание ответа"
STATUS_FROZEN = "Заморожена"
STATUS_POSTPONED = "Отложена"
STATUS_PAUSED_CF: frozenset[str] = frozenset({STATUS_FROZEN.casefold(), STATUS_POSTPONED.casefold()})
PRIORITY_PROCEDURAL = "Критический (Процессуальный срок)"

# Палитра пастельных бейджей для записей пользовательских и системных справочников (v4.3)
DIRECTORY_BADGE_COLORS: tuple[dict[str, str], ...] = (
    {"key": "slate",  "label": "Нейтральный",      "light_bg": "#ffffff", "light_fg": "#334155", "dark_bg": "#2d3748", "dark_fg": "#e2e8f0"},
    {"key": "blue",   "label": "Небесно-голубой",  "light_bg": "#cfe2ff", "light_fg": "#1e40af", "dark_bg": "#1e3a63", "dark_fg": "#bfdbfe"},
    {"key": "green",  "label": "Мятно-шалфейный",  "light_bg": "#ccf4da", "light_fg": "#166534", "dark_bg": "#155730", "dark_fg": "#bbf7d0"},
    {"key": "amber",  "label": "Янтарно-песочный", "light_bg": "#fde9a8", "light_fg": "#92400e", "dark_bg": "#4f2607", "dark_fg": "#fde68a"},
    {"key": "violet", "label": "Лавандовый",       "light_bg": "#e4d7fe", "light_fg": "#5b21b6", "dark_bg": "#43216b", "dark_fg": "#e9d5ff"},
    {"key": "teal",   "label": "Бирюзовый",        "light_bg": "#c5f2f8", "light_fg": "#0e7490", "dark_bg": "#165166", "dark_fg": "#a5f3fc"},
    {"key": "peach",  "label": "Персиковый",       "light_bg": "#ffe5c4", "light_fg": "#9a3412", "dark_bg": "#4f200e", "dark_fg": "#fed7aa"},
    {"key": "rose",   "label": "Пудрово-розовый",  "light_bg": "#fce7f3", "light_fg": "#be185d", "dark_bg": "#4c1d36", "dark_fg": "#fbcfe8"},
    {"key": "indigo", "label": "Индиго",           "light_bg": "#d8e0ff", "light_fg": "#3730a3", "dark_bg": "#34308a", "dark_fg": "#c7d2fe"},
)

DIRECTORY_BADGE_COLOR_MAP: dict[str, dict[str, str]] = {
    item["key"]: item for item in DIRECTORY_BADGE_COLORS
}

DOC_TYPES: tuple[str, ...] = (
    "Договор / Доп. соглашение",
    "Письмо / Запрос",
    "Претензия / Иск",
    "Судебный акт",
    "Акт / Протокол / Предписание",
    "ЕГРН / БТИ / Кадастр",
    "Приказ / ЛНА",
    "Отчёт / Расчёт",
    "Доверенность / Уставные",
    "Скан / Схема / Фото",
    "Прочее",
)

# Подразделы раздела «Уставной фонд» в «Библиотеке документов» (v5.6–v5.7)
CHARTER_SECTIONS: tuple[str, ...] = (
    "Устав и редакции",
    "Приказы Минобрнауки / Учредителя",
    "Внутренние приказы и ЛНА",
    "ЕГРЮЛ / Регистрация / ИНН",
    "ЕГРН",
    "Доверенности и полномочия",
    "Прочие уставные",
)

# Статусы актуальности документов (в первую очередь для редакций Устава и приказов, v5.6)
DOC_STATUSES: tuple[str, ...] = (
    "Действующий",
    "Архивный",
    "Проект",
)

DIRECTORY_TYPES: tuple[str, ...] = ("category", "status", "priority", "counterparty", "doc_type")

# Системные значения, к которым привязаны счётчики дашборда, «Выполненные», «Брифинг» и «Концентрация»
SYSTEM_PROTECTED_DIRECTORIES: dict[str, frozenset[str]] = {
    "category": frozenset(),
    "status": frozenset({STATUS_IN_PROGRESS, STATUS_COMPLETED, STATUS_APPROVAL, STATUS_WAITING, STATUS_FROZEN, STATUS_POSTPONED}),
    "priority": frozenset({PRIORITY_PROCEDURAL}),
    "counterparty": frozenset(),
    "doc_type": frozenset(),
}

DEFAULT_DIRECTORY_COLORS: dict[str, dict[str, str]] = {
    "category": {
        "Договорная работа": "blue",
        "Суды и претензии": "rose",
        "Закупки (44-ФЗ / 223-ФЗ)": "green",
        "Недвижимость и реестры": "indigo",
        "Аренда и контроль оплат": "amber",
        "Запросы органов / Прочее": "teal",
    },
    "status": {
        "Новая": "indigo",
        "В работе": "blue",
        "На согласовании": "teal",
        "Ожидание ответа": "peach",
        "Заморожена": "teal",
        "Отложена": "slate",
        "Выполнена": "green",
    },
    "priority": {
        "Низкий": "slate",
        "Средний": "blue",
        "Высокий": "peach",
        "Критический (Процессуальный срок)": "violet",
    },
    "counterparty": {},
    "doc_type": {
        "Договор / Доп. соглашение": "blue",
        "Письмо / Запрос": "teal",
        "Претензия / Иск": "rose",
        "Судебный акт": "violet",
        "Акт / Протокол / Предписание": "peach",
        "ЕГРН / БТИ / Кадастр": "green",
        "Приказ / ЛНА": "indigo",
        "Отчёт / Расчёт": "amber",
        "Доверенность / Уставные": "blue",
        "Скан / Схема / Фото": "slate",
        "Прочее": "slate",
    },
}

DATE_FORMAT_RU = "%d.%m.%Y"
DATE_FORMAT_ISO = "%Y-%m-%d"
DATETIME_FORMAT_RU = "%d.%m.%Y %H:%M"
DATETIME_FORMAT_RU_SEC = "%d.%m.%Y %H:%M:%S"

DEFAULT_LEGAL_TEMPLATES: tuple[dict[str, Any], ...] = (
    {
        "name": "Согласование аренды / сделки",
        "category": "Аренда и контроль оплат",
        "priority": "Высокий",
        "description": (
            "1. Объект / кадастровый номер / площадь:\n"
            "2. Арендатор / контрагент и срок договора:\n"
            "3. Правовое основание и согласование собственника (ведомство / Росимущество):\n"
            "4. Ключевые условия и риски:"
        ),
        "subtasks": [
            "Проверить выписку ЕГРН, техпаспорт БТИ и отсутствие обременений",
            "Получить отчёт об оценке рыночной величины арендной платы",
            "Подготовить и направить пакет документов на согласование в ведомство / МТУ Росимущества",
            "Провести торги / подготовить проект договора аренды и акт приёма-передачи",
            "Направить договор на государственную регистрацию в Росреестр (при сроке от 1 года)",
        ],
    },
    {
        "name": "Претензионно-исковая работа",
        "category": "Суды и претензии",
        "priority": "Критический (Процессуальный срок)",
        "description": (
            "1. Суд / номер дела / контрагент:\n"
            "2. Суть требований и расчёт задолженности / неустойки:\n"
            "3. Процессуальные сроки и доказательственная база:\n"
            "4. Правовая позиция:"
        ),
        "subtasks": [
            "Собрать первичные документы и сверить расчёт задолженности / неустойки",
            "Подготовить и направить досудебную претензию (контроль 30-дневного срока)",
            "Подготовить исковое заявление (отзыв), оплатить госпошлину и направить копии сторонам",
            "Подать документы в суд («Мой Арбитр» / ГАС «Правосудие») и отследить принятие к производству",
            "Подготовить позицию к судебному заседанию и получить судебный акт / исполнительный лист",
        ],
    },
    {
        "name": "Отработка пункта акта проверки",
        "category": "Недвижимость и реестры",
        "priority": "Высокий",
        "description": (
            "1. Номер пункта акта проверки / предписания и контрольный срок:\n"
            "2. Суть выявленного нарушения:\n"
            "3. План устранения и ответственные подразделения:\n"
            "4. Подтверждающие документы для отчёта:"
        ),
        "subtasks": [
            "Провести правовой анализ замечания и запросить исходные документы у подразделений",
            "Подготовить план-график и проекты распорядительных документов / уведомлений",
            "Направить официальные письма контрагентам / в надзорные или регистрирующие органы",
            "Собрать подтверждающие документы об устранении нарушения",
            "Сформировать и направить итоговый отчёт об исполнении пункта акта проверки",
        ],
    },
    {
        "name": "Закупка (44-ФЗ / 223-ФЗ)",
        "category": "Закупки (44-ФЗ / 223-ФЗ)",
        "priority": "Средний",
        "description": (
            "1. Предмет закупки и НМЦК:\n"
            "2. Способ закупки и обоснование (44-ФЗ / 223-ФЗ):\n"
            "3. Требования к участникам и проекту контракта:\n"
            "4. Особые условия приёмки и обеспечения:"
        ),
        "subtasks": [
            "Проверить техническое задание и обоснование НМЦК",
            "Согласовать проект контракта (договора) и штрафы/пени",
            "Проверить извещение и закупочную документацию перед публикацией в ЕИС",
            "Проверить обеспечение исполнения контракта и подписать контракт с победителем",
        ],
    },
)


DEFAULT_BACKUP_KEEP_COUNT: int = 10
DEFAULT_BACKUP_MAX_AGE_DAYS: int = 30
TRASH_RETENTION_DAYS: int = 30


# 8-цветная нейтрально-пастельная палитра карточек (синхронизирована со Светлой темой планера)
EXCEL_TASK_PASTEL_PALETTE: tuple[tuple[str, str], ...] = (
    ("E8F1FC", "9EBCE4"),  # 1. Небесно-голубой
    ("F8F0E2", "DCC39B"),  # 2. Тёплый песочный
    ("E7F5ED", "9ECFB6"),  # 3. Мятно-шалфейный
    ("F1EBFA", "C3AFE2"),  # 4. Пыльно-лавандовый
    ("FAEEE6", "E3BA9F"),  # 5. Персиково-кремовый
    ("E5F4F6", "9ACBD2"),  # 6. Бирюзово-дымчатый
    ("F1F5E5", "C2CE9B"),  # 7. Оливково-льняной
    ("F8EBF0", "DDB0C2"),  # 8. Пудрово-розовый
)


def format_subtasks_progress_text(done: Any, total: Any) -> str:
    """
    Форматирует прогресс этапов в текстовом виде «X из Y» (или «—»),
    чтобы Microsoft Excel не превращал дробь вроде «5/6» в дату «05.июн».
    """
    try:
        d = max(0, int(done or 0))
        t = max(0, int(total or 0))
    except (TypeError, ValueError):
        return "—"
    return f"{d} из {t}" if t > 0 else "—"


def format_file_size(num_bytes: int) -> str:
    """Форматирует размер файла в человекочитаемый вид (Б / КБ / МБ / ГБ)."""
    size = max(0, int(num_bytes))
    if size < 1024:
        return f"{size} Б"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} КБ"
    if size < 1024 * 1024 * 1024:
        return f"{size / (1024 * 1024):.2f} МБ"
    return f"{size / (1024 * 1024 * 1024):.2f} ГБ"

ENTITY_REF_SEPARATOR: str = "; "


def parse_entity_refs(raw: Optional[str]) -> list[str]:
    """
    Разбирает поле «Контрагенты / Объекты» (entity_ref)
    на список отдельных записей (разделитель «;» или перенос строки) с удалением
    пустых значений и регистронезависимых дубликатов (v5.8).
    Запятые внутри наименований (например, «ООО «Ромашка», г. Краснодар») сохраняются.
    """
    if not raw:
        return []
    seen: set[str] = set()
    out: list[str] = []
    for part in re.split(r"[;\r\n]+", str(raw)):
        cleaned = " ".join(part.split()).strip()
        if not cleaned:
            continue
        cf = cleaned.casefold()
        if cf not in seen:
            seen.add(cf)
            out.append(cleaned)
    return out


def format_entity_refs(items: list[str]) -> str:
    """Объединяет список контрагентов/объектов в каноническую строку через «; » без дубликатов (v5.8)."""
    if not items:
        return ""
    seen: set[str] = set()
    out: list[str] = []
    for raw_item in items:
        for tok in parse_entity_refs(raw_item):
            cf = tok.casefold()
            if cf not in seen:
                seen.add(cf)
                out.append(tok)
    return ENTITY_REF_SEPARATOR.join(out)


def merge_entity_refs(existing: Optional[str], additions: list[str]) -> str:
    """Добавляет новые записи контрагентов/объектов к существующему значению entity_ref без дублей (v5.8)."""
    base = parse_entity_refs(existing)
    return format_entity_refs(base + list(additions or []))


def replace_entity_ref_token(raw: Optional[str], old_name: str, new_name: str) -> tuple[str, bool]:
    """
    Заменяет отдельную запись old_name на new_name внутри (возможно, составного) значения entity_ref.
    Если new_name == "", удаляет old_name из списка. Возвращает (новое_значение, было_ли_изменение).
    """
    tokens = parse_entity_refs(raw)
    if not tokens:
        return "", False
    old_clean = " ".join((old_name or "").split()).strip()
    new_clean = " ".join((new_name or "").split()).strip()
    old_cf = old_clean.casefold()
    changed = False
    updated_tokens: list[str] = []
    for tok in tokens:
        if tok.casefold() == old_cf:
            changed = True
            if new_clean:
                updated_tokens.append(new_clean)
        else:
            updated_tokens.append(tok)
    if not changed:
        return str(raw or "").strip(), False
    return format_entity_refs(updated_tokens), True


# =============================================================================
# Извлечение текста, классификация и индексация документов для «Библиотеки» (v5.2)
# =============================================================================

LIBRARY_EXT_GROUPS: tuple[tuple[str, frozenset[str]], ...] = (
    ("Word", frozenset({".docx", ".doc", ".odt", ".rtf"})),
    ("PDF", frozenset({".pdf"})),
    ("Excel", frozenset({".xlsx", ".xls", ".xlsm", ".ods", ".csv"})),
    ("Изображения", frozenset({".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff"})),
    ("Архивы", frozenset({".zip", ".rar", ".7z", ".tar", ".gz"})),
    ("Текст", frozenset({".txt", ".md", ".html", ".htm", ".xml", ".json", ".log", ".ini", ".sql", ".py"})),
)

IMAGE_PREVIEW_EXTS: frozenset[str] = frozenset({".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff"})

_TEXT_PLAIN_EXTS: frozenset[str] = frozenset(
    {".txt", ".csv", ".md", ".json", ".xml", ".html", ".htm", ".log", ".ini", ".cfg", ".py", ".sql"}
)

_DOC_TYPE_RULES: tuple[tuple[str, str], ...] = (
    ("ЕГРН / БТИ / Кадастр", r"егрн|бти|кадастр|выписк|поэтажн|техпаспорт|техническ\w*\s+паспорт|межев|экспликац|земельн\w*\s+участ"),
    ("Судебный акт", r"решени\w*\s+суд|определени\w*\s+суд|постановлени\w*\s+суд|исполнительн\w*\s+лист|судебн\w*\s+приказ|арбитражн\w*\s+суд"),
    ("Претензия / Иск", r"претенз|исков|иск\b|отзыв\s+на\s+иск|апелляцион|кассацион|жалоб|ходатайств|возражен"),
    ("Отчёт / Расчёт", r"отчет|отчёт|расчет|расчёт|смет|сводк|реестр|таблиц|калькуляц|оценк\w*\s+рыночн"),
    ("Доверенность / Уставные", r"доверенност|устав\b|егрюл|инн\b|огрн\b|реквизит|карточк\w*\s+предприят|свидетельств\w*\s+о\s+регистр"),
    ("Письмо / Запрос", r"письм|запрос|ответ\b|уведомлен|обращен|сопроводительн|исх\.?\s*№|вх\.?\s*№"),
    ("Приказ / ЛНА", r"приказ|распоряжен|положен\w*\s+о|регламент|инструкц|порядок\b|локальн\w*\s+акт"),
    ("Акт / Протокол / Предписание", r"\bакт\b|протокол|предписан|проверк|осмотр|прием\w*-?передач|приём\w*-?передач|сверк"),
    ("Договор / Доп. соглашение", r"договор|доп\.?\s*соглаш|дополнительн\w*\s+соглаш|контракт|оферт|соглашени\w*\s+о\s+расторж"),
)


def classify_file_ext_group(filename: str) -> str:
    """Определяет группу формата файла для каталога «Библиотеки»."""
    ext = os.path.splitext(filename or "")[1].lower()
    for group_name, exts in LIBRARY_EXT_GROUPS:
        if ext in exts:
            return group_name
    return "Прочее"


def is_pypdf_available() -> bool:
    """Возвращает True, если установлена библиотека pypdf для индексации, предпросмотра и склейки PDF."""
    try:
        import pypdf  # noqa: F401
        return True
    except ImportError:
        return False


def is_pypdfium2_available() -> bool:
    """Возвращает True, если установлена библиотека pypdfium2 для визуального предпросмотра PDF-сканов."""
    try:
        import pypdfium2  # noqa: F401
        return True
    except ImportError:
        return False


def get_pdf_page_count(file_path: str) -> int:
    """Возвращает количество страниц PDF-файла (через pypdfium2 или pypdf)."""
    if not file_path or not os.path.isfile(file_path):
        return 0
    try:
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(file_path)
        try:
            return len(doc)
        finally:
            doc.close()
    except Exception:
        pass
    try:
        from pypdf import PdfReader
        return len(PdfReader(file_path).pages)
    except Exception:
        return 0


def render_pdf_page_image(
    file_path: str,
    page_index: int = 0,
    max_width: int = 560,
    max_height: int = 640,
) -> tuple[Any, int]:
    """
    Рендерит одну страницу PDF (0-based) в изображение Pillow с помощью pypdfium2 (v5.4).
    Возвращает кортеж (PIL.Image, total_pages). Сразу закрывает документ, чтобы не блокировать файл в Windows.
    """
    if not file_path or not os.path.isfile(file_path):
        raise FileNotFoundError(f"PDF-файл не найден: {file_path}")
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(file_path)
    try:
        total = len(doc)
        if total <= 0:
            raise ValueError("PDF-файл не содержит страниц.")
        idx = max(0, min(total - 1, int(page_index)))
        page = doc[idx]
        try:
            pw, ph = page.get_size()
            pw = max(1.0, float(pw))
            ph = max(1.0, float(ph))
            fit_scale = min(max_width / pw, max_height / ph)
            render_scale = max(0.5, min(2.0, fit_scale * 1.4))
            bitmap = page.render(scale=render_scale)
            try:
                pil_img = bitmap.to_pil().convert("RGBA")
            finally:
                try:
                    bitmap.close()
                except Exception:
                    pass
        finally:
            try:
                page.close()
            except Exception:
                pass
        pil_img.thumbnail((max_width, max_height))
        return pil_img, total
    finally:
        doc.close()


def merge_documents_to_pdf(
    file_paths: list[str],
    output_pdf_path: str,
) -> dict[str, Any]:
    """
    Объединяет список PDF-файлов и графических сканов (PNG/JPG/WEBP/BMP/GIF/TIFF)
    в один многостраничный PDF-файл с помощью pypdf и Pillow (v5.4).
    Файлы неподдерживаемых форматов (например, .docx) пропускаются и фиксируются в skipped_files.
    """
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError as exc:
        raise RuntimeError(
            "Для склейки PDF требуется библиотека pypdf (pip install pypdf)."
        ) from exc

    try:
        from PIL import Image as _PilImg, ImageOps as _PilOps
    except ImportError:
        _PilImg = None
        _PilOps = None

    writer = PdfWriter()
    merged_files = 0
    total_pages = 0
    skipped_files: list[str] = []

    for fpath in file_paths:
        if not fpath or not os.path.isfile(fpath):
            skipped_files.append(os.path.basename(fpath or ""))
            continue
        ext = os.path.splitext(fpath)[1].lower()
        if ext == ".pdf":
            try:
                reader = PdfReader(fpath)
                if getattr(reader, "is_encrypted", False):
                    try:
                        reader.decrypt("")
                    except Exception:
                        skipped_files.append(os.path.basename(fpath))
                        continue
                pages_added = 0
                for page in reader.pages:
                    writer.add_page(page)
                    pages_added += 1
                if pages_added > 0:
                    merged_files += 1
                    total_pages += pages_added
                else:
                    skipped_files.append(os.path.basename(fpath))
            except Exception:
                skipped_files.append(os.path.basename(fpath))
        elif ext in IMAGE_PREVIEW_EXTS and _PilImg is not None:
            try:
                with _PilImg.open(fpath) as im:
                    n_frames = getattr(im, "n_frames", 1)
                    frames_rgb: list[Any] = []
                    for fr_i in range(max(1, int(n_frames))):
                        try:
                            im.seek(fr_i)
                        except EOFError:
                            break
                        frame = im.copy()
                        if _PilOps is not None:
                            try:
                                frame = _PilOps.exif_transpose(frame)
                            except Exception:
                                pass
                        if frame.mode in ("RGBA", "LA", "P"):
                            rgba = frame.convert("RGBA")
                            bg = _PilImg.new("RGB", rgba.size, (255, 255, 255))
                            bg.paste(rgba, mask=rgba.split()[3])
                            frame = bg
                        else:
                            frame = frame.convert("RGB")
                        frames_rgb.append(frame)
                    if not frames_rgb:
                        skipped_files.append(os.path.basename(fpath))
                        continue
                    buf = io.BytesIO()
                    if len(frames_rgb) == 1:
                        frames_rgb[0].save(buf, format="PDF", resolution=150.0)
                    else:
                        frames_rgb[0].save(
                            buf,
                            format="PDF",
                            resolution=150.0,
                            save_all=True,
                            append_images=frames_rgb[1:],
                        )
                    buf.seek(0)
                    img_reader = PdfReader(buf)
                    for page in img_reader.pages:
                        writer.add_page(page)
                        total_pages += 1
                    merged_files += 1
            except Exception:
                skipped_files.append(os.path.basename(fpath))
        else:
            skipped_files.append(os.path.basename(fpath))

    if total_pages == 0:
        raise ValueError(
            "Среди выбранных документов нет PDF-файлов или изображений-сканов для склейки в единый PDF."
        )

    abs_out = os.path.abspath(output_pdf_path)
    os.makedirs(os.path.dirname(abs_out), exist_ok=True)
    with open(abs_out, "wb") as out_f:
        writer.write(out_f)

    return {
        "path": abs_out,
        "merged_files": merged_files,
        "total_pages": total_pages,
        "skipped_files": skipped_files,
    }


def _strip_rtf_to_text(raw_bytes: bytes) -> str:
    """Извлекает читаемый текст (включая кириллицу CP1251 \'hh) из RTF без сторонних библиотек."""
    try:
        text = raw_bytes.decode("latin-1", errors="ignore")
    except Exception:
        return ""

    def _decode_hex_run(m: re.Match[str]) -> str:
        hex_pairs = re.findall(r"\\'([0-9a-fA-F]{2})", m.group(0))
        try:
            return bytes(int(h, 16) for h in hex_pairs).decode("cp1251", errors="ignore")
        except Exception:
            return ""

    text = re.sub(r"(?:\\'[0-9a-fA-F]{2})+", _decode_hex_run, text)

    def _decode_u(m: re.Match[str]) -> str:
        try:
            code = int(m.group(1))
            if code < 0:
                code += 65536
            return chr(code)
        except Exception:
            return ""

    text = re.sub(r"\\u(-?\d+)\??", _decode_u, text)
    text = re.sub(r"\\par\b|\\line\b", "\n", text)
    text = re.sub(r"\\tab\b", "\t", text)
    text = re.sub(r"\{\\\*\\[^{}]*\}", "", text)
    text = re.sub(r"\\[a-zA-Z]+-?\d* ?", "", text)
    text = text.replace("{", "").replace("}", "")
    lines = [" ".join(ln.split()) for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _extract_docx_text(file_path: str, max_chars: int) -> str:
    """Извлекает текст из абзацев, таблиц и колонтитулов .docx через стандартный zipfile + XML."""
    parts: list[str] = []
    total = 0
    with zipfile.ZipFile(file_path, "r") as zf:
        xml_names = [
            n for n in zf.namelist()
            if n == "word/document.xml"
            or (n.startswith("word/header") and n.endswith(".xml"))
            or (n.startswith("word/footer") and n.endswith(".xml"))
        ]
        xml_names.sort(key=lambda x: (0 if x == "word/document.xml" else 1, x))
        for name in xml_names:
            try:
                root = ET.fromstring(zf.read(name))
            except Exception:
                continue
            for elem in root.iter():
                tag = elem.tag.split("}")[-1]
                if tag == "p":
                    p_texts = [
                        t.text for t in elem.iter()
                        if t.tag.split("}")[-1] == "t" and t.text
                    ]
                    if p_texts:
                        line = "".join(p_texts).strip()
                        if line:
                            parts.append(line)
                            total += len(line) + 1
                            if total >= max_chars:
                                return "\n".join(parts)[:max_chars]
    return "\n".join(parts)[:max_chars]


def _extract_odt_text(file_path: str, max_chars: int) -> str:
    """Извлекает текст из .odt (OpenDocument Text) через zipfile + XML."""
    parts: list[str] = []
    total = 0
    with zipfile.ZipFile(file_path, "r") as zf:
        if "content.xml" not in zf.namelist():
            return ""
        root = ET.fromstring(zf.read("content.xml"))
        for elem in root.iter():
            tag = elem.tag.split("}")[-1]
            if tag in ("p", "h"):
                txt = "".join(elem.itertext()).strip()
                if txt:
                    parts.append(txt)
                    total += len(txt) + 1
                    if total >= max_chars:
                        break
    return "\n".join(parts)[:max_chars]


def _extract_xlsx_text(file_path: str, max_chars: int) -> str:
    """Извлекает текст и таблицы из .xlsx/.xlsm через openpyxl (read_only=True)."""
    try:
        from openpyxl import load_workbook
    except ImportError:
        return ""
    parts: list[str] = []
    total = 0
    wb = load_workbook(file_path, read_only=True, data_only=True)
    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            hdr = f"=== Лист: {sheet_name} ==="
            parts.append(hdr)
            total += len(hdr) + 1
            for row in ws.iter_rows(values_only=True):
                vals = [str(v).strip() for v in row if v is not None and str(v).strip()]
                if not vals:
                    continue
                line = " | ".join(vals)
                parts.append(line)
                total += len(line) + 1
                if total >= max_chars:
                    return "\n".join(parts)[:max_chars]
    finally:
        wb.close()
    return "\n".join(parts)[:max_chars]


def _extract_pdf_text(file_path: str, max_chars: int) -> tuple[str, str]:
    """Извлекает текст из PDF через pypdf. Возвращает (text, status)."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return "", "no_pypdf"

    reader = PdfReader(file_path)
    if getattr(reader, "is_encrypted", False):
        try:
            reader.decrypt("")
        except Exception:
            return "", "encrypted"

    parts: list[str] = []
    total = 0
    for idx, page in enumerate(reader.pages, start=1):
        try:
            page_txt = (page.extract_text() or "").strip()
        except Exception:
            page_txt = ""
        if page_txt:
            header = f"--- Страница {idx} ---" if len(reader.pages) > 1 else ""
            chunk = f"{header}\n{page_txt}" if header else page_txt
            parts.append(chunk)
            total += len(chunk) + 2
            if total >= max_chars:
                break
    text = "\n\n".join(parts)[:max_chars].strip()
    return (text, "ok") if text else ("", "no_text")


def extract_document_text(file_path: str, max_chars: int = 250_000) -> tuple[str, str]:
    """
    Универсально извлекает текст из документа для полнотекстового поиска и предпросмотра.
    Поддерживает: .pdf (pypdf), .docx, .doc (OLE2/RTF/Word), .odt, .xlsx/.xlsm, .rtf, .txt/.csv/.md/.html/.xml/.json.
    """
    if not file_path or not os.path.isfile(file_path):
        return "", "missing"

    ext = os.path.splitext(file_path)[1].lower()
    if ext in IMAGE_PREVIEW_EXTS or ext in (".zip", ".rar", ".7z", ".exe", ".dll", ".mp3", ".mp4"):
        return "", "binary"

    try:
        if ext == ".pdf":
            return _extract_pdf_text(file_path, max_chars)
        if ext == ".docx":
            txt = _extract_docx_text(file_path, max_chars).strip()
            return (txt, "ok") if txt else ("", "no_text")
        if ext == ".doc":
            return _extract_doc_text(file_path, max_chars)
        if ext == ".odt":
            txt = _extract_odt_text(file_path, max_chars).strip()
            return (txt, "ok") if txt else ("", "no_text")
        if ext in (".xlsx", ".xlsm"):
            txt = _extract_xlsx_text(file_path, max_chars).strip()
            return (txt, "ok") if txt else ("", "no_text")
        if ext == ".rtf":
            with open(file_path, "rb") as f:
                raw = f.read(4 * 1024 * 1024)
            txt = _strip_rtf_to_text(raw)[:max_chars].strip()
            return (txt, "ok") if txt else ("", "no_text")
        if ext in _TEXT_PLAIN_EXTS:
            with open(file_path, "rb") as f:
                raw = f.read(2 * 1024 * 1024)
            decoded = ""
            for enc in ("utf-8-sig", "utf-8", "cp1251", "latin-1"):
                try:
                    decoded = raw.decode(enc)
                    break
                except UnicodeDecodeError:
                    continue
            if ext in (".html", ".htm"):
                decoded = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", decoded, flags=re.S | re.I)
                decoded = html.unescape(re.sub(r"<[^>]+>", " ", decoded))
                decoded = "\n".join(" ".join(ln.split()) for ln in decoded.splitlines() if ln.strip())
            txt = decoded[:max_chars].strip()
            return (txt, "ok") if txt else ("", "no_text")
        return "", "binary"
    except Exception:
        return "", "error"



# =============================================================================
# Поддержка legacy .doc (OLE2/CFBF + PieceTable), форматированный предпросмотр
# и экспорт «Лист A4 (HTML)» (v5.5)
# =============================================================================

_OLE2_MAGIC: bytes = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"

_WORD_HIGHLIGHT_MAP: dict[str, str] = {
    "yellow": "#fef08a",
    "green": "#bbf7d0",
    "cyan": "#a5f3fc",
    "magenta": "#f5d0fe",
    "blue": "#bfdbfe",
    "red": "#fecaca",
    "darkYellow": "#fde047",
    "lightGray": "#e2e8f0",
    "darkGray": "#cbd5e1",
}


def _parse_ole2_streams(raw: bytes) -> dict[str, bytes]:
    """
    Чистый Python-парсер контейнера Microsoft Compound File Binary Format (OLE2/CFBF)
    для чтения потоков WordDocument / 1Table / 0Table из файлов .doc без сторонних библиотек (v5.5).
    """
    if len(raw) < 512 or raw[:8] != _OLE2_MAGIC:
        return {}

    sec_shift, mini_shift = struct.unpack_from("<HH", raw, 30)
    sec_size = 1 << sec_shift if sec_shift in (9, 12) else 512
    mini_sec_size = 1 << mini_shift if 3 <= mini_shift <= 9 else 64
    num_fat_sectors = struct.unpack_from("<I", raw, 44)[0]
    first_dir_sec = struct.unpack_from("<I", raw, 48)[0]
    mini_cutoff = struct.unpack_from("<I", raw, 56)[0] or 4096
    first_minifat_sec = struct.unpack_from("<I", raw, 60)[0]
    num_minifat_secs = struct.unpack_from("<I", raw, 64)[0]
    first_difat_sec = struct.unpack_from("<I", raw, 68)[0]
    num_difat_secs = struct.unpack_from("<I", raw, 72)[0]

    ENDOFCHAIN = 0xFFFFFFFE
    FREESECT = 0xFFFFFFFF
    MAXREGSECT = 0xFFFFFFFA

    def _read_sector(sid: int) -> bytes:
        off = (sid + 1) * sec_size
        if off < 0 or off >= len(raw):
            return b""
        return raw[off : off + sec_size]

    # 1. DIFAT -> список номеров секторов FAT
    difat: list[int] = list(struct.unpack_from("<109I", raw, 76))
    cur_difat = first_difat_sec
    visited_difat: set[int] = set()
    for _ in range(min(num_difat_secs, 4096)):
        if cur_difat > MAXREGSECT or cur_difat in visited_difat:
            break
        visited_difat.add(cur_difat)
        sec = _read_sector(cur_difat)
        if len(sec) < sec_size:
            break
        cnt = sec_size // 4
        entries = struct.unpack_from(f"<{cnt}I", sec, 0)
        difat.extend(entries[:-1])
        cur_difat = entries[-1]

    fat_secs = [s for s in difat[: max(num_fat_sectors, 1)] if s <= MAXREGSECT]
    fat: list[int] = []
    for fsid in fat_secs:
        sec = _read_sector(fsid)
        if len(sec) < sec_size:
            sec = sec.ljust(sec_size, b"\xff")
        fat.extend(struct.unpack_from(f"<{sec_size // 4}I", sec, 0))

    if not fat:
        return {}

    def _read_chain(start_sec: int, max_bytes: Optional[int] = None) -> bytes:
        out = bytearray()
        cur = start_sec
        seen: set[int] = set()
        while cur <= MAXREGSECT and cur < len(fat) and cur not in seen:
            seen.add(cur)
            out.extend(_read_sector(cur))
            if max_bytes is not None and len(out) >= max_bytes:
                break
            cur = fat[cur]
        return bytes(out[:max_bytes]) if max_bytes is not None else bytes(out)

    # 2. Каталог потоков (Directory entries, по 128 байт)
    dir_bytes = _read_chain(first_dir_sec, max_bytes=4 * 1024 * 1024)
    entries_list: list[dict[str, Any]] = []
    for off in range(0, len(dir_bytes) - 127, 128):
        name_len = struct.unpack_from("<H", dir_bytes, off + 64)[0]
        obj_type = dir_bytes[off + 66]
        if obj_type == 0 or name_len < 2 or name_len > 64:
            entries_list.append({"name": "", "type": 0, "start": ENDOFCHAIN, "size": 0})
            continue
        raw_name = dir_bytes[off : off + max(0, name_len - 2)]
        try:
            name = raw_name.decode("utf-16-le", errors="ignore")
        except Exception:
            name = ""
        start_s = struct.unpack_from("<I", dir_bytes, off + 116)[0]
        size_s = struct.unpack_from("<I", dir_bytes, off + 120)[0]
        entries_list.append({"name": name, "type": obj_type, "start": start_s, "size": size_s})

    if not entries_list:
        return {}

    # 3. MiniStream (в Root Entry) и MiniFAT
    root_ent = entries_list[0]
    ministream = b""
    minifat: list[int] = []
    if root_ent["type"] == 5 and root_ent["start"] <= MAXREGSECT and root_ent["size"] > 0:
        ministream = _read_chain(root_ent["start"], max_bytes=min(root_ent["size"], 16 * 1024 * 1024))
        if first_minifat_sec <= MAXREGSECT and num_minifat_secs > 0:
            mf_bytes = _read_chain(first_minifat_sec, max_bytes=min(num_minifat_secs * sec_size, 2 * 1024 * 1024))
            cnt_mf = len(mf_bytes) // 4
            if cnt_mf > 0:
                minifat = list(struct.unpack_from(f"<{cnt_mf}I", mf_bytes, 0))

    def _read_mini_chain(start_ms: int, size_bytes: int) -> bytes:
        if not ministream or not minifat:
            return b""
        out = bytearray()
        cur = start_ms
        seen: set[int] = set()
        while cur <= MAXREGSECT and cur < len(minifat) and cur not in seen and len(out) < size_bytes:
            seen.add(cur)
            off = cur * mini_sec_size
            out.extend(ministream[off : off + mini_sec_size])
            cur = minifat[cur]
        return bytes(out[:size_bytes])

    streams: dict[str, bytes] = {}
    wanted = {"WordDocument", "1Table", "0Table"}
    for ent in entries_list:
        if ent["type"] != 2 or not ent["name"]:
            continue
        if ent["name"] not in wanted:
            continue
        sz = min(int(ent["size"]), 32 * 1024 * 1024)
        if sz <= 0:
            streams[ent["name"]] = b""
        elif sz < mini_cutoff and ent["start"] <= MAXREGSECT and ministream and minifat:
            streams[ent["name"]] = _read_mini_chain(ent["start"], sz)
        else:
            streams[ent["name"]] = _read_chain(ent["start"], max_bytes=sz)
    return streams


def _clean_word_field_codes(raw_text: str) -> str:
    """
    Удаляет служебные инструкции полей MS Word (\x13 INSTR \x14 DISPLAY \x15),
    сохраняя только видимый отображаемый текст (DISPLAY).
    """
    out: list[str] = []
    # Стек состояний поля: 0 = читаем инструкцию (пропускаем), 1 = читаем видимый результат
    field_stack: list[int] = []
    for ch in raw_text:
        if ch == "\x13":
            field_stack.append(0)
        elif ch == "\x14":
            if field_stack:
                field_stack[-1] = 1
        elif ch == "\x15":
            if field_stack:
                field_stack.pop()
        else:
            if not field_stack or all(st == 1 for st in field_stack):
                out.append(ch)
    return "".join(out)


def _extract_ole2_doc_raw_stream_text(raw: bytes, max_chars: int = 250_000) -> str:
    """
    Извлекает сырой текст (с маркерами \r, \x07, \x0c) из MS-DOC OLE2 через FIB + Clx + PlcPcd.
    При нестандартной/старой структуре Word 6.0/95 безопасно откатывается на эвристику UTF-16LE/CP1251.
    """
    streams = _parse_ole2_streams(raw)
    wd = streams.get("WordDocument", b"")
    if len(wd) >= 0x1B0:
        w_ident = struct.unpack_from("<H", wd, 0)[0]
        flags = struct.unpack_from("<H", wd, 0x000A)[0]
        tbl_name = "1Table" if (flags & 0x0200) else "0Table"
        tbl = streams.get(tbl_name, b"")
        ccp_text = struct.unpack_from("<I", wd, 0x004C)[0]
        fc_clx = struct.unpack_from("<I", wd, 0x01A2)[0]
        lcb_clx = struct.unpack_from("<I", wd, 0x01A6)[0]

        if w_ident == 0xA5EC and tbl and lcb_clx >= 16 and fc_clx + lcb_clx <= len(tbl):
            pos = fc_clx
            end_clx = fc_clx + lcb_clx
            while pos < end_clx and tbl[pos] == 0x01:
                if pos + 3 > end_clx:
                    break
                cb_grpprl = struct.unpack_from("<H", tbl, pos + 1)[0]
                pos += 3 + cb_grpprl
            if pos + 5 <= end_clx and tbl[pos] == 0x02:
                pcdt_lcb = struct.unpack_from("<I", tbl, pos + 1)[0]
                plc_start = pos + 5
                plc_end = min(end_clx, plc_start + pcdt_lcb)
                n_pieces = (plc_end - plc_start - 4) // 12
                if n_pieces > 0:
                    cps = struct.unpack_from(f"<{n_pieces + 1}I", tbl, plc_start)
                    pcd_base = plc_start + (n_pieces + 1) * 4
                    pieces_out: list[str] = []
                    total_cp = 0
                    limit_cp = min(ccp_text if ccp_text > 0 else max_chars, max_chars)
                    for i in range(n_pieces):
                        cp_start, cp_end = cps[i], cps[i + 1]
                        char_cnt = max(0, cp_end - cp_start)
                        if char_cnt == 0:
                            continue
                        if cp_start >= limit_cp:
                            break
                        take_chars = min(char_cnt, limit_cp - cp_start)
                        fc_comp = struct.unpack_from("<I", tbl, pcd_base + i * 8 + 2)[0]
                        is_compressed = bool(fc_comp & 0x40000000)
                        fc_raw = fc_comp & 0x3FFFFFFF
                        if is_compressed:
                            byte_off = fc_raw // 2
                            chunk_b = wd[byte_off : byte_off + take_chars]
                            pieces_out.append(chunk_b.decode("cp1251", errors="ignore"))
                        else:
                            byte_off = fc_raw
                            chunk_b = wd[byte_off : byte_off + take_chars * 2]
                            pieces_out.append(chunk_b.decode("utf-16-le", errors="ignore"))
                        total_cp += take_chars
                        if total_cp >= max_chars:
                            break
                    joined = _clean_word_field_codes("".join(pieces_out))
                    if joined.strip():
                        return joined[:max_chars]

    # Резервный эвристический разбор для старых Word 6.0 / 95
    scan_buf = wd if len(wd) > 512 else raw
    utf16_runs: list[str] = []
    try:
        dec16 = scan_buf.decode("utf-16-le", errors="ignore")
        for m in re.finditer(r"[А-ЯЁа-яёA-Za-z0-9№«»\"'\(\)\.,;:\-\s\r\n]{16,}", dec16):
            seg = m.group(0).strip()
            if sum(1 for ch in seg if ch.isalpha()) >= 8:
                utf16_runs.append(seg)
    except Exception:
        pass
    if utf16_runs:
        return "\r".join(utf16_runs)[:max_chars]

    cp_runs: list[str] = []
    try:
        dec1251 = scan_buf.decode("cp1251", errors="ignore")
        for m in re.finditer(r"[А-ЯЁа-яё0-9№«»\"'\(\)\.,;:\- \t\r\n]{20,}", dec1251):
            seg = m.group(0).strip()
            if sum(1 for ch in seg if "а" <= ch.lower() <= "я" or ch.lower() == "ё") >= 8:
                cp_runs.append(seg)
    except Exception:
        pass
    return "\r".join(cp_runs)[:max_chars]


def _normalize_doc_raw_to_plain(raw_stream_text: str) -> str:
    """Преобразует сырой текст MS-DOC (с \r, \x07, \x0b, \x0c) в чистый структурированный текст."""
    s = raw_stream_text.replace("\r\n", "\r").replace("\n", "\r")
    s = s.replace("\x0b", "\n").replace("\x0c", "\r\r")
    # Убираем служебные управляющие символы Word (кроме \r, \n, \t, \x07)
    s = re.sub(r"[\x00-\x06\x08\x0e-\x1f]", "", s)

    out_lines: list[str] = []
    cur_cells: list[str] = []
    for part in s.split("\r"):
        if "\x07" in part:
            # Ячейки таблицы в MS-DOC заканчиваются \x07; двойной \x07\x07 — конец строки таблицы
            segs = part.split("\x07")
            for seg in segs:
                cleaned = " ".join(seg.split()).strip()
                if cleaned:
                    cur_cells.append(cleaned)
            if cur_cells:
                out_lines.append(" | ".join(cur_cells))
                cur_cells = []
        else:
            if cur_cells:
                out_lines.append(" | ".join(cur_cells))
                cur_cells = []
            cleaned = part.strip()
            if cleaned:
                out_lines.append(cleaned)
    if cur_cells:
        out_lines.append(" | ".join(cur_cells))
    return "\n".join(out_lines)


def _extract_doc_text(file_path: str, max_chars: int = 250_000) -> tuple[str, str]:
    """
    Универсально извлекает текст из файлов .doc (v5.5):
      - определяет реальный формат по сигнатуре (RTF / DOCX / HTML / XML / бинарный OLE2 MS-DOC);
      - работает на чистом Python без MS Word и сторонних библиотек.
    """
    with open(file_path, "rb") as f:
        head = f.read(512)
    if not head:
        return "", "no_text"

    head_strip = head.lstrip()
    if head[:4] == b"PK\x03\x04":
        txt = _extract_docx_text(file_path, max_chars).strip()
        return (txt, "ok") if txt else ("", "no_text")
    if head_strip.startswith(b"{\\rtf"):
        with open(file_path, "rb") as f:
            raw = f.read(6 * 1024 * 1024)
        txt = _strip_rtf_to_text(raw)[:max_chars].strip()
        return (txt, "ok") if txt else ("", "no_text")
    low_h = head_strip[:256].lower()
    if low_h.startswith((b"<?xml", b"<html", b"<!doctype", b"mime-version:")):
        with open(file_path, "rb") as f:
            raw = f.read(4 * 1024 * 1024)
        decoded = ""
        for enc in ("utf-8-sig", "utf-8", "cp1251", "latin-1"):
            try:
                decoded = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        decoded = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", decoded, flags=re.S | re.I)
        decoded = html.unescape(re.sub(r"<[^>]+>", " ", decoded))
        txt = "\n".join(" ".join(ln.split()) for ln in decoded.splitlines() if ln.strip())[:max_chars].strip()
        return (txt, "ok") if txt else ("", "no_text")

    with open(file_path, "rb") as f:
        raw_all = f.read(24 * 1024 * 1024)
    raw_stream = _extract_ole2_doc_raw_stream_text(raw_all, max_chars=max_chars)
    txt = _normalize_doc_raw_to_plain(raw_stream)[:max_chars].strip()
    return (txt, "ok") if txt else ("", "no_text")


def _extract_docx_rich_blocks(file_path: str, max_blocks: int = 650) -> dict[str, Any]:
    """
    Извлекает структурированное форматирование .docx (OOXML) с сохранением:
      - стилей заголовков (Heading 1..3 / Title), наследования шрифта/жирности/выравнивания из styles.xml;
      - нумерации и маркеров списков из numbering.xml;
      - выравнивания (лево/центр/право/по ширине), красной строки, отступов, межстрочных интервалов;
      - пофрагментных стилей (жирный, курсив, подчёркивание, зачёркивание, кегль, цвет, выделение);
      - таблиц в точном порядке их расположения в документе.
    """
    W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

    def _w(local: str) -> str:
        return f"{{{W_NS}}}{local}"

    def _attr(elem: Any, local: str, default: str = "") -> str:
        if elem is None:
            return default
        return str(elem.attrib.get(_w(local), elem.attrib.get(local, default)) or default)

    def _on_off(elem: Any) -> Optional[bool]:
        if elem is None:
            return None
        val = _attr(elem, "val", "").strip().lower()
        if val in ("0", "false", "none", "off"):
            return False
        return True

    def _twips_to_px(val_str: str, clamp_max: int = 72) -> int:
        try:
            px = int(round(int(val_str) / 18.0))
            return max(0, min(clamp_max, px))
        except (TypeError, ValueError):
            return 0

    def _parse_rpr(rpr: Any, base: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        st = dict(base) if base else {
            "bold": False, "italic": False, "underline": False, "strike": False,
            "size_pt": 11, "color": "", "highlight": "",
        }
        if rpr is None:
            return st
        b_el = rpr.find(_w("b"))
        if b_el is not None:
            st["bold"] = bool(_on_off(b_el))
        i_el = rpr.find(_w("i"))
        if i_el is not None:
            st["italic"] = bool(_on_off(i_el))
        u_el = rpr.find(_w("u"))
        if u_el is not None:
            u_val = _attr(u_el, "val", "single").lower()
            st["underline"] = u_val not in ("none", "0", "false")
        s_el = rpr.find(_w("strike"))
        if s_el is not None:
            st["strike"] = bool(_on_off(s_el))
        sz_el = rpr.find(_w("sz"))
        if sz_el is not None:
            try:
                pt = int(round(int(_attr(sz_el, "val", "22")) / 2.0))
                st["size_pt"] = max(9, min(22, pt))
            except ValueError:
                pass
        col_el = rpr.find(_w("color"))
        if col_el is not None:
            cval = _attr(col_el, "val", "").strip()
            if re.fullmatch(r"[0-9A-Fa-f]{6}", cval):
                st["color"] = "#" + cval.upper()
        hl_el = rpr.find(_w("highlight"))
        if hl_el is not None:
            hval = _attr(hl_el, "val", "").strip()
            if hval in _WORD_HIGHLIGHT_MAP:
                st["highlight"] = _WORD_HIGHLIGHT_MAP[hval]
        return st

    def _parse_ppr(ppr: Any, base: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        ps = dict(base) if base else {
            "align": "left", "indent_first_px": 0, "indent_left_px": 0,
            "space_before_px": 0, "space_after_px": 4, "heading_level": 0,
        }
        if ppr is None:
            return ps
        jc = ppr.find(_w("jc"))
        if jc is not None:
            v = _attr(jc, "val", "").lower()
            if v in ("center", "right", "left"):
                ps["align"] = v
            elif v in ("both", "distribute"):
                ps["align"] = "justify"
        ind = ppr.find(_w("ind"))
        if ind is not None:
            fl = _attr(ind, "firstLine", "")
            lf = _attr(ind, "left", "") or _attr(ind, "start", "")
            if fl:
                ps["indent_first_px"] = _twips_to_px(fl, clamp_max=48)
            if lf:
                ps["indent_left_px"] = _twips_to_px(lf, clamp_max=72)
        sp = ppr.find(_w("spacing"))
        if sp is not None:
            sb = _attr(sp, "before", "")
            sa = _attr(sp, "after", "")
            if sb:
                ps["space_before_px"] = _twips_to_px(sb, clamp_max=22)
            if sa:
                ps["space_after_px"] = _twips_to_px(sa, clamp_max=18)
        return ps

    styles_p: dict[str, dict[str, Any]] = {}
    styles_r: dict[str, dict[str, Any]] = {}
    num_fmt_by_id: dict[str, str] = {}
    blocks: list[dict[str, Any]] = []
    truncated = False

    with zipfile.ZipFile(file_path, "r") as zf:
        names_set = set(zf.namelist())

        # 1. Стили (styles.xml)
        default_r = _parse_rpr(None)
        if "word/styles.xml" in names_set:
            try:
                sroot = ET.fromstring(zf.read("word/styles.xml"))
                doc_def = sroot.find(f".//{_w('rPrDefault')}/{_w('rPr')}")
                if doc_def is not None:
                    default_r = _parse_rpr(doc_def, default_r)
                for st_el in sroot.findall(_w("style")):
                    sid = _attr(st_el, "styleId", "")
                    if not sid:
                        continue
                    sname_el = st_el.find(_w("name"))
                    sname = _attr(sname_el, "val", sid).lower()
                    p_info = _parse_ppr(st_el.find(_w("pPr")))
                    r_info = _parse_rpr(st_el.find(_w("rPr")), default_r)
                    # Распознаём заголовки Heading 1..3 / Заголовок 1..3 / Title
                    m_h = re.search(r"(?:heading|заголовок)\s*([1-3])", sname)
                    if m_h:
                        lvl = int(m_h.group(1))
                        p_info["heading_level"] = lvl
                        r_info["bold"] = True
                        r_info["size_pt"] = max(r_info["size_pt"], 16 - (lvl - 1) * 2)
                        p_info["space_before_px"] = max(p_info["space_before_px"], 8)
                    elif "title" in sname or "название" in sname:
                        p_info["heading_level"] = 1
                        r_info["bold"] = True
                        r_info["size_pt"] = max(r_info["size_pt"], 16)
                    styles_p[sid] = p_info
                    styles_r[sid] = r_info
            except Exception:
                pass

        # 2. Списки (numbering.xml)
        if "word/numbering.xml" in names_set:
            try:
                nroot = ET.fromstring(zf.read("word/numbering.xml"))
                abs_fmt: dict[str, str] = {}
                for ab in nroot.findall(_w("abstractNum")):
                    aid = _attr(ab, "abstractNumId", "")
                    lvl0 = ab.find(_w("lvl"))
                    nf = lvl0.find(_w("numFmt")) if lvl0 is not None else None
                    if aid:
                        abs_fmt[aid] = _attr(nf, "val", "bullet").lower()
                for nm in nroot.findall(_w("num")):
                    nid = _attr(nm, "numId", "")
                    aref = nm.find(_w("abstractNumId"))
                    aid = _attr(aref, "val", "")
                    if nid and aid in abs_fmt:
                        num_fmt_by_id[nid] = abs_fmt[aid]
            except Exception:
                pass

        if "word/document.xml" not in names_set:
            return {"blocks": [], "source_format": "docx", "has_formatting": False, "truncated": False, "page_count": 1}

        droot = ET.fromstring(zf.read("word/document.xml"))
        body = droot.find(_w("body"))
        if body is None:
            return {"blocks": [], "source_format": "docx", "has_formatting": False, "truncated": False, "page_count": 1}

        num_counters: dict[str, int] = {}
        page_num = 1

        def _extract_para_block(p_el: Any) -> Optional[dict[str, Any]]:
            nonlocal page_num
            ppr = p_el.find(_w("pPr"))
            sid = ""
            if ppr is not None:
                ps_el = ppr.find(_w("pStyle"))
                sid = _attr(ps_el, "val", "")
            p_style = _parse_ppr(ppr, styles_p.get(sid))
            base_r = styles_r.get(sid, default_r)

            list_prefix = ""
            if ppr is not None:
                num_pr = ppr.find(_w("numPr"))
                if num_pr is not None:
                    nid = _attr(num_pr.find(_w("numId")), "val", "")
                    ilvl_s = _attr(num_pr.find(_w("ilvl")), "val", "0")
                    ilvl = int(ilvl_s) if ilvl_s.isdigit() else 0
                    if nid and nid != "0":
                        fmt = num_fmt_by_id.get(nid, "bullet")
                        if fmt == "bullet":
                            list_prefix = "• "
                        else:
                            ck = f"{nid}:{ilvl}"
                            num_counters[ck] = num_counters.get(ck, 0) + 1
                            list_prefix = f"{num_counters[ck]}. "
                        p_style["indent_left_px"] = max(p_style["indent_left_px"], 16 + ilvl * 14)

            runs: list[dict[str, Any]] = []
            has_page_break = False

            for child in p_el:
                ctag = child.tag
                # Поддержка гиперссылок <w:hyperlink><w:r>...
                r_nodes = child.findall(_w("r")) if ctag == _w("hyperlink") else ([child] if ctag == _w("r") else [])
                for r_el in r_nodes:
                    r_st = _parse_rpr(r_el.find(_w("rPr")), base_r)
                    r_parts: list[str] = []
                    for sub in r_el:
                        stag = sub.tag
                        if stag == _w("t") and sub.text:
                            r_parts.append(sub.text)
                        elif stag == _w("tab"):
                            r_parts.append("    ")
                        elif stag == _w("br"):
                            if _attr(sub, "type", "").lower() == "page":
                                has_page_break = True
                            else:
                                r_parts.append("\n")
                    r_txt = "".join(r_parts)
                    if r_txt:
                        if (
                            runs
                            and runs[-1]["bold"] == r_st["bold"]
                            and runs[-1]["italic"] == r_st["italic"]
                            and runs[-1]["underline"] == r_st["underline"]
                            and runs[-1]["strike"] == r_st["strike"]
                            and runs[-1]["size_pt"] == r_st["size_pt"]
                            and runs[-1]["color"] == r_st["color"]
                            and runs[-1]["highlight"] == r_st["highlight"]
                        ):
                            runs[-1]["text"] += r_txt
                        else:
                            runs.append({"text": r_txt, **r_st})

            if has_page_break and not runs:
                page_num += 1
                return {"kind": "page_break", "label": f"Страница {page_num}"}

            full_p = "".join(r["text"] for r in runs)
            if not full_p.strip():
                return None

            return {
                "kind": "paragraph",
                "align": p_style["align"],
                "indent_first_px": p_style["indent_first_px"],
                "indent_left_px": p_style["indent_left_px"],
                "space_before_px": p_style["space_before_px"],
                "space_after_px": p_style["space_after_px"],
                "heading_level": p_style["heading_level"],
                "list_prefix": list_prefix,
                "runs": runs,
            }

        for child in body:
            if len(blocks) >= max_blocks:
                truncated = True
                break
            tag = child.tag
            if tag == _w("p"):
                pb = _extract_para_block(child)
                if pb is not None:
                    blocks.append(pb)
            elif tag == _w("tbl"):
                rows_data: list[list[str]] = []
                for tr in child.findall(_w("tr")):
                    row_cells: list[str] = []
                    for tc in tr.findall(_w("tc")):
                        cell_lines: list[str] = []
                        for cp in tc.findall(_w("p")):
                            t_str = "".join(
                                (t.text or "") for t in cp.iter(_w("t"))
                            ).strip()
                            if t_str:
                                cell_lines.append(t_str)
                        row_cells.append(" ".join(cell_lines))
                    if any(c.strip() for c in row_cells):
                        rows_data.append(row_cells)
                if rows_data:
                    blocks.append({"kind": "table", "rows": rows_data, "has_header": len(rows_data) > 1})

    return {
        "blocks": blocks,
        "source_format": "docx",
        "has_formatting": bool(blocks),
        "truncated": truncated,
        "page_count": max(1, page_num),
    }


def _extract_pdf_rich_blocks(file_path: str, max_blocks: int = 650) -> dict[str, Any]:
    """
    Извлекает структурированный форматированный текст из PDF с текстовым слоем (v5.5):
      - использует координаты (x, y), размер шрифта и имя шрифта (Bold/Italic) через pypdf visitor_text;
      - восстанавливает центрирование заголовков, правое выравнивание шапки (адресат), красную строку и разрывы страниц.
    """
    try:
        from pypdf import PdfReader
    except ImportError:
        return {"blocks": [], "source_format": "pdf", "has_formatting": False, "truncated": False, "page_count": 0}

    reader = PdfReader(file_path)
    if getattr(reader, "is_encrypted", False):
        try:
            reader.decrypt("")
        except Exception:
            return {"blocks": [], "source_format": "pdf", "has_formatting": False, "truncated": False, "page_count": 0}

    total_pages = len(reader.pages)
    blocks: list[dict[str, Any]] = []
    truncated = False

    for p_idx, page in enumerate(reader.pages, start=1):
        if len(blocks) >= max_blocks:
            truncated = True
            break
        if p_idx > 1:
            blocks.append({"kind": "page_break", "label": f"Страница {p_idx} из {total_pages}"})

        try:
            page_w = float(page.mediabox.width) or 595.0
        except Exception:
            page_w = 595.0

        spans: list[dict[str, Any]] = []

        def _visitor(text: str, _cm: Any, tm: Any, font_dict: Any, font_size: Any) -> None:
            if not text or not text.strip():
                return
            try:
                x = float(tm[4])
                y = float(tm[5])
            except Exception:
                x, y = 50.0, 0.0
            try:
                fs = float(font_size) if font_size else 11.0
            except Exception:
                fs = 11.0
            if fs <= 1.0 or fs > 48.0:
                fs = 11.0
            fname = str(font_dict.get("/BaseFont", "") if font_dict else "").lower()
            is_bold = any(k in fname for k in ("bold", "black", "heavy", "demi", "semibold", "-bd", "medi"))
            is_italic = any(k in fname for k in ("italic", "oblique", "-it", "slant"))
            spans.append(
                {
                    "x": x, "y": y, "fs": fs,
                    "bold": is_bold, "italic": is_italic,
                    "text": text.replace("\r", "").replace("\n", " "),
                }
            )

        try:
            page.extract_text(visitor_text=_visitor)
        except Exception:
            spans = []

        if not spans:
            # Резервный режим layout из pypdf
            try:
                lay_txt = (page.extract_text(extraction_mode="layout") or "").strip()
            except Exception:
                try:
                    lay_txt = (page.extract_text() or "").strip()
                except Exception:
                    lay_txt = ""
            if lay_txt:
                for ln in lay_txt.splitlines():
                    if len(blocks) >= max_blocks:
                        truncated = True
                        break
                    if ln.strip():
                        blocks.append(
                            {
                                "kind": "paragraph",
                                "align": "left",
                                "indent_first_px": 0,
                                "indent_left_px": 0,
                                "space_before_px": 0,
                                "space_after_px": 2,
                                "heading_level": 0,
                                "list_prefix": "",
                                "runs": [{"text": ln.rstrip(), "bold": False, "italic": False, "underline": False, "strike": False, "size_pt": 11, "color": "", "highlight": ""}],
                            }
                        )
            continue

        # Вычисляем базовый (медианный) размер шрифта и левое поле страницы
        fs_sorted = sorted(s["fs"] for s in spans)
        body_fs = fs_sorted[len(fs_sorted) // 2] if fs_sorted else 11.0
        xs_left = sorted(s["x"] for s in spans if s["x"] > 5.0)
        left_margin = xs_left[max(0, int(len(xs_left) * 0.12))] if xs_left else 55.0

        # Группируем фрагменты в строки по координате Y (в PDF Y растёт снизу вверх)
        spans.sort(key=lambda s: (-round(s["y"] / 3.0), s["x"]))
        lines: list[dict[str, Any]] = []
        for sp in spans:
            if not lines or abs(lines[-1]["y"] - sp["y"]) > max(4.2, sp["fs"] * 0.45):
                lines.append({"y": sp["y"], "x_min": sp["x"], "x_max": sp["x"] + len(sp["text"]) * sp["fs"] * 0.5, "fs": sp["fs"], "spans": [sp]})
            else:
                ln_obj = lines[-1]
                ln_obj["spans"].append(sp)
                ln_obj["x_min"] = min(ln_obj["x_min"], sp["x"])
                ln_obj["x_max"] = max(ln_obj["x_max"], sp["x"] + len(sp["text"]) * sp["fs"] * 0.5)
                ln_obj["fs"] = max(ln_obj["fs"], sp["fs"])

        for idx_l, ln_obj in enumerate(lines):
            if len(blocks) >= max_blocks:
                truncated = True
                break
            ln_spans = sorted(ln_obj["spans"], key=lambda s: s["x"])
            runs: list[dict[str, Any]] = []
            prev_end_x: Optional[float] = None
            for sp in ln_spans:
                t_val = sp["text"]
                if prev_end_x is not None and (sp["x"] - prev_end_x) > max(2.5, sp["fs"] * 0.25):
                    if not t_val.startswith(" ") and runs and not runs[-1]["text"].endswith(" "):
                        t_val = " " + t_val
                prev_end_x = sp["x"] + len(sp["text"]) * sp["fs"] * 0.48
                pt_sz = max(9, min(18, int(round(11.0 * (sp["fs"] / max(6.0, body_fs))))))
                if (
                    runs
                    and runs[-1]["bold"] == sp["bold"]
                    and runs[-1]["italic"] == sp["italic"]
                    and runs[-1]["size_pt"] == pt_sz
                ):
                    runs[-1]["text"] += t_val
                else:
                    runs.append(
                        {
                            "text": t_val,
                            "bold": sp["bold"],
                            "italic": sp["italic"],
                            "underline": False,
                            "strike": False,
                            "size_pt": pt_sz,
                            "color": "",
                            "highlight": "",
                        }
                    )
            line_full = "".join(r["text"] for r in runs).strip()
            if not line_full:
                continue

            # Определяем выравнивание строки по геометрии PDF
            x_min = ln_obj["x_min"]
            x_max = min(page_w - 20.0, ln_obj["x_max"])
            center_x = (x_min + x_max) * 0.5
            align = "left"
            indent_first = 0
            if x_min > page_w * 0.47:
                align = "right"
            elif (
                x_min > left_margin + 32.0
                and abs(center_x - page_w * 0.5) < page_w * 0.13
                and len(line_full) < 88
            ):
                align = "center"
            elif x_min > left_margin + 14.0 and x_min < page_w * 0.35:
                indent_first = min(40, int(round((x_min - left_margin) * 0.9)))

            h_lvl = 0
            if ln_obj["fs"] >= body_fs * 1.28:
                h_lvl = 1
            elif ln_obj["fs"] >= body_fs * 1.12 and all(r["bold"] for r in runs):
                h_lvl = 2

            gap_before = 0
            if idx_l > 0:
                dy = lines[idx_l - 1]["y"] - ln_obj["y"]
                if dy > ln_obj["fs"] * 1.65:
                    gap_before = 6

            blocks.append(
                {
                    "kind": "paragraph",
                    "align": align,
                    "indent_first_px": indent_first,
                    "indent_left_px": 0,
                    "space_before_px": gap_before,
                    "space_after_px": 2,
                    "heading_level": h_lvl,
                    "list_prefix": "",
                    "runs": runs,
                }
            )

    return {
        "blocks": blocks,
        "source_format": "pdf",
        "has_formatting": bool(blocks),
        "truncated": truncated,
        "page_count": max(1, total_pages),
    }


def _extract_rtf_rich_blocks(file_path: str, max_blocks: int = 650) -> dict[str, Any]:
    """Извлекает форматированные абзацы (жирный, курсив, подчёркивание, выравнивание, размер, таблицы) из RTF."""
    with open(file_path, "rb") as f:
        raw = f.read(6 * 1024 * 1024)
    try:
        data = raw.decode("latin-1", errors="ignore")
    except Exception:
        return {"blocks": [], "source_format": "rtf", "has_formatting": False, "truncated": False, "page_count": 1}

    blocks: list[dict[str, Any]] = []
    truncated = False
    state_stack: list[dict[str, Any]] = []
    cur = {"bold": False, "italic": False, "underline": False, "strike": False, "size_pt": 11, "align": "left", "skip": False}
    cur_runs: list[dict[str, Any]] = []
    cur_row_cells: list[str] = []
    pending_table_rows: list[list[str]] = []
    skip_dests = {"fonttbl", "colortbl", "stylesheet", "info", "pict", "object", "header", "footer", "listtable", "listoverridetable"}

    def _append_text(s_txt: str) -> None:
        if not s_txt or cur["skip"]:
            return
        if (
            cur_runs
            and cur_runs[-1]["bold"] == cur["bold"]
            and cur_runs[-1]["italic"] == cur["italic"]
            and cur_runs[-1]["underline"] == cur["underline"]
            and cur_runs[-1]["size_pt"] == cur["size_pt"]
        ):
            cur_runs[-1]["text"] += s_txt
        else:
            cur_runs.append(
                {
                    "text": s_txt,
                    "bold": cur["bold"],
                    "italic": cur["italic"],
                    "underline": cur["underline"],
                    "strike": cur["strike"],
                    "size_pt": cur["size_pt"],
                    "color": "",
                    "highlight": "",
                }
            )

    def _flush_table() -> None:
        nonlocal pending_table_rows, truncated
        if pending_table_rows and len(blocks) < max_blocks:
            blocks.append({"kind": "table", "rows": pending_table_rows, "has_header": len(pending_table_rows) > 1})
        pending_table_rows = []

    def _flush_para() -> None:
        nonlocal cur_runs, truncated
        if cur_runs:
            txt = "".join(r["text"] for r in cur_runs).strip()
            if txt:
                _flush_table()
                if len(blocks) < max_blocks:
                    blocks.append(
                        {
                            "kind": "paragraph",
                            "align": cur["align"],
                            "indent_first_px": 0,
                            "indent_left_px": 0,
                            "space_before_px": 0,
                            "space_after_px": 4,
                            "heading_level": 1 if (cur["size_pt"] >= 14 and cur["bold"]) else 0,
                            "list_prefix": "",
                            "runs": cur_runs,
                        }
                    )
                else:
                    truncated = True
        cur_runs = []

    i = 0
    n = len(data)
    hex_buf = bytearray()

    def _flush_hex() -> None:
        if hex_buf:
            _append_text(hex_buf.decode("cp1251", errors="ignore"))
            hex_buf.clear()

    while i < n and len(blocks) < max_blocks:
        ch = data[i]
        if ch == "{":
            _flush_hex()
            state_stack.append(dict(cur))
            i += 1
        elif ch == "}":
            _flush_hex()
            if state_stack:
                cur = state_stack.pop()
            i += 1
        elif ch == "\\":
            if i + 1 >= n:
                break
            nxt = data[i + 1]
            if nxt == "'":
                if i + 3 < n:
                    try:
                        hex_buf.append(int(data[i + 2 : i + 4], 16))
                    except ValueError:
                        pass
                    i += 4
                else:
                    i += 2
                continue
            _flush_hex()
            if nxt in ("\\", "{", "}"):
                _append_text(nxt)
                i += 2
            elif nxt == "*":
                cur["skip"] = True
                i += 2
            elif nxt == "~":
                _append_text(" ")
                i += 2
            elif nxt in ("\r", "\n"):
                _flush_para()
                i += 2
            elif nxt.isalpha():
                j = i + 1
                while j < n and data[j].isalpha():
                    j += 1
                word = data[i + 1 : j]
                k = j
                if k < n and data[k] == "-":
                    k += 1
                while k < n and data[k].isdigit():
                    k += 1
                param_s = data[j:k]
                i = k + (1 if k < n and data[k] == " " else 0)
                param = int(param_s) if param_s and (param_s.isdigit() or (param_s.startswith("-") and param_s[1:].isdigit())) else None

                if word in skip_dests:
                    cur["skip"] = True
                elif word == "b":
                    cur["bold"] = (param != 0)
                elif word == "i":
                    cur["italic"] = (param != 0)
                elif word == "ul":
                    cur["underline"] = (param != 0)
                elif word == "ulnone":
                    cur["underline"] = False
                elif word == "strike":
                    cur["strike"] = (param != 0)
                elif word == "fs" and param is not None:
                    cur["size_pt"] = max(9, min(20, int(round(param / 2.0))))
                elif word == "qc":
                    cur["align"] = "center"
                elif word == "qr":
                    cur["align"] = "right"
                elif word == "ql":
                    cur["align"] = "left"
                elif word == "qj":
                    cur["align"] = "justify"
                elif word == "pard":
                    cur["align"] = "left"
                elif word == "plain":
                    cur["bold"] = False
                    cur["italic"] = False
                    cur["underline"] = False
                    cur["strike"] = False
                    cur["size_pt"] = 11
                elif word in ("par", "line"):
                    _flush_para()
                elif word == "tab":
                    _append_text("    ")
                elif word == "cell":
                    cell_txt = " ".join("".join(r["text"] for r in cur_runs).split()).strip()
                    cur_row_cells.append(cell_txt)
                    cur_runs = []
                elif word == "row":
                    if cur_row_cells:
                        pending_table_rows.append(cur_row_cells)
                        cur_row_cells = []
                elif word == "u" and param is not None:
                    code = param + 65536 if param < 0 else param
                    try:
                        _append_text(chr(code))
                    except ValueError:
                        pass
                    if i < n and data[i] == "?":
                        i += 1
            else:
                i += 2
        elif ch in ("\r", "\n"):
            _flush_hex()
            i += 1
        else:
            _flush_hex()
            _append_text(ch)
            i += 1

    _flush_hex()
    _flush_para()
    _flush_table()
    return {"blocks": blocks, "source_format": "rtf", "has_formatting": bool(blocks), "truncated": truncated, "page_count": 1}


def _extract_doc_rich_blocks(file_path: str, max_blocks: int = 650) -> dict[str, Any]:
    """
    Форматированное извлечение блоков из файлов .doc (v5.5):
      - если .doc фактически является DOCX или RTF -> применяет полноценный форматированный парсер;
      - для бинарного OLE2 MS-DOC -> сохраняет таблицы (\x07), разрывы страниц (\x0c), красную строку,
        центрированные заголовки и правые шапки юридических писем/договоров.
    """
    with open(file_path, "rb") as f:
        head = f.read(512)
    if not head:
        return {"blocks": [], "source_format": "doc", "has_formatting": False, "truncated": False, "page_count": 1}
    head_s = head.lstrip()
    if head[:4] == b"PK\x03\x04":
        res = _extract_docx_rich_blocks(file_path, max_blocks=max_blocks)
        res["source_format"] = "doc (docx)"
        return res
    if head_s.startswith(b"{\\rtf"):
        res = _extract_rtf_rich_blocks(file_path, max_blocks=max_blocks)
        res["source_format"] = "doc (rtf)"
        return res

    with open(file_path, "rb") as f:
        raw_all = f.read(24 * 1024 * 1024)
    raw_stream = _extract_ole2_doc_raw_stream_text(raw_all, max_chars=250_000)
    if not raw_stream.strip():
        return {"blocks": [], "source_format": "doc", "has_formatting": False, "truncated": False, "page_count": 1}

    s = raw_stream.replace("\r\n", "\r").replace("\n", "\r").replace("\x0b", "\n")
    s = re.sub(r"[\x00-\x06\x08\x0e-\x1f]", "", s)

    blocks: list[dict[str, Any]] = []
    truncated = False
    pending_tbl: list[list[str]] = []
    page_num = 1
    legal_title_re = re.compile(
        r"^(?:ДОГОВОР|СОГЛАШЕНИЕ|ДОПОЛНИТЕЛЬНОЕ\s+СОГЛАШЕНИЕ|ПРИКАЗ|РАСПОРЯЖЕНИЕ|АКТ|ПРОТОКОЛ|УВЕДОМЛЕНИЕ|ПРЕТЕНЗИЯ|ИСКОВОЕ\s+ЗАЯВЛЕНИЕ|СПРАВКА|ЗАКЛЮЧЕНИЕ|ПИСЬМО|ПОЛОЖЕНИЕ|УСТАВ|ДОВЕРЕННОСТЬ)\b",
        re.IGNORECASE,
    )
    right_hdr_re = re.compile(
        r"^(?:УТВЕРЖДАЮ|СОГЛАСОВАНО|Директору|Руководителю|Генеральному\s+директору|Начальнику|Министру|В\s+Арбитражный\s+суд|Приложение\s*№?)\b",
        re.IGNORECASE,
    )

    def _flush_tbl() -> None:
        nonlocal pending_tbl
        if pending_tbl and len(blocks) < max_blocks:
            blocks.append({"kind": "table", "rows": pending_tbl, "has_header": len(pending_tbl) > 1})
        pending_tbl = []

    for part in s.split("\r"):
        if len(blocks) >= max_blocks:
            truncated = True
            break
        if "\x0c" in part:
            _flush_tbl()
            page_num += 1
            blocks.append({"kind": "page_break", "label": f"Страница {page_num}"})
            part = part.replace("\x0c", "")
        if "\x07" in part:
            cells = [" ".join(c.split()).strip() for c in part.split("\x07")]
            while cells and not cells[-1]:
                cells.pop()
            if any(cells):
                pending_tbl.append(cells)
            continue

        _flush_tbl()
        txt = part.strip()
        if not txt:
            continue

        align = "left"
        bold = False
        size_pt = 11
        h_lvl = 0
        indent_first = 0
        space_before = 0

        if len(txt) <= 95 and (legal_title_re.match(txt) or (txt.isupper() and sum(c.isalpha() for c in txt) >= 4)):
            align = "center"
            bold = True
            size_pt = 13
            h_lvl = 1
            space_before = 6
        elif len(blocks) < 6 and len(txt) <= 85 and right_hdr_re.match(txt):
            align = "right"
            bold = txt.upper().startswith(("УТВЕРЖДАЮ", "СОГЛАСОВАНО"))
        elif re.match(r"^(?:\d+\.(?:\d+\.)*\s+|Раздел\s+\d+|Глава\s+\d+|Статья\s+\d+)", txt):
            if len(txt) <= 90 and not txt.endswith("."):
                bold = True
                size_pt = 12
                h_lvl = 2
                space_before = 5
            else:
                indent_first = 20
        elif len(txt) > 95:
            indent_first = 22

        blocks.append(
            {
                "kind": "paragraph",
                "align": align,
                "indent_first_px": indent_first,
                "indent_left_px": 0,
                "space_before_px": space_before,
                "space_after_px": 4,
                "heading_level": h_lvl,
                "list_prefix": "",
                "runs": [{"text": txt, "bold": bold, "italic": False, "underline": False, "strike": False, "size_pt": size_pt, "color": "", "highlight": ""}],
            }
        )

    _flush_tbl()
    return {
        "blocks": blocks,
        "source_format": "doc",
        "has_formatting": bool(blocks),
        "truncated": truncated,
        "page_count": max(1, page_num),
    }


def _extract_odt_rich_blocks(file_path: str, max_blocks: int = 650) -> dict[str, Any]:
    """Извлекает форматированные заголовки, абзацы, списки и таблицы из .odt (OpenDocument Text)."""
    blocks: list[dict[str, Any]] = []
    truncated = False
    with zipfile.ZipFile(file_path, "r") as zf:
        if "content.xml" not in zf.namelist():
            return {"blocks": [], "source_format": "odt", "has_formatting": False, "truncated": False, "page_count": 1}
        root = ET.fromstring(zf.read("content.xml"))
        body_text = None
        for el in root.iter():
            if el.tag.split("}")[-1] == "text":
                body_text = el
                break
        if body_text is None:
            return {"blocks": [], "source_format": "odt", "has_formatting": False, "truncated": False, "page_count": 1}

        for child in body_text:
            if len(blocks) >= max_blocks:
                truncated = True
                break
            tag = child.tag.split("}")[-1]
            if tag == "h":
                txt = "".join(child.itertext()).strip()
                if txt:
                    lvl_s = next((v for k, v in child.attrib.items() if k.endswith("outline-level")), "1")
                    lvl = max(1, min(3, int(lvl_s))) if str(lvl_s).isdigit() else 1
                    blocks.append(
                        {
                            "kind": "paragraph", "align": "left", "indent_first_px": 0, "indent_left_px": 0,
                            "space_before_px": 6, "space_after_px": 4, "heading_level": lvl, "list_prefix": "",
                            "runs": [{"text": txt, "bold": True, "italic": False, "underline": False, "strike": False, "size_pt": 16 - (lvl - 1) * 2, "color": "", "highlight": ""}],
                        }
                    )
            elif tag == "p":
                txt = "".join(child.itertext()).strip()
                if txt:
                    blocks.append(
                        {
                            "kind": "paragraph", "align": "left", "indent_first_px": 18 if len(txt) > 90 else 0, "indent_left_px": 0,
                            "space_before_px": 0, "space_after_px": 4, "heading_level": 0, "list_prefix": "",
                            "runs": [{"text": txt, "bold": False, "italic": False, "underline": False, "strike": False, "size_pt": 11, "color": "", "highlight": ""}],
                        }
                    )
            elif tag == "list":
                for li in child.iter():
                    if li.tag.split("}")[-1] == "p" and len(blocks) < max_blocks:
                        txt = "".join(li.itertext()).strip()
                        if txt:
                            blocks.append(
                                {
                                    "kind": "paragraph", "align": "left", "indent_first_px": 0, "indent_left_px": 18,
                                    "space_before_px": 0, "space_after_px": 3, "heading_level": 0, "list_prefix": "• ",
                                    "runs": [{"text": txt, "bold": False, "italic": False, "underline": False, "strike": False, "size_pt": 11, "color": "", "highlight": ""}],
                                }
                            )
            elif tag == "table":
                rows_d: list[list[str]] = []
                for tr in child:
                    if tr.tag.split("}")[-1] != "table-row":
                        continue
                    row_c: list[str] = []
                    for tc in tr:
                        if tc.tag.split("}")[-1] == "table-cell":
                            row_c.append(" ".join("".join(tc.itertext()).split()))
                    if any(row_c):
                        rows_d.append(row_c)
                if rows_d:
                    blocks.append({"kind": "table", "rows": rows_d, "has_header": len(rows_d) > 1})

    return {"blocks": blocks, "source_format": "odt", "has_formatting": bool(blocks), "truncated": truncated, "page_count": 1}


def _extract_xlsx_rich_blocks(file_path: str, max_blocks: int = 120) -> dict[str, Any]:
    """Извлекает листы Excel как заголовки и структурированные таблицы для форматированного предпросмотра."""
    try:
        from openpyxl import load_workbook
    except ImportError:
        return {"blocks": [], "source_format": "xlsx", "has_formatting": False, "truncated": False, "page_count": 1}

    blocks: list[dict[str, Any]] = []
    truncated = False
    wb = load_workbook(file_path, read_only=True, data_only=True)
    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            blocks.append(
                {
                    "kind": "paragraph", "align": "left", "indent_first_px": 0, "indent_left_px": 0,
                    "space_before_px": 6, "space_after_px": 4, "heading_level": 2, "list_prefix": "",
                    "runs": [{"text": f"Лист: {sheet_name}", "bold": True, "italic": False, "underline": False, "strike": False, "size_pt": 13, "color": "", "highlight": ""}],
                }
            )
            rows_data: list[list[str]] = []
            for row in ws.iter_rows(values_only=True):
                str_vals = [str(v).strip() if v is not None else "" for v in row]
                while str_vals and not str_vals[-1]:
                    str_vals.pop()
                if any(str_vals):
                    rows_data.append(str_vals[:14])
                if len(rows_data) >= 120:
                    truncated = True
                    break
            if rows_data:
                blocks.append({"kind": "table", "rows": rows_data, "has_header": len(rows_data) > 1})
    finally:
        wb.close()
    return {"blocks": blocks, "source_format": "xlsx", "has_formatting": bool(blocks), "truncated": truncated, "page_count": 1}


def extract_document_rich_blocks(file_path: str, max_blocks: int = 650) -> dict[str, Any]:
    """
    Универсальный извлекатель структурированного форматирования для окна предпросмотра Библиотеки (v5.5).
    Поддерживает: .docx, .doc, .pdf (с текстовым слоем), .rtf, .odt, .xlsx/.xlsm.
    """
    if not file_path or not os.path.isfile(file_path):
        return {"blocks": [], "source_format": "", "has_formatting": False, "truncated": False, "page_count": 0}
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext == ".docx":
            return _extract_docx_rich_blocks(file_path, max_blocks=max_blocks)
        if ext == ".doc":
            return _extract_doc_rich_blocks(file_path, max_blocks=max_blocks)
        if ext == ".pdf":
            return _extract_pdf_rich_blocks(file_path, max_blocks=max_blocks)
        if ext == ".rtf":
            return _extract_rtf_rich_blocks(file_path, max_blocks=max_blocks)
        if ext == ".odt":
            return _extract_odt_rich_blocks(file_path, max_blocks=max_blocks)
        if ext in (".xlsx", ".xlsm"):
            return _extract_xlsx_rich_blocks(file_path, max_blocks=max_blocks)
    except Exception:
        pass
    return {"blocks": [], "source_format": ext.lstrip("."), "has_formatting": False, "truncated": False, "page_count": 1}


def export_rich_preview_html(
    file_path: str,
    output_html_path: str,
    doc_title: str = "",
) -> dict[str, Any]:
    """
    Генерирует печатный HTML-лист формата A4 с сохранением оригинального форматирования документа
    (.docx, .doc, .pdf, .rtf, .odt, .xlsx) для просмотра в браузере или печати (v5.5).
    """
    model = extract_document_rich_blocks(file_path, max_blocks=2000)
    blocks = model.get("blocks") or []
    if not blocks:
        raise ValueError("Не удалось извлечь форматированное содержимое документа.")

    title_str = doc_title or os.path.basename(file_path)
    body_parts: list[str] = []
    for blk in blocks:
        kind = blk.get("kind")
        if kind == "page_break":
            lbl = html.escape(str(blk.get("label") or "Новая страница"))
            body_parts.append(f'<div class="page-sep"><span>{lbl}</span></div>')
        elif kind == "table":
            rows = blk.get("rows") or []
            if not rows:
                continue
            max_cols = max(len(r) for r in rows)
            t_html = ["<table class='doc-tbl'>"]
            for r_i, row in enumerate(rows):
                tag = "th" if (r_i == 0 and blk.get("has_header")) else "td"
                cells = [f"<{tag}>{html.escape(row[c] if c < len(row) else '') or '&nbsp;'}</{tag}>" for c in range(max_cols)]
                t_html.append("<tr>" + "".join(cells) + "</tr>")
            t_html.append("</table>")
            body_parts.append("".join(t_html))
        elif kind == "paragraph":
            align = blk.get("align", "left")
            ind_f = int(blk.get("indent_first_px") or 0)
            ind_l = int(blk.get("indent_left_px") or 0)
            sb = int(blk.get("space_before_px") or 0)
            sa = int(blk.get("space_after_px") or 4)
            p_styles = [f"text-align:{align}", f"margin-top:{sb}px", f"margin-bottom:{sa}px"]
            if ind_f > 0:
                p_styles.append(f"text-indent:{ind_f}px")
            if ind_l > 0:
                p_styles.append(f"padding-left:{ind_l}px")
            runs_html: list[str] = []
            if blk.get("list_prefix"):
                runs_html.append(f"<strong>{html.escape(blk['list_prefix'])}</strong>")
            for r in blk.get("runs") or []:
                esc = html.escape(r.get("text") or "").replace("\n", "<br>")
                r_st: list[str] = []
                if r.get("bold"):
                    r_st.append("font-weight:700")
                if r.get("italic"):
                    r_st.append("font-style:italic")
                dec = []
                if r.get("underline"):
                    dec.append("underline")
                if r.get("strike"):
                    dec.append("line-through")
                if dec:
                    r_st.append("text-decoration:" + " ".join(dec))
                sz = int(r.get("size_pt") or 11)
                if sz != 11:
                    r_st.append(f"font-size:{sz}pt")
                if r.get("color"):
                    r_st.append(f"color:{r['color']}")
                if r.get("highlight"):
                    r_st.append(f"background:{r['highlight']};padding:0 2px")
                runs_html.append(f'<span style="{";".join(r_st)}">{esc}</span>' if r_st else esc)
            body_parts.append(f'<p style="{";".join(p_styles)}">{"".join(runs_html)}</p>')

    doc_html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>{html.escape(title_str)} — Предпросмотр</title>
<style>
@page {{ size: A4 portrait; margin: 18mm 15mm 18mm 22mm; }}
body {{ background: #e2e8f0; font-family: "Times New Roman", "Segoe UI", serif; font-size: 12pt; line-height: 1.42; color: #111827; margin: 0; padding: 20px; }}
.bar {{ max-width: 820px; margin: 0 auto 12px auto; display: flex; justify-content: space-between; align-items: center; font-family: "Segoe UI", Arial, sans-serif; font-size: 12px; color: #334155; }}
.btn {{ background: #1d4ed8; color: #fff; border: none; border-radius: 7px; padding: 7px 14px; font-weight: 600; cursor: pointer; }}
.sheet {{ max-width: 820px; margin: 0 auto; background: #fff; padding: 48px 56px; box-shadow: 0 6px 26px rgba(15,23,42,.12); border-radius: 4px; }}
p {{ margin: 0 0 6px 0; }}
table.doc-tbl {{ width: 100%; border-collapse: collapse; margin: 10px 0 14px 0; font-size: 10.5pt; font-family: "Segoe UI", Arial, sans-serif; }}
table.doc-tbl th, table.doc-tbl td {{ border: 1px solid #94a3b8; padding: 5px 8px; vertical-align: top; text-align: left; }}
table.doc-tbl th {{ background: #f1f5f9; font-weight: 700; }}
.page-sep {{ display: flex; align-items: center; text-align: center; color: #64748b; font-family: "Segoe UI", Arial, sans-serif; font-size: 10px; margin: 18px 0; }}
.page-sep::before, .page-sep::after {{ content: ""; flex: 1; border-bottom: 1px dashed #cbd5e1; }}
.page-sep span {{ padding: 0 10px; }}
@media print {{ body {{ background: #fff; padding: 0; }} .bar {{ display: none; }} .sheet {{ box-shadow: none; padding: 0; max-width: none; }} }}
</style>
</head>
<body>
<div class="bar">
  <span><strong>{html.escape(title_str)}</strong> ({html.escape(model.get('source_format', '').upper())}) — Юридический планер v{html.escape(APP_VERSION)}</span>
  <button class="btn" onclick="window.print()">Печать / PDF</button>
</div>
<div class="sheet">
{"".join(body_parts)}
</div>
</body>
</html>"""

    abs_out = os.path.abspath(output_html_path)
    os.makedirs(os.path.dirname(abs_out), exist_ok=True)
    with open(abs_out, "w", encoding="utf-8") as f:
        f.write(doc_html)
    return {"path": abs_out, "blocks_count": len(blocks), "source_format": model.get("source_format", "")}


def _find_soffice_executable() -> Optional[str]:
    """Ищет установленный LibreOffice (soffice.exe) как резервный конвертер .doc/.docx -> PDF."""
    found = shutil.which("soffice")
    if found and os.path.isfile(found):
        return found
    if sys.platform == "win32":
        for env_k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(env_k, "")
            if not base:
                continue
            for rel in (
                os.path.join("LibreOffice", "program", "soffice.exe"),
                os.path.join("Programs", "LibreOffice", "program", "soffice.exe"),
            ):
                cand = os.path.join(base, rel)
                if os.path.isfile(cand):
                    return cand
    return None


def _has_msword_registry_clsid() -> bool:
    """Проверяет наличие зарегистрированного COM-класса Word.Application\\CLSID в реестре Windows."""
    if sys.platform != "win32":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"Word.Application\CLSID"):
            return True
    except Exception:
        return False


def is_msword_com_available() -> bool:
    """Проверяет доступность рендера 1:1 для .doc/.docx (Microsoft Word COM или LibreOffice)."""
    if sys.platform != "win32":
        return False
    return _has_msword_registry_clsid() or (_find_soffice_executable() is not None)


def _decode_console_bytes(raw: bytes) -> str:
    """Надёжно декодирует вывод консольных утилит Windows (UTF-8 / UTF-16LE / CP866 / CP1251)."""
    if not raw:
        return ""
    if raw.startswith(b"\xff\xfe") or (len(raw) >= 4 and raw[1::2].count(0) > len(raw) // 4):
        try:
            return raw.decode("utf-16-le", errors="replace").lstrip("\ufeff").replace("\x00", "").strip()
        except Exception:
            pass
    for enc in ("utf-8-sig", "utf-8", "cp1251", "cp866", "latin-1"):
        try:
            txt = raw.decode(enc)
            if txt.strip():
                return txt.strip()
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace").strip()


def _build_word_com_powershell_script() -> str:
    """
    Формирует PowerShell-скрипт конвертации Word -> PDF (wdFormatPDF = 17):
      - принимает пути через переменные окружения LP_WORD_IN / LP_WORD_OUT (0 проблем с кодировкой и кавычками);
      - отключает макросы и диалоги (AutomationSecurity = 3, DisplayAlerts = 0);
      - пробует ExportAsFixedFormat -> SaveAs2 -> SaveAs;
      - всегда выводит точную причину ошибки в UTF-8 stderr и корректно завершает WINWORD.EXE.
    """
    return (
        "$ErrorActionPreference = 'Stop'\n"
        "try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}\n"
        "$inPath = $env:LP_WORD_IN\n"
        "$outPath = $env:LP_WORD_OUT\n"
        "$word = $null\n"
        "$doc = $null\n"
        "try {\n"
        "  $word = New-Object -ComObject Word.Application\n"
        "  $word.Visible = $false\n"
        "  $word.DisplayAlerts = 0\n"
        "  try { $word.ScreenUpdating = $false } catch {}\n"
        "  try { $word.AutomationSecurity = 3 } catch {}\n"
        "  $doc = $word.Documents.Open($inPath, $false, $true, $false, '', '', $true)\n"
        "  if ($null -eq $doc) { throw 'Microsoft Word вернул пустой документ (возможно, сработал Защищённый просмотр или файл повреждён).' }\n"
        "  $saved = $false\n"
        "  $lastErr = ''\n"
        "  try {\n"
        "    $doc.ExportAsFixedFormat([string]$outPath, [int]17)\n"
        "    if (Test-Path -LiteralPath $outPath) { $saved = $true }\n"
        "  } catch { $lastErr = $_.Exception.Message }\n"
        "  if (-not $saved) {\n"
        "    try {\n"
        "      $doc.SaveAs2([ref]([string]$outPath), [ref]([int]17))\n"
        "      if (Test-Path -LiteralPath $outPath) { $saved = $true }\n"
        "    } catch { $lastErr = $_.Exception.Message }\n"
        "  }\n"
        "  if (-not $saved) {\n"
        "    try {\n"
        "      $doc.SaveAs([ref]([string]$outPath), [ref]([int]17))\n"
        "      if (Test-Path -LiteralPath $outPath) { $saved = $true }\n"
        "    } catch { $lastErr = $_.Exception.Message }\n"
        "  }\n"
        "  if (-not $saved) {\n"
        "    if (-not $lastErr) { $lastErr = 'PDF-файл не был создан после вызова ExportAsFixedFormat / SaveAs.' }\n"
        "    throw $lastErr\n"
        "  }\n"
        "} catch {\n"
        "  $msg = $_.Exception.Message\n"
        "  if ($_.Exception.InnerException -and $_.Exception.InnerException.Message) {\n"
        "    $msg = $msg + ' | ' + $_.Exception.InnerException.Message\n"
        "  }\n"
        "  [Console]::Error.WriteLine($msg)\n"
        "  exit 1\n"
        "} finally {\n"
        "  if ($null -ne $doc) { try { $doc.Close($false) } catch {} }\n"
        "  if ($null -ne $word) { try { $word.Quit($false) } catch {} }\n"
        "  try { if ($null -ne $doc) { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc) } } catch {}\n"
        "  try { if ($null -ne $word) { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) } } catch {}\n"
        "}\n"
    )


def _build_word_com_vbs_script() -> str:
    """Резервный VBScript для cscript.exe (работает даже при блокировке PowerShell групповыми политиками)."""
    return (
        "On Error Resume Next\n"
        "Dim fso, sh, inPath, outPath, w, d, errMsg\n"
        "Set fso = CreateObject(\"Scripting.FileSystemObject\")\n"
        "Set sh = CreateObject(\"WScript.Shell\")\n"
        "inPath = sh.Environment(\"PROCESS\")(\"LP_WORD_IN\")\n"
        "outPath = sh.Environment(\"PROCESS\")(\"LP_WORD_OUT\")\n"
        "Set w = CreateObject(\"Word.Application\")\n"
        "If Err.Number <> 0 Then\n"
        "  WScript.StdErr.WriteLine \"CreateObject(Word.Application): \" & Err.Description\n"
        "  WScript.Quit 1\n"
        "End If\n"
        "w.Visible = False\n"
        "w.DisplayAlerts = 0\n"
        "w.AutomationSecurity = 3\n"
        "Err.Clear\n"
        "Set d = w.Documents.Open(inPath, False, True, False, \"\", \"\", True)\n"
        "If Err.Number <> 0 Or (d Is Nothing) Then\n"
        "  errMsg = \"Documents.Open: \" & Err.Description\n"
        "  w.Quit False\n"
        "  WScript.StdErr.WriteLine errMsg\n"
        "  WScript.Quit 1\n"
        "End If\n"
        "Err.Clear\n"
        "d.ExportAsFixedFormat outPath, 17\n"
        "If Not fso.FileExists(outPath) Then\n"
        "  errMsg = Err.Description\n"
        "  Err.Clear\n"
        "  d.SaveAs2 outPath, 17\n"
        "End If\n"
        "If Not fso.FileExists(outPath) Then\n"
        "  If Len(Err.Description) > 0 Then errMsg = Err.Description\n"
        "  Err.Clear\n"
        "  d.SaveAs outPath, 17\n"
        "End If\n"
        "If Not fso.FileExists(outPath) Then\n"
        "  If Len(Err.Description) > 0 Then errMsg = Err.Description\n"
        "  d.Close False\n"
        "  w.Quit False\n"
        "  WScript.StdErr.WriteLine \"Export PDF: \" & errMsg\n"
        "  WScript.Quit 1\n"
        "End If\n"
        "d.Close False\n"
        "w.Quit False\n"
        "WScript.Quit 0\n"
    )


def convert_word_to_pdf_cached(file_path: str, cache_key: str = "") -> str:
    """
    Конвертирует .doc или .docx в PDF в кэш %TEMP% для 100% оригинального визуального просмотра
    (колонтитулы, таблицы, печати) через pypdfium2 (v5.5).
    Устойчивый многоуровневый конвейер:
      1. Копирует файл во временный чистый ASCII-файл (снимает NTFS-метку Protected View / Zone.Identifier
         и устраняет проблемы с кириллицей, пробелами, «№» и длинными путями в COM);
      2. Пробует MS Word COM через PowerShell (-STA -EncodedCommand, ExportAsFixedFormat / SaveAs2 / SaveAs);
      3. При ограничениях политики PowerShell откатывается на системный cscript.exe (VBScript COM);
      4. При наличии LibreOffice (soffice.exe) использует резервную headless-конвертацию.
    """
    if sys.platform != "win32":
        raise RuntimeError("Режим «Как в Word» доступен только в Windows с установленным Microsoft Word или LibreOffice.")
    if not file_path or not os.path.isfile(file_path):
        raise FileNotFoundError(f"Файл не найден: {file_path}")
    has_word = _has_msword_registry_clsid()
    soffice_exe = _find_soffice_executable()
    if not has_word and not soffice_exe:
        raise RuntimeError(
            "Microsoft Word (или LibreOffice) не обнаружен на этом компьютере.\n"
            "Используйте встроенные режимы «Формат: Вкл» и «Лист A4» (работают без MS Word)."
        )

    cache_dir = os.path.join(tempfile.gettempdir(), "LegalPlanner_WordPdfCache")
    os.makedirs(cache_dir, exist_ok=True)
    key = (cache_key or hashlib.sha256(
        f"{os.path.abspath(file_path)}:{os.path.getmtime(file_path)}:{os.path.getsize(file_path)}".encode("utf-8")
    ).hexdigest()[:20]).strip()
    out_pdf = os.path.join(cache_dir, f"word_preview_{key}.pdf")
    if os.path.isfile(out_pdf) and os.path.getsize(out_pdf) > 500:
        return out_pdf

    # Копируем исходный файл в чистый ASCII-файл (shutil.copyfile НЕ переносит NTFS :Zone.Identifier!)
    ext = os.path.splitext(file_path)[1].lower() or ".doc"
    if ext not in (".doc", ".docx", ".rtf", ".odt"):
        ext = ".doc"
    tmp_token = secrets.token_hex(6)
    tmp_src = os.path.join(cache_dir, f"src_{tmp_token}{ext}")
    tmp_pdf = os.path.join(cache_dir, f"out_{tmp_token}.pdf")
    tmp_vbs = os.path.join(cache_dir, f"conv_{tmp_token}.vbs")

    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    errors_collected: list[str] = []

    try:
        shutil.copyfile(file_path, tmp_src)
        env = dict(os.environ)
        env["LP_WORD_IN"] = os.path.abspath(tmp_src)
        env["LP_WORD_OUT"] = os.path.abspath(tmp_pdf)

        def _check_pdf_ready() -> bool:
            if os.path.isfile(tmp_pdf) and os.path.getsize(tmp_pdf) > 500:
                try:
                    os.replace(tmp_pdf, out_pdf)
                except OSError:
                    shutil.copyfile(tmp_pdf, out_pdf)
                return True
            return False

        # Метод 1: PowerShell (-STA -EncodedCommand UTF-16LE) -> MS Word COM
        if has_word:
            ps_exe = os.path.join(
                os.environ.get("SystemRoot", r"C:\Windows"),
                "System32", "WindowsPowerShell", "v1.0", "powershell.exe",
            )
            if not os.path.isfile(ps_exe):
                ps_exe = "powershell"
            ps_b64 = base64.b64encode(_build_word_com_powershell_script().encode("utf-16-le")).decode("ascii")
            try:
                proc = subprocess.run(
                    [ps_exe, "-STA", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", ps_b64],
                    capture_output=True,
                    timeout=35,
                    env=env,
                    creationflags=creationflags,
                )
                if _check_pdf_ready():
                    return out_pdf
                msg_ps = _decode_console_bytes(proc.stderr) or _decode_console_bytes(proc.stdout)
                errors_collected.append(f"Word/PowerShell (код {proc.returncode}): {msg_ps[:240] or 'PDF не создан'}")
            except subprocess.TimeoutExpired:
                errors_collected.append("Word/PowerShell: превышено время ожидания (35 сек — возможно, Word показал скрытый диалог активации или пароля).")
            except Exception as exc:
                errors_collected.append(f"Word/PowerShell: {exc}")

            # Метод 2: Резервный VBScript (cscript.exe //NoLogo) -> MS Word COM
            cscript_exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "cscript.exe")
            if not os.path.isfile(cscript_exe):
                cscript_exe = "cscript"
            try:
                with open(tmp_vbs, "w", encoding="cp1251", errors="ignore") as vf:
                    vf.write(_build_word_com_vbs_script())
                proc_v = subprocess.run(
                    [cscript_exe, "//NoLogo", "//B", tmp_vbs],
                    capture_output=True,
                    timeout=35,
                    env=env,
                    creationflags=creationflags,
                )
                if _check_pdf_ready():
                    return out_pdf
                msg_v = _decode_console_bytes(proc_v.stderr) or _decode_console_bytes(proc_v.stdout)
                if msg_v:
                    errors_collected.append(f"Word/VBScript: {msg_v[:200]}")
            except subprocess.TimeoutExpired:
                errors_collected.append("Word/VBScript: превышено время ожидания (35 сек).")
            except Exception as exc:
                errors_collected.append(f"Word/VBScript: {exc}")

        # Метод 3: Резервный LibreOffice (soffice.exe --headless --convert-to pdf)
        if soffice_exe:
            try:
                proc_lo = subprocess.run(
                    [soffice_exe, "--headless", "--norestore", "--convert-to", "pdf", "--outdir", cache_dir, tmp_src],
                    capture_output=True,
                    timeout=35,
                    creationflags=creationflags,
                )
                lo_pdf = os.path.join(cache_dir, f"src_{tmp_token}.pdf")
                if os.path.isfile(lo_pdf) and os.path.getsize(lo_pdf) > 500:
                    try:
                        os.replace(lo_pdf, out_pdf)
                    except OSError:
                        shutil.copyfile(lo_pdf, out_pdf)
                    return out_pdf
                msg_lo = _decode_console_bytes(proc_lo.stderr) or _decode_console_bytes(proc_lo.stdout)
                if msg_lo:
                    errors_collected.append(f"LibreOffice: {msg_lo[:200]}")
            except Exception as exc:
                errors_collected.append(f"LibreOffice: {exc}")

        detail = "\n".join(errors_collected) if errors_collected else "Файл PDF не был создан."
        raise RuntimeError(
            f"Не удалось выполнить рендер 1:1 через Microsoft Word.\n\n"
            f"Диагностика:\n{detail}\n\n"
            f"Совет: используйте встроенные режимы «Формат: Вкл» или «Лист A4» (работают мгновенно без MS Word)."
        )
    finally:
        for p_clean in (tmp_src, tmp_pdf, tmp_vbs, os.path.join(cache_dir, f"src_{tmp_token}.pdf")):
            if os.path.isfile(p_clean):
                try:
                    os.remove(p_clean)
                except OSError:
                    pass

def guess_doc_type(
    filename: str,
    text_sample: str = "",
    task_category: str = "",
) -> str:
    """
    Умная автоклассификация документа по имени файла, первым 2000 символам текста
    и (резервно) категории родительской задачи.
    """
    ext = os.path.splitext(filename or "")[1].lower()
    hay_name = (filename or "").casefold()
    hay_text = (text_sample or "")[:2000].casefold()

    for doc_type, pattern in _DOC_TYPE_RULES:
        if re.search(pattern, hay_name):
            return doc_type
    if hay_text:
        for doc_type, pattern in _DOC_TYPE_RULES:
            if re.search(pattern, hay_text):
                return doc_type

    if ext in IMAGE_PREVIEW_EXTS:
        return "Скан / Схема / Фото"

    cat_low = (task_category or "").casefold()
    if "договор" in cat_low or "аренд" in cat_low:
        return "Договор / Доп. соглашение"
    if "суд" in cat_low or "претенз" in cat_low:
        return "Претензия / Иск"
    if "недвиж" in cat_low or "реестр" in cat_low:
        return "ЕГРН / БТИ / Кадастр"
    if "запрос" in cat_low:
        return "Письмо / Запрос"
    return "Прочее"


_CHARTER_MINISTRY_RE = re.compile(
    r"минобрнаук|министерств\w*[\s_]+наук|учредител|(?<![а-яёa-z])фано(?![а-яёa-z])",
    re.IGNORECASE,
)
_NON_CHARTER_FILENAME_RE = re.compile(
    r"письм|запрос|ответ\b|уведомлен|обращен|сопроводительн|дорожн\w*[\s_]+карт"
    r"|план[\s_]+мероприят|график\b|протокол|решени\w*[\s_]+осу|решени\w*[\s_]+суд"
    r"|определени\w*[\s_]+суд|постановлени\w*[\s_]+суд|договор|соглашени|контракт"
    r"|доп\.?[\s_]+соглаш|претенз|исков|(?<![а-яёa-z])иск(?![а-яёa-z])|отзыв[\s_]+на"
    r"|ходатайств|жалоб|(?<![а-яёa-z])акт(?![а-яёa-z])|справк|записк|докладн|служебн"
    r"|отчет|отчёт|расчет|расчёт|смет|таблиц|реестр[\s_]+|перечень|список|заявлен|заявк"
    r"|(?<![а-яёa-z])мип(?![а-яёa-z])|уходов\w*[\s_]+работ|предписан|пояснен",
    re.IGNORECASE,
)
_NON_CHARTER_DOC_TYPES: frozenset[str] = frozenset({
    "Письмо / Запрос",
    "Договор / Доп. соглашение",
    "Претензия / Иск",
    "Судебный акт",
    "Акт / Протокол / Предписание",
    "Отчёт / Расчёт",
})
_LETTER_HEADER_RE = re.compile(
    r"(?:исх\.?\s*№|вх\.?\s*№|уважаем\w+|на\s+ваш\s+запрос|в\s+ответ\s+на|дорожная\s+карта|"
    r"протокол\s+общего\s+собрания|решение\s+общего\s+собрания|договор\s+аренды|дополнительное\s+соглашение)",
    re.IGNORECASE,
)
_CHARTER_EGRN_FNAME_RE = re.compile(
    r"(?<![а-яёa-z])егрн(?![а-яёa-z])|выписк\w*[\s_]+из[\s_]+егрн|кадастров\w*[\s_]+выписк"
    r"|выписк\w*[\s_]+об[\s_]+основн\w*[\s_]+характеристик|выписк\w*[\s_]+о[\s_]+переход\w*[\s_]+прав",
    re.IGNORECASE,
)
_CHARTER_EGRUL_FNAME_RE = re.compile(
    r"(?<![а-яёa-z])егрюл(?![а-яёa-z])|выписк\w*[\s_]+из[\s_]+егрюл|лист[\s_]+запис\w*[\s_]+егрюл"
    r"|свидетельств\w*[\s_]+о[\s_]+(?:государственн\w*[\s_]+)?регистр|свидетельств\w*[\s_]+(?:инн|огрн)"
    r"|постановк\w*[\s_]+на[\s_]+уч[её]т|карточк\w*[\s_]+(?:предприят|учрежден|организац)|реквизит\w*[\s_]+(?:учрежден|организац)"
    r"|(?<![а-яёa-z])инн[\s_]+огрн(?![а-яёa-z])|(?<![а-яёa-z])огрн[\s_]+инн(?![а-яёa-z])",
    re.IGNORECASE,
)
_CHARTER_USTAV_FNAME_RE = re.compile(
    r"(?<![а-яёa-z])устав[а-яё]*(?![а-яёa-z])|изменен\w*[\s_]+в[\s_]+устав|редакц\w*[\s_]+устав",
    re.IGNORECASE,
)
_CHARTER_ORDER_FNAME_RE = re.compile(
    r"(?<![а-яёa-z])приказ[а-яё]*(?![а-яёa-z])|распоряжен\w*|локальн\w*[\s_]+нормативн"
    r"|^\s*(?:\d+[\._\-\s]+)?положен\w*[\s_]+о(?![а-яёa-z])|уч[её]тн\w*[\s_]+политик"
    r"|штатн\w*[\s_]+расписан|^\s*(?:\d+[\._\-\s]+)?регламент[а-яё]*(?![а-яёa-z])|должностн\w*[\s_]+инструкц",
    re.IGNORECASE,
)
_CHARTER_POA_FNAME_RE = re.compile(
    r"доверенност|полномоч\w*[\s_]+директор|(?<![а-яёa-z])врио(?![а-яёa-z])",
    re.IGNORECASE,
)
_DOC_STATUS_DRAFT_RE = re.compile(
    r"(?<![а-яёa-z])проект[а-яё]*(?![а-яёa-z])|черновик|(?<![a-z])draft(?![a-z])|на[\s_]+согласован",
    re.IGNORECASE,
)
_DOC_STATUS_ARCHIVE_RE = re.compile(
    r"архив|устарев|старая[\s_]+редакц|предыдущ\w*[\s_]+редакц|утратил\w*[\s_]+сил|недейств|отмен[её]н|(?<![a-z])old(?![a-z])",
    re.IGNORECASE,
)


def guess_charter_section(
    filename: str,
    text_sample: str = "",
    doc_type: str = "",
    addressee: str = "",
) -> str:
    """
    Строго определяет подраздел «Уставного фонда» (v5.7):
    относит туда только реальные уставы/редакции, приказы Минобрнауки/учредителя,
    внутренние приказы/ЛНА, выписки ЕГРЮЛ/свидетельства, выписки ЕГРН и доверенности.
    Письма, дорожные карты, протоколы/решения ОСУ, договоры, соглашения, акты и иски исключаются.
    """
    fname = (filename or "").casefold()
    stem = os.path.splitext(fname)[0].strip()
    txt_head = (text_sample or "")[:1200]
    txt_low = txt_head.casefold()
    addr = (addressee or "").casefold()
    dt = (doc_type or "").strip()

    # 0. Жёсткий стоп-лист по имени файла и виду документа (письма, дорожные карты, протоколы, договоры, соглашения)
    if _NON_CHARTER_FILENAME_RE.search(stem):
        return ""
    if dt in _NON_CHARTER_DOC_TYPES:
        return ""

    # 1. Точное определение по имени файла (наивысший приоритет)
    # Приказ/распоряжение (в т.ч. об утверждении Устава или порядке учёта ЕГРН/ЕГРЮЛ) -> Приказы
    starts_with_order = bool(re.match(r"^\s*(?:\d+[\._\-\s]+)?(?:проект[\s_]+)?(?:приказ|распоряжен)", stem))
    if starts_with_order:
        if _CHARTER_MINISTRY_RE.search(stem) or _CHARTER_MINISTRY_RE.search(txt_low[:700]) or _CHARTER_MINISTRY_RE.search(addr):
            return "Приказы Минобрнауки / Учредителя"
        return "Внутренние приказы и ЛНА"

    if _CHARTER_EGRN_FNAME_RE.search(stem):
        return "ЕГРН"
    if _CHARTER_EGRUL_FNAME_RE.search(stem):
        return "ЕГРЮЛ / Регистрация / ИНН"

    if _CHARTER_USTAV_FNAME_RE.search(stem):
        return "Устав и редакции"
    if _CHARTER_POA_FNAME_RE.search(stem):
        return "Доверенности и полномочия"
    if _CHARTER_ORDER_FNAME_RE.search(stem):
        if _CHARTER_MINISTRY_RE.search(stem) or _CHARTER_MINISTRY_RE.search(txt_low[:700]) or _CHARTER_MINISTRY_RE.search(addr):
            return "Приказы Минобрнауки / Учредителя"
        return "Внутренние приказы и ЛНА"

    # 2. Строгая проверка шапки/заголовка текста (если имя файла обезличено: scan001.pdf и т. п.)
    if txt_low:
        first_600 = txt_low[:600]
        if _LETTER_HEADER_RE.search(first_600):
            return ""
        if re.search(r"выписк\w*\s+из\s+единого\s+государственного\s+реестра\s+недвижимости", first_600):
            return "ЕГРН"
        if re.search(
            r"(?:выписк\w*|лист\s+записи)\s+(?:из\s+)?единого\s+государственного\s+реестра\s+юридических\s+лиц"
            r"|свидетельств\w*\s+о\s+(?:государственной\s+регистрации\s+юридического\s+лица|постановке\s+на\s+уч[её]т)",
            first_600,
        ):
            return "ЕГРЮЛ / Регистрация / ИНН"
        # Заголовок самого документа «УСТАВ» / «ИЗМЕНЕНИЯ В УСТАВ» на отдельной строке (а не «на основании Устава»)
        if re.search(r"(?m)^\s*[«\"']?(?:устав|изменения\s+в\s+устав)\b", first_600):
            if not re.search(r"на\s+основании\s+устав|согласно\s+устав|в\s+соответствии\s+с\s+устав", first_600):
                return "Устав и редакции"
        # Заголовок «ПРИКАЗ» / «РАСПОРЯЖЕНИЕ» на отдельной строке + «приказываю»
        if re.search(r"(?m)^\s*(?:приказ|распоряжение)\b", txt_low[:700]) and re.search(r"приказываю|обязываю|утвердить", txt_low):
            if _CHARTER_MINISTRY_RE.search(txt_low[:700]) or _CHARTER_MINISTRY_RE.search(addr):
                return "Приказы Минобрнауки / Учредителя"
            return "Внутренние приказы и ЛНА"
        if re.search(r"(?m)^\s*доверенность\b", first_600):
            return "Доверенности и полномочия"

    # 3. Опора на явно проставленный вид документа «Приказ / ЛНА»
    if dt == "Приказ / ЛНА":
        if _CHARTER_MINISTRY_RE.search(addr) or _CHARTER_MINISTRY_RE.search(txt_low[:700]):
            return "Приказы Минобрнауки / Учредителя"
        return "Внутренние приказы и ЛНА"
    return ""


def guess_doc_status(
    filename: str,
    text_sample: str = "",
    is_charter: bool = False,
) -> str:
    """
    Определяет статус действия документа (Действующий / Архивный / Проект) по имени и началу текста (v5.6).
    Для документов «Уставного фонда» по умолчанию возвращает «Действующий».
    """
    fname = (filename or "").casefold()
    head = (text_sample or "")[:900].casefold()
    if _DOC_STATUS_DRAFT_RE.search(fname) or _DOC_STATUS_DRAFT_RE.search(head[:260]):
        return "Проект"
    if _DOC_STATUS_ARCHIVE_RE.search(fname) or re.search(r"утратил\w*\s+сил|недейств|отмен[её]н", head[:400]):
        return "Архивный"
    return "Действующий" if is_charter else ""


def format_library_doc_citation(doc: dict[str, Any]) -> str:
    """
    Формирует готовую юридическую ссылку на документ для вставки в письма, справки и служебные записки (v5.7).
    Пример: «Приказ Минобрнауки России от 24.11.2026 № 1086» или «Устав (от 15.05.2025 № 120)».
    """
    ch_sec = str(doc.get("charter_section") or "").strip()
    doc_type = str(doc.get("doc_type") or "").strip()
    addr = str(doc.get("addressee") or "").strip()
    num = str(doc.get("doc_number") or "").strip()
    date_ru = str(doc.get("doc_date_ru") or "").strip()
    fname = str(doc.get("filename") or "").strip()
    stem = os.path.splitext(fname)[0].replace("_", " ").strip()
    tags_list = [str(t).strip() for t in (doc.get("tags_list") or []) if str(t).strip()]

    req_parts: list[str] = []
    if date_ru:
        req_parts.append(f"от {date_ru}")
    if num:
        req_parts.append(f"№ {num}")
    req_str = " ".join(req_parts)

    if ch_sec == "Приказы Минобрнауки / Учредителя":
        issuer = addr if addr and re.search(r"минобрнаук|министерств|учредител|росимуществ", addr, re.I) else "Минобрнауки России"
        base = f"Приказ {issuer}"
        return f"{base} {req_str}".strip()
    if ch_sec == "Устав и редакции":
        base = "Устав"
        if re.search(r"изменен", stem, re.I):
            base = "Изменения в Устав"
        st_lbl = str(doc.get("doc_status") or "").strip()
        tail = f" ({req_str})" if req_str else ""
        if st_lbl == "Архивный":
            tail += " [архивная редакция]"
        return f"{base}{tail}".strip()
    if ch_sec == "Внутренние приказы и ЛНА":
        base = "Приказ" if re.search(r"приказ", stem, re.I) else (stem if len(stem) <= 55 else "Локальный нормативный акт")
        return f"{base} {req_str}".strip()
    if ch_sec == "ЕГРЮЛ / Регистрация / ИНН":
        base = "Выписка из ЕГРЮЛ" if re.search(r"егрюл", stem, re.I) else (stem if len(stem) <= 55 else "Регистрационный документ")
        return f"{base} {req_str}".strip()
    if ch_sec == "ЕГРН":
        cads = [t for t in tags_list if re.fullmatch(r"\d{2}:\d{2}:\d{6,7}:\d{1,6}", t)]
        cad_part = f" по объекту {cads[0]}" if cads else ""
        return f"Выписка из ЕГРН{cad_part} {req_str}".strip()
    if ch_sec == "Доверенности и полномочия":
        return f"Доверенность {req_str}".strip()

    # Общий документ
    base_name = doc_type.split("/")[0].strip() if doc_type and doc_type != "Прочее" else stem
    if addr and base_name.lower() in ("письмо", "запрос", "договор", "претензия", "акт"):
        base_name = f"{base_name} ({addr})"
    return f"{base_name} {req_str}".strip() if req_str else (stem or fname)


_RU_MONTHS_GEN_MAP: dict[str, int] = {
    "января": 1, "янв": 1,
    "февраля": 2, "фев": 2,
    "марта": 3, "мар": 3,
    "апреля": 4, "апр": 4,
    "мая": 5,
    "июня": 6, "июн": 6,
    "июля": 7, "июл": 7,
    "августа": 8, "авг": 8,
    "сентября": 9, "сен": 9, "сент": 9,
    "октября": 10, "окт": 10,
    "ноября": 11, "ноя": 11,
    "декабря": 12, "дек": 12,
}


def _safe_valid_iso_date(year: int, month: int, day: int) -> str:
    if year < 100:
        year = 2000 + year if year <= 79 else 1900 + year
    if not (1990 <= year <= 2100):
        return ""
    try:
        return date(year, month, day).strftime(DATE_FORMAT_ISO)
    except ValueError:
        return ""


def extract_legal_requisites(filename: str, text_sample: str = "") -> dict[str, Any]:
    """
    Автоматически извлекает юридические реквизиты из имени файла и текста документа (v5.3):
      - doc_number: номер документа (№ 1861/51, № 4А-2026, № исх-125/04 и др.);
      - doc_date: дата документа в ISO ГГГГ-ММ-ДД (от 25.11.2026, «25» ноября 2026 г., 2026-11-25);
      - cadastral_numbers: кадастровые номера (XX:XX:XXXXXXX:XXX, включая 23_43_0000000_81 в имени файла);
      - case_numbers: номера судебных дел (арбитражные А32-12345/2026 и СОЮ 2-1234/2026);
      - suggested_tags: объединённый дедуплицированный список тегов (кадастровые + судебные номера).
    """
    fname = str(filename or "")
    stem = os.path.splitext(fname)[0]
    head_text = str(text_sample or "")[:12000]
    full_text = f"{stem}\n{head_text}"

    # 1. Кадастровые номера (XX:XX:XXXXXXX:XXX в тексте + XX_XX_XXXXXXX_XXX в имени файла)
    cadastral_numbers: list[str] = []
    seen_cad: set[str] = set()
    for m in re.finditer(r"(?<!\d)(\d{2}:\d{2}:\d{6,7}:\d{1,6})(?!\d)", full_text):
        val = m.group(1)
        if val not in seen_cad:
            seen_cad.add(val)
            cadastral_numbers.append(val)
    for m in re.finditer(r"(?<!\d)(\d{2})[_\-\.](\d{2})[_\-\.](\d{6,7})[_\-\.](\d{1,6})(?!\d)", stem):
        val = f"{m.group(1)}:{m.group(2)}:{m.group(3)}:{m.group(4)}"
        if val not in seen_cad:
            seen_cad.add(val)
            cadastral_numbers.append(val)

    # 2. Номера судебных дел (арбитражные А32-12345/2026, А40-... и СОЮ в контексте слова «дело»)
    case_numbers: list[str] = []
    seen_cases: set[str] = set()
    for m in re.finditer(r"(?<![А-ЯЁA-Za-z0-9])([АA]\d{2}-\d{1,7}/\d{2,4})(?!\d)", full_text):
        norm_case = "А" + m.group(1)[1:]
        if norm_case.casefold() not in seen_cases:
            seen_cases.add(norm_case.casefold())
            case_numbers.append(norm_case)
    for m in re.finditer(
        r"(?i)(?:дел[аоуе]|делом|производств[оау])\s*(?:№\s*)?((?:2а?|3а?|9|11|12|33)-\d{1,6}/\d{4})(?!\d)",
        full_text,
    ):
        val = m.group(1)
        if val.casefold() not in seen_cases:
            seen_cases.add(val.casefold())
            case_numbers.append(val)

    # 3. Номер документа (приоритет: явный № в имени файла -> явный № в тексте -> шаблон в имени файла)
    doc_number = ""
    invalid_num_words = {"п/п", "пп", "участка", "здания", "помещения", "комнаты", "листа", "стр", "страницы"}
    num_pat = re.compile(
        r"(?:№|N\b)\s*([0-9A-Za-zА-ЯЁа-яё][0-9A-Za-zА-ЯЁа-яё/\-\.]{0,28})",
        re.IGNORECASE,
    )

    def _clean_doc_num(raw_n: str) -> str:
        c = raw_n.strip(" .,;:()[]«»\"'")
        if not c or len(c) > 28:
            return ""
        if c.casefold() in invalid_num_words:
            return ""
        if not any(ch.isdigit() for ch in c):
            return ""
        # Отсекаем кадастровые номера, случайно идущие сразу после №
        if re.fullmatch(r"\d{2}:\d{2}:\d{6,7}:\d{1,6}", c):
            return ""
        return c

    for src_chunk in (stem, head_text[:4500]):
        if doc_number:
            break
        for m in num_pat.finditer(src_chunk):
            cand = _clean_doc_num(m.group(1))
            if cand:
                doc_number = cand
                break

    if not doc_number:
        # Типовые имена файлов без знака №: «Договор_4А-2026», «Письмо_исх_1861-51», «Акт_12-2026»
        m_fn = re.search(
            r"(?i)(?:договор|соглашени\w*|письм\w*|исх|вх|приказ|акт|претензи\w*|иск|доп)[\s_\-]+(?:№\s*)?(\d{1,6}[А-ЯЁA-Za-z]?[\-/]\d{1,6}(?:[\-/]\d{1,4})?)",
            stem,
        )
        if m_fn:
            cand = _clean_doc_num(m_fn.group(1))
            if cand and not re.fullmatch(r"\d{2}[\.\-]\d{2}[\.\-]\d{2,4}", cand):
                doc_number = cand

    # 4. Дата документа (приоритет: «от ДД.ММ.ГГГГ» -> «от «ДД» месяца ГГГГ» -> дата в имени файла -> первая дата с «г.»)
    doc_date = ""
    # 4a. Явное «от ДД.ММ.ГГГГ» (или ДД.ММ.ГГ) в имени файла и тексте
    for src_chunk in (stem, head_text[:4500]):
        if doc_date:
            break
        m = re.search(r"(?i)(?:от|дата)\s*[«\"']?(\d{1,2})[»\"']?[\.\-/\s](\d{1,2})[\.\-/\s](\d{2,4})", src_chunk)
        if m:
            doc_date = _safe_valid_iso_date(int(m.group(3)), int(m.group(2)), int(m.group(1)))

    # 4b. Словесная дата РФ: «от «25» ноября 2026 г.» / «25 ноября 2026 года»
    if not doc_date:
        months_re = "|".join(sorted(_RU_MONTHS_GEN_MAP.keys(), key=len, reverse=True))
        m_word = re.search(
            rf"(?i)(?:от\s*)?[«\"']?(\d{{1,2}})[»\"']?\s+({months_re})\.?\s+(\d{{4}})\s*(?:г\.?|года)?",
            head_text[:5000],
        )
        if m_word:
            mon = _RU_MONTHS_GEN_MAP.get(m_word.group(2).casefold(), 0)
            if mon:
                doc_date = _safe_valid_iso_date(int(m_word.group(3)), mon, int(m_word.group(1)))

    # 4c. Дата в имени файла (ГГГГ-ММ-ДД или ДД.ММ.ГГГГ / ДД_ММ_ГГГГ)
    if not doc_date:
        m_iso = re.search(r"(?<!\d)((?:199\d|20\d{2}))[\.\-_](\d{2})[\.\-_](\d{2})(?!\d)", stem)
        if m_iso:
            doc_date = _safe_valid_iso_date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
    if not doc_date:
        m_ru = re.search(r"(?<!\d)(\d{2})[\.\-_](\d{2})[\.\-_]((?:199\d|20\d{2}))(?!\d)", stem)
        if m_ru:
            doc_date = _safe_valid_iso_date(int(m_ru.group(3)), int(m_ru.group(2)), int(m_ru.group(1)))

    # 4d. Резервно — первая явная дата «ДД.ММ.ГГГГ г.» в начале текста
    if not doc_date:
        m_txt = re.search(r"(?<!\d)(\d{2})\.(\d{2})\.((?:199\d|20\d{2}))(?:\s*г\.?|\b)", head_text[:3000])
        if m_txt:
            doc_date = _safe_valid_iso_date(int(m_txt.group(3)), int(m_txt.group(2)), int(m_txt.group(1)))

    suggested_tags: list[str] = []
    seen_tags: set[str] = set()
    for t in (*cadastral_numbers[:8], *case_numbers[:5]):
        cf = t.casefold()
        if cf not in seen_tags:
            seen_tags.add(cf)
            suggested_tags.append(t)

    return {
        "doc_number": doc_number,
        "doc_date": doc_date,
        "cadastral_numbers": cadastral_numbers,
        "case_numbers": case_numbers,
        "suggested_tags": suggested_tags,
    }



# =============================================================================
# Форматированный текст (жирный, курсив, подчеркивание, цветной маркер)
# =============================================================================

HIGHLIGHT_COLORS: tuple[str, ...] = ("yellow", "green", "blue", "pink", "orange")

HIGHLIGHT_HTML_BG: dict[str, str] = {
    "yellow": "#fef08a",
    "green": "#bbf7d0",
    "blue": "#bae6fd",
    "pink": "#fbcfe8",
    "orange": "#fed7aa",
}

_RICH_TOKEN_RE = re.compile(
    r"(\{\{(?:/?(?:b|i|u)|hl:(?:yellow|green|blue|pink|orange)|/hl)\}\})"
)


def strip_rich_markup(markup: Optional[str]) -> str:
    """Удаляет служебные теги форматирования и возвращает чистый текст."""
    if not markup:
        return ""
    return _RICH_TOKEN_RE.sub("", str(markup))


def parse_rich_text(markup: Optional[str]) -> list[dict[str, Any]]:
    """
    Разбирает строку (обычный текст или текст с тегами {{b}}, {{i}}, {{u}}, {{hl:color}})
    в список смежных фрагментов с их стилями. 100% обратно совместимо с обычным текстом.
    """
    if not markup:
        return []

    raw = str(markup)
    bold = False
    italic = False
    underline = False
    hl_stack: list[str] = []

    runs: list[dict[str, Any]] = []
    for part in _RICH_TOKEN_RE.split(raw):
        if not part:
            continue
        if part == "{{b}}":
            bold = True
        elif part == "{{/b}}":
            bold = False
        elif part == "{{i}}":
            italic = True
        elif part == "{{/i}}":
            italic = False
        elif part == "{{u}}":
            underline = True
        elif part == "{{/u}}":
            underline = False
        elif part.startswith("{{hl:") and part.endswith("}}"):
            color = part[5:-2]
            if color in HIGHLIGHT_COLORS:
                hl_stack.append(color)
        elif part == "{{/hl}}":
            if hl_stack:
                hl_stack.pop()
        else:
            current_hl = hl_stack[-1] if hl_stack else None
            if (
                runs
                and runs[-1]["bold"] == bold
                and runs[-1]["italic"] == italic
                and runs[-1]["underline"] == underline
                and runs[-1]["highlight"] == current_hl
            ):
                runs[-1]["text"] += part
            else:
                runs.append(
                    {
                        "text": part,
                        "bold": bold,
                        "italic": italic,
                        "underline": underline,
                        "highlight": current_hl,
                    }
                )
    return runs


def serialize_rich_runs(runs: list[dict[str, Any]]) -> str:
    """
    Преобразует список фрагментов со стилями обратно в компактную строку разметки.
    Если форматирование отсутствует — возвращает обычный текст без каких-либо тегов.
    """
    merged: list[dict[str, Any]] = []
    for r in runs:
        text = str(r.get("text", ""))
        if not text:
            continue
        bold = bool(r.get("bold", False))
        italic = bool(r.get("italic", False))
        underline = bool(r.get("underline", False))
        hl = r.get("highlight")
        if hl not in HIGHLIGHT_COLORS:
            hl = None
        if (
            merged
            and merged[-1]["bold"] == bold
            and merged[-1]["italic"] == italic
            and merged[-1]["underline"] == underline
            and merged[-1]["highlight"] == hl
        ):
            merged[-1]["text"] += text
        else:
            merged.append(
                {
                    "text": text,
                    "bold": bold,
                    "italic": italic,
                    "underline": underline,
                    "highlight": hl,
                }
            )

    # Обрезаем пробелы/переносы только по внешним краям всего документа, сохраняя стили
    while merged and not merged[0]["text"].lstrip():
        merged.pop(0)
    if merged:
        merged[0]["text"] = merged[0]["text"].lstrip()
    while merged and not merged[-1]["text"].rstrip():
        merged.pop()
    if merged:
        merged[-1]["text"] = merged[-1]["text"].rstrip()

    out_parts: list[str] = []
    for r in merged:
        chunk = r["text"]
        if not chunk:
            continue
        if r["underline"]:
            chunk = f"{{{{u}}}}{chunk}{{{{/u}}}}"
        if r["italic"]:
            chunk = f"{{{{i}}}}{chunk}{{{{/i}}}}"
        if r["bold"]:
            chunk = f"{{{{b}}}}{chunk}{{{{/b}}}}"
        if r["highlight"]:
            chunk = f"{{{{hl:{r['highlight']}}}}}{chunk}{{{{/hl}}}}"
        out_parts.append(chunk)
    return "".join(out_parts)


def render_rich_text_to_html(markup: Optional[str]) -> str:
    """Преобразует форматированный текст в безопасный HTML для печатного отчета."""
    runs = parse_rich_text(markup)
    if not runs:
        return ""
    parts: list[str] = []
    for r in runs:
        escaped = html.escape(r["text"]).replace("\n", "<br>")
        styles: list[str] = []
        if r["bold"]:
            styles.append("font-weight:700")
        if r["italic"]:
            styles.append("font-style:italic")
        if r["underline"]:
            styles.append("text-decoration:underline")
        if r["highlight"] and r["highlight"] in HIGHLIGHT_HTML_BG:
            bg = HIGHLIGHT_HTML_BG[r["highlight"]]
            styles.append(
                f"background-color:{bg};color:#0f172a;padding:0 2px;border-radius:3px"
            )
        if styles:
            parts.append(f'<span style="{";".join(styles)}">{escaped}</span>')
        else:
            parts.append(escaped)
    return "".join(parts)


# =============================================================================
# Утилиты портативности и дат
# =============================================================================

def get_base_dir() -> str:
    """
    Возвращает корневую директорию приложения для полной портативности (режим флешки).
    При запуске из собранного PyInstaller .exe — папку рядом с исполняемым файлом,
    при запуске из исходников — папку с текущим .py файлом.
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def get_resource_path(filename: str) -> str:
    """
    Возвращает путь к встроенному ресурсу приложения (например, app_icon.ico).
    Сначала ищет внутри распакованного бандла PyInstaller (_MEIPASS),
    затем рядом с исполняемым файлом или исходниками.
    """
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = os.path.join(meipass, filename)
        if os.path.isfile(bundled):
            return bundled

    base_candidate = os.path.join(get_base_dir(), filename)
    if os.path.isfile(base_candidate):
        return base_candidate

    return os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)


def now_ru_str() -> str:
    """Возвращает текущие дату и время в формате ДД.ММ.ГГГГ ЧЧ:ММ."""
    return datetime.now().strftime(DATETIME_FORMAT_RU)


def now_ru_sec_str() -> str:
    """Возвращает текущие дату и время с секундами (ДД.ММ.ГГГГ ЧЧ:ММ:СС) для точной сортировки изменений."""
    return datetime.now().strftime(DATETIME_FORMAT_RU_SEC)


def format_datetime_short(value: Optional[str]) -> str:
    """Форматирует дату/время в компактный вид ДД.ММ.ГГГГ ЧЧ:ММ (убирая секунды для отображения в UI)."""
    if not value or not str(value).strip():
        return ""
    cleaned = str(value).strip()
    for fmt in (DATETIME_FORMAT_RU_SEC, DATETIME_FORMAT_RU, "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt.strftime(DATETIME_FORMAT_RU)
        except ValueError:
            continue
    return cleaned


def parse_date_to_iso(date_str: Optional[str]) -> str:
    """
    Преобразует строку даты (ДД.ММ.ГГГГ или ГГГГ-ММ-ДД) в ISO-формат ГГГГ-ММ-ДД.
    Пустая строка возвращается как "".
    При некорректной дате выбрасывает ValueError.
    """
    if not date_str or not date_str.strip():
        return ""
    cleaned = date_str.strip()
    for fmt in (DATE_FORMAT_RU, DATE_FORMAT_ISO):
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt.strftime(DATE_FORMAT_ISO)
        except ValueError:
            continue
    raise ValueError(
        f"Некорректный формат даты: «{cleaned}». Ожидается формат ДД.ММ.ГГГГ."
    )


def format_iso_to_ru(iso_str: Optional[str]) -> str:
    """Преобразует ISO-дату ГГГГ-ММ-ДД в отображаемый формат ДД.ММ.ГГГГ."""
    if not iso_str or not iso_str.strip():
        return ""
    cleaned = iso_str.strip()
    for fmt in (DATE_FORMAT_ISO, DATE_FORMAT_RU):
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt.strftime(DATE_FORMAT_RU)
        except ValueError:
            continue
    return cleaned


def calculate_days_left(iso_deadline: Optional[str]) -> Optional[int]:
    """
    Вычисляет количество календарных дней до дедлайна.
    Отрицательное значение означает просрочку, 0 — дедлайн сегодня,
    None — дедлайн не задан.
    """
    if not iso_deadline or not iso_deadline.strip():
        return None
    try:
        target = datetime.strptime(iso_deadline.strip(), DATE_FORMAT_ISO).date()
        return (target - date.today()).days
    except ValueError:
        return None


# Нерабочие праздничные дни Российской Федерации (ст. 112 ТК РФ)
RU_FIXED_HOLIDAYS: frozenset[tuple[int, int]] = frozenset(
    {
        (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (1, 8),
        (2, 23),
        (3, 8),
        (5, 1),
        (5, 9),
        (6, 12),
        (11, 4),
    }
)


def is_ru_non_working_day(day: date) -> bool:
    """Возвращает True, если дата является выходным (Сб/Вс) или официальным праздником РФ (ст. 112 ТК РФ)."""
    return day.weekday() >= 5 or (day.month, day.day) in RU_FIXED_HOLIDAYS


def add_business_days_ru(start_date: date, business_days: int) -> date:
    """
    Прибавляет (или вычитает) указанное число рабочих дней по календарю РФ
    с пропуском суббот, воскресений и федеральных праздников РФ (ст. 112 ТК РФ).
    Применяется для расчёта процессуальных сроков (АПК/ГПК/КАС) и сроков ответов.
    """
    n = int(business_days)
    if n == 0:
        return start_date
    step = 1 if n > 0 else -1
    remaining = abs(n)
    cur = start_date
    while remaining > 0:
        cur = cur + timedelta(days=step)
        if not is_ru_non_working_day(cur):
            remaining -= 1
    return cur


def count_business_days_ru(start_date: date, end_date: date) -> int:
    """Подсчитывает количество рабочих дней РФ между start_date (искл.) и end_date (вкл.)."""
    if end_date == start_date:
        return 0
    step = 1 if end_date > start_date else -1
    cur = start_date
    count = 0
    while cur != end_date:
        cur = cur + timedelta(days=step)
        if not is_ru_non_working_day(cur):
            count += step
    return count

RU_WEEKDAY_NAMES_FULL: tuple[str, ...] = (
    "понедельник",
    "вторник",
    "среда",
    "четверг",
    "пятница",
    "суббота",
    "воскресенье",
)

# Популярные процессуальные и договорные сроки РФ (v6.4)
LEGAL_DEADLINE_PRESETS: tuple[dict[str, Any], ...] = (
    {"label": "Претензия АПК (30 к.д.)", "amount": 30, "unit": "calendar_days", "direction": 1, "basis": "ч. 5 ст. 4 АПК РФ — досудебный претензионный порядок (30 календарных дней)"},
    {"label": "Ответ 59-ФЗ (30 к.д.)", "amount": 30, "unit": "calendar_days", "direction": 1, "basis": "ч. 1 ст. 12 ФЗ № 59-ФЗ — рассмотрение обращения (30 календарных дней)"},
    {"label": "Апелляция АПК/ГПК (1 мес.)", "amount": 1, "unit": "months", "direction": 1, "basis": "ч. 1 ст. 259 АПК РФ / ч. 2 ст. 321 ГПК РФ — апелляционное обжалование (1 месяц)"},
    {"label": "Кассация АПК (2 мес.)", "amount": 2, "unit": "months", "direction": 1, "basis": "ч. 1 ст. 276 АПК РФ — кассационная жалоба в арбитражный суд округа (2 месяца)"},
    {"label": "Кассация ГПК (3 мес.)", "amount": 3, "unit": "months", "direction": 1, "basis": "ч. 1 ст. 376.1 ГПК РФ — кассационная жалоба в СОЮ (3 месяца)"},
    {"label": "Частная жалоба (15 р.д.)", "amount": 15, "unit": "business_days", "direction": 1, "basis": "ст. 332 ГПК РФ — частная жалоба на определение суда (15 рабочих дней)"},
    {"label": "Замечания на протокол (5 р.д.)", "amount": 5, "unit": "business_days", "direction": 1, "basis": "ст. 155 АПК РФ / ст. 231 ГПК РФ — замечания на протокол (5 рабочих дней)"},
    {"label": "Отзыв / ходатайство (5 р.д.)", "amount": 5, "unit": "business_days", "direction": 1, "basis": "ст. 131 АПК РФ — подготовка и направление отзыва / документов (5 рабочих дней)"},
    {"label": "Ответ на требование (10 р.д.)", "amount": 10, "unit": "business_days", "direction": 1, "basis": "10 рабочих дней по календарю РФ (ответ на запрос / требование)"},
    {"label": "Протокол разногласий (30 к.д.)", "amount": 30, "unit": "calendar_days", "direction": 1, "basis": "ст. 445 ГК РФ — рассмотрение оферты / протокола разногласий (30 календарных дней)"},
    {"label": "За 5 р.д. до заседания", "amount": 5, "unit": "business_days", "direction": -1, "basis": "Обратный расчёт: за 5 рабочих дней до судебного заседания / события"},
    {"label": "Исковая давность (3 года)", "amount": 3, "unit": "years", "direction": 1, "basis": "ч. 1 ст. 196 ГК РФ — общий срок исковой давности (3 года)"},
)


def _shift_months_clamped(base_day: date, delta_months: int) -> date:
    """Смещает дату на delta_months месяцев с точным учётом конца месяца (ст. 192 ГК РФ)."""
    total_m = (base_day.year * 12 + (base_day.month - 1)) + int(delta_months)
    ny = total_m // 12
    nm = (total_m % 12) + 1
    last_dom = calendar.monthrange(ny, nm)[1]
    nd = min(base_day.day, last_dom)
    return date(ny, nm, nd)


def calculate_legal_deadline_ru(
    start_date: date,
    amount: int,
    unit: str = "business_days",
    direction: int = 1,
    rollover_art193: bool = True,
    basis_note: str = "",
    today: Optional[date] = None,
) -> dict[str, Any]:
    """
    Вычисляет юридический / процессуальный срок по правилам ст. 191–193 ГК РФ, АПК/ГПК/КАС РФ
    и производственного календаря праздников РФ (ст. 112 ТК РФ) (v6.4).
    """
    n = max(0, int(amount))
    sgn = -1 if int(direction) < 0 else 1
    u = str(unit or "business_days").strip().lower()
    if u not in ("business_days", "calendar_days", "months", "years"):
        u = "business_days"
    ref_today = today if today is not None else date.today()

    if n == 0:
        raw_end = start_date
    elif u == "business_days":
        raw_end = add_business_days_ru(start_date, sgn * n)
    elif u == "calendar_days":
        raw_end = start_date + timedelta(days=sgn * n)
    elif u == "months":
        raw_end = _shift_months_clamped(start_date, sgn * n)
    else:
        raw_end = _shift_months_clamped(start_date, sgn * n * 12)

    final_end = raw_end
    rolled_over = False
    if rollover_art193 and is_ru_non_working_day(final_end):
        step = 1 if sgn > 0 else -1
        while is_ru_non_working_day(final_end):
            final_end = final_end + timedelta(days=step)
        rolled_over = (final_end != raw_end)

    cal_from_today = (final_end - ref_today).days
    biz_from_today = count_business_days_ru(ref_today, final_end)
    cal_span = abs((final_end - start_date).days)
    biz_span = abs(count_business_days_ru(start_date, final_end))

    unit_labels = {
        "business_days": "раб. дн. РФ",
        "calendar_days": "кал. дн.",
        "months": "мес.",
        "years": "г. / лет",
    }
    dir_txt = "+" if sgn > 0 else "−"
    start_ru = start_date.strftime(DATE_FORMAT_RU)
    raw_ru = raw_end.strftime(DATE_FORMAT_RU)
    final_ru = final_end.strftime(DATE_FORMAT_RU)
    weekday_final = RU_WEEKDAY_NAMES_FULL[final_end.weekday()]
    weekday_raw = RU_WEEKDAY_NAMES_FULL[raw_end.weekday()]

    lines: list[str] = [
        f"Расчёт срока: {final_ru} ({weekday_final})",
        f"Исходная дата: {start_ru} | Период: {dir_txt}{n} {unit_labels[u]}",
    ]
    if basis_note and basis_note.strip():
        lines.append(f"Основание: {basis_note.strip()}")
    if rolled_over:
        if sgn > 0:
            lines.append(
                f"Перенос по ст. 193 ГК РФ: {raw_ru} ({weekday_raw} — нерабочий/праздничный день РФ) → {final_ru} ({weekday_final})."
            )
        else:
            lines.append(
                f"Корректировка на рабочий день: {raw_ru} ({weekday_raw} — нерабочий/праздничный день РФ) → {final_ru} ({weekday_final})."
            )
    else:
        lines.append("Перенос не потребовался (итоговая дата — рабочий день по календарю РФ).")
    lines.append(
        f"Длительность интервала: {cal_span} кал. дн. / {biz_span} раб. дн. РФ."
    )

    return {
        "start_date": start_date,
        "start_ru": start_ru,
        "raw_end_date": raw_end,
        "raw_end_ru": raw_ru,
        "raw_weekday": weekday_raw,
        "final_date": final_end,
        "final_ru": final_ru,
        "final_iso": final_end.strftime(DATE_FORMAT_ISO),
        "final_weekday": weekday_final,
        "rolled_over": rolled_over,
        "calendar_days_span": cal_span,
        "business_days_span": biz_span,
        "calendar_days_from_today": cal_from_today,
        "business_days_from_today": biz_from_today,
        "summary_text": "\n".join(lines),
    }


def extract_date_iso(value: Optional[str]) -> str:
    """
    Извлекает дату в ISO-формате ГГГГ-ММ-ДД из строки даты/времени
    (ДД.ММ.ГГГГ ЧЧ:ММ, ДД.ММ.ГГГГ, ГГГГ-ММ-ДД ЧЧ:ММ или ГГГГ-ММ-ДД).
    Возвращает "" при пустой или некорректной строке.
    """
    if not value or not str(value).strip():
        return ""
    date_part = str(value).strip().split()[0]
    for fmt in (DATE_FORMAT_RU, DATE_FORMAT_ISO):
        try:
            return datetime.strptime(date_part, fmt).strftime(DATE_FORMAT_ISO)
        except ValueError:
            continue
    return ""


def extract_datetime_sort_key(value: Optional[str]) -> str:
    """
    Преобразует строку даты/времени (ДД.ММ.ГГГГ ЧЧ:ММ[:СС]) в сортируемый ключ ГГГГ-ММ-ДД ЧЧ:ММ:СС.
    """
    if not value or not str(value).strip():
        return ""
    cleaned = str(value).strip()
    for fmt in (
        DATETIME_FORMAT_RU_SEC,
        DATETIME_FORMAT_RU,
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        DATE_FORMAT_RU,
        DATE_FORMAT_ISO,
    ):
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    iso = extract_date_iso(cleaned)
    return f"{iso} 00:00:00" if iso else cleaned


CONFIG_FILENAME = "planner_config.json"


def get_config_path() -> str:
    """Возвращает путь к файлу локальной конфигурации рядом с программой."""
    return os.path.join(get_base_dir(), CONFIG_FILENAME)


def get_default_db_path() -> str:
    """Возвращает путь к базе данных по умолчанию (портативно рядом с программой)."""
    return os.path.join(get_base_dir(), "legal_planner.db")


def _same_path(path_a: str, path_b: str) -> bool:
    """Сравнивает два файловых пути с учетом регистра ОС (Windows)."""
    return os.path.normcase(os.path.abspath(path_a)) == os.path.normcase(os.path.abspath(path_b))


def _load_local_config() -> dict[str, Any]:
    """Читает локальный JSON-конфиг planner_config.json рядом с программой."""
    cfg_path = get_config_path()
    if os.path.isfile(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except (OSError, ValueError, TypeError):
            pass
    return {}


def _save_local_config(data: dict[str, Any]) -> None:
    """Сохраняет локальный JSON-конфиг planner_config.json рядом с программой."""
    cfg_path = get_config_path()
    os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_configured_db_path() -> str:
    """
    Читает сохраненный путь к рабочей БД из planner_config.json.
    Если файл отсутствует, поврежден или путь пуст — возвращает путь по умолчанию.
    """
    data = _load_local_config()
    raw_path = str(data.get("db_path", "") or "").strip()
    if raw_path:
        return os.path.abspath(raw_path)
    return get_default_db_path()


def save_configured_db_path(db_path: Optional[str]) -> str:
    """
    Сохраняет выбранный путь к БД в planner_config.json рядом с программой,
    сохраняя остальные локальные настройки (например, папку синхронизации).
    """
    default_path = get_default_db_path()
    cleaned = (db_path or "").strip()
    if not cleaned or _same_path(cleaned, default_path):
        stored_value = ""
        effective_path = default_path
    else:
        effective_path = os.path.abspath(cleaned)
        stored_value = effective_path

    data = _load_local_config()
    data["db_path"] = stored_value
    _save_local_config(data)
    return effective_path


def load_sync_target_dir() -> str:
    """Возвращает последнюю сохраненную папку для переноса/синхронизации."""
    data = _load_local_config()
    return str(data.get("sync_target_dir", "") or "").strip()


def save_sync_target_dir(folder_path: str) -> None:
    """Сохраняет последнюю использованную папку переноса/синхронизации в локальный конфиг."""
    data = _load_local_config()
    cleaned = (folder_path or "").strip()
    data["sync_target_dir"] = os.path.abspath(cleaned) if cleaned else ""
    _save_local_config(data)

class SyncCancelledError(RuntimeError):
    """Исключение для корректной остановки переноса по запросу пользователя."""


_ACTIVE_CONNS_LOCK = threading.Lock()
_ACTIVE_CONNS_BY_EVENT: dict[int, set[Any]] = {}


def _register_active_conn(cancel_event: Optional[threading.Event], conn: Any) -> None:
    if cancel_event is None or conn is None:
        return
    key = id(cancel_event)
    with _ACTIVE_CONNS_LOCK:
        _ACTIVE_CONNS_BY_EVENT.setdefault(key, set()).add(conn)
    if cancel_event.is_set():
        _force_close_conn(conn)


def _unregister_active_conn(cancel_event: Optional[threading.Event], conn: Any) -> None:
    if cancel_event is None or conn is None:
        return
    key = id(cancel_event)
    with _ACTIVE_CONNS_LOCK:
        bucket = _ACTIVE_CONNS_BY_EVENT.get(key)
        if bucket is not None:
            bucket.discard(conn)
            if not bucket:
                _ACTIVE_CONNS_BY_EVENT.pop(key, None)


def _force_close_conn(conn: Any) -> None:
    """Принудительно закрывает активное TCP/TLS соединение, мгновенно прерывая send/getresponse."""
    try:
        sock = getattr(conn, "sock", None)
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass
    except Exception:
        pass
    try:
        conn.close()
    except Exception:
        pass


def abort_sync_cancel(cancel_event: Optional[threading.Event]) -> None:
    """Устанавливает флаг отмены и мгновенно обрывает все активные сетевые соединения этой операции."""
    if cancel_event is None:
        return
    cancel_event.set()
    key = id(cancel_event)
    with _ACTIVE_CONNS_LOCK:
        conns = list(_ACTIVE_CONNS_BY_EVENT.get(key, ()))
    for conn in conns:
        _force_close_conn(conn)


# Форматы файлов, которые уже сжаты — в ZIP-бэкапах кладём их без повторного сжатия
# (стандартный ZIP_STORED): 100% совместимость с любым архиватором и в 3–5 раз быстрее.
_PRECOMPRESSED_ZIP_EXTS: frozenset[str] = frozenset(
    {
        ".pdf", ".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp",
        ".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic",
        ".zip", ".rar", ".7z", ".gz", ".bz2", ".xz",
        ".mp4", ".mov", ".avi", ".mkv", ".mp3", ".ogg", ".flac", ".m4a",
    }
)


def _zip_compress_type_for_file(file_path: str) -> int:
    """Выбирает ZIP_STORED для уже сжатых файлов и ZIP_DEFLATED для БД/текстов."""
    ext = os.path.splitext(file_path)[1].lower()
    return zipfile.ZIP_STORED if ext in _PRECOMPRESSED_ZIP_EXTS else zipfile.ZIP_DEFLATED


def _check_sync_cancel(cancel_event: Optional[threading.Event]) -> None:
    if cancel_event is not None and cancel_event.is_set():
        raise SyncCancelledError("Операция переноса отменена пользователем.")


def _sha256_file(
    file_path: str,
    cancel_event: Optional[threading.Event] = None,
    chunk_size: int = 512 * 1024,
) -> str:
    """Вычисляет SHA-256 файла поточным чтением."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            _check_sync_cancel(cancel_event)
            buf = f.read(chunk_size)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def _build_attachments_manifest(
    attachments_dir: str,
    base_dir: str,
    cancel_event: Optional[threading.Event] = None,
) -> dict[str, dict[str, Any]]:
    """
    Строит карту всех файлов папки attachments/:
      rel_path_posix -> {"size": int, "sha256": str, "abs_path": str}
    """
    manifest: dict[str, dict[str, Any]] = {}
    if not os.path.isdir(attachments_dir):
        return manifest
    for root, _dirs, files in os.walk(attachments_dir):
        for fname in sorted(files):
            _check_sync_cancel(cancel_event)
            full_p = os.path.join(root, fname)
            if not os.path.isfile(full_p):
                continue
            rel_posix = os.path.relpath(full_p, base_dir).replace("\\", "/")
            try:
                sz = int(os.path.getsize(full_p))
                digest = _sha256_file(full_p, cancel_event=cancel_event)
            except OSError:
                continue
            manifest[rel_posix] = {
                "size": sz,
                "sha256": digest,
                "abs_path": full_p,
            }
    return manifest


YANDEX_DISK_API_BASE: str = "https://cloud-api.yandex.net/v1/disk"
YANDEX_DISK_DEFAULT_FOLDER: str = "disk:/LegalPlanner"
YANDEX_DISK_CLOUD_ZIP: str = "legal_planner_cloud.zip"
YANDEX_DISK_DB_ZIP: str = "legal_planner_db.zip"
YANDEX_DISK_META_JSON: str = "legal_planner_cloud_meta.json"
YANDEX_DISK_PARTIAL_JSON: str = "legal_planner_cloud_partial.json"
YANDEX_DISK_CHUNKS_DIR: str = "_chunks"
YANDEX_DISK_CHUNK_SIZE_BYTES: int = 2 * 1024 * 1024  # 2 МБ на часть (быстрое прохождение любых сетей/файрволов)
YANDEX_DISK_FALLBACK_CHUNK_SIZE: int = 512 * 1024    # 512 КБ авто-откат, если сеть режет PUT > 1 МБ
YANDEX_DISK_MAX_WORKERS: int = 2
YANDEX_DISK_USER_AGENT: str = f"LegalPlanner/{APP_VERSION}"


def _compute_file_chunks(
    file_path: str,
    file_sha256: str,
    chunk_size: int = YANDEX_DISK_CHUNK_SIZE_BYTES,
    cancel_event: Optional[threading.Event] = None,
    start_offset: int = 0,
    total_length: Optional[int] = None,
    name_prefix: str = "part",
) -> list[dict[str, Any]]:
    """Разбивает файл (или его диапазон) на список метаданных частей с offset, size и sha256."""
    chunks: list[dict[str, Any]] = []
    chunk_folder = f"{YANDEX_DISK_CHUNKS_DIR}/{file_sha256[:16]}"
    offset = int(start_offset)
    left_in_range = None if total_length is None else max(0, int(total_length))
    idx = 0
    with open(file_path, "rb") as f:
        if offset > 0:
            f.seek(offset)
        while True:
            _check_sync_cancel(cancel_event)
            if left_in_range is not None and left_in_range <= 0:
                break
            to_read = chunk_size if left_in_range is None else min(chunk_size, left_in_range)
            h = hashlib.sha256()
            remaining = to_read
            read_total = 0
            while remaining > 0:
                _check_sync_cancel(cancel_event)
                buf = f.read(min(256 * 1024, remaining))
                if not buf:
                    break
                h.update(buf)
                n = len(buf)
                read_total += n
                remaining -= n
            if read_total == 0:
                break
            chunks.append(
                {
                    "index": idx,
                    "offset": offset,
                    "size": read_total,
                    "sha256": h.hexdigest(),
                    "path": f"{chunk_folder}/{name_prefix}_{idx:04d}.part",
                }
            )
            offset += read_total
            if left_in_range is not None:
                left_in_range -= read_total
            idx += 1
    return chunks


def normalize_yandex_disk_folder(remote_folder: str) -> str:
    """Нормализует путь папки на Яндекс.Диске к формату disk:/Папка (или app:/Папка)."""
    raw = (remote_folder or "").strip().replace("\\", "/")
    if not raw:
        return YANDEX_DISK_DEFAULT_FOLDER
    if raw.startswith("disk:/"):
        tail = raw[6:].strip("/")
        return f"disk:/{tail}" if tail else "disk:/"
    if raw.startswith("app:/"):
        tail = raw[5:].strip("/")
        return f"app:/{tail}" if tail else "app:/"
    tail = raw.strip("/")
    return f"disk:/{tail}" if tail else YANDEX_DISK_DEFAULT_FOLDER


def load_yandex_disk_config() -> dict[str, Any]:
    """Читает локальные настройки Яндекс.Диска из planner_config.json."""
    data = _load_local_config()
    folder = normalize_yandex_disk_folder(
        str(data.get("yandex_disk_folder", "") or YANDEX_DISK_DEFAULT_FOLDER)
    )
    remember = bool(data.get("yandex_disk_remember_token", True))
    token = str(data.get("yandex_disk_token", "") or "").strip() if remember else ""
    return {
        "token": token,
        "remote_folder": folder,
        "remember_token": remember,
    }


def save_yandex_disk_config(
    token: str,
    remote_folder: str,
    remember_token: bool = True,
) -> None:
    """Сохраняет локальные настройки Яндекс.Диска в planner_config.json."""
    data = _load_local_config()
    data["yandex_disk_folder"] = normalize_yandex_disk_folder(remote_folder)
    data["yandex_disk_remember_token"] = bool(remember_token)
    data["yandex_disk_token"] = (token or "").strip() if remember_token else ""
    _save_local_config(data)


# =============================================================================
# Комбо-модуль «Почта v6.0»: SMTP (Mail.ru / Яндекс / Gmail / Свой),
# черновики .eml / Outlook и помощник веб-почты (без сторонних зависимостей)
# =============================================================================

EMAIL_PROVIDER_PRESETS: dict[str, dict[str, Any]] = {
    "mailru": {
        "key": "mailru",
        "label": "Mail.ru (mail.ru / inbox.ru / list.ru / bk.ru)",
        "short_label": "Mail.ru",
        "smtp_host": "smtp.mail.ru",
        "smtp_port": 465,
        "security": "ssl",
        "imap_host": "imap.mail.ru",
        "imap_port": 993,
        "imap_sent_folder": "Отправленные",
        "webmail_url": "https://e.mail.ru/compose/",
        "app_password_hint": (
            "Для Mail.ru используйте отдельный «Пароль для внешнего приложения» "
            "(id.mail.ru → Безопасность → Пароли для внешних приложений → Создать)."
        ),
    },
    "yandex": {
        "key": "yandex",
        "label": "Яндекс Почта (yandex.ru / ya.ru)",
        "short_label": "Яндекс Почта",
        "smtp_host": "smtp.yandex.ru",
        "smtp_port": 465,
        "security": "ssl",
        "imap_host": "imap.yandex.ru",
        "imap_port": 993,
        "imap_sent_folder": "Sent",
        "webmail_url": "https://mail.yandex.ru/compose",
        "app_password_hint": (
            "Для Яндекс Почты включите доступ почтовых программ и создайте «Пароль приложения» "
            "(id.yandex.ru → Безопасность → Пароли приложений → Почта)."
        ),
    },
    "gmail": {
        "key": "gmail",
        "label": "Gmail (gmail.com)",
        "short_label": "Gmail",
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 465,
        "security": "ssl",
        "imap_host": "imap.gmail.com",
        "imap_port": 993,
        "imap_sent_folder": "[Gmail]/Sent Mail",
        "webmail_url": "https://mail.google.com/mail/?view=cm&fs=1",
        "app_password_hint": (
            "Для Gmail включите двухфакторную аутентификацию и создайте «Пароль приложения» "
            "(myaccount.google.com → Безопасность → Пароли приложений)."
        ),
    },
    "custom": {
        "key": "custom",
        "label": "Свой / корпоративный почтовый сервер (SMTP)",
        "short_label": "Свой SMTP",
        "smtp_host": "",
        "smtp_port": 587,
        "security": "starttls",
        "imap_host": "",
        "imap_port": 993,
        "imap_sent_folder": "Sent",
        "webmail_url": "",
        "app_password_hint": (
            "Укажите адрес и порт SMTP-сервера вашей организации (обычно 465 SSL или 587 STARTTLS) "
            "и учётные данные почтового ящика."
        ),
    },
}

EMAIL_BODY_TEMPLATES: tuple[tuple[str, str], ...] = (
    (
        "Сопроводительное письмо",
        "Добрый день!\n\nНаправляем вам документы по вопросу: {title}.\n"
        "Просим ознакомиться и подтвердить получение.\n\n{attachments_block}",
    ),
    (
        "Запрос документов / информации",
        "Добрый день!\n\nВ рамках работы по вопросу «{title}» просим направить необходимые документы и сведения "
        "в возможно короткий срок.\n\n{attachments_block}",
    ),
    (
        "Уведомление контрагенту",
        "Добрый день!\n\nНастоящим направляем официальное уведомление по вопросу: {title}.\n"
        "Просим рассмотреть и сообщить о принятых мерах.\n\n{attachments_block}",
    ),
    (
        "Сводка по карточке дела",
        "Добрый день!\n\nНаправляем актуальную информацию по делу #{task_id}: {title}.\n"
        "Контрагенты / Объекты: {entity_ref}\n"
        "Статус: {status} | Дедлайн: {deadline}\n\n"
        "{description}\n\n{attachments_block}",
    ),
    ("Пустое письмо", ""),
)

EMAIL_TEMPLATE_PLACEHOLDERS: tuple[tuple[str, str], ...] = (
    ("{title}", "Название дела / тема"),
    ("{task_id}", "№ задачи (ID)"),
    ("{entity_ref}", "Контрагенты / Объекты"),
    ("{status}", "Статус дела"),
    ("{deadline}", "Дедлайн"),
    ("{description}", "Описание / позиция"),
    ("{attachments_block}", "Список вложений"),
)

_EMAIL_TPL_TOKEN_RE = re.compile(
    r"\{(task_id|title|entity_ref|status|deadline|description|attachments_block)\}"
)


def render_email_template_text(template_str: Optional[str], context: Optional[dict[str, Any]] = None) -> str:
    """
    Безопасно подставляет переменные в шаблон темы или текста письма (v6.0).
    В отличие от str.format(), произвольные фигурные скобки пользователя (например {текст})
    не вызывают KeyError/ValueError и остаются без изменений.
    """
    raw = str(template_str or "")
    if not raw:
        return ""
    ctx = context or {}
    mapping = {
        "task_id": str(ctx.get("task_id") if ctx.get("task_id") not in (None, "") else "—"),
        "title": str(ctx.get("title") or "").strip(),
        "entity_ref": str(ctx.get("entity_ref") or "").strip() or "—",
        "status": str(ctx.get("status") or "").strip() or "—",
        "deadline": str(ctx.get("deadline") or "").strip() or "не задан",
        "description": str(ctx.get("description") or "").strip(),
        "attachments_block": str(ctx.get("attachments_block") or "").strip(),
    }
    return _EMAIL_TPL_TOKEN_RE.sub(lambda m: mapping.get(m.group(1), m.group(0)), raw)

_EMAIL_ADDR_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")
_EMAIL_EXTRACT_RE = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


def validate_email_address(addr: str) -> bool:
    """Проверяет базовую корректность адреса электронной почты."""
    return bool(_EMAIL_ADDR_RE.fullmatch((addr or "").strip()))


def parse_email_addresses(raw: Optional[str]) -> list[str]:
    """
    Разбирает строку с одним или несколькими e-mail (разделители «;», «,», пробел, перенос строки)
    в упорядоченный список без дубликатов (регистронезависимо).
    """
    if not raw:
        return []
    seen: set[str] = set()
    out: list[str] = []
    for part in re.split(r"[;,\r\n\s]+", str(raw)):
        cleaned = part.strip(" <>\"'()[]")
        if not cleaned:
            continue
        cf = cleaned.casefold()
        if cf not in seen:
            seen.add(cf)
            out.append(cleaned)
    return out


def format_email_addresses(items: list[str]) -> str:
    """Форматирует список e-mail адресов через «; » без дубликатов."""
    return "; ".join(parse_email_addresses("; ".join(str(x or "") for x in (items or []))))


def extract_emails_from_text(text: Optional[str]) -> list[str]:
    """Извлекает все валидные e-mail адреса из произвольной строки (например, из поля Контрагенты / Объекты)."""
    if not text:
        return []
    seen: set[str] = set()
    out: list[str] = []
    for m in _EMAIL_EXTRACT_RE.finditer(str(text)):
        val = m.group(0).strip()
        cf = val.casefold()
        if cf not in seen:
            seen.add(cf)
            out.append(val)
    return out


def load_email_config() -> dict[str, Any]:
    """
    Читает локальные настройки почтового модуля v6.0 из planner_config.json.
    Пароль и параметры SMTP хранятся строго локально рядом с программой и не попадают в БД/Git.
    """
    data = _load_local_config()
    raw = data.get("email_config") if isinstance(data.get("email_config"), dict) else {}
    provider = str(raw.get("provider") or "mailru").strip().lower()
    if provider not in EMAIL_PROVIDER_PRESETS:
        provider = "mailru"
    preset = EMAIL_PROVIDER_PRESETS[provider]
    remember_pwd = bool(raw.get("remember_password", True))
    try:
        smtp_port = int(raw.get("smtp_port") or preset["smtp_port"])
    except (TypeError, ValueError):
        smtp_port = int(preset["smtp_port"])
    try:
        imap_port = int(raw.get("imap_port") or preset["imap_port"])
    except (TypeError, ValueError):
        imap_port = int(preset["imap_port"])
    security = str(raw.get("security") or preset["security"]).strip().lower()
    if security not in ("ssl", "starttls", "none"):
        security = preset["security"]
    default_mode = str(raw.get("default_mode") or "smtp").strip().lower()
    if default_mode not in ("smtp", "eml", "webmail"):
        default_mode = "smtp"

    return {
        "provider": provider,
        "smtp_host": str(raw.get("smtp_host") or preset["smtp_host"]).strip(),
        "smtp_port": smtp_port,
        "security": security,
        "username": str(raw.get("username") or "").strip(),
        "password": str(raw.get("password") or "").strip() if remember_pwd else "",
        "remember_password": remember_pwd,
        "sender_name": str(raw.get("sender_name") or "").strip(),
        "signature": str(raw.get("signature") if raw.get("signature") is not None else "С уважением,\nЮридическая служба"),
        "save_to_imap_sent": bool(raw.get("save_to_imap_sent", False)),
        "imap_host": str(raw.get("imap_host") or preset["imap_host"]).strip(),
        "imap_port": imap_port,
        "imap_sent_folder": str(raw.get("imap_sent_folder") or preset["imap_sent_folder"]).strip(),
        "verify_ssl": bool(raw.get("verify_ssl", True)),
        "default_mode": default_mode,
        "webmail_provider": str(raw.get("webmail_provider") or (provider if provider in ("mailru", "yandex", "gmail") else "mailru")).strip().lower(),
    }


def save_email_config(cfg: dict[str, Any]) -> dict[str, Any]:
    """Сохраняет настройки почтового модуля в локальный planner_config.json."""
    provider = str(cfg.get("provider") or "mailru").strip().lower()
    if provider not in EMAIL_PROVIDER_PRESETS:
        provider = "custom"
    preset = EMAIL_PROVIDER_PRESETS[provider]
    remember_pwd = bool(cfg.get("remember_password", True))
    try:
        smtp_port = max(1, min(65535, int(cfg.get("smtp_port") or preset["smtp_port"])))
    except (TypeError, ValueError):
        smtp_port = int(preset["smtp_port"])
    try:
        imap_port = max(1, min(65535, int(cfg.get("imap_port") or preset["imap_port"])))
    except (TypeError, ValueError):
        imap_port = int(preset["imap_port"])
    security = str(cfg.get("security") or preset["security"]).strip().lower()
    if security not in ("ssl", "starttls", "none"):
        security = preset["security"]
    default_mode = str(cfg.get("default_mode") or "smtp").strip().lower()
    if default_mode not in ("smtp", "eml", "webmail"):
        default_mode = "smtp"
    webmail_prov = str(cfg.get("webmail_provider") or provider).strip().lower()
    if webmail_prov not in ("mailru", "yandex", "gmail"):
        webmail_prov = "mailru"

    clean_cfg = {
        "provider": provider,
        "smtp_host": str(cfg.get("smtp_host") or "").strip(),
        "smtp_port": smtp_port,
        "security": security,
        "username": str(cfg.get("username") or "").strip(),
        "password": str(cfg.get("password") or "").strip() if remember_pwd else "",
        "remember_password": remember_pwd,
        "sender_name": str(cfg.get("sender_name") or "").strip(),
        "signature": str(cfg.get("signature") or ""),
        "save_to_imap_sent": bool(cfg.get("save_to_imap_sent", False)),
        "imap_host": str(cfg.get("imap_host") or "").strip(),
        "imap_port": imap_port,
        "imap_sent_folder": str(cfg.get("imap_sent_folder") or preset["imap_sent_folder"]).strip(),
        "verify_ssl": bool(cfg.get("verify_ssl", True)),
        "default_mode": default_mode,
        "webmail_provider": webmail_prov,
    }
    data = _load_local_config()
    data["email_config"] = clean_cfg
    _save_local_config(data)
    return clean_cfg


def pack_attachments_to_zip(file_paths: list[str], output_zip_path: str) -> tuple[str, int, list[str]]:
    """Упаковывает выбранные файлы в единый .zip архив для отправки по почте (v6.0)."""
    valid_paths = [os.path.abspath(p) for p in (file_paths or []) if p and os.path.isfile(p)]
    if not valid_paths:
        raise ValueError("Нет доступных файлов для упаковки в архив.")
    abs_out = os.path.abspath(output_zip_path)
    os.makedirs(os.path.dirname(abs_out), exist_ok=True)
    used_names: set[str] = set()
    included: list[str] = []
    with zipfile.ZipFile(abs_out, "w") as zf:
        for fpath in valid_paths:
            base = os.path.basename(fpath)
            stem, ext = os.path.splitext(base)
            arc = base
            idx = 2
            while arc.casefold() in used_names:
                arc = f"{stem}_{idx}{ext}"
                idx += 1
            used_names.add(arc.casefold())
            zf.write(fpath, arcname=arc, compress_type=_zip_compress_type_for_file(fpath))
            included.append(arc)
    return abs_out, int(os.path.getsize(abs_out)), included


def build_email_mime_message(
    from_addr: str,
    to_addrs: list[str],
    subject: str,
    body_text: str,
    cc_addrs: Optional[list[str]] = None,
    sender_name: str = "",
    attachment_paths: Optional[list[str]] = None,
    pack_as_zip: bool = False,
    zip_filename: str = "Документы.zip",
    unsent_draft: bool = False,
) -> tuple[EmailMessage, int, list[str]]:
    """
    Формирует стандартизованное MIME-письмо (UTF-8, text/plain + вложения или единый .zip).
    При unsent_draft=True добавляет заголовок X-Unsent: 1 для открытия редактируемого черновика в Outlook/Thunderbird.
    """
    clean_to = parse_email_addresses("; ".join(to_addrs or []))
    clean_cc = parse_email_addresses("; ".join(cc_addrs or []))
    if not unsent_draft and not clean_to:
        raise ValueError("Укажите хотя бы одного получателя в поле «Кому».")
    for addr in clean_to + clean_cc:
        if not validate_email_address(addr):
            raise ValueError(f"Некорректный адрес электронной почты: «{addr}».")

    msg = EmailMessage()
    if from_addr and from_addr.strip():
        msg["From"] = formataddr((sender_name.strip(), from_addr.strip())) if sender_name.strip() else from_addr.strip()
    if clean_to:
        msg["To"] = ", ".join(clean_to)
    if clean_cc:
        msg["Cc"] = ", ".join(clean_cc)
    msg["Subject"] = (subject or "").strip() or "(без темы)"
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="legalplanner.local")
    msg["X-Mailer"] = f"LegalPlanner/{APP_VERSION}"
    if unsent_draft:
        msg["X-Unsent"] = "1"

    msg.set_content(body_text or "", subtype="plain", charset="utf-8")

    valid_files = [os.path.abspath(p) for p in (attachment_paths or []) if p and os.path.isfile(p)]
    attached_names: list[str] = []
    total_bytes = 0

    if valid_files:
        if pack_as_zip and len(valid_files) >= 1:
            safe_zname = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", (zip_filename or "Документы.zip").strip())
            if not safe_zname.lower().endswith(".zip"):
                safe_zname += ".zip"
            with tempfile.TemporaryDirectory() as tmp_d:
                tmp_zip = os.path.join(tmp_d, safe_zname)
                z_path, z_sz, _inc = pack_attachments_to_zip(valid_files, tmp_zip)
                with open(z_path, "rb") as zf:
                    z_bytes = zf.read()
                msg.add_attachment(
                    z_bytes,
                    maintype="application",
                    subtype="zip",
                    filename=safe_zname,
                )
                total_bytes += z_sz
                attached_names.append(safe_zname)
        else:
            for fpath in valid_files:
                fname = os.path.basename(fpath)
                ctype, _enc = mimetypes.guess_type(fpath)
                if ctype and "/" in ctype:
                    maintype, subtype = ctype.split("/", 1)
                else:
                    maintype, subtype = "application", "octet-stream"
                with open(fpath, "rb") as af:
                    raw_b = af.read()
                msg.add_attachment(raw_b, maintype=maintype, subtype=subtype, filename=fname)
                total_bytes += len(raw_b)
                attached_names.append(fname)

    return msg, total_bytes, attached_names


def _cleanup_old_temp_files(folder: str, keep_last: int = 20) -> None:
    try:
        entries = [
            os.path.join(folder, f)
            for f in os.listdir(folder)
            if os.path.isfile(os.path.join(folder, f))
        ]
        entries.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        for old_p in entries[keep_last:]:
            try:
                os.remove(old_p)
            except OSError:
                pass
    except OSError:
        pass


def create_eml_draft(
    to_addrs: list[str],
    subject: str,
    body_text: str,
    cc_addrs: Optional[list[str]] = None,
    from_addr: str = "",
    sender_name: str = "",
    attachment_paths: Optional[list[str]] = None,
    pack_as_zip: bool = False,
    zip_filename: str = "Документы.zip",
    output_path: Optional[str] = None,
) -> dict[str, Any]:
    """
    Создаёт готовый редактируемый черновик письма в формате .eml (с заголовком X-Unsent: 1
    и всеми вложениями) для открытия в установленном почтовом клиенте (Outlook, Thunderbird и др.).
    """
    msg, total_bytes, attached_names = build_email_mime_message(
        from_addr=from_addr,
        to_addrs=to_addrs,
        subject=subject,
        body_text=body_text,
        cc_addrs=cc_addrs,
        sender_name=sender_name,
        attachment_paths=attachment_paths,
        pack_as_zip=pack_as_zip,
        zip_filename=zip_filename,
        unsent_draft=True,
    )
    if output_path:
        abs_out = os.path.abspath(output_path)
        os.makedirs(os.path.dirname(abs_out), exist_ok=True)
    else:
        drafts_dir = os.path.join(tempfile.gettempdir(), "LegalPlanner_EmailDrafts")
        os.makedirs(drafts_dir, exist_ok=True)
        _cleanup_old_temp_files(drafts_dir, keep_last=20)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_subj = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", (subject or "draft").strip())[:40].strip(" ._") or "draft"
        abs_out = os.path.join(drafts_dir, f"LegalPlanner_{safe_subj}_{ts}.eml")

    with open(abs_out, "wb") as f:
        f.write(msg.as_bytes())

    return {
        "eml_path": abs_out,
        "attached_names": attached_names,
        "total_bytes": total_bytes,
    }


def open_outlook_draft_win32(
    to_addrs: list[str],
    subject: str,
    body_text: str,
    cc_addrs: Optional[list[str]] = None,
    attachment_paths: Optional[list[str]] = None,
    pack_as_zip: bool = False,
    zip_filename: str = "Документы.zip",
) -> dict[str, Any]:
    """
    Открывает готовый редактируемый черновик с вложениями напрямую в Microsoft Outlook (Windows COM).
    Все строки и пути передаются через временный UTF-8 JSON (0 проблем с кириллицей и кавычками).
    """
    if sys.platform != "win32":
        raise RuntimeError("Прямое открытие в Microsoft Outlook доступно только в Windows.")
    valid_files = [os.path.abspath(p) for p in (attachment_paths or []) if p and os.path.isfile(p)]
    attached_names: list[str] = []
    files_for_outlook: list[str] = []
    if valid_files:
        if pack_as_zip:
            out_dir = os.path.join(tempfile.gettempdir(), "LegalPlanner_EmailDrafts")
            os.makedirs(out_dir, exist_ok=True)
            safe_zname = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", (zip_filename or "Документы.zip").strip())
            if not safe_zname.lower().endswith(".zip"):
                safe_zname += ".zip"
            z_path = os.path.join(out_dir, f"{datetime.now().strftime('%H%M%S')}_{safe_zname}")
            pack_attachments_to_zip(valid_files, z_path)
            files_for_outlook = [z_path]
            attached_names = [safe_zname]
        else:
            files_for_outlook = valid_files
            attached_names = [os.path.basename(p) for p in valid_files]

    payload = {
        "to": "; ".join(parse_email_addresses("; ".join(to_addrs or []))),
        "cc": "; ".join(parse_email_addresses("; ".join(cc_addrs or []))),
        "subject": (subject or "").strip(),
        "body": body_text or "",
        "attachments": files_for_outlook,
    }
    tmp_json = os.path.join(tempfile.gettempdir(), f"lp_outlook_{secrets.token_hex(6)}.json")
    try:
        with open(tmp_json, "w", encoding="utf-8") as jf:
            json.dump(payload, jf, ensure_ascii=False)
        ps_script = (
            "$ErrorActionPreference = 'Stop'\n"
            "try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}\n"
            "$cfg = Get-Content -LiteralPath $env:LP_OUTLOOK_JSON -Raw -Encoding UTF8 | ConvertFrom-Json\n"
            "$ol = New-Object -ComObject Outlook.Application\n"
            "$mail = $ol.CreateItem(0)\n"
            "$mail.To = [string]$cfg.to\n"
            "if ($cfg.cc) { $mail.CC = [string]$cfg.cc }\n"
            "$mail.Subject = [string]$cfg.subject\n"
            "$mail.Body = [string]$cfg.body\n"
            "foreach ($fp in $cfg.attachments) {\n"
            "  if ($fp -and (Test-Path -LiteralPath $fp)) { [void]$mail.Attachments.Add([string]$fp) }\n"
            "}\n"
            "$mail.Display()\n"
        )
        ps_exe = os.path.join(
            os.environ.get("SystemRoot", r"C:\Windows"),
            "System32", "WindowsPowerShell", "v1.0", "powershell.exe",
        )
        if not os.path.isfile(ps_exe):
            ps_exe = "powershell"
        ps_b64 = base64.b64encode(ps_script.encode("utf-16-le")).decode("ascii")
        env = dict(os.environ)
        env["LP_OUTLOOK_JSON"] = os.path.abspath(tmp_json)
        proc = subprocess.run(
            [ps_exe, "-STA", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", ps_b64],
            capture_output=True,
            timeout=25,
            env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if proc.returncode != 0:
            err_txt = _decode_console_bytes(proc.stderr) or _decode_console_bytes(proc.stdout)
            raise RuntimeError(err_txt or "Microsoft Outlook не установлен или не отвечает.")
        return {"attached_names": attached_names, "method": "outlook"}
    finally:
        if os.path.isfile(tmp_json):
            try:
                os.remove(tmp_json)
            except OSError:
                pass


def _create_email_ssl_context(verify_ssl: bool = True) -> ssl.SSLContext:
    """
    Создаёт SSLContext для SMTP/IMAP с расширенной поддержкой сертификатов Windows (v6.0):
      - при verify_ssl=True подгружает стандартное хранилище, certifi (если установлен)
        и сертификаты из хранилищ Windows ROOT + CA (для промежуточных CA, сертификатов Минцифры и антивирусов);
      - при verify_ssl=False сохраняет полное TLS-шифрование канала, отключая строгую проверку цепочки CA
        (для корпоративных прокси/антивирусов с SSL-инспекцией).
    """
    ctx = ssl.create_default_context()
    if not verify_ssl:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx

    try:
        import certifi  # type: ignore[import-not-found]
        ca_bundle = certifi.where()
        if ca_bundle and os.path.isfile(ca_bundle):
            ctx.load_verify_locations(cafile=ca_bundle)
    except Exception:
        pass

    if sys.platform == "win32" and hasattr(ssl, "enum_certificates"):
        pem_chunks: list[str] = []
        for store_name in ("ROOT", "CA"):
            try:
                for cert_bytes, enc_type, _trust in ssl.enum_certificates(store_name):
                    if enc_type == "x509_asn" and cert_bytes:
                        try:
                            pem_chunks.append(ssl.DER_cert_to_PEM_cert(cert_bytes))
                        except Exception:
                            continue
            except Exception:
                continue
        if pem_chunks:
            try:
                ctx.load_verify_locations(cadata="\n".join(pem_chunks))
            except Exception:
                for pem_one in pem_chunks:
                    try:
                        ctx.load_verify_locations(cadata=pem_one)
                    except Exception:
                        continue
    return ctx


def _encode_imap_utf7(name: str) -> str:
    """Кодирует не-ASCII имя папки IMAP (например, «Отправленные») в IMAP Modified UTF-7 (RFC 3501)."""
    if not name:
        return ""
    out: list[str] = []
    non_ascii: list[str] = []

    def _flush() -> None:
        if not non_ascii:
            return
        raw_u16 = "".join(non_ascii).encode("utf-16-be")
        b64 = base64.b64encode(raw_u16).decode("ascii").rstrip("=").replace("/", ",")
        out.append(f"&{b64}-")
        non_ascii.clear()

    for ch in name:
        code = ord(ch)
        if 0x20 <= code <= 0x7E:
            _flush()
            out.append("&-" if ch == "&" else ch)
        else:
            non_ascii.append(ch)
    _flush()
    return "".join(out)


def _extract_imap_sent_mailbox(list_lines: list[Any]) -> Optional[str]:
    """Ищет имя папки с флагом \Sent в ответе команды IMAP LIST."""
    for raw_line in list_lines or ():
        if not raw_line:
            continue
        line = raw_line.decode("ascii", errors="ignore") if isinstance(raw_line, (bytes, bytearray)) else str(raw_line)
        if "\\Sent" not in line:
            continue
        m_q = re.search(r'"([^"]+)"\s*$', line)
        if m_q:
            return m_q.group(1)
        parts = line.rsplit(" ", 1)
        if len(parts) == 2 and parts[1].strip():
            return parts[1].strip().strip('"')
    return None


def _translate_smtp_error(exc: Exception, provider: str = "custom") -> str:
    """Преобразует технические ошибки SMTP/SSL в понятные подсказки для пользователя."""
    preset = EMAIL_PROVIDER_PRESETS.get(provider, EMAIL_PROVIDER_PRESETS["custom"])
    hint = preset.get("app_password_hint") or ""
    if isinstance(exc, ssl.SSLError):
        return (
            "Ошибка проверки SSL-сертификата почтового сервера (CERTIFICATE_VERIFY_FAILED).\n\n"
            "Обычно это возникает из-за антивируса с проверкой защищённого трафика (Kaspersky, Dr.Web, ESET), "
            "корпоративного прокси или отсутствия корневого/промежуточного сертификата в хранилище Windows.\n\n"
            "Решение: включите галочку «Отключить строгую проверку SSL-сертификата» в окне настроек почты "
            "(TLS-шифрование канала при этом сохраняется).\n\n"
            f"Детали: {exc}"
        )
    if isinstance(exc, smtplib.SMTPAuthenticationError):
        return (
            f"Почтовый сервер отклонил логин или пароль (ошибка авторизации SMTP).\n\n"
            f"{hint}\n\nДетали сервера: {exc}"
        )
    if isinstance(exc, (socket.timeout, TimeoutError)):
        return (
            "Превышено время ожидания ответа от SMTP-сервера.\n"
            "Проверьте интернет-соединение, порт (465 SSL или 587 STARTTLS) и не блокирует ли корпоративный файрвол исходящий SMTP."
        )
    if isinstance(exc, (socket.gaierror, ConnectionRefusedError, OSError)):
        return (
            f"Не удалось подключиться к SMTP-серверу.\n"
            f"Проверьте адрес сервера, порт и доступ к интернету.\n\nДетали: {exc}"
        )
    return f"Ошибка отправки почты (SMTP): {exc}"


def _open_smtp_client(config: dict[str, Any], timeout: int = 25) -> smtplib.SMTP:
    host = str(config.get("smtp_host") or "").strip()
    if not host:
        raise ValueError("Не указан адрес SMTP-сервера в настройках почты.")
    port = int(config.get("smtp_port") or 465)
    security = str(config.get("security") or "ssl").strip().lower()
    username = str(config.get("username") or "").strip()
    password = str(config.get("password") or "").strip()
    if not username or not password:
        raise ValueError("Укажите логин (e-mail отправителя) и пароль приложения в настройках почты.")

    verify_ssl = bool(config.get("verify_ssl", True))
    ctx = _create_email_ssl_context(verify_ssl=verify_ssl)
    if security == "ssl":
        srv: smtplib.SMTP = smtplib.SMTP_SSL(host, port, timeout=timeout, context=ctx)
    else:
        srv = smtplib.SMTP(host, port, timeout=timeout)
        srv.ehlo()
        if security == "starttls":
            srv.starttls(context=ctx)
            srv.ehlo()
    srv.login(username, password)
    return srv


def test_smtp_connection(config: dict[str, Any]) -> dict[str, Any]:
    """Проверяет подключение и авторизацию на SMTP-сервере без отправки письма."""
    provider = str(config.get("provider") or "custom").strip().lower()
    try:
        srv = _open_smtp_client(config, timeout=18)
        try:
            srv.noop()
        finally:
            try:
                srv.quit()
            except Exception:
                pass
        ssl_note = "" if bool(config.get("verify_ssl", True)) else " [TLS без строгой проверки CA]"
        return {
            "ok": True,
            "ssl_error": False,
            "message": f"Успешное подключение к {config.get('smtp_host')}:{config.get('smtp_port')} ({config.get('username')}){ssl_note}.",
        }
    except ssl.SSLError as exc:
        # Важно: ssl.SSLCertVerificationError наследуется от ValueError — перехватываем ДО ValueError!
        return {"ok": False, "ssl_error": True, "message": _translate_smtp_error(exc, provider=provider)}
    except ValueError as exc:
        return {"ok": False, "ssl_error": False, "message": str(exc)}
    except Exception as exc:
        return {"ok": False, "ssl_error": False, "message": _translate_smtp_error(exc, provider=provider)}


def _append_imap_sent_copy(config: dict[str, Any], msg_bytes: bytes) -> tuple[bool, str]:
    """Опционально сохраняет копию отправленного письма в папку «Отправленные» по IMAP (с поддержкой Modified UTF-7 и \Sent)."""
    imap_host = str(config.get("imap_host") or "").strip()
    username = str(config.get("username") or "").strip()
    password = str(config.get("password") or "").strip()
    if not imap_host or not username or not password:
        return False, "IMAP-сервер не настроен"
    imap_port = int(config.get("imap_port") or 993)
    sent_folder = str(config.get("imap_sent_folder") or "Sent").strip() or "Sent"
    try:
        ctx = _create_email_ssl_context(verify_ssl=bool(config.get("verify_ssl", True)))
        imap = imaplib.IMAP4_SSL(imap_host, imap_port, ssl_context=ctx)
        try:
            imap.login(username, password)
            candidates: list[tuple[str, str]] = []
            try:
                st_l, list_data = imap.list()
                if st_l == "OK" and list_data:
                    detected = _extract_imap_sent_mailbox(list_data)
                    if detected:
                        candidates.append((detected, sent_folder))
            except Exception:
                pass

            for raw_cand in (sent_folder, "Sent", "INBOX.Sent", "[Gmail]/Sent Mail", "Отправленные"):
                enc_cand = _encode_imap_utf7(raw_cand)
                if enc_cand and all(c[0] != enc_cand for c in candidates):
                    candidates.append((enc_cand, raw_cand))

            for enc_name, disp_name in candidates:
                try:
                    mailbox = f'"{enc_name}"' if (" " in enc_name or "/" in enc_name or "&" in enc_name) else enc_name
                    status, _data = imap.append(
                        mailbox,
                        "\\Seen",
                        imaplib.Time2Internaldate(time.time()),
                        msg_bytes,
                    )
                    if status == "OK":
                        return True, disp_name
                except Exception:
                    continue
            return False, f"Папка «{sent_folder}» не найдена на IMAP-сервере"
        finally:
            try:
                imap.logout()
            except Exception:
                pass
    except Exception as exc:
        return False, str(exc)

def send_email_smtp(
    config: dict[str, Any],
    to_addrs: list[str],
    subject: str,
    body_text: str,
    cc_addrs: Optional[list[str]] = None,
    attachment_paths: Optional[list[str]] = None,
    pack_as_zip: bool = False,
    zip_filename: str = "Документы.zip",
    on_status: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """
    Отправляет электронное письмо напрямую через SMTP (SSL / STARTTLS) с вложениями.
    При включённой опции save_to_imap_sent дополнительно сохраняет копию в «Отправленные».
    """
    provider = str(config.get("provider") or "custom").strip().lower()
    from_addr = str(config.get("username") or "").strip()
    sender_name = str(config.get("sender_name") or "").strip()
    if not validate_email_address(from_addr):
        raise ValueError("В настройках почты укажите корректный e-mail отправителя (логин).")

    if on_status:
        on_status("Формирование письма и вложений...")
    msg, total_bytes, attached_names = build_email_mime_message(
        from_addr=from_addr,
        to_addrs=to_addrs,
        subject=subject,
        body_text=body_text,
        cc_addrs=cc_addrs,
        sender_name=sender_name,
        attachment_paths=attachment_paths,
        pack_as_zip=pack_as_zip,
        zip_filename=zip_filename,
        unsent_draft=False,
    )
    all_rcpts = parse_email_addresses("; ".join(to_addrs or [])) + parse_email_addresses("; ".join(cc_addrs or []))

    if on_status:
        on_status(f"Подключение к {config.get('smtp_host')}:{config.get('smtp_port')}...")
    try:
        srv = _open_smtp_client(config, timeout=30)
        try:
            if on_status:
                on_status(f"Отправка письма ({format_file_size(total_bytes)} вложений)...")
            srv.send_message(msg, from_addr=from_addr, to_addrs=all_rcpts)
        finally:
            try:
                srv.quit()
            except Exception:
                pass
    except ssl.SSLError as exc:
        raise RuntimeError(_translate_smtp_error(exc, provider=provider)) from exc
    except ValueError:
        raise
    except Exception as exc:
        raise RuntimeError(_translate_smtp_error(exc, provider=provider)) from exc

    imap_saved = False
    imap_note = ""
    if bool(config.get("save_to_imap_sent")):
        if on_status:
            on_status("Сохранение копии в «Отправленные» (IMAP)...")
        imap_saved, imap_note = _append_imap_sent_copy(config, msg.as_bytes())

    return {
        "sent": True,
        "from_addr": from_addr,
        "to_addrs": parse_email_addresses("; ".join(to_addrs or [])),
        "cc_addrs": parse_email_addresses("; ".join(cc_addrs or [])),
        "subject": msg["Subject"],
        "attached_names": attached_names,
        "total_bytes": total_bytes,
        "imap_saved": imap_saved,
        "imap_note": imap_note,
    }


def build_webmail_compose_url(
    provider: str,
    to_addrs: list[str],
    subject: str,
    body_text: str,
    cc_addrs: Optional[list[str]] = None,
) -> str:
    """Формирует URL создания письма в веб-интерфейсе Mail.ru, Яндекс Почты или Gmail."""
    prov = (provider or "mailru").strip().lower()
    to_s = ",".join(parse_email_addresses("; ".join(to_addrs or [])))
    cc_s = ",".join(parse_email_addresses("; ".join(cc_addrs or [])))
    subj_s = (subject or "").strip()[:300]
    body_s = (body_text or "")[:1400]

    if prov == "gmail":
        params = {"view": "cm", "fs": "1", "to": to_s, "su": subj_s, "body": body_s}
        if cc_s:
            params["cc"] = cc_s
        return "https://mail.google.com/mail/?" + urllib.parse.urlencode(params)
    if prov == "yandex":
        params = {"to": to_s, "subject": subj_s, "body": body_s}
        if cc_s:
            params["cc"] = cc_s
        return "https://mail.yandex.ru/compose?" + urllib.parse.urlencode(params)
    params = {"to": to_s, "subject": subj_s, "body": body_s}
    if cc_s:
        params["cc"] = cc_s
    return "https://e.mail.ru/compose/?" + urllib.parse.urlencode(params)


def prepare_webmail_attachments_folder(
    attachment_paths: list[str],
    pack_as_zip: bool = False,
    zip_filename: str = "Документы.zip",
) -> tuple[str, list[str]]:
    """
    Подготавливает чистую временную папку с выбранными файлами (или единым .zip)
    для перетаскивания одним движением в окно веб-почты браузера.
    """
    valid_files = [os.path.abspath(p) for p in (attachment_paths or []) if p and os.path.isfile(p)]
    if not valid_files:
        return "", []
    base_tmp = os.path.join(tempfile.gettempdir(), "LegalPlanner_WebmailOutbox")
    os.makedirs(base_tmp, exist_ok=True)
    try:
        sub_dirs = [os.path.join(base_tmp, d) for d in os.listdir(base_tmp) if os.path.isdir(os.path.join(base_tmp, d))]
        sub_dirs.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        for old_d in sub_dirs[10:]:
            shutil.rmtree(old_d, ignore_errors=True)
    except OSError:
        pass

    out_dir = os.path.join(base_tmp, f"mail_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(2)}")
    os.makedirs(out_dir, exist_ok=True)
    if pack_as_zip:
        safe_zname = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", (zip_filename or "Документы.zip").strip())
        if not safe_zname.lower().endswith(".zip"):
            safe_zname += ".zip"
        z_path = os.path.join(out_dir, safe_zname)
        pack_attachments_to_zip(valid_files, z_path)
        return out_dir, [safe_zname]

    copied: list[str] = []
    used: set[str] = set()
    for fpath in valid_files:
        base = os.path.basename(fpath)
        stem, ext = os.path.splitext(base)
        cand = base
        idx = 2
        while cand.casefold() in used:
            cand = f"{stem}_{idx}{ext}"
            idx += 1
        used.add(cand.casefold())
        shutil.copy2(fpath, os.path.join(out_dir, cand))
        copied.append(cand)
    return out_dir, copied


def _detect_yandex_disk_registry_paths() -> list[str]:
    """Пытается прочитать локальный путь синхронизации Яндекс.Диска из реестра Windows."""
    if sys.platform != "win32":
        return []
    found: list[str] = []
    try:
        import winreg

        reg_keys = (
            r"Software\Yandex\Yandex.Disk.2",
            r"Software\Yandex\Yandex.Disk",
        )
        val_names = ("RootDir", "SyncFolder", "Path", "DiskPath")
        for subkey in reg_keys:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey) as key:
                    for vname in val_names:
                        try:
                            val, _vtype = winreg.QueryValueEx(key, vname)
                            if isinstance(val, str) and val.strip() and os.path.isdir(val.strip()):
                                found.append(os.path.abspath(val.strip()))
                        except OSError:
                            continue
            except OSError:
                continue
    except Exception:
        return []
    return found


def list_cloud_folders() -> list[dict[str, Any]]:
    """
    Обнаруживает локальные папки облачных хранилищ на ПК (Яндекс.Диск, Облако Mail.ru,
    OneDrive, Google Диск, Dropbox) для переноса данных через облачный клиент в 1 клик.
    """
    home = os.path.expanduser("~")
    candidates: list[tuple[str, str]] = []

    for reg_path in _detect_yandex_disk_registry_paths():
        candidates.append(("Яндекс.Диск", reg_path))
    for sub in ("YandexDisk", "Яндекс.Диск", "Yandex.Disk", "YandexDisk2"):
        candidates.append(("Яндекс.Диск", os.path.join(home, sub)))

    for sub in ("Cloud Mail.ru", "Облако Mail.ru", "Mail.ru Cloud"):
        candidates.append(("Облако Mail.ru", os.path.join(home, sub)))

    for env_key in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        env_val = (os.environ.get(env_key) or "").strip()
        if env_val:
            candidates.append(("OneDrive", env_val))
    candidates.append(("OneDrive", os.path.join(home, "OneDrive")))

    for sub in ("Google Drive", "Google Диск", "Мой диск"):
        candidates.append(("Google Диск", os.path.join(home, sub)))

    candidates.append(("Dropbox", os.path.join(home, "Dropbox")))

    for drv in list_available_drives():
        lbl_low = (drv.get("label") or "").lower()
        if "yandex" in lbl_low or "яндекс" in lbl_low:
            candidates.append(("Яндекс.Диск", drv["root"]))
        elif "google" in lbl_low:
            candidates.append(("Google Диск", drv["root"]))

    seen: set[str] = set()
    results: list[dict[str, Any]] = []
    current_base = os.path.abspath(get_base_dir())

    for provider, raw_root in candidates:
        if not raw_root or not os.path.isdir(raw_root):
            continue
        abs_root = os.path.abspath(raw_root)
        norm_key = os.path.normcase(abs_root)
        if norm_key in seen:
            continue
        seen.add(norm_key)

        suggested = os.path.join(abs_root, "Юридический планер")
        for cand in (
            os.path.join(abs_root, "Юридический планер"),
            os.path.join(abs_root, "LegalPlanner"),
            abs_root,
        ):
            if os.path.isfile(os.path.join(cand, "legal_planner.db")):
                suggested = cand
                break

        short_root = abs_root if len(abs_root) <= 34 else ("..." + abs_root[-31:])
        is_current = _is_nested_or_same_path(abs_root, current_base)
        display = f"☁ {provider} ({short_root}) — Облако"
        if is_current:
            display += " [текущая]"

        results.append(
            {
                "provider": provider,
                "root": abs_root,
                "is_cloud": True,
                "is_current": is_current,
                "display": display,
                "suggested_folder": suggested,
            }
        )

    return results


def _yandex_api_request(
    method: str,
    url: str,
    token: str,
    headers: Optional[dict[str, str]] = None,
    data: Optional[bytes] = None,
    timeout: int = 30,
    cancel_event: Optional[threading.Event] = None,
) -> tuple[int, bytes]:
    """Выполняет авторизованный запрос к REST API Яндекс.Диска с понятной обработкой ошибок."""
    _check_sync_cancel(cancel_event)
    clean_token = (token or "").strip()
    if not clean_token:
        raise ValueError("Укажите OAuth-токен Яндекс.Диска.")

    req_headers: dict[str, str] = {
        "Authorization": f"OAuth {clean_token}",
        "Accept": "application/json",
        "User-Agent": YANDEX_DISK_USER_AGENT,
        "Connection": "close",
    }
    if headers:
        req_headers.update(headers)

    req = urllib.request.Request(url, data=data, headers=req_headers, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            _register_active_conn(cancel_event, resp)
            try:
                return int(resp.status), resp.read()
            finally:
                _unregister_active_conn(cancel_event, resp)
    except urllib.error.HTTPError as exc:
        body = b""
        try:
            body = exc.read()
        except Exception:
            pass
        code = int(exc.code)
        if code == 401:
            raise RuntimeError(
                "Яндекс.Диск отклонил авторизацию (HTTP 401).\n"
                "Проверьте правильность OAuth-токена или получите новый токен."
            ) from exc
        if code == 403:
            raise RuntimeError(
                "Доступ к Яндекс.Диску запрещён (HTTP 403).\n"
                "Убедитесь, что OAuth-токен имеет права на чтение и запись диска."
            ) from exc
        if code == 507:
            raise RuntimeError("На Яндекс.Диске недостаточно свободного места (HTTP 507).") from exc
        if code in (404, 409):
            return code, body
        detail = ""
        try:
            err_json = json.loads(body.decode("utf-8", errors="replace"))
            detail = str(err_json.get("message") or err_json.get("description") or "")
        except Exception:
            detail = body.decode("utf-8", errors="replace")[:200]
        raise RuntimeError(
            f"Ошибка Яндекс.Диска (HTTP {code})" + (f": {detail}" if detail else ".")
        ) from exc
    except urllib.error.URLError as exc:
        if cancel_event is not None and cancel_event.is_set():
            raise SyncCancelledError("Операция переноса отменена пользователем.") from exc
        raise RuntimeError(
            f"Не удалось подключиться к Яндекс.Диску. Проверьте интернет-соединение.\nДетали: {exc.reason}"
        ) from exc
    except OSError as exc:
        if cancel_event is not None and cancel_event.is_set():
            raise SyncCancelledError("Операция переноса отменена пользователем.") from exc
        raise RuntimeError(f"Сетевая ошибка при обращении к Яндекс.Диску: {exc}") from exc


def _parse_iso_datetime_to_local_ts(iso_str: Optional[str]) -> tuple[float, str]:
    """Преобразует ISO-8601 метку времени Яндекс.Диска в локальный timestamp и строку ДД.ММ.ГГГГ ЧЧ:ММ:СС."""
    if not iso_str:
        return 0.0, "—"
    raw = str(iso_str).strip()
    try:
        normalized = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
        dt = datetime.fromisoformat(normalized)
        ts = dt.timestamp()
        return ts, datetime.fromtimestamp(ts).strftime("%d.%m.%Y %H:%M:%S")
    except Exception:
        return 0.0, raw


def _is_retryable_yandex_error(exc: Exception) -> bool:
    """Определяет временные сетевые/серверные ошибки Яндекс.Диска, подлежащие автоповтору."""
    if isinstance(exc, (SyncCancelledError, ValueError, FileNotFoundError)):
        return False
    if isinstance(exc, (TimeoutError, socket.timeout, http.client.HTTPException, OSError, urllib.error.URLError)):
        return True
    msg = str(exc)
    for transient_code in (
        "HTTP 408", "HTTP 429", "HTTP 500", "HTTP 502", "HTTP 503", "HTTP 504",
        "timed out", "Сетевая ошибка", "подключиться", "Remote end closed",
    ):
        if transient_code in msg:
            return True
    return False


def _resolve_system_proxy(target_url: str) -> Optional[tuple[str, int, dict[str, str]]]:
    """Определяет системный HTTP/HTTPS прокси Windows (если настроен) с учётом proxy_bypass."""
    parsed = urllib.parse.urlsplit(target_url)
    host = parsed.hostname or ""
    if not host:
        return None
    try:
        if urllib.request.proxy_bypass(host):
            return None
        proxies = urllib.request.getproxies()
    except Exception:
        return None
    scheme = parsed.scheme.lower()
    proxy_raw = proxies.get(scheme) or proxies.get("https") or proxies.get("http")
    if not proxy_raw:
        return None
    if "://" not in proxy_raw:
        proxy_raw = f"http://{proxy_raw}"
    p = urllib.parse.urlsplit(proxy_raw)
    if not p.hostname:
        return None
    tunnel_headers: dict[str, str] = {}
    if p.username is not None:
        creds = f"{urllib.parse.unquote(p.username)}:{urllib.parse.unquote(p.password or '')}"
        b64 = base64.b64encode(creds.encode("utf-8")).decode("ascii")
        tunnel_headers["Proxy-Authorization"] = f"Basic {b64}"
    default_p = 443 if p.scheme.lower() == "https" else 80
    return p.hostname, int(p.port or default_p), tunnel_headers


def _yandex_verify_remote_file(
    token: str,
    remote_path: str,
    expected_size: int,
    expected_sha256: Optional[str] = None,
    cancel_event: Optional[threading.Event] = None,
) -> bool:
    """
    Проверяет на Яндекс.Диске, сохранился ли файл/часть фактически (например, если
    HTTP-ответ 201 потерялся в NAT/файрволе после отправки последнего байта).
    """
    q = urllib.parse.urlencode({"path": remote_path, "fields": "size,sha256"})
    url = f"{YANDEX_DISK_API_BASE}/resources?{q}"
    for check_idx in range(2):
        _check_sync_cancel(cancel_event)
        try:
            status, body = _yandex_api_request("GET", url, token, timeout=15, cancel_event=cancel_event)
            if status == 200:
                info = json.loads(body.decode("utf-8", errors="replace"))
                rem_size = int(info.get("size", -1))
                rem_sha = str(info.get("sha256") or "").strip().lower()
                if rem_size == int(expected_size):
                    if not expected_sha256 or not rem_sha or rem_sha == expected_sha256.strip().lower():
                        return True
        except SyncCancelledError:
            raise
        except Exception:
            pass
        if check_idx == 0:
            if cancel_event is not None:
                if cancel_event.wait(1.2):
                    raise SyncCancelledError("Операция переноса отменена пользователем.")
            else:
                time.sleep(1.2)
    return False


def _yandex_upload_file_stream(
    upload_href: str,
    local_file_path: str,
    on_chunk: Optional[Callable[[int, int], None]] = None,
    on_waiting_response: Optional[Callable[[], None]] = None,
    chunk_size: int = 64 * 1024,
    cancel_event: Optional[threading.Event] = None,
    offset: int = 0,
    length: Optional[int] = None,
    send_timeout: int = 30,
    response_timeout: int = 25,
) -> None:
    """
    Потоково загружает файл (или его часть offset..offset+length) по pre-signed URL Яндекс.Диска:
      - Сохраняет системный Windows TCP Auto-Tuning (не режет SO_SNDBUF);
      - Поддерживает системный прокси Windows, HTTP-редиректы (301/302/307/308) и Connection: close;
      - Поддерживает мгновенный разрыв сокета при отмене и быстрое обнаружение зависания ответа.
    """
    total_file_size = os.path.getsize(local_file_path)
    file_size = total_file_size - offset if length is None else min(int(length), max(0, total_file_size - offset))

    current_url = upload_href
    for _redirect_hop in range(4):
        _check_sync_cancel(cancel_event)
        parsed = urllib.parse.urlsplit(current_url)
        is_https = parsed.scheme.lower() == "https"
        target_host = parsed.hostname or ""
        target_port = int(parsed.port or (443 if is_https else 80))
        target_path = parsed.path + (f"?{parsed.query}" if parsed.query else "")

        proxy_info = _resolve_system_proxy(current_url)
        if proxy_info is not None:
            proxy_host, proxy_port, tunnel_headers = proxy_info
            if is_https:
                conn: http.client.HTTPConnection = http.client.HTTPSConnection(
                    proxy_host, proxy_port, timeout=send_timeout
                )
                conn.set_tunnel(target_host, target_port, headers=tunnel_headers or None)
                req_target = target_path
            else:
                conn = http.client.HTTPConnection(
                    proxy_host, proxy_port, timeout=send_timeout
                )
                req_target = current_url
        else:
            if is_https:
                conn = http.client.HTTPSConnection(
                    target_host, target_port, timeout=send_timeout
                )
            else:
                conn = http.client.HTTPConnection(
                    target_host, target_port, timeout=send_timeout
                )
            req_target = target_path

        sent = 0
        _register_active_conn(cancel_event, conn)
        try:
            _check_sync_cancel(cancel_event)
            conn.connect()
            if conn.sock is not None:
                try:
                    conn.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                except OSError:
                    pass

            conn.putrequest("PUT", req_target)
            conn.putheader("Content-Length", str(file_size))
            conn.putheader("Content-Type", "application/octet-stream")
            conn.putheader("User-Agent", YANDEX_DISK_USER_AGENT)
            conn.putheader("Connection", "close")
            if proxy_info is not None and (not is_https) and proxy_info[2]:
                for hk, hv in proxy_info[2].items():
                    conn.putheader(hk, hv)
            conn.endheaders()

            with open(local_file_path, "rb") as f:
                if offset > 0:
                    f.seek(offset)
                remaining = file_size
                while remaining > 0:
                    _check_sync_cancel(cancel_event)
                    buf = f.read(min(chunk_size, remaining))
                    if not buf:
                        break
                    conn.send(buf)
                    n = len(buf)
                    sent += n
                    remaining -= n
                    if on_chunk is not None:
                        on_chunk(sent, max(1, file_size))

            _check_sync_cancel(cancel_event)
            if on_waiting_response is not None:
                on_waiting_response()

            if conn.sock is not None:
                try:
                    conn.sock.settimeout(response_timeout)
                except OSError:
                    pass

            resp = conn.getresponse()
            if resp.status in (301, 302, 303, 307, 308):
                loc = resp.getheader("Location")
                if loc:
                    current_url = urllib.parse.urljoin(current_url, loc)
                    continue

            if resp.status not in (200, 201, 202, 204):
                resp_body = b""
                try:
                    resp_body = resp.read(2048)
                except Exception:
                    resp_body = b""
                raise RuntimeError(
                    f"Ошибка загрузки файла на Яндекс.Диск (HTTP {resp.status}): "
                    f"{resp_body.decode('utf-8', errors='replace')[:200]}"
                )

            cl_hdr = resp.getheader("Content-Length")
            if cl_hdr and cl_hdr.isdigit() and 0 < int(cl_hdr) <= 4096:
                try:
                    resp.read(int(cl_hdr))
                except Exception:
                    pass
            return
        except Exception:
            if cancel_event is not None and cancel_event.is_set():
                raise SyncCancelledError("Операция переноса отменена пользователем.")
            raise
        finally:
            _unregister_active_conn(cancel_event, conn)
            conn.close()

    raise RuntimeError("Превышено число перенаправлений при загрузке файла на Яндекс.Диск.")


def _yandex_download_file_stream(
    download_href: str,
    dest_file_path: str,
    on_chunk: Optional[Callable[[int, int], None]] = None,
    chunk_size: int = 256 * 1024,
    cancel_event: Optional[threading.Event] = None,
) -> int:
    """Потоково скачивает файл по временной ссылке Яндекс.Диска с прогрессом и отменой."""
    _check_sync_cancel(cancel_event)
    req = urllib.request.Request(
        download_href,
        headers={"Connection": "close", "User-Agent": YANDEX_DISK_USER_AGENT},
        method="GET",
    )
    downloaded = 0
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            _register_active_conn(cancel_event, resp)
            try:
                total_raw = resp.headers.get("Content-Length")
                total = int(total_raw) if (total_raw and total_raw.isdigit()) else 0
                os.makedirs(os.path.dirname(os.path.abspath(dest_file_path)), exist_ok=True)
                with open(dest_file_path, "wb") as dst_f:
                    while True:
                        _check_sync_cancel(cancel_event)
                        buf = resp.read(chunk_size)
                        if not buf:
                            break
                        dst_f.write(buf)
                        downloaded += len(buf)
                        if on_chunk is not None:
                            on_chunk(downloaded, total)
            finally:
                _unregister_active_conn(cancel_event, resp)
    except Exception:
        if cancel_event is not None and cancel_event.is_set():
            raise SyncCancelledError("Операция переноса отменена пользователем.")
        raise
    return downloaded


def _yandex_ensure_remote_folder(
    token: str,
    remote_folder: str,
    created_cache: Optional[set[str]] = None,
    cache_lock: Optional[threading.Lock] = None,
    cancel_event: Optional[threading.Event] = None,
) -> str:
    """Создает цепочку папок на Яндекс.Диске, потокобезопасно кэшируя уже созданные пути."""
    norm = normalize_yandex_disk_folder(remote_folder)
    prefix = "app:/" if norm.startswith("app:/") else "disk:/"
    rel = norm[len(prefix):].strip("/")
    if not rel:
        return norm

    current = prefix.rstrip("/")
    for part in rel.split("/"):
        _check_sync_cancel(cancel_event)
        current = f"{current}/{part}"
        if created_cache is not None:
            if cache_lock is not None:
                with cache_lock:
                    if current in created_cache:
                        continue
            elif current in created_cache:
                continue

        q = urllib.parse.urlencode({"path": current})
        last_exc: Optional[Exception] = None
        for attempt in range(3):
            try:
                status, _body = _yandex_api_request(
                    "PUT",
                    f"{YANDEX_DISK_API_BASE}/resources?{q}",
                    token,
                    cancel_event=cancel_event,
                )
                if status not in (201, 200, 409):
                    raise RuntimeError(
                        f"Не удалось создать папку на Яндекс.Диске: {current} (HTTP {status})."
                    )
                last_exc = None
                break
            except Exception as exc:
                last_exc = exc
                if attempt >= 2 or not _is_retryable_yandex_error(exc):
                    raise
                if cancel_event is not None:
                    if cancel_event.wait(1.0 * (attempt + 1)):
                        raise SyncCancelledError("Операция переноса отменена пользователем.") from exc
                else:
                    time.sleep(1.0 * (attempt + 1))
        if last_exc is not None:
            raise last_exc

        if created_cache is not None:
            if cache_lock is not None:
                with cache_lock:
                    created_cache.add(current)
            else:
                created_cache.add(current)
    return norm


def _yandex_upload_local_file(
    token: str,
    remote_path: str,
    local_file_path: str,
    on_chunk: Optional[Callable[[int, int], None]] = None,
    on_waiting_response: Optional[Callable[[], None]] = None,
    on_verifying: Optional[Callable[[], None]] = None,
    on_retry: Optional[Callable[[int, int, Exception], None]] = None,
    cancel_event: Optional[threading.Event] = None,
    max_attempts: int = 3,
    offset: int = 0,
    length: Optional[int] = None,
    expected_sha256: Optional[str] = None,
) -> None:
    """
    Запрашивает pre-signed upload URL и загружает локальный файл (или его часть) на Яндекс.Диск:
      - При таймауте/обрыве после отправки всех байт сначала проверяет через API, не сохранился ли
        файл на Яндекс.Диске фактически (исключает зацикливание при потере ответа HTTP 201);
      - При временных сетевых/серверных сбоях автоматически повторяет загрузку со свежим URL.
    """
    total_file_size = os.path.getsize(local_file_path)
    expected_size = total_file_size - offset if length is None else min(int(length), max(0, total_file_size - offset))

    last_exc: Optional[Exception] = None
    for attempt in range(1, max(1, max_attempts) + 1):
        _check_sync_cancel(cancel_event)
        reached_wait = False

        def _wrapped_wait() -> None:
            nonlocal reached_wait
            reached_wait = True
            if on_waiting_response is not None:
                on_waiting_response()

        try:
            q_up = urllib.parse.urlencode({"path": remote_path, "overwrite": "true"})
            status, body = _yandex_api_request(
                "GET",
                f"{YANDEX_DISK_API_BASE}/resources/upload?{q_up}",
                token,
                cancel_event=cancel_event,
            )
            if status != 200:
                raise RuntimeError(
                    f"Яндекс.Диск не выдал ссылку для загрузки «{os.path.basename(remote_path)}» (HTTP {status})."
                )
            upload_href = str(json.loads(body.decode("utf-8")).get("href") or "")
            if not upload_href:
                raise RuntimeError("Яндекс.Диск вернул пустой URL для загрузки.")
            _yandex_upload_file_stream(
                upload_href,
                local_file_path,
                on_chunk=on_chunk,
                on_waiting_response=_wrapped_wait,
                cancel_event=cancel_event,
                offset=offset,
                length=length,
            )
            return
        except Exception as exc:
            if cancel_event is not None and cancel_event.is_set():
                raise SyncCancelledError("Операция переноса отменена пользователем.") from exc

            # Если все байты уже были отправлены, но ответ 201 потерялся/завис — проверяем на сервере
            if reached_wait and _is_retryable_yandex_error(exc):
                if on_verifying is not None:
                    on_verifying()
                if _yandex_verify_remote_file(
                    token,
                    remote_path,
                    expected_size=expected_size,
                    expected_sha256=expected_sha256,
                    cancel_event=cancel_event,
                ):
                    return

            last_exc = exc
            if attempt >= max_attempts or not _is_retryable_yandex_error(exc):
                raise
            if on_retry is not None:
                on_retry(attempt + 1, max_attempts, exc)
            delay = 1.5 * attempt
            if cancel_event is not None:
                if cancel_event.wait(delay):
                    raise SyncCancelledError("Операция переноса отменена пользователем.") from exc
            else:
                time.sleep(delay)

    if last_exc is not None:
        raise last_exc


def _yandex_download_remote_file(
    token: str,
    remote_path: str,
    dest_file_path: str,
    on_chunk: Optional[Callable[[int, int], None]] = None,
    on_retry: Optional[Callable[[int, int, Exception], None]] = None,
    cancel_event: Optional[threading.Event] = None,
    max_attempts: int = 3,
) -> int:
    """Запрашивает ссылку скачивания и сохраняет файл с Яндекс.Диска с автоповторами."""
    last_exc: Optional[Exception] = None
    for attempt in range(1, max(1, max_attempts) + 1):
        _check_sync_cancel(cancel_event)
        try:
            q_dl = urllib.parse.urlencode({"path": remote_path})
            status, body = _yandex_api_request(
                "GET",
                f"{YANDEX_DISK_API_BASE}/resources/download?{q_dl}",
                token,
                cancel_event=cancel_event,
            )
            if status == 404:
                raise FileNotFoundError(f"Файл не найден на Яндекс.Диске: {remote_path}")
            if status != 200:
                raise RuntimeError(
                    f"Яндекс.Диск не выдал ссылку для скачивания «{os.path.basename(remote_path)}» (HTTP {status})."
                )
            download_href = str(json.loads(body.decode("utf-8")).get("href") or "")
            if not download_href:
                raise RuntimeError("Яндекс.Диск вернул пустой URL для скачивания.")
            return _yandex_download_file_stream(
                download_href,
                dest_file_path,
                on_chunk=on_chunk,
                cancel_event=cancel_event,
            )
        except Exception as exc:
            if cancel_event is not None and cancel_event.is_set():
                raise SyncCancelledError("Операция переноса отменена пользователем.") from exc
            last_exc = exc
            if attempt >= max_attempts or not _is_retryable_yandex_error(exc):
                raise
            if on_retry is not None:
                on_retry(attempt + 1, max_attempts, exc)
            delay = 1.5 * attempt
            if cancel_event is not None:
                if cancel_event.wait(delay):
                    raise SyncCancelledError("Операция переноса отменена пользователем.") from exc
            else:
                time.sleep(delay)

    if last_exc is not None:
        raise last_exc
    return 0


def _yandex_read_json(token: str, remote_path: str) -> Optional[dict[str, Any]]:
    """Читает JSON-файл с Яндекс.Диска; возвращает None, если файл не существует."""
    q = urllib.parse.urlencode({"path": remote_path})
    status, body = _yandex_api_request(
        "GET", f"{YANDEX_DISK_API_BASE}/resources/download?{q}", token
    )
    if status != 200:
        return None
    href = str(json.loads(body.decode("utf-8")).get("href") or "")
    if not href:
        return None
    try:
        with urllib.request.urlopen(href, timeout=20) as resp:
            parsed = json.loads(resp.read().decode("utf-8"))
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def _yandex_write_json(
    token: str,
    remote_path: str,
    payload: dict[str, Any],
    cancel_event: Optional[threading.Event] = None,
) -> None:
    """Записывает компактный JSON-файл на Яндекс.Диск."""
    with tempfile.TemporaryDirectory() as tmp_d:
        tmp_f = os.path.join(tmp_d, "meta.json")
        with open(tmp_f, "w", encoding="utf-8") as mf:
            json.dump(payload, mf, ensure_ascii=False, indent=2)
        _yandex_upload_local_file(token, remote_path, tmp_f, cancel_event=cancel_event)


def _yandex_delete_resource(token: str, remote_path: str) -> None:
    """Удаляет устаревший файл на Яндекс.Диске (best-effort, ошибки не критичны)."""
    try:
        q = urllib.parse.urlencode({"path": remote_path, "permanently": "true"})
        _yandex_api_request("DELETE", f"{YANDEX_DISK_API_BASE}/resources?{q}", token, timeout=15)
    except Exception:
        pass


def yandex_disk_get_info(token: str) -> dict[str, Any]:
    """Проверяет подключение к Яндекс.Диску и возвращает сведения о пользователе и свободном месте."""
    status, body = _yandex_api_request("GET", f"{YANDEX_DISK_API_BASE}/", token)
    if status != 200:
        raise RuntimeError(f"Не удалось получить сведения о Яндекс.Диске (HTTP {status}).")
    data = json.loads(body.decode("utf-8"))
    total_space = int(data.get("total_space") or 0)
    used_space = int(data.get("used_space") or 0)
    free_space = max(0, total_space - used_space)
    user = data.get("user") or {}
    user_name = str(user.get("display_name") or user.get("login") or "Пользователь Яндекс")
    return {
        "user_name": user_name,
        "total_space": total_space,
        "used_space": used_space,
        "free_space": free_space,
        "free_space_label": format_file_size(free_space),
        "total_space_label": format_file_size(total_space),
    }


def yandex_disk_inspect_folder(token: str, remote_folder: str) -> dict[str, Any]:
    """
    Проверяет подключение к Яндекс.Диску и состояние облачной копии LegalPlanner
    в указанной папке (поддерживает и быструю инкрементальную копию incremental_v2,
    и классический монолитный legal_planner_cloud.zip).
    """
    norm_folder = normalize_yandex_disk_folder(remote_folder)
    base_prefix = norm_folder.rstrip("/")
    result: dict[str, Any] = {
        "connected": False,
        "user_name": "",
        "free_space_label": "—",
        "remote_folder": norm_folder,
        "remote_zip_path": f"{base_prefix}/{YANDEX_DISK_CLOUD_ZIP}",
        "sync_format": "",
        "has_backup": False,
        "zip_size_bytes": 0,
        "zip_size_label": "—",
        "tasks_count": None,
        "subtasks_count": None,
        "attachments_count": None,
        "app_version": "",
        "last_updated_str": "—",
        "last_updated_ts": 0.0,
        "error": "",
    }

    try:
        disk_info = yandex_disk_get_info(token)
        result["connected"] = True
        result["user_name"] = disk_info["user_name"]
        result["free_space_label"] = disk_info["free_space_label"]

        meta = _yandex_read_json(token, f"{base_prefix}/{YANDEX_DISK_META_JSON}")
        if meta and meta.get("format") == "incremental_v2":
            db_zip_path = f"{base_prefix}/{YANDEX_DISK_DB_ZIP}"
            q_db = urllib.parse.urlencode({"path": db_zip_path})
            st_db, body_db = _yandex_api_request(
                "GET", f"{YANDEX_DISK_API_BASE}/resources?{q_db}", token
            )
            if st_db == 200:
                res_db = json.loads(body_db.decode("utf-8"))
                mod_ts, mod_str = _parse_iso_datetime_to_local_ts(res_db.get("modified"))
                total_sz = int(meta.get("total_size_bytes") or res_db.get("size") or 0)
                result["has_backup"] = True
                result["sync_format"] = "incremental_v2"
                result["remote_zip_path"] = db_zip_path
                result["zip_size_bytes"] = total_sz
                result["zip_size_label"] = format_file_size(total_sz)
                result["tasks_count"] = meta.get("tasks_count")
                result["subtasks_count"] = meta.get("subtasks_count")
                result["attachments_count"] = meta.get("attachments_count")
                result["app_version"] = str(meta.get("app_version") or "")
                meta_ts = float(meta.get("updated_at_ts") or 0.0)
                if meta_ts >= mod_ts and meta_ts > 0:
                    result["last_updated_ts"] = meta_ts
                    result["last_updated_str"] = str(
                        meta.get("updated_at_str")
                        or datetime.fromtimestamp(meta_ts).strftime("%d.%m.%Y %H:%M:%S")
                    )
                else:
                    result["last_updated_ts"] = mod_ts
                    result["last_updated_str"] = mod_str
                return result

        # Fallback: проверка классического монолитного архива legal_planner_cloud.zip
        zip_path = f"{base_prefix}/{YANDEX_DISK_CLOUD_ZIP}"
        q = urllib.parse.urlencode({"path": zip_path})
        status, body = _yandex_api_request("GET", f"{YANDEX_DISK_API_BASE}/resources?{q}", token)
        if status == 404:
            return result
        if status != 200:
            result["error"] = f"Не удалось проверить файл на Яндекс.Диске (HTTP {status})."
            return result

        res_data = json.loads(body.decode("utf-8"))
        size_b = int(res_data.get("size") or 0)
        mod_ts, mod_str = _parse_iso_datetime_to_local_ts(res_data.get("modified"))

        result["has_backup"] = True
        result["sync_format"] = "legacy_zip"
        result["zip_size_bytes"] = size_b
        result["zip_size_label"] = format_file_size(size_b)
        result["last_updated_ts"] = mod_ts
        result["last_updated_str"] = mod_str

        if meta:
            if "tasks_count" in meta:
                result["tasks_count"] = int(meta["tasks_count"])
            if "subtasks_count" in meta:
                result["subtasks_count"] = int(meta["subtasks_count"])
            if "attachments_count" in meta:
                result["attachments_count"] = int(meta["attachments_count"])
            if meta.get("app_version"):
                result["app_version"] = str(meta["app_version"])
            if meta.get("updated_at_ts"):
                meta_ts = float(meta["updated_at_ts"])
                if meta_ts > result["last_updated_ts"]:
                    result["last_updated_ts"] = meta_ts
                    result["last_updated_str"] = str(
                        meta.get("updated_at_str")
                        or datetime.fromtimestamp(meta_ts).strftime("%d.%m.%Y %H:%M:%S")
                    )
    except Exception as exc:
        result["error"] = str(exc)

    return result


def _is_nested_or_same_path(path_a: str, path_b: str) -> bool:
    """Проверяет, совпадают ли пути или является ли одна папка вложенной в другую."""
    norm_a = os.path.normcase(os.path.abspath(path_a))
    norm_b = os.path.normcase(os.path.abspath(path_b))
    if norm_a == norm_b:
        return True
    try:
        common = os.path.commonpath([norm_a, norm_b])
        return common in (norm_a, norm_b)
    except ValueError:
        return False


def list_available_drives() -> list[dict[str, Any]]:
    """
    Возвращает список доступных дисков Windows (в первую очередь съемных USB-флешек
    и внешних HDD/SSD) с меткой тома и признаком наличия папки Юридического планера.
    """
    drives: list[dict[str, Any]] = []
    if sys.platform != "win32":
        return drives

    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        bitmask = kernel32.GetLogicalDrives()
        current_drive = os.path.splitdrive(os.path.abspath(get_base_dir()))[0].upper()

        for idx in range(26):
            if not (bitmask & (1 << idx)):
                continue
            letter = chr(ord("A") + idx)
            root = f"{letter}:\\"
            drive_type = kernel32.GetDriveTypeW(root)
            # 2 = DRIVE_REMOVABLE (флешка), 3 = DRIVE_FIXED (локальный или внешний USB HDD/SSD)
            if drive_type not in (2, 3):
                continue

            vol_buf = ctypes.create_unicode_buffer(256)
            fs_buf = ctypes.create_unicode_buffer(256)
            label = ""
            try:
                ok = kernel32.GetVolumeInformationW(
                    root, vol_buf, 256, None, None, None, fs_buf, 256
                )
                if ok:
                    label = vol_buf.value.strip()
            except Exception:
                label = ""

            # Ищем существующую папку планера на этом диске
            suggested_folder = os.path.join(root, "Юридический планер")
            for candidate in (
                os.path.join(root, "Юридический планер"),
                os.path.join(root, "LegalPlanner"),
                root,
            ):
                if os.path.isfile(os.path.join(candidate, "legal_planner.db")):
                    suggested_folder = candidate
                    break

            is_removable = drive_type == 2
            is_current = f"{letter}:" == current_drive
            type_label = "Съемный носитель" if is_removable else "Локальный / внешний диск"
            display_label = f"{letter}:\\"
            if label:
                display_label += f" ({label})"
            display_label += f" — {type_label}"
            if is_current:
                display_label += " [текущий]"

            drives.append(
                {
                    "letter": f"{letter}:",
                    "root": root,
                    "label": label,
                    "is_removable": is_removable,
                    "is_current": is_current,
                    "type_label": type_label,
                    "display": display_label,
                    "suggested_folder": suggested_folder,
                }
            )
    except Exception:
        return []

    # Сначала съемные носители, затем не-текущие диски (внешние HDD / D:), в конце текущий диск
    drives.sort(
        key=lambda d: (
            0 if (d["is_removable"] and not d["is_current"]) else (1 if not d["is_current"] else 2),
            d["letter"],
        )
    )
    return drives


def find_db_file_in_folder(folder_path: str) -> Optional[str]:
    """Ищет файл базы данных SQLite в указанной папке (приоритет у legal_planner.db)."""
    if not folder_path or not os.path.isdir(folder_path):
        return None
    default_candidate = os.path.join(folder_path, "legal_planner.db")
    if os.path.isfile(default_candidate):
        return os.path.abspath(default_candidate)

    for fname in sorted(os.listdir(folder_path)):
        if fname.lower().endswith((".db", ".sqlite", ".sqlite3")):
            full = os.path.join(folder_path, fname)
            if os.path.isfile(full):
                return os.path.abspath(full)
    return None


def _count_db_tasks(conn: sqlite3.Connection, tables: set[str]) -> tuple[int, int, int]:
    """
    Возвращает кортеж (active_tasks, trash_tasks, active_subtasks),
    корректно поддерживая как современные БД с колонкой tasks.deleted_at, так и старые БД v1.0–v3.8.
    """
    task_cols = {
        row[1]
        for row in conn.execute("PRAGMA table_info(tasks)").fetchall()
    }
    has_deleted_at = "deleted_at" in task_cols
    if has_deleted_at:
        active_tasks = int(
            conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE COALESCE(deleted_at, '') = ''"
            ).fetchone()[0]
        )
        trash_tasks = int(
            conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE COALESCE(deleted_at, '') != ''"
            ).fetchone()[0]
        )
        active_subtasks = (
            int(
                conn.execute(
                    """
                    SELECT COUNT(*)
                    FROM subtasks s
                    INNER JOIN tasks t ON t.id = s.task_id
                    WHERE COALESCE(t.deleted_at, '') = ''
                    """
                ).fetchone()[0]
            )
            if "subtasks" in tables
            else 0
        )
    else:
        active_tasks = int(conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0])
        trash_tasks = 0
        active_subtasks = (
            int(conn.execute("SELECT COUNT(*) FROM subtasks").fetchone()[0])
            if "subtasks" in tables
            else 0
        )
    return active_tasks, trash_tasks, active_subtasks


def _escape_like_pattern(text: str) -> str:
    """Экранирует спецсимволы SQL LIKE (\, %, _) для точного поиска подстроки с ESCAPE '\\'."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def inspect_planner_folder(folder_path: str) -> dict[str, Any]:
    """
    Анализирует произвольную папку (на ПК, флешке или внешнем диске) и возвращает сводку:
    наличие программы, БД, число задач/этапов/вложений и точную метку последнего обновления.
    """
    cleaned = (folder_path or "").strip()
    if not cleaned:
        return {
            "folder": "",
            "exists": False,
            "has_exe": False,
            "has_db": False,
            "db_path": "",
            "tasks_count": 0,
            "trash_count": 0,
            "subtasks_count": 0,
            "logs_count": 0,
            "attachments_count": 0,
            "last_updated_str": "—",
            "last_updated_ts": 0.0,
            "error": "",
        }

    abs_folder = os.path.abspath(cleaned)
    exists = os.path.isdir(abs_folder)
    has_exe = exists and os.path.isfile(os.path.join(abs_folder, "LegalPlanner.exe"))
    db_path = find_db_file_in_folder(abs_folder) if exists else None

    attachments_count = 0
    att_dir = os.path.join(abs_folder, "attachments")
    if os.path.isdir(att_dir):
        for _root, _dirs, files in os.walk(att_dir):
            attachments_count += len(files)

    result: dict[str, Any] = {
        "folder": abs_folder,
        "exists": exists,
        "has_exe": has_exe,
        "has_db": False,
        "db_path": db_path or os.path.join(abs_folder, "legal_planner.db"),
        "tasks_count": 0,
        "trash_count": 0,
        "subtasks_count": 0,
        "logs_count": 0,
        "attachments_count": attachments_count,
        "last_updated_str": "—",
        "last_updated_ts": 0.0,
        "error": "",
    }

    if not db_path or not os.path.isfile(db_path):
        return result

    try:
        validate_sqlite_file(db_path)
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=5.0)
        try:
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                ).fetchall()
            }
            if "tasks" not in tables:
                result["error"] = "Файл БД не содержит таблицу tasks."
                return result

            tasks_count, trash_count, subtasks_count = _count_db_tasks(conn, tables)
            logs_count = (
                int(conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0])
                if "logs" in tables
                else 0
            )

            max_ts = os.path.getmtime(db_path)
            wal_path = db_path + "-wal"
            if os.path.isfile(wal_path):
                max_ts = max(max_ts, os.path.getmtime(wal_path))

            latest_record_dt: Optional[datetime] = None
            for tbl, col in (("tasks", "updated_at"), ("logs", "created_at")):
                if tbl not in tables:
                    continue
                for (val,) in conn.execute(f"SELECT {col} FROM {tbl}").fetchall():
                    if not val:
                        continue
                    parsed = None
                    raw_s = str(val).strip()
                    for fmt in (DATETIME_FORMAT_RU_SEC, DATETIME_FORMAT_RU):
                        try:
                            parsed = datetime.strptime(raw_s, fmt)
                            break
                        except ValueError:
                            continue
                    if parsed is not None and (latest_record_dt is None or parsed > latest_record_dt):
                        latest_record_dt = parsed

            if latest_record_dt is not None:
                max_ts = max(max_ts, latest_record_dt.timestamp())

            result["has_db"] = True
            result["tasks_count"] = tasks_count
            result["trash_count"] = trash_count
            result["subtasks_count"] = subtasks_count
            result["logs_count"] = logs_count
            result["last_updated_ts"] = max_ts
            result["last_updated_str"] = datetime.fromtimestamp(max_ts).strftime(
                "%d.%m.%Y %H:%M:%S"
            )
        finally:
            conn.close()
    except Exception as exc:
        result["error"] = str(exc)

    return result


def validate_sqlite_file(file_path: str) -> None:
    """
    Проверяет, что существующий непустой файл является корректной базой данных SQLite,
    чтобы предотвратить случайное повреждение посторонних файлов.
    """
    if not os.path.exists(file_path):
        return
    if os.path.isdir(file_path):
        raise ValueError(f"Указанный путь является папкой, а не файлом БД:\n{file_path}")
    if os.path.getsize(file_path) == 0:
        return

    with open(file_path, "rb") as f:
        header = f.read(16)
    if header != b"SQLite format 3\x00":
        raise ValueError(
            "Выбранный файл не является базой данных SQLite.\n"
            "Выберите корректный файл с расширением .db или создайте новую базу."
        )

    conn = sqlite3.connect(file_path, timeout=10.0)
    try:
        conn.execute("SELECT name FROM sqlite_master LIMIT 1;").fetchone()
    except sqlite3.DatabaseError as exc:
        raise ValueError(f"Файл базы данных поврежден или недоступен:\n{exc}") from exc
    finally:
        conn.close()


def _py_lower(value: Optional[str]) -> str:
    """Пользовательская SQL-функция регистронезависимого сравнения для кириллицы (без учета тегов форматирования)."""
    if value is None:
        return ""
    return strip_rich_markup(str(value)).casefold()


# =============================================================================
# Основной класс управления базой данных
# =============================================================================

class DatabaseManager:
    """Управляет SQLite-базой, настройками, вложениями, журналом, отчетами и бэкапами."""

    DB_FILENAME = "legal_planner.db"
    ATTACHMENTS_DIRNAME = "attachments"
    BACKUPS_DIRNAME = "backups"

    def __init__(
        self,
        base_dir: Optional[str] = None,
        db_path: Optional[str] = None,
    ) -> None:
        if db_path:
            resolved_db = os.path.abspath(db_path)
            self.db_path: str = resolved_db
            self.base_dir: str = os.path.dirname(resolved_db)
            self.db_filename: str = os.path.basename(resolved_db)
        elif base_dir:
            self.base_dir = os.path.abspath(base_dir)
            self.db_filename = self.DB_FILENAME
            self.db_path = os.path.join(self.base_dir, self.db_filename)
        else:
            resolved_db = load_configured_db_path()
            self.db_path = os.path.abspath(resolved_db)
            self.base_dir = os.path.dirname(self.db_path)
            self.db_filename = os.path.basename(self.db_path)

        validate_sqlite_file(self.db_path)

        self.attachments_dir: str = os.path.join(self.base_dir, self.ATTACHMENTS_DIRNAME)
        self.backups_dir: str = os.path.join(self.base_dir, self.BACKUPS_DIRNAME)

        os.makedirs(self.base_dir, exist_ok=True)
        os.makedirs(self.attachments_dir, exist_ok=True)
        os.makedirs(self.backups_dir, exist_ok=True)

        self._init_database()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Открывает соединение SQLite с включенными внешними ключами и PY_LOWER."""
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.create_function("PY_LOWER", 1, _py_lower)
        conn.create_function("PY_DATE_ISO", 1, extract_date_iso)
        conn.create_function("PY_DATETIME_SORT", 1, extract_datetime_sort_key)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_database(self) -> None:
        """Создает таблицы и индексы, если они еще не существуют."""
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    title       TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    category    TEXT NOT NULL DEFAULT 'Договорная работа',
                    priority    TEXT NOT NULL DEFAULT 'Средний',
                    status      TEXT NOT NULL DEFAULT 'Новая',
                    entity_ref  TEXT NOT NULL DEFAULT '',
                    created_at  TEXT NOT NULL,
                    deadline    TEXT NOT NULL DEFAULT '',
                    updated_at  TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS subtasks (
                    id       INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id  INTEGER NOT NULL,
                    title    TEXT NOT NULL,
                    is_done  INTEGER NOT NULL DEFAULT 0 CHECK (is_done IN (0, 1)),
                    position INTEGER NOT NULL DEFAULT 0,
                    comment  TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS attachments (
                    id       INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id  INTEGER NOT NULL,
                    filename TEXT NOT NULL,
                    rel_path TEXT NOT NULL,
                    added_at TEXT NOT NULL,
                    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS logs (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id    INTEGER NOT NULL,
                    note       TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key   TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_tasks_status   ON tasks(status);
                CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority);
                CREATE INDEX IF NOT EXISTS idx_tasks_category ON tasks(category);
                CREATE INDEX IF NOT EXISTS idx_tasks_deadline ON tasks(deadline);
                CREATE INDEX IF NOT EXISTS idx_subtasks_task  ON subtasks(task_id, position, id);
                CREATE INDEX IF NOT EXISTS idx_attach_task    ON attachments(task_id, id);
                CREATE INDEX IF NOT EXISTS idx_logs_task      ON logs(task_id, id DESC);
                """
            )
            # Безопасная миграция существующих БД (добавление колонки comment в subtasks)
            sub_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(subtasks)").fetchall()
            }
            if "comment" not in sub_cols:
                conn.execute(
                    "ALTER TABLE subtasks ADD COLUMN comment TEXT NOT NULL DEFAULT ''"
                )
            if "deadline" not in sub_cols:
                conn.execute(
                    "ALTER TABLE subtasks ADD COLUMN deadline TEXT NOT NULL DEFAULT ''"
                )
            # v3.8: закрепление задач (tasks.is_pinned), библиотека шаблонов и связанные дела
            task_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(tasks)").fetchall()
            }
            if "is_pinned" not in task_cols:
                conn.execute(
                    "ALTER TABLE tasks ADD COLUMN is_pinned INTEGER NOT NULL DEFAULT 0"
                )
            if "deleted_at" not in task_cols:
                conn.execute(
                    "ALTER TABLE tasks ADD COLUMN deleted_at TEXT NOT NULL DEFAULT ''"
                )
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS task_templates (
                    id                INTEGER PRIMARY KEY AUTOINCREMENT,
                    name              TEXT NOT NULL,
                    category          TEXT NOT NULL DEFAULT 'Договорная работа',
                    priority          TEXT NOT NULL DEFAULT 'Средний',
                    description       TEXT NOT NULL DEFAULT '',
                    subtasks_json     TEXT NOT NULL DEFAULT '[]',
                    default_days      INTEGER NOT NULL DEFAULT 0,
                    default_days_mode TEXT NOT NULL DEFAULT 'business',
                    created_at        TEXT NOT NULL,
                    updated_at        TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS task_link_groups (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    title      TEXT NOT NULL DEFAULT '',
                    basis      TEXT NOT NULL DEFAULT '',
                    color_idx  INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS task_group_members (
                    group_id INTEGER NOT NULL,
                    task_id  INTEGER NOT NULL,
                    added_at TEXT NOT NULL,
                    PRIMARY KEY (group_id, task_id),
                    FOREIGN KEY (group_id) REFERENCES task_link_groups(id) ON DELETE CASCADE,
                    FOREIGN KEY (task_id)  REFERENCES tasks(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_tgm_task ON task_group_members(task_id);

                CREATE TABLE IF NOT EXISTS task_links (
                    id            INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id_1     INTEGER NOT NULL,
                    task_id_2     INTEGER NOT NULL,
                    relation_note TEXT NOT NULL DEFAULT '',
                    group_id      INTEGER DEFAULT NULL,
                    created_at    TEXT NOT NULL,
                    UNIQUE (task_id_1, task_id_2),
                    FOREIGN KEY (task_id_1) REFERENCES tasks(id) ON DELETE CASCADE,
                    FOREIGN KEY (task_id_2) REFERENCES tasks(id) ON DELETE CASCADE,
                    FOREIGN KEY (group_id)  REFERENCES task_link_groups(id) ON DELETE SET NULL
                );

                CREATE INDEX IF NOT EXISTS idx_task_links_1 ON task_links(task_id_1);
                CREATE INDEX IF NOT EXISTS idx_task_links_2 ON task_links(task_id_2);
                """
            )
            tlg_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(task_link_groups)").fetchall()
            }
            if "color_idx" not in tlg_cols:
                conn.execute("ALTER TABLE task_link_groups ADD COLUMN color_idx INTEGER NOT NULL DEFAULT 0")
                for _c_idx, _gr in enumerate(
                    conn.execute("SELECT id FROM task_link_groups ORDER BY id ASC").fetchall()
                ):
                    conn.execute(
                        "UPDATE task_link_groups SET color_idx = ? WHERE id = ?",
                        (_c_idx % LINK_GROUP_COLOR_COUNT, int(_gr["id"])),
                    )
            tl_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(task_links)").fetchall()
            }
            if "group_id" not in tl_cols:
                conn.execute("ALTER TABLE task_links ADD COLUMN group_id INTEGER DEFAULT NULL")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_task_links_group ON task_links(group_id)")

            # Однократная автоматическая миграция старых парных связей task_links -> Общие задачи (многие-ко-многим)
            m2m_done = conn.execute(
                "SELECT value FROM settings WHERE key = 'migrated_task_links_to_m2m_v69'"
            ).fetchone()
            if m2m_done is None:
                self._migrate_legacy_task_links_to_groups(conn)
                conn.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES ('migrated_task_links_to_m2m_v69', '1')"
                )

            tpl_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(task_templates)").fetchall()
            }
            if "default_days" not in tpl_cols:
                conn.execute(
                    "ALTER TABLE task_templates ADD COLUMN default_days INTEGER NOT NULL DEFAULT 0"
                )
            if "default_days_mode" not in tpl_cols:
                conn.execute(
                    "ALTER TABLE task_templates ADD COLUMN default_days_mode TEXT NOT NULL DEFAULT 'business'"
                )
            if "updated_at" not in tpl_cols:
                conn.execute(
                    "ALTER TABLE task_templates ADD COLUMN updated_at TEXT NOT NULL DEFAULT ''"
                )

            seeded = conn.execute(
                "SELECT value FROM settings WHERE key = 'default_templates_seeded'"
            ).fetchone()
            if seeded is None:
                tpl_cnt = int(
                    conn.execute("SELECT COUNT(*) FROM task_templates").fetchone()[0]
                )
                if tpl_cnt == 0:
                    ts_now = now_ru_str()
                    for tpl in DEFAULT_LEGAL_TEMPLATES:
                        conn.execute(
                            """
                            INSERT INTO task_templates (name, category, priority, description, subtasks_json, created_at)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (
                                tpl["name"],
                                tpl["category"],
                                tpl["priority"],
                                tpl["description"],
                                json.dumps(tpl["subtasks"], ensure_ascii=False),
                                ts_now,
                            ),
                        )
                conn.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES ('default_templates_seeded', '1')"
                )

            # v5.2: метаданные и полнотекстовый индекс вложений + самостоятельные документы «Библиотеки»
            att_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(attachments)").fetchall()
            }
            for col_name, col_ddl in (
                ("doc_type", "TEXT NOT NULL DEFAULT ''"),
                ("addressee", "TEXT NOT NULL DEFAULT ''"),
                ("doc_number", "TEXT NOT NULL DEFAULT ''"),
                ("doc_date", "TEXT NOT NULL DEFAULT ''"),
                ("summary", "TEXT NOT NULL DEFAULT ''"),
                ("tags", "TEXT NOT NULL DEFAULT ''"),
                ("is_favorite", "INTEGER NOT NULL DEFAULT 0"),
                ("file_size", "INTEGER NOT NULL DEFAULT 0"),
                ("sha256", "TEXT NOT NULL DEFAULT ''"),
                ("content_text", "TEXT NOT NULL DEFAULT ''"),
                ("indexed_mtime", "REAL NOT NULL DEFAULT 0.0"),
                ("indexed_size", "INTEGER NOT NULL DEFAULT -1"),
                ("charter_section", "TEXT NOT NULL DEFAULT ''"),
                ("doc_status", "TEXT NOT NULL DEFAULT ''"),
            ):
                if col_name not in att_cols:
                    conn.execute(f"ALTER TABLE attachments ADD COLUMN {col_name} {col_ddl}")

            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS library_documents (
                    id            INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename      TEXT NOT NULL,
                    rel_path      TEXT NOT NULL,
                    added_at      TEXT NOT NULL,
                    doc_type      TEXT NOT NULL DEFAULT '',
                    addressee     TEXT NOT NULL DEFAULT '',
                    doc_number    TEXT NOT NULL DEFAULT '',
                    doc_date      TEXT NOT NULL DEFAULT '',
                    summary       TEXT NOT NULL DEFAULT '',
                    tags          TEXT NOT NULL DEFAULT '',
                    is_favorite   INTEGER NOT NULL DEFAULT 0,
                    file_size     INTEGER NOT NULL DEFAULT 0,
                    sha256        TEXT NOT NULL DEFAULT '',
                    content_text  TEXT NOT NULL DEFAULT '',
                    indexed_mtime   REAL NOT NULL DEFAULT 0.0,
                    indexed_size    INTEGER NOT NULL DEFAULT -1,
                    updated_at      TEXT NOT NULL DEFAULT '',
                    charter_section TEXT NOT NULL DEFAULT '',
                    doc_status      TEXT NOT NULL DEFAULT ''
                );
                """
            )

            # v5.6: автомиграция полей «Уставного фонда» для существующих таблиц library_documents
            lib_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(library_documents)").fetchall()
            }
            for col_name, col_ddl in (
                ("charter_section", "TEXT NOT NULL DEFAULT ''"),
                ("doc_status", "TEXT NOT NULL DEFAULT ''"),
            ):
                if col_name not in lib_cols:
                    conn.execute(f"ALTER TABLE library_documents ADD COLUMN {col_name} {col_ddl}")

            conn.executescript(
                """
                CREATE INDEX IF NOT EXISTS idx_attach_doc_type ON attachments(doc_type);
                CREATE INDEX IF NOT EXISTS idx_attach_sha256   ON attachments(sha256);
                CREATE INDEX IF NOT EXISTS idx_attach_charter  ON attachments(charter_section);
                CREATE INDEX IF NOT EXISTS idx_libdoc_type     ON library_documents(doc_type);
                CREATE INDEX IF NOT EXISTS idx_libdoc_sha256   ON library_documents(sha256);
                CREATE INDEX IF NOT EXISTS idx_libdoc_charter  ON library_documents(charter_section);
                """
            )

            # v4.3 / v5.2: редактируемые справочники планера (Категории, Статусы, Приоритеты, Контрагенты, Виды документов)
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS directories (
                    id            INTEGER PRIMARY KEY AUTOINCREMENT,
                    dir_type      TEXT NOT NULL,
                    name          TEXT NOT NULL,
                    color_key     TEXT NOT NULL DEFAULT '',
                    position      INTEGER NOT NULL DEFAULT 0,
                    is_system     INTEGER NOT NULL DEFAULT 0,
                    created_at    TEXT NOT NULL,
                    contact_email TEXT NOT NULL DEFAULT '',
                    UNIQUE (dir_type, name)
                );
                CREATE INDEX IF NOT EXISTS idx_directories_type_pos ON directories(dir_type, position, id);
                """
            )
            # v6.0: автомиграция поля contact_email в справочнике «Контрагенты / Объекты»
            dir_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(directories)").fetchall()
            }
            if "contact_email" not in dir_cols:
                conn.execute("ALTER TABLE directories ADD COLUMN contact_email TEXT NOT NULL DEFAULT ''")
            self._ensure_default_directories(conn)

            # v6.0: редактируемые шаблоны текста и заголовка (темы) электронных писем
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS email_templates (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    name        TEXT NOT NULL,
                    subject_tpl TEXT NOT NULL DEFAULT '',
                    body_tpl    TEXT NOT NULL DEFAULT '',
                    position    INTEGER NOT NULL DEFAULT 0,
                    is_default  INTEGER NOT NULL DEFAULT 0,
                    created_at  TEXT NOT NULL,
                    updated_at  TEXT NOT NULL DEFAULT ''
                );
                CREATE INDEX IF NOT EXISTS idx_email_templates_pos ON email_templates(position, id);
                """
            )
            et_seeded = conn.execute(
                "SELECT value FROM settings WHERE key = 'default_email_templates_seeded'"
            ).fetchone()
            if et_seeded is None:
                et_cnt = int(
                    conn.execute("SELECT COUNT(*) FROM email_templates").fetchone()[0]
                )
                if et_cnt == 0:
                    ts_now = now_ru_str()
                    for pos_i, (tpl_name, tpl_body) in enumerate(EMAIL_BODY_TEMPLATES):
                        conn.execute(
                            """
                            INSERT INTO email_templates
                                (name, subject_tpl, body_tpl, position, is_default, created_at, updated_at)
                            VALUES (?, ?, ?, ?, 1, ?, ?)
                            """,
                            (tpl_name, "", tpl_body, pos_i, ts_now, ts_now),
                        )
                conn.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES ('default_email_templates_seeded', '1')"
                )

    # -------------------------------------------------------------------------
    # Настройки приложения (settings)
    # -------------------------------------------------------------------------

    def get_setting(self, key: str, default: str = "") -> str:
        """Возвращает сохраненное значение настройки или default, если ключ не задан."""
        with self._connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )
            row = conn.execute(
                "SELECT value FROM settings WHERE key = ?",
                (key,),
            ).fetchone()
            return str(row["value"]) if row is not None else default

    def set_setting(self, key: str, value: str) -> None:
        """Сохраняет или обновляет значение настройки приложения в локальной БД."""
        with self._connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                (key, str(value)),
            )
        self.checkpoint()

    def checkpoint(self) -> None:
        """Сбрасывает WAL-журнал в основной файл legal_planner.db для гарантированной записи на диск."""
        try:
            with self._connect() as conn:
                conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        except sqlite3.Error:
            pass

    # -------------------------------------------------------------------------
    # Внутреннее обогащение записи задачи вычисляемыми полями
    # -------------------------------------------------------------------------

    @staticmethod
    def _enrich_task_row(row: sqlite3.Row) -> dict[str, Any]:
        """Преобразует строку SQLite в словарь с вычисляемыми полями для UI и отчетов."""
        data = dict(row)
        iso_deadline = data.get("deadline", "") or ""
        days_left = calculate_days_left(iso_deadline)
        status_cf = str(data.get("status") or "").strip().casefold()
        is_completed = status_cf == STATUS_COMPLETED.casefold()
        is_frozen = status_cf == STATUS_FROZEN.casefold()
        is_postponed = status_cf == STATUS_POSTPONED.casefold()
        is_paused = is_frozen or is_postponed

        subtasks_done = int(data.get("subtasks_done") or 0)
        subtasks_total = int(data.get("subtasks_total") or 0)
        attachments_count = int(data.get("attachments_count") or 0)
        logs_count = int(data.get("logs_count") or 0)

        # Вариант S2 (v6.7): у статусов «Заморожена» и «Отложена» дедлайн сохранён, но поставлен на паузу
        # (не горит и не просрочивается); для «Отложена» в дату дедлайна (days_left <= 0) срабатывает мягкое напоминание
        is_overdue = (not is_completed) and (not is_paused) and (days_left is not None) and (days_left < 0)
        is_burning = (not is_completed) and (not is_paused) and (days_left is not None) and (0 <= days_left <= 3)
        is_postponed_due = is_postponed and (days_left is not None) and (days_left <= 0)

        created_iso = extract_date_iso(data.get("created_at", ""))
        data["created_date_iso"] = created_iso
        data["created_date_ru"] = format_iso_to_ru(created_iso)
        data["created_at_sort"] = extract_datetime_sort_key(data.get("created_at", ""))
        updated_raw = data.get("updated_at") or data.get("created_at") or ""
        data["updated_at_sort"] = extract_datetime_sort_key(updated_raw)
        data["updated_at_display"] = format_datetime_short(updated_raw)
        data["updated_date_ru"] = format_iso_to_ru(extract_date_iso(updated_raw))
        data["deadline_ru"] = format_iso_to_ru(iso_deadline)
        data["days_left"] = days_left
        data["is_completed"] = is_completed
        data["is_frozen"] = is_frozen
        data["is_postponed"] = is_postponed
        data["is_paused"] = is_paused
        data["is_postponed_due"] = is_postponed_due
        data["is_overdue"] = is_overdue
        data["is_burning"] = is_burning
        data["subtasks_done"] = subtasks_done
        data["subtasks_total"] = subtasks_total
        data["subtasks_label"] = f"{subtasks_done}/{subtasks_total}" if subtasks_total > 0 else "—"
        data["attachments_count"] = attachments_count
        data["logs_count"] = logs_count
        data["is_pinned"] = bool(data.get("is_pinned") or 0)

        next_sub_iso = str(data.get("next_subtask_deadline") or "").strip()
        next_sub_days = calculate_days_left(next_sub_iso) if next_sub_iso else None
        data["next_subtask_deadline"] = next_sub_iso
        data["next_subtask_deadline_ru"] = format_iso_to_ru(next_sub_iso)
        data["next_subtask_days_left"] = next_sub_days
        data["has_overdue_subtask"] = (
            (not is_completed) and (not is_paused) and (next_sub_days is not None) and (next_sub_days < 0)
        )
        data["has_burning_subtask"] = (
            (not is_completed) and (not is_paused) and (next_sub_days is not None) and (0 <= next_sub_days <= 3)
        )
        return data

    # -------------------------------------------------------------------------
    # CRUD и управление нумерацией (ID) таблицы tasks
    # -------------------------------------------------------------------------

    @staticmethod
    def _sync_tasks_sequence(conn: sqlite3.Connection) -> None:
        """Синхронизирует счетчик sqlite_sequence с фактическим максимальным ID в таблице tasks."""
        has_seq = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'sqlite_sequence'"
        ).fetchone()
        if not has_seq:
            return
        max_row = conn.execute("SELECT COALESCE(MAX(id), 0) AS max_id FROM tasks").fetchone()
        max_id = int(max_row["max_id"]) if max_row else 0
        updated = conn.execute(
            "UPDATE sqlite_sequence SET seq = ? WHERE name = 'tasks'",
            (max_id,),
        )
        if updated.rowcount == 0 and max_id > 0:
            conn.execute(
                "INSERT INTO sqlite_sequence (name, seq) VALUES ('tasks', ?)",
                (max_id,),
            )

    @staticmethod
    def _rewrite_attachment_rel_path(rel_path: str, old_task_id: int, new_task_id: int) -> str:
        """Переписывает относительный путь вложения при смене ID задачи."""
        normalized = rel_path.replace("\\", "/")
        old_prefix = f"{DatabaseManager.ATTACHMENTS_DIRNAME}/task_{old_task_id}/"
        new_prefix = f"{DatabaseManager.ATTACHMENTS_DIRNAME}/task_{new_task_id}/"
        if normalized.startswith(old_prefix):
            return new_prefix + normalized[len(old_prefix):]
        return normalized

    def get_next_free_task_id(self) -> int:
        """
        Возвращает минимальный свободный положительный порядковый номер (ID) задачи (1, 2, 3...),
        чтобы при удалении ошибочной задачи новые задачи не образовывали пробелов.
        """
        with self._connect() as conn:
            rows = conn.execute("SELECT id FROM tasks ORDER BY id ASC").fetchall()
        expected = 1
        for row in rows:
            current = int(row["id"])
            if current == expected:
                expected += 1
            elif current > expected:
                break
        return expected

    def has_id_gaps(self) -> bool:
        """Возвращает True, если в нумерации задач имеются пропуски или номера не начинаются с 1."""
        with self._connect() as conn:
            rows = conn.execute("SELECT id FROM tasks ORDER BY id ASC").fetchall()
        for expected, row in enumerate(rows, start=1):
            if int(row["id"]) != expected:
                return True
        return False

    def create_task(
        self,
        title: str,
        description: str = "",
        category: str = CATEGORIES[0],
        priority: str = PRIORITIES[1],
        status: str = STATUSES[0],
        entity_ref: str = "",
        deadline: str = "",
        add_initial_log: bool = True,
        task_id: Optional[int] = None,
    ) -> int:
        """
        Создает новую задачу и возвращает ее ID.
        Если task_id не указан — автоматически подбирает минимальный свободный номер без пробелов.
        """
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("Наименование задачи не может быть пустым.")

        iso_deadline = parse_date_to_iso(deadline)
        timestamp = now_ru_str()
        updated_ts = now_ru_sec_str()

        if task_id is not None:
            if not isinstance(task_id, int) or task_id <= 0:
                raise ValueError("Порядковый номер (ID) задачи должен быть целым числом больше 0.")
            target_id = task_id
        else:
            target_id = self.get_next_free_task_id()

        with self._connect() as conn:
            occupied = conn.execute(
                "SELECT id, COALESCE(deleted_at, '') AS deleted_at FROM tasks WHERE id = ?",
                (target_id,),
            ).fetchone()
            if occupied is not None:
                if str(occupied["deleted_at"] or "").strip():
                    raise ValueError(
                        f"Задача с номером (ID) #{target_id} находится в «Корзине». "
                        "Восстановите её, очистите корзину или укажите другой номер."
                    )
                raise ValueError(f"Задача с номером (ID) #{target_id} уже существует.")

            conn.execute(
                """
                INSERT INTO tasks (
                    id, title, description, category, priority, status,
                    entity_ref, created_at, deadline, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    target_id,
                    clean_title,
                    description.strip(),
                    category or CATEGORIES[0],
                    priority or PRIORITIES[1],
                    status or STATUSES[0],
                    entity_ref.strip(),
                    timestamp,
                    iso_deadline,
                    updated_ts,
                ),
            )

            if add_initial_log:
                conn.execute(
                    "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                    (target_id, f"Задача создана (статус: «{status or STATUSES[0]}»).", timestamp),
                )
            self._sync_tasks_sequence(conn)
            return target_id

    def update_task(
        self,
        task_id: int,
        title: str,
        description: str = "",
        category: str = CATEGORIES[0],
        priority: str = PRIORITIES[1],
        status: str = STATUSES[0],
        entity_ref: str = "",
        deadline: str = "",
        log_changes: bool = True,
    ) -> bool:
        """Обновляет существующую задачу. При смене статуса или дедлайна пишет запись в журнал."""
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("Наименование задачи не может быть пустым.")

        iso_deadline = parse_date_to_iso(deadline)
        timestamp = now_ru_str()
        updated_ts = now_ru_sec_str()

        clean_entity_ref = format_entity_refs(parse_entity_refs(entity_ref))

        with self._connect() as conn:
            existing = conn.execute(
                "SELECT status, deadline, priority, entity_ref FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
            if existing is None:
                return False

            old_entity_ref = str(existing["entity_ref"] or "").strip()

            conn.execute(
                """
                UPDATE tasks
                SET title = ?,
                    description = ?,
                    category = ?,
                    priority = ?,
                    status = ?,
                    entity_ref = ?,
                    deadline = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    clean_title,
                    description.strip(),
                    category or CATEGORIES[0],
                    priority or PRIORITIES[1],
                    status or STATUSES[0],
                    clean_entity_ref,
                    iso_deadline,
                    updated_ts,
                    task_id,
                ),
            )

            # v5.9: синхронизируем addressee у вложений задачи при изменении контрагентов карточки
            old_tokens = parse_entity_refs(old_entity_ref)
            new_tokens = parse_entity_refs(clean_entity_ref)
            if [t.casefold() for t in old_tokens] != [t.casefold() for t in new_tokens]:
                old_cf_set = {t.casefold() for t in old_tokens}
                att_rows = conn.execute(
                    "SELECT id, COALESCE(addressee, '') AS addressee FROM attachments WHERE task_id = ?",
                    (task_id,),
                ).fetchall()
                for arow in att_rows:
                    att_tokens = parse_entity_refs(str(arow["addressee"] or ""))
                    att_cf_set = {t.casefold() for t in att_tokens}
                    # Обновляем вложение, если адресат был пуст или совпадал/являлся подмножеством прежних контрагентов задачи
                    if (not att_cf_set) or (old_cf_set and att_cf_set.issubset(old_cf_set)):
                        conn.execute(
                            "UPDATE attachments SET addressee = ? WHERE id = ?",
                            (clean_entity_ref, int(arow["id"])),
                        )

            if log_changes:
                change_notes: list[str] = []
                if existing["status"] != status:
                    change_notes.append(f"Статус: «{existing['status']}» -> «{status}»")
                if existing["deadline"] != iso_deadline:
                    old_d = format_iso_to_ru(existing["deadline"]) or "не задан"
                    new_d = format_iso_to_ru(iso_deadline) or "не задан"
                    change_notes.append(f"Дедлайн: {old_d} -> {new_d}")
                if existing["priority"] != priority:
                    change_notes.append(f"Приоритет: «{existing['priority']}» -> «{priority}»")

                if change_notes:
                    conn.execute(
                        "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                        (task_id, "Изменены реквизиты карточки. " + "; ".join(change_notes) + ".", timestamp),
                    )
            return True

    def delete_task(self, task_id: int, permanent: bool = False) -> bool:
        """
        При permanent=False (по умолчанию, v3.9) переносит задачу в «Корзину» (мягкое удаление
        на 30 дней с сохранением этапов, журнала и файлов вложений).
        При permanent=True безвозвратно удаляет задачу, связанные записи и папку attachments/task_<id>/.
        """
        if not permanent:
            del_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with self._connect() as conn:
                cursor = conn.execute(
                    "UPDATE tasks SET deleted_at = ?, is_pinned = 0 WHERE id = ? AND COALESCE(deleted_at, '') = ''",
                    (del_iso, task_id),
                )
                return cursor.rowcount > 0

        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            deleted = cursor.rowcount > 0
            if deleted:
                self._sync_tasks_sequence(conn)

        if deleted:
            task_folder = self.get_task_attachments_dir(task_id, ensure_exists=False)
            if os.path.isdir(task_folder):
                shutil.rmtree(task_folder, ignore_errors=True)
        return deleted

    def _move_attachment_folder(self, old_id: int, new_id: int) -> None:
        """Переносит папку attachments/task_<old_id>/ в attachments/task_<new_id>/."""
        src = self.get_task_attachments_dir(old_id, ensure_exists=False)
        dst = self.get_task_attachments_dir(new_id, ensure_exists=False)
        if not os.path.isdir(src):
            return
        if os.path.exists(dst):
            shutil.copytree(src, dst, dirs_exist_ok=True)
            shutil.rmtree(src, ignore_errors=True)
        else:
            os.rename(src, dst)

    def _swap_attachment_folders(self, id_a: int, id_b: int) -> None:
        """Меняет местами папки вложений двух задач на диске."""
        dir_a = self.get_task_attachments_dir(id_a, ensure_exists=False)
        dir_b = self.get_task_attachments_dir(id_b, ensure_exists=False)
        has_a = os.path.isdir(dir_a)
        has_b = os.path.isdir(dir_b)
        if not has_a and not has_b:
            return

        tmp_dir = os.path.join(self.attachments_dir, f"_tmp_swap_{id_a}_{id_b}")
        if os.path.exists(tmp_dir):
            shutil.rmtree(tmp_dir, ignore_errors=True)

        if has_a:
            os.rename(dir_a, tmp_dir)
        if has_b:
            os.rename(dir_b, dir_a)
        if has_a:
            os.rename(tmp_dir, dir_b)

    def change_task_id(
        self,
        old_id: int,
        new_id: int,
        swap_if_exists: bool = False,
    ) -> int:
        """
        Безопасно меняет порядковый номер (ID) задачи old_id -> new_id с перепривязкой
        всех этапов, записей журнала, записей вложений и папки attachments/task_<id>/.
        При swap_if_exists=True и занятом new_id меняет номера двух задач местами.
        """
        if not isinstance(new_id, int) or new_id <= 0:
            raise ValueError("Порядковый номер (ID) задачи должен быть целым числом больше 0.")
        if old_id == new_id:
            return new_id

        timestamp = now_ru_str()
        updated_ts = now_ru_sec_str()
        conn = sqlite3.connect(self.db_path, timeout=15.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        swapped = False
        try:
            conn.execute("PRAGMA foreign_keys = OFF;")
            conn.execute("BEGIN IMMEDIATE;")

            src_row = conn.execute("SELECT id FROM tasks WHERE id = ?", (old_id,)).fetchone()
            if src_row is None:
                raise ValueError(f"Задача #{old_id} не найдена в базе данных.")

            dst_row = conn.execute(
                "SELECT id, title, COALESCE(deleted_at, '') AS deleted_at FROM tasks WHERE id = ?",
                (new_id,),
            ).fetchone()
            if dst_row is not None and not swap_if_exists:
                if str(dst_row["deleted_at"] or "").strip():
                    raise ValueError(
                        f"Задача с номером (ID) #{new_id} находится в «Корзине». "
                        "Восстановите её, очистите корзину или укажите другой номер."
                    )
                raise ValueError(f"Задача с номером (ID) #{new_id} уже существует.")

            if dst_row is None:
                # Перенос на свободный ID
                conn.execute(
                    "UPDATE tasks SET id = ?, updated_at = ? WHERE id = ?",
                    (new_id, updated_ts, old_id),
                )
                conn.execute("UPDATE subtasks SET task_id = ? WHERE task_id = ?", (new_id, old_id))
                conn.execute("UPDATE logs SET task_id = ? WHERE task_id = ?", (new_id, old_id))
                conn.execute("UPDATE task_group_members SET task_id = ? WHERE task_id = ?", (new_id, old_id))
                conn.execute("UPDATE task_links SET task_id_1 = ? WHERE task_id_1 = ?", (new_id, old_id))
                conn.execute("UPDATE task_links SET task_id_2 = ? WHERE task_id_2 = ?", (new_id, old_id))
                conn.execute("UPDATE task_links SET task_id_1 = task_id_2, task_id_2 = task_id_1 WHERE task_id_1 > task_id_2")

                att_rows = conn.execute(
                    "SELECT id, rel_path FROM attachments WHERE task_id = ?",
                    (old_id,),
                ).fetchall()
                for arow in att_rows:
                    new_rel = self._rewrite_attachment_rel_path(arow["rel_path"], old_id, new_id)
                    conn.execute(
                        "UPDATE attachments SET task_id = ?, rel_path = ? WHERE id = ?",
                        (new_id, new_rel, int(arow["id"])),
                    )

                conn.execute(
                    "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                    (new_id, f"Изменен порядковый номер (ID) задачи: #{old_id} -> #{new_id}.", timestamp),
                )
            else:
                # Обмен номеров двух задач через временный отрицательный ID
                swapped = True
                tmp_id = -(max(old_id, new_id) + 1_000_000)

                att_old = conn.execute(
                    "SELECT id, rel_path FROM attachments WHERE task_id = ?",
                    (old_id,),
                ).fetchall()
                att_new = conn.execute(
                    "SELECT id, rel_path FROM attachments WHERE task_id = ?",
                    (new_id,),
                ).fetchall()

                # Шаг 1: old_id -> tmp_id
                conn.execute("UPDATE tasks SET id = ? WHERE id = ?", (tmp_id, old_id))
                conn.execute("UPDATE subtasks SET task_id = ? WHERE task_id = ?", (tmp_id, old_id))
                conn.execute("UPDATE logs SET task_id = ? WHERE task_id = ?", (tmp_id, old_id))
                conn.execute("UPDATE attachments SET task_id = ? WHERE task_id = ?", (tmp_id, old_id))
                conn.execute("UPDATE task_group_members SET task_id = ? WHERE task_id = ?", (tmp_id, old_id))
                conn.execute("UPDATE task_links SET task_id_1 = ? WHERE task_id_1 = ?", (tmp_id, old_id))
                conn.execute("UPDATE task_links SET task_id_2 = ? WHERE task_id_2 = ?", (tmp_id, old_id))

                # Шаг 2: new_id -> old_id
                conn.execute(
                    "UPDATE tasks SET id = ?, updated_at = ? WHERE id = ?",
                    (old_id, updated_ts, new_id),
                )
                conn.execute("UPDATE subtasks SET task_id = ? WHERE task_id = ?", (old_id, new_id))
                conn.execute("UPDATE logs SET task_id = ? WHERE task_id = ?", (old_id, new_id))
                conn.execute("UPDATE task_group_members SET task_id = ? WHERE task_id = ?", (old_id, new_id))
                conn.execute("UPDATE task_links SET task_id_1 = ? WHERE task_id_1 = ?", (old_id, new_id))
                conn.execute("UPDATE task_links SET task_id_2 = ? WHERE task_id_2 = ?", (old_id, new_id))
                for arow in att_new:
                    rewritten = self._rewrite_attachment_rel_path(arow["rel_path"], new_id, old_id)
                    conn.execute(
                        "UPDATE attachments SET task_id = ?, rel_path = ? WHERE id = ?",
                        (old_id, rewritten, int(arow["id"])),
                    )

                # Шаг 3: tmp_id -> new_id
                conn.execute(
                    "UPDATE tasks SET id = ?, updated_at = ? WHERE id = ?",
                    (new_id, updated_ts, tmp_id),
                )
                conn.execute("UPDATE subtasks SET task_id = ? WHERE task_id = ?", (new_id, tmp_id))
                conn.execute("UPDATE logs SET task_id = ? WHERE task_id = ?", (new_id, tmp_id))
                conn.execute("UPDATE task_group_members SET task_id = ? WHERE task_id = ?", (new_id, tmp_id))
                conn.execute("UPDATE task_links SET task_id_1 = ? WHERE task_id_1 = ?", (new_id, tmp_id))
                conn.execute("UPDATE task_links SET task_id_2 = ? WHERE task_id_2 = ?", (new_id, tmp_id))
                conn.execute("UPDATE task_links SET task_id_1 = task_id_2, task_id_2 = task_id_1 WHERE task_id_1 > task_id_2")
                for arow in att_old:
                    rewritten = self._rewrite_attachment_rel_path(arow["rel_path"], old_id, new_id)
                    conn.execute(
                        "UPDATE attachments SET task_id = ?, rel_path = ? WHERE id = ?",
                        (new_id, rewritten, int(arow["id"])),
                    )

                conn.execute(
                    "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                    (new_id, f"Выполнен обмен порядковых номеров (ID): #{old_id} <-> #{new_id}.", timestamp),
                )
                conn.execute(
                    "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                    (old_id, f"Выполнен обмен порядковых номеров (ID): #{new_id} <-> #{old_id}.", timestamp),
                )

            self._sync_tasks_sequence(conn)
            conn.execute("COMMIT;")
            conn.execute("PRAGMA foreign_keys = ON;")
            fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
            if fk_issues:
                raise RuntimeError(f"Нарушение целостности внешних ключей: {len(fk_issues)}")
        except Exception:
            try:
                conn.execute("ROLLBACK;")
            except sqlite3.Error:
                pass
            raise
        finally:
            conn.close()

        if swapped:
            self._swap_attachment_folders(old_id, new_id)
        else:
            self._move_attachment_folder(old_id, new_id)

        self.checkpoint()
        return new_id

    def renumber_tasks_sequentially(self) -> dict[int, int]:
        """
        Перенумеровывает все задачи по порядку 1..N без пробелов (с сохранением текущего порядка ID).
        Перепривязывает этапы, журнал, вложения и переименовывает папки attachments/task_<id>/.
        Возвращает словарь соответствия {старый_id: новый_id}.
        """
        with self._connect() as conn:
            rows = conn.execute("SELECT id FROM tasks ORDER BY id ASC").fetchall()

        old_ids = [int(r["id"]) for r in rows]
        mapping = {old_id: idx for idx, old_id in enumerate(old_ids, start=1)}
        changed_pairs = [(o, n) for o, n in mapping.items() if o != n]
        if not changed_pairs:
            return mapping

        timestamp = now_ru_str()
        conn = sqlite3.connect(self.db_path, timeout=15.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = OFF;")
            conn.execute("BEGIN IMMEDIATE;")

            att_by_old: dict[int, list[dict[str, Any]]] = {}
            for old_id, _new_id in changed_pairs:
                arows = conn.execute(
                    "SELECT id, rel_path FROM attachments WHERE task_id = ?",
                    (old_id,),
                ).fetchall()
                att_by_old[old_id] = [dict(r) for r in arows]

            # Фаза 1: переносим все изменяемые ID во временный отрицательный диапазон
            for old_id, _new_id in changed_pairs:
                tmp_id = -old_id
                conn.execute("UPDATE tasks SET id = ? WHERE id = ?", (tmp_id, old_id))
                conn.execute("UPDATE subtasks SET task_id = ? WHERE task_id = ?", (tmp_id, old_id))
                conn.execute("UPDATE logs SET task_id = ? WHERE task_id = ?", (tmp_id, old_id))
                conn.execute("UPDATE attachments SET task_id = ? WHERE task_id = ?", (tmp_id, old_id))
                conn.execute("UPDATE task_group_members SET task_id = ? WHERE task_id = ?", (tmp_id, old_id))
                conn.execute("UPDATE task_links SET task_id_1 = ? WHERE task_id_1 = ?", (tmp_id, old_id))
                conn.execute("UPDATE task_links SET task_id_2 = ? WHERE task_id_2 = ?", (tmp_id, old_id))

            # Фаза 2: назначаем итоговые номера 1..N без пробелов (сохраняя реальные даты изменения задач)
            for old_id, new_id in changed_pairs:
                tmp_id = -old_id
                conn.execute(
                    "UPDATE tasks SET id = ? WHERE id = ?",
                    (new_id, tmp_id),
                )
                conn.execute("UPDATE subtasks SET task_id = ? WHERE task_id = ?", (new_id, tmp_id))
                conn.execute("UPDATE logs SET task_id = ? WHERE task_id = ?", (new_id, tmp_id))
                conn.execute("UPDATE task_group_members SET task_id = ? WHERE task_id = ?", (new_id, tmp_id))
                conn.execute("UPDATE task_links SET task_id_1 = ? WHERE task_id_1 = ?", (new_id, tmp_id))
                conn.execute("UPDATE task_links SET task_id_2 = ? WHERE task_id_2 = ?", (new_id, tmp_id))
                for arow in att_by_old[old_id]:
                    rewritten = self._rewrite_attachment_rel_path(arow["rel_path"], old_id, new_id)
                    conn.execute(
                        "UPDATE attachments SET task_id = ?, rel_path = ? WHERE id = ?",
                        (new_id, rewritten, int(arow["id"])),
                    )
                conn.execute(
                    "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                    (new_id, f"Автонумерация без пробелов: ID #{old_id} -> #{new_id}.", timestamp),
                )

            conn.execute("UPDATE task_links SET task_id_1 = task_id_2, task_id_2 = task_id_1 WHERE task_id_1 > task_id_2")
            self._sync_tasks_sequence(conn)
            conn.execute("COMMIT;")
            conn.execute("PRAGMA foreign_keys = ON;")
            fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
            if fk_issues:
                raise RuntimeError(f"Нарушение целостности внешних ключей: {len(fk_issues)}")
        except Exception:
            try:
                conn.execute("ROLLBACK;")
            except sqlite3.Error:
                pass
            raise
        finally:
            conn.close()

        # Двухфазное переименование папок вложений без коллизий
        staged_folders: list[tuple[str, int]] = []
        for old_id, new_id in changed_pairs:
            src = self.get_task_attachments_dir(old_id, ensure_exists=False)
            if os.path.isdir(src):
                tmp_folder = os.path.join(self.attachments_dir, f"_tmp_renum_{old_id}")
                if os.path.exists(tmp_folder):
                    shutil.rmtree(tmp_folder, ignore_errors=True)
                os.rename(src, tmp_folder)
                staged_folders.append((tmp_folder, new_id))

        for tmp_folder, new_id in staged_folders:
            dst = self.get_task_attachments_dir(new_id, ensure_exists=False)
            if os.path.exists(dst):
                shutil.copytree(tmp_folder, dst, dirs_exist_ok=True)
                shutil.rmtree(tmp_folder, ignore_errors=True)
            else:
                os.rename(tmp_folder, dst)

        self.checkpoint()
        return mapping

    def get_task_by_id(self, task_id: int) -> Optional[dict[str, Any]]:
        """Возвращает одну задачу по ID с быстрыми индексными счетчиками этапов, вложений и журнала."""
        query = """
            SELECT
                t.*,
                (SELECT COALESCE(SUM(CASE WHEN is_done = 1 THEN 1 ELSE 0 END), 0)
                   FROM subtasks WHERE task_id = t.id) AS subtasks_done,
                (SELECT COUNT(*) FROM subtasks WHERE task_id = t.id) AS subtasks_total,
                (SELECT MIN(deadline) FROM subtasks WHERE task_id = t.id AND is_done = 0 AND COALESCE(deadline, '') != '') AS next_subtask_deadline,
                (SELECT COUNT(*) FROM attachments WHERE task_id = t.id) AS attachments_count,
                (SELECT COUNT(*) FROM logs WHERE task_id = t.id) AS logs_count
            FROM tasks t
            WHERE t.id = ?
        """
        with self._connect() as conn:
            row = conn.execute(query, (task_id,)).fetchone()
            return self._enrich_task_row(row) if row else None

    # -------------------------------------------------------------------------
    # Фильтрация, поиск и статистика дашборда
    # -------------------------------------------------------------------------

    def get_tasks(
        self,
        search_query: str = "",
        category: str = "",
        status: str = "",
        priority: str = "",
        hide_completed: bool = False,
        dashboard_filter: str = "all",
        created_from: str = "",
        created_to: str = "",
        link_group_id: Optional[int] = None,
    ) -> list[dict[str, Any]]:
        """
        Возвращает список задач с учетом фильтров, живого поиска и быстрого среза дашборда.

        Допустимые значения dashboard_filter:
            - "all"        : без дополнительного среза дашборда
            - "active"     : «Всего» — все незавершённые задачи (status != 'Выполнена')
            - "in_progress": «В работе» (status == 'В работе')
            - "burning"    : «Горит (<= 3 дн.)» (не выполнена, дедлайн от 0 до 3 дней включительно)
            - "overdue"    : «Просрочено» (не выполнена, дедлайн < сегодня)
            - "procedural" : «Процессуальный срок» (не выполнена, критический приоритет)
            - "approval"   : «На согласовании» (status == 'На согласовании')
            - "waiting"    : «Ожидание ответа» (status == 'Ожидание ответа')
            - "frozen"     : «Заморожена» (status == 'Заморожена')
            - "postponed"  : «Отложена» (status == 'Отложена')
            - "completed"  : «Выполнено» (status == 'Выполнена')
        """
        where_clauses: list[str] = ["COALESCE(t.deleted_at, '') = ''"]
        params: list[Any] = []

        if search_query and search_query.strip():
            needle = f"%{_escape_like_pattern(search_query.strip().casefold())}%"
            where_clauses.append(
                """(
                    PY_LOWER(t.title) LIKE ? ESCAPE '\\'
                    OR PY_LOWER(t.description) LIKE ? ESCAPE '\\'
                    OR PY_LOWER(t.entity_ref) LIKE ? ESCAPE '\\'
                    OR PY_LOWER(t.category) LIKE ? ESCAPE '\\'
                    OR CAST(t.id AS TEXT) LIKE ? ESCAPE '\\'
                    OR EXISTS (
                        SELECT 1 FROM subtasks st
                        WHERE st.task_id = t.id
                          AND (PY_LOWER(st.title) LIKE ? ESCAPE '\\' OR PY_LOWER(COALESCE(st.comment, '')) LIKE ? ESCAPE '\\')
                    )
                    OR EXISTS (
                        SELECT 1 FROM task_group_members tgm
                        INNER JOIN task_link_groups tlg ON tlg.id = tgm.group_id
                        WHERE tgm.task_id = t.id
                          AND (
                              PY_LOWER(COALESCE(tlg.title, '')) LIKE ? ESCAPE '\\'
                              OR PY_LOWER(COALESCE(tlg.basis, '')) LIKE ? ESCAPE '\\'
                          )
                    )
                )"""
            )
            params.extend([needle, needle, needle, needle, needle, needle, needle, needle, needle])

        if link_group_id is not None:
            lg_val = int(link_group_id)
            if lg_val == -1:
                where_clauses.append(
                    "NOT EXISTS (SELECT 1 FROM task_group_members tgm WHERE tgm.task_id = t.id)"
                )
            elif lg_val == -2:
                where_clauses.append(
                    "EXISTS (SELECT 1 FROM task_group_members tgm WHERE tgm.task_id = t.id)"
                )
            elif lg_val > 0:
                where_clauses.append(
                    "EXISTS (SELECT 1 FROM task_group_members tgm WHERE tgm.task_id = t.id AND tgm.group_id = ?)"
                )
                params.append(lg_val)

        if category and category != "Все":
            where_clauses.append("t.category = ?")
            params.append(category)

        if status and status != "Все":
            where_clauses.append("t.status = ?")
            params.append(status)

        if priority and priority != "Все":
            where_clauses.append("t.priority = ?")
            params.append(priority)

        if hide_completed and dashboard_filter != "completed":
            where_clauses.append("t.status != ?")
            params.append(STATUS_COMPLETED)

        today_iso = date.today().strftime(DATE_FORMAT_ISO)
        if dashboard_filter == "active":
            where_clauses.append("t.status != ?")
            params.append(STATUS_COMPLETED)
        elif dashboard_filter == "in_progress":
            where_clauses.append("PY_LOWER(COALESCE(t.status, '')) = ?")
            params.append(STATUS_IN_PROGRESS.casefold())
        elif dashboard_filter == "overdue":
            where_clauses.append(
                "PY_LOWER(COALESCE(t.status, '')) NOT IN (?, ?, ?) AND t.deadline != '' AND t.deadline < ?"
            )
            params.extend([STATUS_COMPLETED.casefold(), STATUS_FROZEN.casefold(), STATUS_POSTPONED.casefold(), today_iso])
        elif dashboard_filter == "burning":
            limit_iso = date.fromordinal(date.today().toordinal() + 3).strftime(DATE_FORMAT_ISO)
            where_clauses.append(
                "PY_LOWER(COALESCE(t.status, '')) NOT IN (?, ?, ?) AND t.deadline != '' AND t.deadline >= ? AND t.deadline <= ?"
            )
            params.extend([STATUS_COMPLETED.casefold(), STATUS_FROZEN.casefold(), STATUS_POSTPONED.casefold(), today_iso, limit_iso])
        elif dashboard_filter == "procedural":
            where_clauses.append("t.status != ? AND t.priority = ?")
            params.extend([STATUS_COMPLETED, PRIORITY_PROCEDURAL])
        elif dashboard_filter == "approval":
            where_clauses.append("PY_LOWER(COALESCE(t.status, '')) = ?")
            params.append(STATUS_APPROVAL.casefold())
        elif dashboard_filter == "waiting":
            where_clauses.append("PY_LOWER(COALESCE(t.status, '')) = ?")
            params.append(STATUS_WAITING.casefold())
        elif dashboard_filter == "frozen":
            where_clauses.append("PY_LOWER(COALESCE(t.status, '')) = ?")
            params.append(STATUS_FROZEN.casefold())
        elif dashboard_filter == "postponed":
            where_clauses.append("PY_LOWER(COALESCE(t.status, '')) = ?")
            params.append(STATUS_POSTPONED.casefold())
        elif dashboard_filter == "completed":
            where_clauses.append("t.status = ?")
            params.append(STATUS_COMPLETED)

        if created_from and created_from.strip():
            iso_from = parse_date_to_iso(created_from)
            if iso_from:
                where_clauses.append("PY_DATE_ISO(t.created_at) != '' AND PY_DATE_ISO(t.created_at) >= ?")
                params.append(iso_from)

        if created_to and created_to.strip():
            iso_to = parse_date_to_iso(created_to)
            if iso_to:
                where_clauses.append("PY_DATE_ISO(t.created_at) != '' AND PY_DATE_ISO(t.created_at) <= ?")
                params.append(iso_to)

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        query = f"""
            SELECT
                t.*,
                COALESCE(s.done_cnt, 0)  AS subtasks_done,
                COALESCE(s.total_cnt, 0) AS subtasks_total,
                COALESCE(s.next_sub_dl, '') AS next_subtask_deadline,
                COALESCE(a.att_cnt, 0)   AS attachments_count,
                COALESCE(l.log_cnt, 0)   AS logs_count
            FROM tasks t
            LEFT JOIN (
                SELECT task_id,
                       SUM(CASE WHEN is_done = 1 THEN 1 ELSE 0 END) AS done_cnt,
                       COUNT(*) AS total_cnt,
                       MIN(CASE WHEN is_done = 0 AND COALESCE(deadline, '') != '' THEN deadline END) AS next_sub_dl
                FROM subtasks
                GROUP BY task_id
            ) s ON s.task_id = t.id
            LEFT JOIN (
                SELECT task_id, COUNT(*) AS att_cnt
                FROM attachments
                GROUP BY task_id
            ) a ON a.task_id = t.id
            LEFT JOIN (
                SELECT task_id, COUNT(*) AS log_cnt
                FROM logs
                GROUP BY task_id
            ) l ON l.task_id = t.id
            {where_sql}
            ORDER BY
                COALESCE(t.is_pinned, 0) DESC,
                PY_DATETIME_SORT(COALESCE(NULLIF(t.updated_at, ''), t.created_at)) DESC,
                t.id DESC
        """

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [self._enrich_task_row(row) for row in rows]

    def get_dashboard_stats(self) -> dict[str, int]:
        """Подсчитывает показатели для карточек верхнего дашборда."""
        today_iso = date.today().strftime(DATE_FORMAT_ISO)
        limit_iso = date.fromordinal(date.today().toordinal() + 3).strftime(DATE_FORMAT_ISO)

        query = """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status != ? THEN 1 ELSE 0 END) AS active,
                SUM(CASE WHEN PY_LOWER(COALESCE(status, '')) = ? THEN 1 ELSE 0 END) AS in_progress,
                SUM(CASE WHEN status = ? THEN 1 ELSE 0 END) AS completed,
                SUM(
                    CASE WHEN PY_LOWER(COALESCE(status, '')) NOT IN (?, ?, ?)
                          AND deadline != '' AND deadline >= ? AND deadline <= ?
                         THEN 1 ELSE 0 END
                ) AS burning,
                SUM(
                    CASE WHEN PY_LOWER(COALESCE(status, '')) NOT IN (?, ?, ?)
                          AND deadline != '' AND deadline < ?
                         THEN 1 ELSE 0 END
                ) AS overdue,
                SUM(
                    CASE WHEN status != ? AND priority = ?
                         THEN 1 ELSE 0 END
                ) AS procedural,
                SUM(
                    CASE WHEN PY_LOWER(COALESCE(status, '')) = ?
                         THEN 1 ELSE 0 END
                ) AS approval,
                SUM(
                    CASE WHEN PY_LOWER(COALESCE(status, '')) = ?
                         THEN 1 ELSE 0 END
                ) AS waiting,
                SUM(
                    CASE WHEN PY_LOWER(COALESCE(status, '')) = ?
                         THEN 1 ELSE 0 END
                ) AS frozen,
                SUM(
                    CASE WHEN PY_LOWER(COALESCE(status, '')) = ?
                         THEN 1 ELSE 0 END
                ) AS postponed
            FROM tasks
            WHERE COALESCE(deleted_at, '') = ''
        """
        params = (
            STATUS_COMPLETED,
            STATUS_IN_PROGRESS.casefold(),
            STATUS_COMPLETED,
            STATUS_COMPLETED.casefold(),
            STATUS_FROZEN.casefold(),
            STATUS_POSTPONED.casefold(),
            today_iso,
            limit_iso,
            STATUS_COMPLETED.casefold(),
            STATUS_FROZEN.casefold(),
            STATUS_POSTPONED.casefold(),
            today_iso,
            STATUS_COMPLETED,
            PRIORITY_PROCEDURAL,
            STATUS_APPROVAL.casefold(),
            STATUS_WAITING.casefold(),
            STATUS_FROZEN.casefold(),
            STATUS_POSTPONED.casefold(),
        )

        with self._connect() as conn:
            row = conn.execute(query, params).fetchone()
            return {
                "total": int(row["total"] or 0),
                "active": int(row["active"] or 0),
                "in_progress": int(row["in_progress"] or 0),
                "completed": int(row["completed"] or 0),
                "burning": int(row["burning"] or 0),
                "overdue": int(row["overdue"] or 0),
                "procedural": int(row["procedural"] or 0),
                "approval": int(row["approval"] or 0),
                "waiting": int(row["waiting"] or 0),
                "frozen": int(row["frozen"] or 0),
                "postponed": int(row["postponed"] or 0),
            }

    def get_calendar_events(
        self,
        year: int,
        month: int,
        include_completed: bool = False,
    ) -> dict[str, list[dict[str, Any]]]:
        """
        Возвращает события календаря за указанный месяц (дедлайны задач и промежуточных этапов),
        сгруппированные по ISO-дате ГГГГ-ММ-ДД.
        """
        month_prefix = f"{int(year):04d}-{int(month):02d}-"
        events: dict[str, list[dict[str, Any]]] = {}

        with self._connect() as conn:
            task_where = "COALESCE(t.deleted_at, '') = '' AND t.deadline LIKE ?"
            task_params: list[Any] = [month_prefix + "%"]
            if not include_completed:
                task_where += " AND t.status != ?"
                task_params.append(STATUS_COMPLETED)

            t_rows = conn.execute(
                f"""
                SELECT t.id, t.title, COALESCE(t.description, '') AS description,
                       t.category, t.priority, t.status, t.entity_ref, t.deadline
                FROM tasks t
                WHERE {task_where}
                ORDER BY t.deadline ASC, t.id ASC
                """,
                task_params,
            ).fetchall()

            for row in t_rows:
                iso_d = str(row["deadline"] or "").strip()
                if not iso_d:
                    continue
                st_cf = str(row["status"] or "").strip().casefold()
                is_comp = st_cf == STATUS_COMPLETED.casefold()
                is_frz = st_cf == STATUS_FROZEN.casefold()
                is_post = st_cf == STATUS_POSTPONED.casefold()
                is_psd = is_frz or is_post
                d_left = calculate_days_left(iso_d)
                events.setdefault(iso_d, []).append(
                    {
                        "kind": "task",
                        "task_id": int(row["id"]),
                        "title": row["title"],
                        "task_title": row["title"],
                        "description": " ".join(strip_rich_markup(row["description"] or "").split()),
                        "category": row["category"],
                        "priority": row["priority"],
                        "status": row["status"],
                        "entity_ref": row["entity_ref"] or "",
                        "deadline": iso_d,
                        "deadline_ru": format_iso_to_ru(iso_d),
                        "days_left": d_left,
                        "is_completed": is_comp,
                        "is_frozen": is_frz,
                        "is_postponed": is_post,
                        "is_paused": is_psd,
                        "is_postponed_due": is_post and (d_left is not None) and (d_left <= 0),
                        "is_overdue": (not is_comp) and (not is_psd) and (d_left is not None) and (d_left < 0),
                        "is_burning": (not is_comp) and (not is_psd) and (d_left is not None) and (0 <= d_left <= 3),
                    }
                )

            sub_where = "COALESCE(t.deleted_at, '') = '' AND COALESCE(s.deadline, '') LIKE ?"
            sub_params: list[Any] = [month_prefix + "%"]
            if not include_completed:
                sub_where += " AND s.is_done = 0 AND t.status != ?"
                sub_params.append(STATUS_COMPLETED)

            s_rows = conn.execute(
                f"""
                SELECT s.id AS subtask_id, s.task_id, s.title AS subtask_title,
                       COALESCE(s.comment, '') AS comment,
                       s.is_done, s.deadline, t.title AS task_title, t.status AS task_status,
                       t.priority, t.category, t.entity_ref
                FROM subtasks s
                INNER JOIN tasks t ON t.id = s.task_id
                WHERE {sub_where}
                ORDER BY s.deadline ASC, s.task_id ASC, s.position ASC
                """,
                sub_params,
            ).fetchall()

            for row in s_rows:
                iso_d = str(row["deadline"] or "").strip()
                if not iso_d:
                    continue
                ts_cf = str(row["task_status"] or "").strip().casefold()
                is_comp = bool(row["is_done"]) or (ts_cf == STATUS_COMPLETED.casefold())
                is_frz = ts_cf == STATUS_FROZEN.casefold()
                is_post = ts_cf == STATUS_POSTPONED.casefold()
                is_psd = is_frz or is_post
                d_left = calculate_days_left(iso_d)
                events.setdefault(iso_d, []).append(
                    {
                        "kind": "subtask",
                        "subtask_id": int(row["subtask_id"]),
                        "task_id": int(row["task_id"]),
                        "title": strip_rich_markup(row["subtask_title"]).replace("\n", " ").strip(),
                        "task_title": row["task_title"],
                        "description": " ".join(strip_rich_markup(row["comment"] or "").split()),
                        "category": row["category"],
                        "priority": row["priority"],
                        "status": (
                            "Выполнен"
                            if row["is_done"]
                            else ("Этап заморожен" if is_frz else ("Этап отложен" if is_post else "Этап в работе"))
                        ),
                        "entity_ref": row["entity_ref"] or "",
                        "deadline": iso_d,
                        "deadline_ru": format_iso_to_ru(iso_d),
                        "days_left": d_left,
                        "is_completed": is_comp,
                        "is_frozen": is_frz,
                        "is_postponed": is_post,
                        "is_paused": is_psd,
                        "is_postponed_due": is_post and (not row["is_done"]) and (d_left is not None) and (d_left <= 0),
                        "is_overdue": (not is_comp) and (not is_psd) and (d_left is not None) and (d_left < 0),
                        "is_burning": (not is_comp) and (not is_psd) and (d_left is not None) and (0 <= d_left <= 3),
                    }
                )

        return events

    def get_morning_briefing_data(self) -> dict[str, Any]:
        """
        Собирает данные для «Утреннего брифинга» юрисконсульта:
          - overdue_tasks: просроченные активные задачи;
          - burning_tasks: активные задачи со сроком <= 3 дней;
          - urgent_subtasks: просроченные и горящие (<= 3 дн.) промежуточные этапы;
          - waiting_tasks: задачи в статусе «Ожидание ответа» с подсчетом дней ожидания.
        """
        active_tasks = self.get_tasks(hide_completed=True)
        overdue_tasks = sorted(
            [t for t in active_tasks if t.get("is_overdue")],
            key=lambda x: (x.get("days_left") or 0, x["id"]),
        )
        burning_tasks = sorted(
            [t for t in active_tasks if t.get("is_burning")],
            key=lambda x: (x.get("days_left") or 0, x["id"]),
        )

        today_d = date.today()
        waiting_tasks: list[dict[str, Any]] = []
        for t in active_tasks:
            if str(t.get("status") or "").strip().casefold() == STATUS_WAITING.casefold():
                upd_iso = extract_date_iso(t.get("updated_at") or t.get("created_at") or "")
                wait_days = 0
                if upd_iso:
                    try:
                        wait_days = max(0, (today_d - datetime.strptime(upd_iso, DATE_FORMAT_ISO).date()).days)
                    except ValueError:
                        wait_days = 0
                item_copy = dict(t)
                item_copy["waiting_days"] = wait_days
                waiting_tasks.append(item_copy)
        waiting_tasks.sort(key=lambda x: (-x["waiting_days"], x["id"]))

        postponed_due_tasks = sorted(
            [t for t in active_tasks if t.get("is_postponed_due")],
            key=lambda x: (x.get("days_left") or 0, x["id"]),
        )

        limit_iso = date.fromordinal(today_d.toordinal() + 3).strftime(DATE_FORMAT_ISO)
        urgent_subtasks: list[dict[str, Any]] = []
        with self._connect() as conn:
            s_rows = conn.execute(
                """
                SELECT s.id AS subtask_id, s.task_id, s.title AS subtask_title,
                       s.deadline, COALESCE(s.comment, '') AS comment,
                       t.title AS task_title, t.priority
                FROM subtasks s
                INNER JOIN tasks t ON t.id = s.task_id
                WHERE s.is_done = 0
                  AND COALESCE(t.deleted_at, '') = ''
                  AND PY_LOWER(COALESCE(t.status, '')) NOT IN (?, ?, ?)
                  AND COALESCE(s.deadline, '') != ''
                  AND s.deadline <= ?
                ORDER BY s.deadline ASC, s.task_id ASC, s.position ASC
                """,
                (STATUS_COMPLETED.casefold(), STATUS_FROZEN.casefold(), STATUS_POSTPONED.casefold(), limit_iso),
            ).fetchall()
            for r in s_rows:
                iso_d = str(r["deadline"] or "").strip()
                d_left = calculate_days_left(iso_d)
                urgent_subtasks.append(
                    {
                        "subtask_id": int(r["subtask_id"]),
                        "task_id": int(r["task_id"]),
                        "title": strip_rich_markup(r["subtask_title"]).replace("\n", " ").strip(),
                        "task_title": r["task_title"],
                        "priority": r["priority"],
                        "deadline": iso_d,
                        "deadline_ru": format_iso_to_ru(iso_d),
                        "days_left": d_left,
                        "is_overdue": (d_left is not None) and (d_left < 0),
                        "is_burning": (d_left is not None) and (0 <= d_left <= 3),
                    }
                )

        total_attention = len(overdue_tasks) + len(burning_tasks) + len(urgent_subtasks) + len(postponed_due_tasks)
        return {
            "generated_at": now_ru_str(),
            "overdue_tasks": overdue_tasks,
            "burning_tasks": burning_tasks,
            "urgent_subtasks": urgent_subtasks,
            "waiting_tasks": waiting_tasks,
            "postponed_due_tasks": postponed_due_tasks,
            "total_attention": total_attention,
        }

    # -------------------------------------------------------------------------
    # Промежуточные этапы (subtasks)
    # -------------------------------------------------------------------------

    def get_subtasks(self, task_id: int) -> list[dict[str, Any]]:
        """Возвращает список этапов задачи в порядке следования (с комментарием и промежуточным дедлайном)."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, task_id, title, is_done, position,
                       COALESCE(comment, '') AS comment,
                       COALESCE(deadline, '') AS deadline
                FROM subtasks
                WHERE task_id = ?
                ORDER BY position ASC, id ASC
                """,
                (task_id,),
            ).fetchall()
            result: list[dict[str, Any]] = []
            for row in rows:
                d = dict(row)
                iso_dl = str(d.get("deadline") or "").strip()
                days_l = calculate_days_left(iso_dl) if iso_dl else None
                is_done_s = bool(d.get("is_done"))
                d["deadline"] = iso_dl
                d["deadline_ru"] = format_iso_to_ru(iso_dl)
                d["days_left"] = days_l
                d["is_overdue"] = (not is_done_s) and (days_l is not None) and (days_l < 0)
                d["is_burning"] = (not is_done_s) and (days_l is not None) and (0 <= days_l <= 3)
                result.append(d)
            return result

    @staticmethod
    def _normalize_subtask_positions(conn: sqlite3.Connection, task_id: int) -> list[int]:
        """Выстраивает сквозные позиции 0..N-1 для всех этапов задачи и возвращает их ID по порядку."""
        rows = conn.execute(
            """
            SELECT id
            FROM subtasks
            WHERE task_id = ?
            ORDER BY position ASC, id ASC
            """,
            (task_id,),
        ).fetchall()
        ordered_ids = [int(r["id"]) for r in rows]
        for pos, sid in enumerate(ordered_ids):
            conn.execute("UPDATE subtasks SET position = ? WHERE id = ?", (pos, sid))
        return ordered_ids

    def add_subtask(
        self,
        task_id: int,
        title: str,
        insert_index: Optional[int] = None,
        comment: str = "",
        deadline: str = "",
    ) -> int:
        """
        Добавляет новый этап задачи и возвращает его ID.
        При insert_index=None добавляет в конец списка; при указании 0-базового индекса
        вставляет этап в нужную позицию со сдвигом последующих этапов.
        """
        clean_title = title.strip()
        if not strip_rich_markup(clean_title).strip():
            raise ValueError("Текст этапа не может быть пустым.")
        clean_comment = (comment or "").strip()
        iso_deadline = parse_date_to_iso(deadline) if (deadline or "").strip() else ""

        with self._connect() as conn:
            ordered_ids = self._normalize_subtask_positions(conn, task_id)
            next_pos = len(ordered_ids)
            cursor = conn.execute(
                """
                INSERT INTO subtasks (task_id, title, is_done, position, comment, deadline)
                VALUES (?, ?, 0, ?, ?, ?)
                """,
                (task_id, clean_title, next_pos, clean_comment, iso_deadline),
            )
            new_subtask_id = int(cursor.lastrowid)

            if insert_index is not None:
                clamped = max(0, min(len(ordered_ids), int(insert_index)))
                ordered_ids.insert(clamped, new_subtask_id)
                for pos, sid in enumerate(ordered_ids):
                    conn.execute("UPDATE subtasks SET position = ? WHERE id = ?", (pos, sid))

            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )
            return new_subtask_id

    def move_subtask_to_position(self, subtask_id: int, target_index: int) -> Optional[int]:
        """
        Перемещает этап на указанную 0-базовую позицию target_index (0 — первый этап, 1 — второй и т. д.),
        автоматически сдвигая остальные этапы. Возвращает task_id, если порядок изменился, иначе None.
        """
        with self._connect() as conn:
            row = conn.execute(
                "SELECT task_id FROM subtasks WHERE id = ?",
                (subtask_id,),
            ).fetchone()
            if row is None:
                return None

            task_id = int(row["task_id"])
            ordered_ids = self._normalize_subtask_positions(conn, task_id)
            if subtask_id not in ordered_ids or len(ordered_ids) < 2:
                return None

            current_idx = ordered_ids.index(subtask_id)
            clamped_target = max(0, min(len(ordered_ids) - 1, int(target_index)))
            if current_idx == clamped_target:
                return None

            moved = ordered_ids.pop(current_idx)
            ordered_ids.insert(clamped_target, moved)

            for pos, sid in enumerate(ordered_ids):
                conn.execute("UPDATE subtasks SET position = ? WHERE id = ?", (pos, sid))

            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )
            return task_id

    def move_subtask(self, subtask_id: int, direction: int) -> Optional[int]:
        """
        Сдвигает этап на 1 позицию вверх (direction < 0) или вниз (direction > 0).
        Возвращает task_id, если перемещение выполнено, иначе None.
        """
        if direction == 0:
            return None
        step = -1 if direction < 0 else 1

        with self._connect() as conn:
            row = conn.execute(
                "SELECT task_id FROM subtasks WHERE id = ?",
                (subtask_id,),
            ).fetchone()
            if row is None:
                return None
            task_id = int(row["task_id"])
            ordered_ids = self._normalize_subtask_positions(conn, task_id)
            if subtask_id not in ordered_ids:
                return None
            current_idx = ordered_ids.index(subtask_id)
            target_idx = current_idx + step
            if target_idx < 0 or target_idx >= len(ordered_ids):
                return None

        return self.move_subtask_to_position(subtask_id, target_idx)

    def update_subtask(
        self,
        subtask_id: int,
        title: str,
        comment: Optional[str] = None,
        deadline: Optional[str] = None,
    ) -> Optional[int]:
        """Обновляет текст, комментарий и опционально промежуточный дедлайн этапа. Возвращает task_id."""
        clean_title = title.strip()
        if not strip_rich_markup(clean_title).strip():
            raise ValueError("Текст этапа не может быть пустым.")
        iso_dl: Optional[str] = None
        if deadline is not None:
            iso_dl = parse_date_to_iso(deadline) if deadline.strip() else ""

        with self._connect() as conn:
            row = conn.execute(
                "SELECT task_id FROM subtasks WHERE id = ?",
                (subtask_id,),
            ).fetchone()
            if row is None:
                return None
            task_id = int(row["task_id"])
            sets = ["title = ?"]
            params_u: list[Any] = [clean_title]
            if comment is not None:
                sets.append("comment = ?")
                params_u.append(comment.strip())
            if iso_dl is not None:
                sets.append("deadline = ?")
                params_u.append(iso_dl)
            params_u.append(subtask_id)
            conn.execute(
                f"UPDATE subtasks SET {', '.join(sets)} WHERE id = ?",
                params_u,
            )
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )
            return task_id

    def update_subtask_deadline(self, subtask_id: int, deadline: str) -> Optional[int]:
        """Сохраняет или очищает промежуточный дедлайн этапа. Возвращает task_id."""
        iso_dl = parse_date_to_iso(deadline) if (deadline or "").strip() else ""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT task_id FROM subtasks WHERE id = ?",
                (subtask_id,),
            ).fetchone()
            if row is None:
                return None
            task_id = int(row["task_id"])
            conn.execute(
                "UPDATE subtasks SET deadline = ? WHERE id = ?",
                (iso_dl, subtask_id),
            )
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )
            return task_id

    def update_subtask_comment(self, subtask_id: int, comment: str) -> Optional[int]:
        """Сохраняет или очищает пользовательский комментарий к выполнению этапа. Возвращает task_id."""
        clean_comment = (comment or "").strip()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT task_id FROM subtasks WHERE id = ?",
                (subtask_id,),
            ).fetchone()
            if row is None:
                return None
            task_id = int(row["task_id"])
            conn.execute(
                "UPDATE subtasks SET comment = ? WHERE id = ?",
                (clean_comment, subtask_id),
            )
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )
            return task_id

    def toggle_subtask(self, subtask_id: int, is_done: bool) -> Optional[int]:
        """Переключает статус выполнения этапа. Возвращает task_id затронутой задачи."""
        flag = 1 if is_done else 0
        with self._connect() as conn:
            row = conn.execute(
                "SELECT task_id FROM subtasks WHERE id = ?",
                (subtask_id,),
            ).fetchone()
            if row is None:
                return None
            task_id = int(row["task_id"])
            conn.execute(
                "UPDATE subtasks SET is_done = ? WHERE id = ?",
                (flag, subtask_id),
            )
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )
            return task_id

    def delete_subtask(self, subtask_id: int) -> Optional[int]:
        """Удаляет этап и выравнивает порядковые позиции оставшихся этапов. Возвращает task_id."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT task_id FROM subtasks WHERE id = ?",
                (subtask_id,),
            ).fetchone()
            if row is None:
                return None
            task_id = int(row["task_id"])
            conn.execute("DELETE FROM subtasks WHERE id = ?", (subtask_id,))
            self._normalize_subtask_positions(conn, task_id)
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )
            return task_id

    def get_subtasks_progress(self, task_id: int) -> tuple[int, int]:
        """Возвращает кортеж (выполнено, всего) для указанной задачи."""
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN is_done = 1 THEN 1 ELSE 0 END), 0) AS done_cnt,
                    COUNT(*) AS total_cnt
                FROM subtasks
                WHERE task_id = ?
                """,
                (task_id,),
            ).fetchone()
            return int(row["done_cnt"]), int(row["total_cnt"])

    # -------------------------------------------------------------------------
    # v3.9: «Корзина» (мягкое удаление на 30 дней), Глобальный поиск (Ctrl+K) и Защита PIN/паролем
    # -------------------------------------------------------------------------

    def get_trash_tasks(self) -> list[dict[str, Any]]:
        """Возвращает задачи в корзине (от недавно удалённых к старым) с остатком дней до автоочистки."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    t.*,
                    (SELECT COUNT(*) FROM subtasks WHERE task_id = t.id) AS subtasks_total,
                    (SELECT COUNT(*) FROM attachments WHERE task_id = t.id) AS attachments_count,
                    (SELECT COUNT(*) FROM logs WHERE task_id = t.id) AS logs_count
                FROM tasks t
                WHERE COALESCE(t.deleted_at, '') != ''
                ORDER BY t.deleted_at DESC, t.id DESC
                """
            ).fetchall()

        now_dt = datetime.now()
        out: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            del_raw = str(d.get("deleted_at") or "").strip()
            days_left = TRASH_RETENTION_DAYS
            del_ru = del_raw
            try:
                del_dt = datetime.strptime(del_raw, "%Y-%m-%d %H:%M:%S")
                del_ru = del_dt.strftime(DATETIME_FORMAT_RU)
                elapsed = max(0, (now_dt - del_dt).days)
                days_left = max(0, TRASH_RETENTION_DAYS - elapsed)
            except ValueError:
                pass
            d["deleted_at_ru"] = del_ru
            d["days_until_purge"] = days_left
            out.append(d)
        return out

    def get_trash_count(self) -> int:
        """Возвращает количество задач в корзине."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM tasks WHERE COALESCE(deleted_at, '') != ''"
            ).fetchone()
            return int(row["cnt"]) if row else 0

    def restore_task_from_trash(self, task_id: int) -> bool:
        """Восстанавливает задачу из корзины со всеми этапами, журналом и файлами вложений."""
        ts = now_ru_str()
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE tasks SET deleted_at = '', updated_at = ? WHERE id = ? AND COALESCE(deleted_at, '') != ''",
                (now_ru_sec_str(), task_id),
            )
            if cur.rowcount > 0:
                conn.execute(
                    "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                    (task_id, "Задача восстановлена из корзины.", ts),
                )
                return True
            return False

    def empty_trash(self) -> int:
        """Безвозвратно очищает всю корзину вместе с папками вложений удалённых задач."""
        trashed = self.get_trash_tasks()
        removed = 0
        for item in trashed:
            if self.delete_task(int(item["id"]), permanent=True):
                removed += 1
        return removed

    def purge_expired_trash(self, retention_days: int = TRASH_RETENTION_DAYS) -> int:
        """Автоматически удаляет из корзины задачи, находящиеся там дольше retention_days дней."""
        cutoff = (datetime.now() - timedelta(days=max(1, int(retention_days)))).strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id FROM tasks WHERE COALESCE(deleted_at, '') != '' AND deleted_at < ?",
                (cutoff,),
            ).fetchall()
        removed = 0
        for r in rows:
            if self.delete_task(int(r["id"]), permanent=True):
                removed += 1
        return removed

    @staticmethod
    def _make_search_snippet(text: str, needle_low: str, max_len: int = 120) -> str:
        clean = " ".join(strip_rich_markup(text).split())
        if len(clean) <= max_len:
            return clean
        pos = clean.casefold().find(needle_low)
        if pos < 0:
            return clean[: max_len - 1].rstrip() + "…"
        start = max(0, pos - 32)
        end = min(len(clean), start + max_len)
        prefix = "…" if start > 0 else ""
        suffix = "…" if end < len(clean) else ""
        return prefix + clean[start:end].strip() + suffix

    def global_search(self, query: str, limit: int = 80) -> list[dict[str, Any]]:
        """
        Глобальный поиск по всему содержимому планера (Ctrl+K):
          - Карточки задач (ID, наименование, контрагент/дело, описание, категория);
          - Промежуточные этапы (текст и комментарий этапа);
          - Записи журнала хода работы;
          - Имена прикреплённых файлов.
        """
        q = (query or "").strip()
        if not q:
            return []
        needle_low = q.casefold()
        like_pat = f"%{_escape_like_pattern(needle_low)}%"
        results: list[dict[str, Any]] = []

        with self._connect() as conn:
            t_rows = conn.execute(
                """
                SELECT id, title, description, entity_ref, category, status, deadline
                FROM tasks
                WHERE COALESCE(deleted_at, '') = ''
                  AND (
                      PY_LOWER(title) LIKE ? ESCAPE '\\'
                      OR PY_LOWER(description) LIKE ? ESCAPE '\\'
                      OR PY_LOWER(entity_ref) LIKE ? ESCAPE '\\'
                      OR PY_LOWER(category) LIKE ? ESCAPE '\\'
                      OR CAST(id AS TEXT) LIKE ? ESCAPE '\\'
                  )
                ORDER BY id DESC
                LIMIT ?
                """,
                (like_pat, like_pat, like_pat, like_pat, like_pat, limit),
            ).fetchall()
            for r in t_rows:
                matched_src = r["title"]
                if needle_low in _py_lower(r["entity_ref"]):
                    matched_src = f"Контрагент/Дело: {r['entity_ref']}"
                elif needle_low in _py_lower(r["description"]):
                    matched_src = self._make_search_snippet(r["description"], needle_low)
                results.append(
                    {
                        "kind": "card",
                        "kind_label": "📋 Карточка",
                        "task_id": int(r["id"]),
                        "task_title": r["title"],
                        "status": r["status"],
                        "snippet": matched_src,
                        "target_tab": "Карточка",
                    }
                )

            s_rows = conn.execute(
                """
                SELECT s.task_id, s.title AS sub_title, COALESCE(s.comment, '') AS sub_comment,
                       t.title AS task_title, t.status
                FROM subtasks s
                INNER JOIN tasks t ON t.id = s.task_id
                WHERE COALESCE(t.deleted_at, '') = ''
                  AND (PY_LOWER(s.title) LIKE ? ESCAPE '\\' OR PY_LOWER(COALESCE(s.comment, '')) LIKE ? ESCAPE '\\')
                ORDER BY s.task_id DESC, s.position ASC
                LIMIT ?
                """,
                (like_pat, like_pat, limit),
            ).fetchall()
            for r in s_rows:
                if needle_low in _py_lower(r["sub_comment"]):
                    snip = "Комментарий: " + self._make_search_snippet(r["sub_comment"], needle_low)
                else:
                    snip = self._make_search_snippet(r["sub_title"], needle_low)
                results.append(
                    {
                        "kind": "subtask",
                        "kind_label": "☑ Этап",
                        "task_id": int(r["task_id"]),
                        "task_title": r["task_title"],
                        "status": r["status"],
                        "snippet": snip,
                        "target_tab": "Этапы",
                    }
                )

            l_rows = conn.execute(
                """
                SELECT l.task_id, l.note, l.created_at, t.title AS task_title, t.status
                FROM logs l
                INNER JOIN tasks t ON t.id = l.task_id
                WHERE COALESCE(t.deleted_at, '') = ''
                  AND (PY_LOWER(l.note) LIKE ? ESCAPE '\\' OR PY_LOWER(l.created_at) LIKE ? ESCAPE '\\')
                ORDER BY l.id DESC
                LIMIT ?
                """,
                (like_pat, like_pat, limit),
            ).fetchall()
            for r in l_rows:
                results.append(
                    {
                        "kind": "log",
                        "kind_label": "🕒 Журнал",
                        "task_id": int(r["task_id"]),
                        "task_title": r["task_title"],
                        "status": r["status"],
                        "snippet": f"[{r['created_at']}] {self._make_search_snippet(r['note'], needle_low)}",
                        "target_tab": "Ход работы",
                    }
                )

            a_rows = conn.execute(
                """
                SELECT a.task_id, a.filename, a.added_at,
                       COALESCE(a.doc_type, '') AS doc_type,
                       COALESCE(a.addressee, '') AS addressee,
                       COALESCE(a.summary, '') AS summary,
                       COALESCE(a.tags, '') AS tags,
                       COALESCE(a.content_text, '') AS content_text,
                       t.title AS task_title, t.status
                FROM attachments a
                INNER JOIN tasks t ON t.id = a.task_id
                WHERE COALESCE(t.deleted_at, '') = ''
                  AND (
                      PY_LOWER(a.filename) LIKE ? ESCAPE '\\'
                      OR PY_LOWER(COALESCE(a.doc_type, '')) LIKE ? ESCAPE '\\'
                      OR PY_LOWER(COALESCE(a.addressee, '')) LIKE ? ESCAPE '\\'
                      OR PY_LOWER(COALESCE(a.summary, '')) LIKE ? ESCAPE '\\'
                      OR PY_LOWER(COALESCE(a.tags, '')) LIKE ? ESCAPE '\\'
                      OR PY_LOWER(COALESCE(a.content_text, '')) LIKE ? ESCAPE '\\'
                  )
                ORDER BY a.id DESC
                LIMIT ?
                """,
                (like_pat, like_pat, like_pat, like_pat, like_pat, like_pat, limit),
            ).fetchall()
            for r in a_rows:
                if needle_low in _py_lower(r["filename"]):
                    snip = f"{r['filename']} (добавлен {r['added_at']})"
                elif needle_low in _py_lower(r["content_text"]):
                    snip = f"{r['filename']} • {self._make_search_snippet(r['content_text'], needle_low)}"
                else:
                    snip = f"{r['filename']} ({r['doc_type'] or 'Документ'})"
                results.append(
                    {
                        "kind": "doc",
                        "kind_label": "📎 Документ",
                        "task_id": int(r["task_id"]),
                        "task_title": r["task_title"],
                        "status": r["status"],
                        "snippet": snip,
                        "target_tab": "Документы",
                    }
                )

            lg_rows = conn.execute(
                """
                SELECT DISTINCT
                    t.id AS task_id, t.title AS task_title, t.status,
                    COALESCE(g.title, '') AS grp_title,
                    COALESCE(g.basis, '') AS grp_basis
                FROM task_group_members m
                INNER JOIN task_link_groups g ON g.id = m.group_id
                INNER JOIN tasks t ON t.id = m.task_id
                WHERE COALESCE(t.deleted_at, '') = ''
                  AND (
                      PY_LOWER(COALESCE(g.title, '')) LIKE ? ESCAPE '\\'
                      OR PY_LOWER(COALESCE(g.basis, '')) LIKE ? ESCAPE '\\'
                  )
                ORDER BY t.id DESC
                LIMIT ?
                """,
                (like_pat, like_pat, limit),
            ).fetchall()
            seen_lg_tids: set[int] = set()
            for r in lg_rows:
                tid_lg = int(r["task_id"])
                if tid_lg in seen_lg_tids:
                    continue
                seen_lg_tids.add(tid_lg)
                parts_sn = []
                if (r["grp_title"] or "").strip():
                    parts_sn.append(f"Общая задача: «{r['grp_title'].strip()}»")
                if (r["grp_basis"] or "").strip():
                    parts_sn.append(r["grp_basis"].strip())
                results.append(
                    {
                        "kind": "link_group",
                        "kind_label": "🔗 Общая задача",
                        "task_id": tid_lg,
                        "task_title": r["task_title"],
                        "status": r["status"],
                        "snippet": " • ".join(parts_sn) or r["task_title"],
                        "target_tab": "Карточка",
                    }
                )

        return results[:limit]

    @staticmethod
    def _hash_app_secret(secret: str, salt_hex: str) -> str:
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            secret.encode("utf-8"),
            bytes.fromhex(salt_hex),
            120_000,
        )
        return dk.hex()

    def has_app_lock_secret(self) -> bool:
        """Возвращает True, если в базе сохранён PIN-код или пароль (даже если запрос при входе сейчас выключен)."""
        salt_hex = self.get_setting("app_lock_salt", "").strip()
        hash_hex = self.get_setting("app_lock_hash", "").strip()
        return bool(salt_hex and hash_hex)

    def is_app_lock_enabled(self) -> bool:
        """Возвращает True, если при запуске программы требуется ввод PIN-кода / пароля."""
        enabled = self.get_setting("app_lock_enabled", "0").strip() == "1"
        return enabled and self.has_app_lock_secret()

    def get_app_lock_hint(self) -> str:
        return self.get_setting("app_lock_hint", "").strip()

    def set_app_lock(self, pin_or_password: str, hint: str = "", enable: bool = True) -> None:
        """Сохраняет новый PIN-код / пароль (PBKDF2-HMAC-SHA256) и при enable=True включает запрос при входе."""
        clean_secret = (pin_or_password or "").strip()
        if len(clean_secret) < 4:
            raise ValueError("PIN-код или пароль должен содержать не менее 4 символов.")
        salt_hex = secrets.token_hex(16)
        hash_hex = self._hash_app_secret(clean_secret, salt_hex)
        self.set_setting("app_lock_salt", salt_hex)
        self.set_setting("app_lock_hash", hash_hex)
        self.set_setting("app_lock_hint", (hint or "").strip())
        self.set_setting("app_lock_enabled", "1" if enable else "0")

    def set_app_lock_enabled(self, enabled: bool) -> bool:
        """
        Включает или отключает запрос PIN-кода / пароля при входе в программу.
        При enabled=False активируется свободный вход без ввода PIN (сохранённый PIN остаётся в базе
        на случай повторного включения в 1 клик). При enabled=True требует наличия сохранённого PIN.
        """
        if enabled:
            if not self.has_app_lock_secret():
                raise ValueError("Сначала задайте PIN-код или пароль (от 4 символов).")
            self.set_setting("app_lock_enabled", "1")
            return True
        self.set_setting("app_lock_enabled", "0")
        return False

    def clear_app_lock(self) -> None:
        """Полностью удаляет установленный PIN-код / пароль и включает свободный вход без PIN."""
        self.set_setting("app_lock_enabled", "0")
        self.set_setting("app_lock_hash", "")
        self.set_setting("app_lock_salt", "")
        self.set_setting("app_lock_hint", "")

    def verify_stored_app_secret(self, pin_or_password: str) -> bool:
        """Проверяет введённый PIN / пароль по сохранённому хэшу независимо от флага app_lock_enabled."""
        salt_hex = self.get_setting("app_lock_salt", "").strip()
        expected = self.get_setting("app_lock_hash", "").strip()
        if not salt_hex or not expected:
            return True
        try:
            actual = self._hash_app_secret((pin_or_password or "").strip(), salt_hex)
            return hmac.compare_digest(actual, expected)
        except ValueError:
            return False

    def verify_app_lock(self, pin_or_password: str) -> bool:
        if not self.is_app_lock_enabled():
            return True
        return self.verify_stored_app_secret(pin_or_password)

    def disable_app_lock(
        self,
        current_pin_or_password: Optional[str] = None,
        clear_secret: bool = True,
    ) -> bool:
        """
        Отключает защиту входа по PIN-коду / паролю (включает свободный вход).
        Если передан current_pin_or_password — предварительно проверяет его; если None — отключает напрямую.
        """
        if current_pin_or_password is not None and not self.verify_app_lock(current_pin_or_password):
            return False
        if clear_secret:
            self.clear_app_lock()
        else:
            self.set_app_lock_enabled(False)
        return True

    # -------------------------------------------------------------------------
    # Закрепление дел (📌), клонирование, библиотека шаблонов и связанные дела (v3.8)
    # -------------------------------------------------------------------------

    def toggle_task_pin(self, task_id: int) -> Optional[bool]:
        """Переключает флаг закрепления задачи наверху реестра (is_pinned). Возвращает новое состояние."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT COALESCE(is_pinned, 0) AS is_pinned FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
            if row is None:
                return None
            new_val = 0 if int(row["is_pinned"]) else 1
            conn.execute(
                "UPDATE tasks SET is_pinned = ? WHERE id = ?",
                (new_val, task_id),
            )
            return bool(new_val)

    def duplicate_task(
        self,
        source_task_id: int,
        copy_subtasks: bool = True,
        reset_subtasks_done: bool = True,
        clear_deadline: bool = False,
        new_title: Optional[str] = None,
    ) -> int:
        """
        Создаёт копию существующей задачи (с опциональным переносом этапов и сбросом статусов).
        Возвращает ID созданной копии.
        """
        src = self.get_task_by_id(source_task_id)
        if src is None:
            raise ValueError(f"Задача #{source_task_id} не найдена.")

        title_val = (new_title or "").strip() or f"{src['title']} (копия)"
        deadline_val = "" if clear_deadline else (src.get("deadline_ru") or "")
        new_id = self.create_task(
            title=title_val,
            description=src.get("description") or "",
            category=src.get("category") or CATEGORIES[0],
            priority=src.get("priority") or PRIORITIES[1],
            status=STATUSES[0],
            entity_ref=src.get("entity_ref") or "",
            deadline=deadline_val,
            add_initial_log=False,
        )

        timestamp = now_ru_str()
        copied_subs = 0
        if copy_subtasks:
            src_subs = self.get_subtasks(source_task_id)
            with self._connect() as conn:
                for idx, sub in enumerate(src_subs):
                    done_flag = 0 if reset_subtasks_done else (1 if sub.get("is_done") else 0)
                    sub_dl = "" if clear_deadline else (sub.get("deadline") or "")
                    conn.execute(
                        """
                        INSERT INTO subtasks (task_id, title, is_done, position, comment, deadline)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (new_id, sub["title"], done_flag, idx, sub.get("comment") or "", sub_dl),
                    )
                    copied_subs += 1

        with self._connect() as conn:
            note = f"Задача создана дублированием из #{source_task_id}"
            if copy_subtasks and copied_subs > 0:
                note += f" (перенесено этапов: {copied_subs})"
            note += "."
            conn.execute(
                "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                (new_id, note, timestamp),
            )
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), new_id),
            )
        return new_id

    @staticmethod
    def _normalize_template_subtasks(raw_items: Any) -> list[dict[str, Any]]:
        """
        Приводит список этапов шаблона к единому структурированному формату:
          [{"title": str, "offset_days": int, "days_mode": "business"|"calendar", "comment": str}, ...]
        Полностью обратно совместим со строковым форматом v3.8–v4.0 (["Этап 1", "Этап 2"]).
        """
        if not isinstance(raw_items, list):
            return []
        result: list[dict[str, Any]] = []
        for item in raw_items:
            if isinstance(item, dict):
                title = str(item.get("title") or "").strip()
                if not strip_rich_markup(title).strip():
                    continue
                try:
                    offset = max(0, int(item.get("offset_days") or 0))
                except (TypeError, ValueError):
                    offset = 0
                mode = str(item.get("days_mode") or "business").strip().lower()
                if mode not in ("business", "calendar"):
                    mode = "business"
                comment = str(item.get("comment") or "").strip()
                result.append(
                    {
                        "title": title,
                        "offset_days": offset,
                        "days_mode": mode,
                        "comment": comment,
                    }
                )
            else:
                title = str(item or "").strip()
                if not strip_rich_markup(title).strip():
                    continue
                result.append(
                    {
                        "title": title,
                        "offset_days": 0,
                        "days_mode": "business",
                        "comment": "",
                    }
                )
        return result

    @staticmethod
    def _calc_relative_deadline_iso(
        offset_days: int,
        days_mode: str = "business",
        base_date: Optional[date] = None,
    ) -> str:
        """Вычисляет ISO-дату смещения (+N рабочих дней РФ или +N календарных дней)."""
        n = max(0, int(offset_days or 0))
        if n <= 0:
            return ""
        start = base_date if base_date is not None else date.today()
        if str(days_mode or "business").strip().lower() == "calendar":
            target = start + timedelta(days=n)
        else:
            target = add_business_days_ru(start, n)
        return target.strftime(DATE_FORMAT_ISO)

    def _hydrate_template_row(self, row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        try:
            parsed = json.loads(d.get("subtasks_json") or "[]")
        except (ValueError, TypeError):
            parsed = []
        detailed = self._normalize_template_subtasks(parsed)
        d["subtasks_detailed"] = detailed
        d["subtasks"] = [x["title"] for x in detailed]
        try:
            d["default_days"] = max(0, int(d.get("default_days") or 0))
        except (TypeError, ValueError):
            d["default_days"] = 0
        mode = str(d.get("default_days_mode") or "business").strip().lower()
        d["default_days_mode"] = mode if mode in ("business", "calendar") else "business"
        d["updated_at"] = str(d.get("updated_at") or d.get("created_at") or "")
        return d

    def get_templates(
        self,
        search_query: str = "",
        category: str = "",
    ) -> list[dict[str, Any]]:
        """Возвращает список шаблонов задач (с фильтрацией по тексту и категории) и структурированными этапами."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, name, category, priority, description, subtasks_json,
                       COALESCE(default_days, 0) AS default_days,
                       COALESCE(default_days_mode, 'business') AS default_days_mode,
                       created_at,
                       COALESCE(updated_at, '') AS updated_at
                FROM task_templates
                ORDER BY id ASC
                """
            ).fetchall()

        q = (search_query or "").strip().casefold()
        cat_filter = (category or "").strip()
        out: list[dict[str, Any]] = []
        for row in rows:
            d = self._hydrate_template_row(row)
            if cat_filter and cat_filter != "Все" and d["category"] != cat_filter:
                continue
            if q:
                hay = " ".join(
                    [
                        d["name"],
                        d["category"],
                        d["priority"],
                        strip_rich_markup(d.get("description") or ""),
                        " ".join(strip_rich_markup(s["title"]) for s in d["subtasks_detailed"]),
                    ]
                ).casefold()
                if q not in hay:
                    continue
            out.append(d)
        return out

    def get_template_by_id(self, template_id: int) -> Optional[dict[str, Any]]:
        """Возвращает один шаблон задачи по ID."""
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, name, category, priority, description, subtasks_json,
                       COALESCE(default_days, 0) AS default_days,
                       COALESCE(default_days_mode, 'business') AS default_days_mode,
                       created_at,
                       COALESCE(updated_at, '') AS updated_at
                FROM task_templates
                WHERE id = ?
                """,
                (template_id,),
            ).fetchone()
        return self._hydrate_template_row(row) if row is not None else None

    def create_template(
        self,
        name: str,
        category: str = CATEGORIES[0],
        priority: str = PRIORITIES[1],
        description: str = "",
        subtasks: Optional[list[Any]] = None,
        default_days: int = 0,
        default_days_mode: str = "business",
    ) -> int:
        """Создаёт новый шаблон задачи в библиотеке и возвращает его ID."""
        clean_name = (name or "").strip()
        if not clean_name:
            raise ValueError("Название шаблона не может быть пустым.")
        detailed_subs = self._normalize_template_subtasks(subtasks or [])
        clean_days = max(0, int(default_days or 0))
        clean_mode = "calendar" if str(default_days_mode).strip().lower() == "calendar" else "business"
        ts = now_ru_str()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO task_templates (
                    name, category, priority, description, subtasks_json,
                    default_days, default_days_mode, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    clean_name,
                    category or CATEGORIES[0],
                    priority or PRIORITIES[1],
                    (description or "").strip(),
                    json.dumps(detailed_subs, ensure_ascii=False),
                    clean_days,
                    clean_mode,
                    ts,
                    ts,
                ),
            )
            return int(cur.lastrowid)

    def update_template(
        self,
        template_id: int,
        name: str,
        category: str = CATEGORIES[0],
        priority: str = PRIORITIES[1],
        description: str = "",
        subtasks: Optional[list[Any]] = None,
        default_days: int = 0,
        default_days_mode: str = "business",
    ) -> bool:
        """Обновляет существующий шаблон (реквизиты, срок по умолчанию, описание и чек-лист этапов)."""
        clean_name = (name or "").strip()
        if not clean_name:
            raise ValueError("Название шаблона не может быть пустым.")
        detailed_subs = self._normalize_template_subtasks(subtasks or [])
        clean_days = max(0, int(default_days or 0))
        clean_mode = "calendar" if str(default_days_mode).strip().lower() == "calendar" else "business"
        with self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE task_templates
                SET name = ?,
                    category = ?,
                    priority = ?,
                    description = ?,
                    subtasks_json = ?,
                    default_days = ?,
                    default_days_mode = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    clean_name,
                    category or CATEGORIES[0],
                    priority or PRIORITIES[1],
                    (description or "").strip(),
                    json.dumps(detailed_subs, ensure_ascii=False),
                    clean_days,
                    clean_mode,
                    now_ru_str(),
                    int(template_id),
                ),
            )
            return cur.rowcount > 0

    def duplicate_template(
        self,
        template_id: int,
        new_name: Optional[str] = None,
    ) -> int:
        """Создаёт точную копию шаблона (включая все этапы, сроки и форматирование) и возвращает новый ID."""
        src = self.get_template_by_id(template_id)
        if src is None:
            raise ValueError(f"Шаблон #{template_id} не найден.")
        copy_name = (new_name or "").strip() or f"{src['name']} (копия)"
        return self.create_template(
            name=copy_name,
            category=src["category"],
            priority=src["priority"],
            description=src.get("description") or "",
            subtasks=src.get("subtasks_detailed") or [],
            default_days=int(src.get("default_days") or 0),
            default_days_mode=str(src.get("default_days_mode") or "business"),
        )

    def delete_template(self, template_id: int) -> bool:
        """Удаляет шаблон задачи из библиотеки."""
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM task_templates WHERE id = ?", (template_id,))
            return cur.rowcount > 0

    def save_task_as_template(self, task_id: int, template_name: str) -> int:
        """
        Сохраняет существующую задачу вместе со всеми её этапами и комментариями этапов как новый шаблон.
        Если у задачи и этапов заданы дедлайны — рассчитывает примерные относительные сроки в рабочих днях РФ.
        """
        task = self.get_task_by_id(task_id)
        if task is None:
            raise ValueError(f"Задача #{task_id} не найдена.")

        base_d = date.today()
        created_iso = extract_date_iso(task.get("created_at") or "")
        if created_iso:
            try:
                base_d = datetime.strptime(created_iso, DATE_FORMAT_ISO).date()
            except ValueError:
                base_d = date.today()

        default_days = 0
        t_dl_iso = (task.get("deadline") or "").strip()
        if t_dl_iso:
            try:
                t_dl = datetime.strptime(t_dl_iso, DATE_FORMAT_ISO).date()
                if t_dl > base_d:
                    default_days = max(0, count_business_days_ru(base_d, t_dl))
            except ValueError:
                pass

        subs = self.get_subtasks(task_id)
        detailed: list[dict[str, Any]] = []
        for s in subs:
            if not strip_rich_markup(s["title"]).strip():
                continue
            off = 0
            s_dl_iso = (s.get("deadline") or "").strip()
            if s_dl_iso:
                try:
                    s_dl = datetime.strptime(s_dl_iso, DATE_FORMAT_ISO).date()
                    if s_dl > base_d:
                        off = max(0, count_business_days_ru(base_d, s_dl))
                except ValueError:
                    pass
            detailed.append(
                {
                    "title": s["title"],
                    "offset_days": off,
                    "days_mode": "business",
                    "comment": (s.get("comment") or "").strip(),
                }
            )

        return self.create_template(
            name=template_name,
            category=task["category"],
            priority=task["priority"],
            description=task.get("description") or "",
            subtasks=detailed,
            default_days=default_days,
            default_days_mode="business",
        )

    def create_task_from_template(
        self,
        template_id: int,
        custom_title: str = "",
        entity_ref: str = "",
        deadline: str = "",
        auto_calc_deadlines: bool = True,
        base_date: Optional[date] = None,
    ) -> int:
        """
        Создаёт новую задачу и её готовый чек-лист этапов по выбранному шаблону.
        Если дедлайн задачи не указан вручную, а у шаблона задан срок по умолчанию — рассчитывает его автоматически.
        При auto_calc_deadlines=True также рассчитывает промежуточные сроки этапов по календарю РФ.
        """
        tpl = self.get_template_by_id(template_id)
        if tpl is None:
            raise ValueError("Выбранный шаблон не найден.")

        ref_date = base_date if base_date is not None else date.today()
        eff_deadline = (deadline or "").strip()
        if not eff_deadline and auto_calc_deadlines and int(tpl.get("default_days") or 0) > 0:
            iso_dl = self._calc_relative_deadline_iso(
                int(tpl["default_days"]),
                str(tpl.get("default_days_mode") or "business"),
                base_date=ref_date,
            )
            eff_deadline = format_iso_to_ru(iso_dl)

        detailed_subs = tpl.get("subtasks_detailed") or []
        title_final = (custom_title or "").strip() or str(tpl["name"])
        new_id = self.create_task(
            title=title_final,
            description=tpl.get("description") or "",
            category=tpl.get("category") or CATEGORIES[0],
            priority=tpl.get("priority") or PRIORITIES[1],
            status=STATUSES[0],
            entity_ref=entity_ref.strip(),
            deadline=eff_deadline,
            add_initial_log=False,
        )
        ts = now_ru_str()
        with self._connect() as conn:
            for pos, st in enumerate(detailed_subs):
                clean_st = str(st.get("title") or "").strip()
                if not clean_st:
                    continue
                sub_dl_iso = ""
                if auto_calc_deadlines and int(st.get("offset_days") or 0) > 0:
                    sub_dl_iso = self._calc_relative_deadline_iso(
                        int(st["offset_days"]),
                        str(st.get("days_mode") or "business"),
                        base_date=ref_date,
                    )
                conn.execute(
                    "INSERT INTO subtasks (task_id, title, is_done, position, comment, deadline) VALUES (?, ?, 0, ?, ?, ?)",
                    (new_id, clean_st, pos, str(st.get("comment") or "").strip(), sub_dl_iso),
                )
            conn.execute(
                "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                (new_id, f"Задача создана по шаблону «{tpl['name']}» (этапов: {len(detailed_subs)}).", ts),
            )
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), new_id),
            )
        return new_id

    def apply_template_to_task(
        self,
        template_id: int,
        task_id: int,
        append_description: bool = False,
        auto_calc_deadlines: bool = True,
        base_date: Optional[date] = None,
    ) -> int:
        """
        Добавляет этапы выбранного шаблона в уже существующую задачу (в конец списка этапов).
        Возвращает количество добавленных этапов.
        """
        tpl = self.get_template_by_id(template_id)
        if tpl is None:
            raise ValueError("Выбранный шаблон не найден.")
        task = self.get_task_by_id(task_id)
        if task is None:
            raise ValueError(f"Задача #{task_id} не найдена.")

        ref_date = base_date if base_date is not None else date.today()
        detailed_subs = tpl.get("subtasks_detailed") or []
        added = 0
        ts = now_ru_str()
        with self._connect() as conn:
            ordered = self._normalize_subtask_positions(conn, task_id)
            next_pos = len(ordered)
            for st in detailed_subs:
                clean_st = str(st.get("title") or "").strip()
                if not clean_st:
                    continue
                sub_dl_iso = ""
                if auto_calc_deadlines and int(st.get("offset_days") or 0) > 0:
                    sub_dl_iso = self._calc_relative_deadline_iso(
                        int(st["offset_days"]),
                        str(st.get("days_mode") or "business"),
                        base_date=ref_date,
                    )
                conn.execute(
                    "INSERT INTO subtasks (task_id, title, is_done, position, comment, deadline) VALUES (?, ?, 0, ?, ?, ?)",
                    (task_id, clean_st, next_pos, str(st.get("comment") or "").strip(), sub_dl_iso),
                )
                next_pos += 1
                added += 1

            if append_description and (tpl.get("description") or "").strip():
                old_desc = (task.get("description") or "").strip()
                tpl_desc = str(tpl["description"]).strip()
                merged_desc = f"{old_desc}\n\n{tpl_desc}" if old_desc else tpl_desc
                conn.execute(
                    "UPDATE tasks SET description = ? WHERE id = ?",
                    (merged_desc, task_id),
                )

            conn.execute(
                "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                (task_id, f"Применён шаблон «{tpl['name']}»: добавлено этапов — {added}.", ts),
            )
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )
        return added

    def export_templates_to_json(
        self,
        output_path: str,
        template_ids: Optional[list[int]] = None,
    ) -> dict[str, Any]:
        """Экспортирует библиотеку шаблонов (или выбранные шаблоны) в переносной .json файл."""
        all_tpls = self.get_templates()
        if template_ids is not None:
            id_set = {int(x) for x in template_ids}
            all_tpls = [t for t in all_tpls if int(t["id"]) in id_set]

        payload = {
            "format": "legal_planner_templates_v1",
            "app_version": APP_VERSION,
            "exported_at": now_ru_str(),
            "templates": [
                {
                    "name": t["name"],
                    "category": t["category"],
                    "priority": t["priority"],
                    "description": t.get("description") or "",
                    "default_days": int(t.get("default_days") or 0),
                    "default_days_mode": t.get("default_days_mode") or "business",
                    "subtasks": t.get("subtasks_detailed") or [],
                }
                for t in all_tpls
            ],
        }
        abs_out = os.path.abspath(output_path)
        os.makedirs(os.path.dirname(abs_out), exist_ok=True)
        with open(abs_out, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return {"path": abs_out, "count": len(all_tpls)}

    def import_templates_from_json(self, json_path: str) -> dict[str, Any]:
        """Импортирует шаблоны из .json файла (при совпадении имени автоматически добавляет суффикс)."""
        if not json_path or not os.path.isfile(json_path):
            raise FileNotFoundError(f"Файл не найден: {json_path}")
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        items = data.get("templates") if isinstance(data, dict) else (data if isinstance(data, list) else None)
        if not isinstance(items, list) or not items:
            raise ValueError("Файл не содержит корректного списка шаблонов LegalPlanner.")

        existing_names = {t["name"].strip().casefold() for t in self.get_templates()}
        imported_ids: list[int] = []
        for raw in items:
            if not isinstance(raw, dict):
                continue
            base_name = str(raw.get("name") or "").strip()
            if not base_name:
                continue
            final_name = base_name
            suffix = 2
            while final_name.casefold() in existing_names:
                final_name = f"{base_name} ({suffix})"
                suffix += 1
            existing_names.add(final_name.casefold())

            live_cats = self.get_directory_names("category")
            live_prios = self.get_directory_names("priority")
            default_cat = live_cats[0] if live_cats else CATEGORIES[0]
            default_prio = PRIORITIES[1] if PRIORITIES[1] in live_prios else (live_prios[0] if live_prios else PRIORITIES[1])

            cat = " ".join(str(raw.get("category") or "").split()).strip()
            if not cat:
                cat = default_cat
            elif cat.casefold() not in {c.casefold() for c in live_cats} and cat.casefold() != "все":
                try:
                    self.add_directory_item("category", cat)
                except ValueError:
                    pass

            prio = " ".join(str(raw.get("priority") or "").split()).strip()
            if not prio:
                prio = default_prio
            elif prio.casefold() not in {p.casefold() for p in live_prios} and prio.casefold() != "все":
                try:
                    self.add_directory_item("priority", prio)
                except ValueError:
                    pass
            try:
                safe_def_days = max(0, int(raw.get("default_days") or 0))
            except (TypeError, ValueError):
                safe_def_days = 0
            tid = self.create_template(
                name=final_name,
                category=cat,
                priority=prio,
                description=str(raw.get("description") or ""),
                subtasks=raw.get("subtasks") or [],
                default_days=safe_def_days,
                default_days_mode=str(raw.get("default_days_mode") or "business"),
            )
            imported_ids.append(tid)

        return {"imported_count": len(imported_ids), "imported_ids": imported_ids}

    def restore_default_templates(self) -> int:
        """Добавляет отсутствующие встроенные юридические шаблоны без удаления пользовательских."""
        existing = {t["name"].strip().casefold() for t in self.get_templates()}
        added = 0
        for tpl in DEFAULT_LEGAL_TEMPLATES:
            if tpl["name"].strip().casefold() not in existing:
                self.create_template(
                    name=tpl["name"],
                    category=tpl["category"],
                    priority=tpl["priority"],
                    description=tpl["description"],
                    subtasks=tpl["subtasks"],
                )
                added += 1
        return added

    # -------------------------------------------------------------------------
    # Управление справочниками планера (Категории, Статусы, Приоритеты, Контрагенты) — v4.3
    # -------------------------------------------------------------------------

    @staticmethod
    def _ensure_default_directories(conn: sqlite3.Connection) -> None:
        """
        Инициализирует и синхронизирует справочники планера:
          - Базовые категории, статусы и приоритеты (при первом запуске);
          - Любые нестандартные значения, уже имеющиеся в задачах или шаблонах;
          - Уникальные непустые контрагенты/объекты из существующих задач (при первой инициализации).
        """
        ts_now = now_ru_str()
        dir_seeded = conn.execute(
            "SELECT value FROM settings WHERE key = 'directories_seeded'"
        ).fetchone()
        doc_types_seeded = conn.execute(
            "SELECT value FROM settings WHERE key = 'doc_types_seeded'"
        ).fetchone()

        defaults_by_type: dict[str, tuple[str, ...]] = {
            "category": CATEGORIES,
            "status": STATUSES,
            "priority": PRIORITIES,
            "doc_type": DOC_TYPES,
        }

        for dtype, base_items in defaults_by_type.items():
            existing_rows = conn.execute(
                "SELECT id, name, position FROM directories WHERE dir_type = ? ORDER BY position ASC, id ASC",
                (dtype,),
            ).fetchall()
            existing_cf = {str(r["name"]).strip().casefold() for r in existing_rows}
            next_pos = len(existing_rows)
            protected = SYSTEM_PROTECTED_DIRECTORIES.get(dtype, frozenset())
            color_defaults = DEFAULT_DIRECTORY_COLORS.get(dtype, {})

            need_seed = (
                (doc_types_seeded is None or len(existing_rows) == 0)
                if dtype == "doc_type"
                else (dir_seeded is None or len(existing_rows) == 0)
            )
            if need_seed:
                for item_name in base_items:
                    if item_name.casefold() not in existing_cf:
                        conn.execute(
                            """
                            INSERT OR IGNORE INTO directories (dir_type, name, color_key, position, is_system, created_at)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (
                                dtype,
                                item_name,
                                color_defaults.get(item_name, "blue"),
                                next_pos,
                                1 if item_name in protected else 0,
                                ts_now,
                            ),
                        )
                        existing_cf.add(item_name.casefold())
                        next_pos += 1
            else:
                for sys_name in protected:
                    if sys_name.casefold() not in existing_cf:
                        conn.execute(
                            """
                            INSERT OR IGNORE INTO directories (dir_type, name, color_key, position, is_system, created_at)
                            VALUES (?, ?, ?, ?, 1, ?)
                            """,
                            (
                                dtype,
                                sys_name,
                                color_defaults.get(sys_name, "blue"),
                                next_pos,
                                ts_now,
                            ),
                        )
                        existing_cf.add(sys_name.casefold())
                        next_pos += 1

            db_values: list[str] = []
            if dtype == "doc_type":
                for tbl_n in ("attachments", "library_documents"):
                    for (val,) in conn.execute(
                        f"SELECT DISTINCT doc_type FROM {tbl_n} WHERE COALESCE(doc_type, '') != ''"
                    ).fetchall():
                        db_values.append(str(val).strip())
            else:
                for (val,) in conn.execute(f"SELECT DISTINCT {dtype} FROM tasks WHERE COALESCE({dtype}, '') != ''").fetchall():
                    db_values.append(str(val).strip())
                if dtype in ("category", "priority"):
                    for (val,) in conn.execute(
                        f"SELECT DISTINCT {dtype} FROM task_templates WHERE COALESCE({dtype}, '') != ''"
                    ).fetchall():
                        db_values.append(str(val).strip())

            for v in db_values:
                if v and v.casefold() not in existing_cf:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO directories (dir_type, name, color_key, position, is_system, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            dtype,
                            v,
                            color_defaults.get(v, "teal"),
                            next_pos,
                            1 if v in protected else 0,
                            ts_now,
                        ),
                    )
                    existing_cf.add(v.casefold())
                    next_pos += 1

        if dir_seeded is None:
            cp_rows = conn.execute(
                "SELECT name FROM directories WHERE dir_type = 'counterparty'"
            ).fetchall()
            cp_cf = {str(r["name"]).strip().casefold() for r in cp_rows}
            cp_pos = len(cp_rows)
            for (ent,) in conn.execute(
                "SELECT DISTINCT entity_ref FROM tasks WHERE COALESCE(TRIM(entity_ref), '') != '' ORDER BY id ASC"
            ).fetchall():
                for clean_ent in parse_entity_refs(str(ent)):
                    if clean_ent and clean_ent.casefold() not in cp_cf:
                        conn.execute(
                            """
                            INSERT OR IGNORE INTO directories (dir_type, name, color_key, position, is_system, created_at)
                            VALUES ('counterparty', ?, 'teal', ?, 0, ?)
                            """,
                            (clean_ent, cp_pos, ts_now),
                        )
                        cp_cf.add(clean_ent.casefold())
                        cp_pos += 1

            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('directories_seeded', '1')"
            )
        if doc_types_seeded is None:
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('doc_types_seeded', '1')"
            )

    @staticmethod
    def _validate_directory_type(dir_type: str) -> str:
        dt = (dir_type or "").strip().lower()
        if dt not in DIRECTORY_TYPES:
            raise ValueError(f"Неизвестный тип справочника: {dir_type}")
        return dt

    @staticmethod
    def _normalize_directory_positions(conn: sqlite3.Connection, dir_type: str) -> list[int]:
        rows = conn.execute(
            "SELECT id FROM directories WHERE dir_type = ? ORDER BY position ASC, id ASC",
            (dir_type,),
        ).fetchall()
        ids = [int(r["id"]) for r in rows]
        for pos, did in enumerate(ids):
            conn.execute("UPDATE directories SET position = ? WHERE id = ?", (pos, did))
        return ids

    def get_directory_items(self, dir_type: str, search_query: str = "") -> list[dict[str, Any]]:
        """Возвращает упорядоченный список записей справочника с подсчётом использования в задачах и шаблонах."""
        dt = self._validate_directory_type(dir_type)
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, dir_type, name, color_key, position, is_system, created_at,
                       COALESCE(contact_email, '') AS contact_email
                FROM directories
                WHERE dir_type = ?
                ORDER BY position ASC, id ASC
                """,
                (dt,),
            ).fetchall()

            tasks_counts: dict[str, int] = {}
            trash_counts: dict[str, int] = {}
            tpl_counts: dict[str, int] = {}
            if dt == "doc_type":
                for r in conn.execute(
                    """
                    SELECT a.doc_type AS k,
                           SUM(CASE WHEN COALESCE(t.deleted_at, '') = '' THEN 1 ELSE 0 END) AS active_c,
                           SUM(CASE WHEN COALESCE(t.deleted_at, '') != '' THEN 1 ELSE 0 END) AS trash_c
                    FROM attachments a
                    INNER JOIN tasks t ON t.id = a.task_id
                    WHERE COALESCE(a.doc_type, '') != ''
                    GROUP BY a.doc_type
                    """
                ).fetchall():
                    key_s = str(r["k"])
                    tasks_counts[key_s] = int(r["active_c"] or 0)
                    trash_counts[key_s] = int(r["trash_c"] or 0)
                for r in conn.execute(
                    "SELECT doc_type AS k, COUNT(*) AS c FROM library_documents WHERE COALESCE(doc_type, '') != '' GROUP BY doc_type"
                ).fetchall():
                    key_s = str(r["k"])
                    tasks_counts[key_s] = tasks_counts.get(key_s, 0) + int(r["c"] or 0)
            elif dt == "counterparty":
                # v5.8: учитываем каждое значение внутри составного поля entity_ref (через «; »)
                cp_active_cf: dict[str, int] = {}
                cp_trash_cf: dict[str, int] = {}
                for r in conn.execute(
                    "SELECT entity_ref, COALESCE(deleted_at, '') AS deleted_at FROM tasks WHERE COALESCE(TRIM(entity_ref), '') != ''"
                ).fetchall():
                    is_tr = bool(str(r["deleted_at"] or "").strip())
                    for tok in parse_entity_refs(str(r["entity_ref"] or "")):
                        cf = tok.casefold()
                        if is_tr:
                            cp_trash_cf[cf] = cp_trash_cf.get(cf, 0) + 1
                        else:
                            cp_active_cf[cf] = cp_active_cf.get(cf, 0) + 1
                for row_cp in rows:
                    nm_cp = str(row_cp["name"])
                    cf_cp = nm_cp.casefold()
                    tasks_counts[nm_cp] = cp_active_cf.get(cf_cp, 0)
                    trash_counts[nm_cp] = cp_trash_cf.get(cf_cp, 0)
            else:
                col_map = {
                    "category": "category",
                    "status": "status",
                    "priority": "priority",
                }
                col_name = col_map[dt]
                for r in conn.execute(
                    f"""
                    SELECT {col_name} AS k,
                           SUM(CASE WHEN COALESCE(deleted_at, '') = '' THEN 1 ELSE 0 END) AS active_c,
                           SUM(CASE WHEN COALESCE(deleted_at, '') != '' THEN 1 ELSE 0 END) AS trash_c
                    FROM tasks
                    GROUP BY {col_name}
                    """
                ).fetchall():
                    key_s = str(r["k"])
                    tasks_counts[key_s] = int(r["active_c"] or 0)
                    trash_counts[key_s] = int(r["trash_c"] or 0)

                if dt in ("category", "priority"):
                    for r in conn.execute(
                        f"SELECT {col_name} AS k, COUNT(*) AS c FROM task_templates GROUP BY {col_name}"
                    ).fetchall():
                        tpl_counts[str(r["k"])] = int(r["c"])

        q = (search_query or "").strip().casefold()
        protected = SYSTEM_PROTECTED_DIRECTORIES.get(dt, frozenset())
        out: list[dict[str, Any]] = []
        for row in rows:
            d = dict(row)
            nm = str(d["name"])
            c_email = str(d.get("contact_email") or "").strip()
            d["contact_email"] = c_email
            if q and (q not in nm.casefold()) and (q not in c_email.casefold()):
                continue
            d["is_system"] = bool(d.get("is_system")) or (nm in protected)
            d["color_key"] = str(d.get("color_key") or DEFAULT_DIRECTORY_COLORS.get(dt, {}).get(nm, "blue"))
            d["tasks_count"] = tasks_counts.get(nm, 0)
            d["trash_tasks_count"] = trash_counts.get(nm, 0)
            d["templates_count"] = tpl_counts.get(nm, 0)
            d["usage_total"] = d["tasks_count"] + d["trash_tasks_count"] + d["templates_count"]
            out.append(d)
        return out

    def get_directory_names(self, dir_type: str) -> list[str]:
        """Возвращает список наименований записей справочника в пользовательском порядке."""
        dt = self._validate_directory_type(dir_type)
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT name FROM directories WHERE dir_type = ? ORDER BY position ASC, id ASC",
                (dt,),
            ).fetchall()
        names = [str(r["name"]) for r in rows if str(r["name"]).strip()]
        if names:
            return names
        if dt == "category":
            return list(CATEGORIES)
        if dt == "status":
            return list(STATUSES)
        if dt == "priority":
            return list(PRIORITIES)
        if dt == "doc_type":
            return list(DOC_TYPES)
        return []

    def get_directory_color_map(self, dir_type: str) -> dict[str, str]:
        """Возвращает словарь {наименование: color_key} для оформления бейджей."""
        dt = self._validate_directory_type(dir_type)
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT name, color_key FROM directories WHERE dir_type = ?",
                (dt,),
            ).fetchall()
        res: dict[str, str] = {}
        defaults = DEFAULT_DIRECTORY_COLORS.get(dt, {})
        for r in rows:
            nm = str(r["name"])
            ck = str(r["color_key"] or "").strip()
            res[nm] = ck if ck in DIRECTORY_BADGE_COLOR_MAP else defaults.get(nm, "slate")
        return res

    def add_directory_item(
        self,
        dir_type: str,
        name: str,
        color_key: str = "",
        contact_email: str = "",
    ) -> int:
        """Добавляет новую запись в указанный справочник и возвращает её ID."""
        dt = self._validate_directory_type(dir_type)
        clean_name = " ".join((name or "").split()).strip()
        if not clean_name:
            raise ValueError("Наименование записи справочника не может быть пустым.")
        if dt in ("category", "status", "priority", "doc_type") and clean_name.casefold() == "все":
            raise ValueError("Слово «Все» зарезервировано для фильтра реестра.")

        ck = (color_key or "").strip()
        if ck not in DIRECTORY_BADGE_COLOR_MAP:
            palette_keys = [c["key"] for c in DIRECTORY_BADGE_COLORS if c["key"] != "slate"]
            existing_cnt = len(self.get_directory_names(dt))
            ck = "teal" if dt == "counterparty" else palette_keys[existing_cnt % len(palette_keys)]

        with self._connect() as conn:
            dup = conn.execute(
                "SELECT id FROM directories WHERE dir_type = ? AND PY_LOWER(name) = ?",
                (dt, clean_name.casefold()),
            ).fetchone()
            if dup is not None:
                raise ValueError(f"Запись «{clean_name}» уже существует в этом справочнике.")

            ordered = self._normalize_directory_positions(conn, dt)
            next_pos = len(ordered)
            clean_email = format_email_addresses(parse_email_addresses(contact_email)) if dt == "counterparty" else ""
            for em in parse_email_addresses(clean_email):
                if not validate_email_address(em):
                    raise ValueError(f"Некорректный E-mail контрагента: «{em}».")
            cur = conn.execute(
                """
                INSERT INTO directories (dir_type, name, color_key, position, is_system, created_at, contact_email)
                VALUES (?, ?, ?, ?, 0, ?, ?)
                """,
                (dt, clean_name, ck, next_pos, now_ru_str(), clean_email),
            )
            return int(cur.lastrowid)

    def update_directory_item(
        self,
        item_id: int,
        new_name: str,
        color_key: Optional[str] = None,
        propagate: bool = True,
        contact_email: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Обновляет наименование и/или цвет бейджа записи справочника.
        Для системных статусов и приоритетов запрещает переименование, но разрешает смену цвета.
        При propagate=True автоматически обновляет значение во всех существующих задачах и шаблонах.
        """
        clean_new = " ".join((new_name or "").split()).strip()
        if not clean_new:
            raise ValueError("Наименование записи справочника не может быть пустым.")

        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, dir_type, name, color_key, is_system, COALESCE(contact_email, '') AS contact_email FROM directories WHERE id = ?",
                (int(item_id),),
            ).fetchone()
            if row is None:
                raise ValueError("Запись справочника не найдена.")

            dt = str(row["dir_type"])
            old_name = str(row["name"])
            protected = SYSTEM_PROTECTED_DIRECTORIES.get(dt, frozenset())
            is_sys = bool(row["is_system"]) or (old_name in protected)

            if is_sys and clean_new != old_name:
                raise ValueError(
                    f"«{old_name}» — системное значение (используется для расчёта показателей дашборда и разделов). "
                    "Его нельзя переименовать, но можно изменить цвет бейджа или порядок в списке."
                )

            if dt in ("category", "status", "priority", "doc_type") and clean_new.casefold() == "все":
                raise ValueError("Слово «Все» зарезервировано для фильтра реестра.")

            if clean_new.casefold() != old_name.casefold():
                dup = conn.execute(
                    "SELECT id FROM directories WHERE dir_type = ? AND PY_LOWER(name) = ? AND id != ?",
                    (dt, clean_new.casefold(), int(item_id)),
                ).fetchone()
                if dup is not None:
                    raise ValueError(f"Запись «{clean_new}» уже существует в этом справочнике.")

            eff_color = str(row["color_key"] or "blue")
            if color_key is not None and color_key.strip() in DIRECTORY_BADGE_COLOR_MAP:
                eff_color = color_key.strip()

            eff_email = str(row["contact_email"] or "").strip()
            if dt == "counterparty" and contact_email is not None:
                eff_email = format_email_addresses(parse_email_addresses(contact_email))
                for em in parse_email_addresses(eff_email):
                    if not validate_email_address(em):
                        raise ValueError(f"Некорректный E-mail контрагента: «{em}».")
            conn.execute(
                "UPDATE directories SET name = ?, color_key = ?, contact_email = ? WHERE id = ?",
                (clean_new, eff_color, eff_email, int(item_id)),
            )

            updated_tasks = 0
            updated_templates = 0
            if propagate and clean_new != old_name:
                if dt == "category":
                    c1 = conn.execute("UPDATE tasks SET category = ? WHERE category = ?", (clean_new, old_name))
                    c2 = conn.execute("UPDATE task_templates SET category = ? WHERE category = ?", (clean_new, old_name))
                    updated_tasks = int(c1.rowcount)
                    updated_templates = int(c2.rowcount)
                elif dt == "status":
                    c1 = conn.execute("UPDATE tasks SET status = ? WHERE status = ?", (clean_new, old_name))
                    updated_tasks = int(c1.rowcount)
                elif dt == "priority":
                    c1 = conn.execute("UPDATE tasks SET priority = ? WHERE priority = ?", (clean_new, old_name))
                    c2 = conn.execute("UPDATE task_templates SET priority = ? WHERE priority = ?", (clean_new, old_name))
                    updated_tasks = int(c1.rowcount)
                    updated_templates = int(c2.rowcount)
                elif dt == "counterparty":
                    for tr in conn.execute(
                        "SELECT id, entity_ref FROM tasks WHERE COALESCE(TRIM(entity_ref), '') != ''"
                    ).fetchall():
                        new_ent, changed = replace_entity_ref_token(tr["entity_ref"], old_name, clean_new)
                        if changed:
                            conn.execute("UPDATE tasks SET entity_ref = ? WHERE id = ?", (new_ent, int(tr["id"])))
                            updated_tasks += 1
                    for tbl_addr in ("attachments", "library_documents"):
                        for ar in conn.execute(
                            f"SELECT id, addressee FROM {tbl_addr} WHERE COALESCE(TRIM(addressee), '') != ''"
                        ).fetchall():
                            new_a, ch_a = replace_entity_ref_token(ar["addressee"], old_name, clean_new)
                            if ch_a:
                                conn.execute(f"UPDATE {tbl_addr} SET addressee = ? WHERE id = ?", (new_a, int(ar["id"])))
                elif dt == "doc_type":
                    c1 = conn.execute("UPDATE attachments SET doc_type = ? WHERE doc_type = ?", (clean_new, old_name))
                    c2 = conn.execute("UPDATE library_documents SET doc_type = ? WHERE doc_type = ?", (clean_new, old_name))
                    updated_tasks = int(c1.rowcount) + int(c2.rowcount)

        return {
            "id": int(item_id),
            "dir_type": dt,
            "old_name": old_name,
            "new_name": clean_new,
            "color_key": eff_color,
            "contact_email": eff_email,
            "updated_tasks": updated_tasks,
            "updated_templates": updated_templates,
        }

    def move_directory_item(self, item_id: int, direction: int) -> bool:
        """Перемещает запись справочника вверх (direction < 0) или вниз (direction > 0)."""
        if direction == 0:
            return False
        step = -1 if direction < 0 else 1
        with self._connect() as conn:
            row = conn.execute("SELECT dir_type FROM directories WHERE id = ?", (int(item_id),)).fetchone()
            if row is None:
                return False
            dt = str(row["dir_type"])
            ordered = self._normalize_directory_positions(conn, dt)
            if int(item_id) not in ordered:
                return False
            idx = ordered.index(int(item_id))
            target = idx + step
            if target < 0 or target >= len(ordered):
                return False
            ordered[idx], ordered[target] = ordered[target], ordered[idx]
            for pos, did in enumerate(ordered):
                conn.execute("UPDATE directories SET position = ? WHERE id = ?", (pos, did))
            return True

    def delete_directory_item(
        self,
        item_id: int,
        replacement_name: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Удаляет запись справочника.
        Системные записи защищены от удаления.
        Если запись используется в задачах или шаблонах:
          - для category/status/priority требует replacement_name и переносит на него все задачи/шаблоны;
          - для counterparty при replacement_name=None очищает поле или переносит на replacement_name.
        """
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, dir_type, name, is_system FROM directories WHERE id = ?",
                (int(item_id),),
            ).fetchone()
            if row is None:
                raise ValueError("Запись справочника не найдена.")

            dt = str(row["dir_type"])
            name = str(row["name"])
            protected = SYSTEM_PROTECTED_DIRECTORIES.get(dt, frozenset())
            if bool(row["is_system"]) or (name in protected):
                raise ValueError(f"Системную запись «{name}» нельзя удалить.")

            remaining_rows = conn.execute(
                "SELECT name FROM directories WHERE dir_type = ? AND id != ? ORDER BY position ASC, id ASC",
                (dt, int(item_id)),
            ).fetchall()
            remaining_names = [str(r["name"]) for r in remaining_rows]

            if dt in ("category", "status", "priority") and not remaining_names:
                raise ValueError("В справочнике должна оставаться хотя бы одна запись.")

            t_cnt = 0
            tpl_cnt = 0
            if dt == "category":
                t_cnt = int(conn.execute("SELECT COUNT(*) FROM tasks WHERE category = ?", (name,)).fetchone()[0])
                tpl_cnt = int(conn.execute("SELECT COUNT(*) FROM task_templates WHERE category = ?", (name,)).fetchone()[0])
            elif dt == "status":
                t_cnt = int(conn.execute("SELECT COUNT(*) FROM tasks WHERE status = ?", (name,)).fetchone()[0])
            elif dt == "priority":
                t_cnt = int(conn.execute("SELECT COUNT(*) FROM tasks WHERE priority = ?", (name,)).fetchone()[0])
                tpl_cnt = int(conn.execute("SELECT COUNT(*) FROM task_templates WHERE priority = ?", (name,)).fetchone()[0])
            elif dt == "counterparty":
                name_cf = name.casefold()
                t_cnt = sum(
                    1
                    for (eref,) in conn.execute(
                        "SELECT entity_ref FROM tasks WHERE COALESCE(TRIM(entity_ref), '') != ''"
                    ).fetchall()
                    if any(tok.casefold() == name_cf for tok in parse_entity_refs(eref))
                )
            elif dt == "doc_type":
                t_cnt = (
                    int(conn.execute("SELECT COUNT(*) FROM attachments WHERE doc_type = ?", (name,)).fetchone()[0])
                    + int(conn.execute("SELECT COUNT(*) FROM library_documents WHERE doc_type = ?", (name,)).fetchone()[0])
                )

            reassigned_tasks = 0
            reassigned_templates = 0
            if (t_cnt + tpl_cnt) > 0:
                if dt in ("category", "status", "priority"):
                    repl = (replacement_name or "").strip()
                    if not repl or repl not in remaining_names:
                        raise ValueError(
                            f"Запись «{name}» используется (задач: {t_cnt}, шаблонов: {tpl_cnt}). "
                            "Укажите, на какое значение перенести эти записи перед удалением."
                        )
                    if dt == "category":
                        reassigned_tasks = int(conn.execute("UPDATE tasks SET category = ? WHERE category = ?", (repl, name)).rowcount)
                        reassigned_templates = int(conn.execute("UPDATE task_templates SET category = ? WHERE category = ?", (repl, name)).rowcount)
                    elif dt == "status":
                        reassigned_tasks = int(conn.execute("UPDATE tasks SET status = ? WHERE status = ?", (repl, name)).rowcount)
                    elif dt == "priority":
                        reassigned_tasks = int(conn.execute("UPDATE tasks SET priority = ? WHERE priority = ?", (repl, name)).rowcount)
                        reassigned_templates = int(conn.execute("UPDATE task_templates SET priority = ? WHERE priority = ?", (repl, name)).rowcount)
                elif dt == "counterparty" and replacement_name is not None:
                    repl = replacement_name.strip()
                    for tr in conn.execute(
                        "SELECT id, entity_ref FROM tasks WHERE COALESCE(TRIM(entity_ref), '') != ''"
                    ).fetchall():
                        new_ent, changed = replace_entity_ref_token(tr["entity_ref"], name, repl)
                        if changed:
                            conn.execute("UPDATE tasks SET entity_ref = ? WHERE id = ?", (new_ent, int(tr["id"])))
                            reassigned_tasks += 1
                    for tbl_addr in ("attachments", "library_documents"):
                        for ar in conn.execute(
                            f"SELECT id, addressee FROM {tbl_addr} WHERE COALESCE(TRIM(addressee), '') != ''"
                        ).fetchall():
                            new_a, ch_a = replace_entity_ref_token(ar["addressee"], name, repl)
                            if ch_a:
                                conn.execute(f"UPDATE {tbl_addr} SET addressee = ? WHERE id = ?", (new_a, int(ar["id"])))
                elif dt == "doc_type" and replacement_name is not None:
                    repl = replacement_name.strip()
                    c1 = conn.execute("UPDATE attachments SET doc_type = ? WHERE doc_type = ?", (repl, name))
                    c2 = conn.execute("UPDATE library_documents SET doc_type = ? WHERE doc_type = ?", (repl, name))
                    reassigned_tasks = int(c1.rowcount) + int(c2.rowcount)

            conn.execute("DELETE FROM directories WHERE id = ?", (int(item_id),))
            self._normalize_directory_positions(conn, dt)

        return {
            "deleted_name": name,
            "dir_type": dt,
            "reassigned_tasks": reassigned_tasks,
            "reassigned_templates": reassigned_templates,
        }

    def restore_default_directories(self, dir_type: Optional[str] = None) -> int:
        """Добавляет недостающие базовые значения справочников без удаления пользовательских записей."""
        types_to_check = (self._validate_directory_type(dir_type),) if dir_type else ("category", "status", "priority", "doc_type")
        defaults_by_type: dict[str, tuple[str, ...]] = {
            "category": CATEGORIES,
            "status": STATUSES,
            "priority": PRIORITIES,
            "doc_type": DOC_TYPES,
        }
        added = 0
        ts_now = now_ru_str()
        with self._connect() as conn:
            for dt in types_to_check:
                base_items = defaults_by_type.get(dt, ())
                if not base_items:
                    continue
                rows = conn.execute(
                    "SELECT name FROM directories WHERE dir_type = ?",
                    (dt,),
                ).fetchall()
                existing_cf = {str(r["name"]).strip().casefold() for r in rows}
                next_pos = len(rows)
                protected = SYSTEM_PROTECTED_DIRECTORIES.get(dt, frozenset())
                color_defaults = DEFAULT_DIRECTORY_COLORS.get(dt, {})
                for nm in base_items:
                    if nm.casefold() not in existing_cf:
                        conn.execute(
                            """
                            INSERT INTO directories (dir_type, name, color_key, position, is_system, created_at)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (
                                dt,
                                nm,
                                color_defaults.get(nm, "blue"),
                                next_pos,
                                1 if nm in protected else 0,
                                ts_now,
                            ),
                        )
                        existing_cf.add(nm.casefold())
                        next_pos += 1
                        added += 1
        return added

    # -------------------------------------------------------------------------
    # Шаблоны электронных писем (email_templates — v6.0)
    # -------------------------------------------------------------------------

    def _normalize_email_template_positions(self, conn: sqlite3.Connection) -> list[int]:
        rows = conn.execute(
            "SELECT id FROM email_templates ORDER BY position ASC, id ASC"
        ).fetchall()
        ids = [int(r["id"]) for r in rows]
        for idx, tid in enumerate(ids):
            conn.execute("UPDATE email_templates SET position = ? WHERE id = ?", (idx, tid))
        return ids

    def get_email_templates(self, search_query: str = "") -> list[dict[str, Any]]:
        """Возвращает упорядоченный список шаблонов текста и заголовка электронных писем."""
        q = (search_query or "").strip().casefold()
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, name, subject_tpl, body_tpl, position, is_default, created_at, updated_at
                FROM email_templates
                ORDER BY position ASC, id ASC
                """
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["id"] = int(d["id"])
            d["position"] = int(d.get("position") or 0)
            d["is_default"] = bool(d.get("is_default"))
            d["subject_tpl"] = str(d.get("subject_tpl") or "")
            d["body_tpl"] = str(d.get("body_tpl") or "")
            if q:
                hay = f"{d['name']} {d['subject_tpl']} {d['body_tpl']}".casefold()
                if q not in hay:
                    continue
            out.append(d)
        return out

    def get_email_template_by_id(self, tpl_id: int) -> Optional[dict[str, Any]]:
        """Возвращает один шаблон письма по ID или None."""
        with self._connect() as conn:
            r = conn.execute(
                """
                SELECT id, name, subject_tpl, body_tpl, position, is_default, created_at, updated_at
                FROM email_templates
                WHERE id = ?
                """,
                (int(tpl_id),),
            ).fetchone()
        if r is None:
            return None
        d = dict(r)
        d["id"] = int(d["id"])
        d["position"] = int(d.get("position") or 0)
        d["is_default"] = bool(d.get("is_default"))
        d["subject_tpl"] = str(d.get("subject_tpl") or "")
        d["body_tpl"] = str(d.get("body_tpl") or "")
        return d

    def create_email_template(
        self,
        name: str,
        subject_tpl: str = "",
        body_tpl: str = "",
        is_default: bool = False,
    ) -> int:
        """Создаёт новый шаблон письма (название, необязательный шаблон темы/заголовка и текст)."""
        clean_name = " ".join((name or "").split()).strip()
        if not clean_name:
            raise ValueError("Название шаблона письма не может быть пустым.")
        ts_now = now_ru_str()
        with self._connect() as conn:
            dup = conn.execute(
                "SELECT id FROM email_templates WHERE PY_LOWER(name) = ?",
                (clean_name.casefold(),),
            ).fetchone()
            if dup is not None:
                raise ValueError(f"Шаблон письма «{clean_name}» уже существует.")
            ids = self._normalize_email_template_positions(conn)
            cur = conn.execute(
                """
                INSERT INTO email_templates
                    (name, subject_tpl, body_tpl, position, is_default, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    clean_name,
                    str(subject_tpl or "").strip(),
                    str(body_tpl or ""),
                    len(ids),
                    1 if is_default else 0,
                    ts_now,
                    ts_now,
                ),
            )
            return int(cur.lastrowid)

    def update_email_template(
        self,
        tpl_id: int,
        name: str,
        subject_tpl: str = "",
        body_tpl: str = "",
    ) -> bool:
        """Обновляет название, шаблон темы/заголовка и текст существующего шаблона письма."""
        clean_name = " ".join((name or "").split()).strip()
        if not clean_name:
            raise ValueError("Название шаблона письма не может быть пустым.")
        ts_now = now_ru_str()
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM email_templates WHERE id = ?",
                (int(tpl_id),),
            ).fetchone()
            if existing is None:
                return False
            dup = conn.execute(
                "SELECT id FROM email_templates WHERE PY_LOWER(name) = ? AND id != ?",
                (clean_name.casefold(), int(tpl_id)),
            ).fetchone()
            if dup is not None:
                raise ValueError(f"Шаблон письма «{clean_name}» уже существует.")
            conn.execute(
                """
                UPDATE email_templates
                SET name = ?, subject_tpl = ?, body_tpl = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    clean_name,
                    str(subject_tpl or "").strip(),
                    str(body_tpl or ""),
                    ts_now,
                    int(tpl_id),
                ),
            )
            return True

    def duplicate_email_template(self, tpl_id: int) -> Optional[int]:
        """Создаёт копию существующего шаблона письма с уникальным названием."""
        src = self.get_email_template_by_id(tpl_id)
        if src is None:
            return None
        existing_cf = {t["name"].casefold() for t in self.get_email_templates()}
        base_nm = f"{src['name']} (копия)"
        cand = base_nm
        idx = 2
        while cand.casefold() in existing_cf:
            cand = f"{src['name']} (копия {idx})"
            idx += 1
        return self.create_email_template(
            name=cand,
            subject_tpl=src["subject_tpl"],
            body_tpl=src["body_tpl"],
            is_default=False,
        )

    def move_email_template(self, tpl_id: int, delta: int) -> bool:
        """Сдвигает шаблон письма вверх (-1) или вниз (+1) в списке."""
        step = -1 if int(delta) < 0 else 1
        with self._connect() as conn:
            ids = self._normalize_email_template_positions(conn)
            target = int(tpl_id)
            if target not in ids:
                return False
            pos = ids.index(target)
            new_pos = pos + step
            if not (0 <= new_pos < len(ids)):
                return False
            ids[pos], ids[new_pos] = ids[new_pos], ids[pos]
            for idx, tid in enumerate(ids):
                conn.execute("UPDATE email_templates SET position = ? WHERE id = ?", (idx, tid))
            return True

    def delete_email_template(self, tpl_id: int) -> bool:
        """Удаляет шаблон письма по ID и перенумеровывает позиции оставшихся."""
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM email_templates WHERE id = ?", (int(tpl_id),))
            self._normalize_email_template_positions(conn)
            return int(cur.rowcount) > 0

    def restore_default_email_templates(self) -> int:
        """Восстанавливает отсутствующие встроенные шаблоны писем (пользовательские и изменённые не трогает)."""
        added = 0
        ts_now = now_ru_str()
        with self._connect() as conn:
            existing_cf = {
                str(r["name"]).strip().casefold()
                for r in conn.execute("SELECT name FROM email_templates").fetchall()
            }
            ids = self._normalize_email_template_positions(conn)
            next_pos = len(ids)
            for tpl_name, tpl_body in EMAIL_BODY_TEMPLATES:
                if tpl_name.casefold() in existing_cf:
                    continue
                conn.execute(
                    """
                    INSERT INTO email_templates
                        (name, subject_tpl, body_tpl, position, is_default, created_at, updated_at)
                    VALUES (?, ?, ?, ?, 1, ?, ?)
                    """,
                    (tpl_name, "", tpl_body, next_pos, ts_now, ts_now),
                )
                existing_cf.add(tpl_name.casefold())
                next_pos += 1
                added += 1
        return added

    def export_email_templates_to_json(
        self,
        output_path: str,
        template_ids: Optional[list[int]] = None,
    ) -> dict[str, Any]:
        """Экспортирует шаблоны электронных писем в переносной .json файл."""
        items = self.get_email_templates()
        if template_ids is not None:
            id_set = {int(x) for x in template_ids}
            items = [t for t in items if int(t["id"]) in id_set]
        payload = {
            "format": "legal_planner_email_templates_v1",
            "app_version": APP_VERSION,
            "exported_at": now_ru_str(),
            "email_templates": [
                {
                    "name": t["name"],
                    "subject_tpl": t["subject_tpl"],
                    "body_tpl": t["body_tpl"],
                }
                for t in items
            ],
        }
        abs_out = os.path.abspath(output_path)
        os.makedirs(os.path.dirname(abs_out), exist_ok=True)
        with open(abs_out, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return {"path": abs_out, "count": len(items)}

    def import_email_templates_from_json(self, json_path: str) -> dict[str, Any]:
        """Импортирует шаблоны электронных писем из .json файла (при совпадении имени добавляет суффикс)."""
        if not json_path or not os.path.isfile(json_path):
            raise FileNotFoundError(f"Файл не найден: {json_path}")
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        items = (
            data.get("email_templates")
            if isinstance(data, dict)
            else (data if isinstance(data, list) else None)
        )
        if not isinstance(items, list) or not items:
            raise ValueError("Файл не содержит корректного списка шаблонов писем LegalPlanner.")

        existing_cf = {t["name"].strip().casefold() for t in self.get_email_templates()}
        imported_ids: list[int] = []
        for raw in items:
            if not isinstance(raw, dict):
                continue
            base_nm = " ".join(str(raw.get("name") or "").split()).strip()
            if not base_nm:
                continue
            cand = base_nm
            idx = 2
            while cand.casefold() in existing_cf:
                cand = f"{base_nm} ({idx})"
                idx += 1
            new_id = self.create_email_template(
                name=cand,
                subject_tpl=str(raw.get("subject_tpl") or ""),
                body_tpl=str(raw.get("body_tpl") or ""),
                is_default=False,
            )
            existing_cf.add(cand.casefold())
            imported_ids.append(new_id)
        return {"imported_count": len(imported_ids), "imported_ids": imported_ids}

    def export_directories_to_json(self, output_path: str) -> dict[str, Any]:
        """Экспортирует все справочники планера в переносной .json файл."""
        payload: dict[str, Any] = {
            "format": "legal_planner_directories_v1",
            "app_version": APP_VERSION,
            "exported_at": now_ru_str(),
            "directories": {},
        }
        total = 0
        for dt in DIRECTORY_TYPES:
            items = self.get_directory_items(dt)
            payload["directories"][dt] = [
                (
                    {"name": it["name"], "color_key": it["color_key"], "contact_email": it.get("contact_email", "")}
                    if dt == "counterparty"
                    else {"name": it["name"], "color_key": it["color_key"]}
                )
                for it in items
            ]
            total += len(items)

        abs_out = os.path.abspath(output_path)
        os.makedirs(os.path.dirname(abs_out), exist_ok=True)
        with open(abs_out, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return {"path": abs_out, "count": total}

    def import_directories_from_json(self, json_path: str) -> dict[str, Any]:
        """Импортирует отсутствующие записи справочников из .json файла."""
        if not json_path or not os.path.isfile(json_path):
            raise FileNotFoundError(f"Файл не найден: {json_path}")
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        dirs_obj = data.get("directories") if isinstance(data, dict) else None
        if not isinstance(dirs_obj, dict):
            raise ValueError("Файл не содержит корректного раздела directories LegalPlanner.")

        imported = 0
        for dt in DIRECTORY_TYPES:
            raw_list = dirs_obj.get(dt)
            if not isinstance(raw_list, list):
                continue
            existing_cf = {n.casefold() for n in self.get_directory_names(dt)}
            for raw_item in raw_list:
                if isinstance(raw_item, dict):
                    nm = " ".join(str(raw_item.get("name") or "").split()).strip()
                    ck = str(raw_item.get("color_key") or "").strip()
                    cem = str(raw_item.get("contact_email") or "").strip() if dt == "counterparty" else ""
                else:
                    nm = " ".join(str(raw_item or "").split()).strip()
                    ck = ""
                    cem = ""
                if not nm or nm.casefold() in existing_cf:
                    continue
                if dt in ("category", "status", "priority", "doc_type") and nm.casefold() == "все":
                    continue
                try:
                    self.add_directory_item(dt, nm, color_key=ck, contact_email=cem)
                except ValueError:
                    continue
                existing_cf.add(nm.casefold())
                imported += 1
        return {"imported_count": imported}

    def get_counterparty_emails_map(self) -> dict[str, str]:
        """Возвращает карту {наименование_casefold: contact_email} для справочника «Контрагенты / Объекты» (v6.0)."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT name, COALESCE(contact_email, '') AS contact_email
                FROM directories
                WHERE dir_type = 'counterparty' AND COALESCE(TRIM(contact_email), '') != ''
                """
            ).fetchall()
        return {str(r["name"]).strip().casefold(): str(r["contact_email"]).strip() for r in rows}

    def resolve_emails_for_entity_refs(self, entity_ref: Optional[str]) -> list[str]:
        """
        Подбирает список e-mail получателей по строке «Контрагенты / Объекты» (через «; »):
          1. Ищет e-mail каждого контрагента в справочнике directories.contact_email;
          2. Дополнительно извлекает e-mail адреса, если они указаны прямо в тексте строки.
        """
        tokens = parse_entity_refs(entity_ref)
        email_map = self.get_counterparty_emails_map()
        collected: list[str] = []
        for tok in tokens:
            mapped = email_map.get(tok.casefold())
            if mapped:
                collected.extend(parse_email_addresses(mapped))
            collected.extend(extract_emails_from_text(tok))
        return parse_email_addresses("; ".join(collected))

    def get_recent_email_recipients(self, limit: int = 15) -> list[str]:
        """Возвращает список недавних e-mail получателей из settings БД (v6.0)."""
        raw = self.get_setting("email_recent_recipients", "")
        if not raw.strip():
            return []
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return parse_email_addresses("; ".join(str(x) for x in parsed))[:limit]
        except Exception:
            pass
        return []

    def add_recent_email_recipients(self, emails: list[str], limit: int = 15) -> list[str]:
        """Добавляет использованные e-mail адреса в начало списка недавних получателей."""
        fresh = parse_email_addresses("; ".join(emails or []))
        if not fresh:
            return self.get_recent_email_recipients(limit=limit)
        prev = self.get_recent_email_recipients(limit=limit * 2)
        merged = parse_email_addresses("; ".join(fresh + prev))[:limit]
        self.set_setting("email_recent_recipients", json.dumps(merged, ensure_ascii=False))
        return merged

    def log_email_sent(
        self,
        task_id: int,
        to_addrs: list[str],
        subject: str,
        mode_label: str = "SMTP",
        attachment_names: Optional[list[str]] = None,
        cc_addrs: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        """Фиксирует факт отправки/подготовки письма в журнале «Ход работы» задачи (v6.0)."""
        to_str = ", ".join(parse_email_addresses("; ".join(to_addrs or []))) or "—"
        cc_clean = parse_email_addresses("; ".join(cc_addrs or []))
        cc_part = f" (копия: {', '.join(cc_clean)})" if cc_clean else ""
        att_list = [str(a).strip() for a in (attachment_names or []) if str(a).strip()]
        att_part = f" | Вложения ({len(att_list)}): {', '.join(att_list)}" if att_list else " | Без вложений"
        note = f"Почта [{mode_label}] → {to_str}{cc_part} | Тема: «{(subject or '').strip() or '(без темы)'}»{att_part}."
        return self.add_log(task_id, note)

    @staticmethod
    def _migrate_legacy_task_links_to_groups(conn: sqlite3.Connection) -> int:
        """
        Однократно переносит все существующие парные связи task_links (v2.6–v6.9) в систему
        общих задач многие-ко-многим (task_link_groups + task_group_members) с сохранением
        уже заданных заголовков и оснований. Возвращает число перенесённых групп.
        """
        rows = conn.execute(
            """
            SELECT l.task_id_1, l.task_id_2, l.group_id, l.created_at
            FROM task_links l
            INNER JOIN tasks t1 ON t1.id = l.task_id_1
            INNER JOIN tasks t2 ON t2.id = l.task_id_2
            ORDER BY l.id ASC
            """
        ).fetchall()
        if not rows:
            return 0

        existing_gids = {
            int(r["id"]): (str(r["title"] or "").strip(), str(r["basis"] or "").strip(), int(r["color_idx"] or 0))
            for r in conn.execute("SELECT id, title, basis, COALESCE(color_idx, 0) AS color_idx FROM task_link_groups").fetchall()
        }
        adj: dict[int, list[int]] = {}
        edge_gids: dict[tuple[int, int], Optional[int]] = {}
        for r in rows:
            a, b = int(r["task_id_1"]), int(r["task_id_2"])
            lo, hi = (a, b) if a < b else (b, a)
            adj.setdefault(a, []).append(b)
            adj.setdefault(b, []).append(a)
            gid = int(r["group_id"]) if r["group_id"] is not None else None
            edge_gids[(lo, hi)] = gid if gid in existing_gids else None

        visited: set[int] = set()
        components: list[list[int]] = []
        for tid in sorted(adj.keys()):
            if tid in visited:
                continue
            comp: list[int] = []
            stack = [tid]
            visited.add(tid)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for nb in adj.get(cur, ()):
                    if nb not in visited:
                        visited.add(nb)
                        stack.append(nb)
            comp.sort()
            components.append(comp)
        components.sort(key=lambda c: c[0])

        ts = now_ru_str()
        migrated = 0
        used_gids: set[int] = set()
        for c_idx, comp in enumerate(components):
            cset = set(comp)
            chosen_gid: Optional[int] = None
            for (lo, hi), gid in edge_gids.items():
                if gid is not None and lo in cset and hi in cset and gid not in used_gids:
                    if chosen_gid is None:
                        chosen_gid = gid
                    else:
                        if (not existing_gids[chosen_gid][0]) and existing_gids[gid][0]:
                            chosen_gid = gid
            if chosen_gid is None:
                cur = conn.execute(
                    "INSERT INTO task_link_groups (title, basis, color_idx, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                    ("", "", c_idx % LINK_GROUP_COLOR_COUNT, ts, ts),
                )
                chosen_gid = int(cur.lastrowid)
            else:
                conn.execute(
                    "UPDATE task_link_groups SET color_idx = ? WHERE id = ?",
                    (c_idx % LINK_GROUP_COLOR_COUNT, chosen_gid),
                )
            used_gids.add(chosen_gid)
            for tid in comp:
                conn.execute(
                    "INSERT OR IGNORE INTO task_group_members (group_id, task_id, added_at) VALUES (?, ?, ?)",
                    (chosen_gid, tid, ts),
                )
            migrated += 1
        return migrated

    def get_task_groups_full(self) -> dict[str, Any]:
        """
        За один быстрый проход возвращает полную структуру общих задач (многие-ко-многим, v6.9):
          - groups:      {group_id: {id, title, basis, color_idx, task_ids, active_ids, tasks_count, active_count, ...}}
          - groups_list: список всех общих задач (отсортированный по ID)
          - task_groups: {task_id: [group_dict_1, group_dict_2, ...]}
          - links_map:   {task_id: [соседние_id_по_общим_задачам...]} (для обратной совместимости)
        """
        with self._connect() as conn:
            g_rows = conn.execute(
                """
                SELECT id, title, basis, COALESCE(color_idx, 0) AS color_idx, created_at, updated_at
                FROM task_link_groups
                ORDER BY id ASC
                """
            ).fetchall()
            m_rows = conn.execute(
                """
                SELECT m.group_id, m.task_id, t.status
                FROM task_group_members m
                INNER JOIN tasks t ON t.id = m.task_id
                WHERE COALESCE(t.deleted_at, '') = ''
                ORDER BY m.group_id ASC, m.task_id ASC
                """
            ).fetchall()

        groups: dict[int, dict[str, Any]] = {}
        for idx_g, r in enumerate(g_rows):
            gid = int(r["id"])
            groups[gid] = {
                "id": gid,
                "title": str(r["title"] or "").strip(),
                "basis": str(r["basis"] or "").strip(),
                "color_idx": int(r["color_idx"] if r["color_idx"] is not None else idx_g) % LINK_GROUP_COLOR_COUNT,
                "created_at": str(r["created_at"] or ""),
                "updated_at": str(r["updated_at"] or ""),
                "task_ids": [],
                "active_ids": [],
                "tasks_count": 0,
                "active_count": 0,
            }

        task_groups: dict[int, list[dict[str, Any]]] = {}
        for r in m_rows:
            gid = int(r["group_id"])
            tid = int(r["task_id"])
            g_obj = groups.get(gid)
            if g_obj is None:
                continue
            g_obj["task_ids"].append(tid)
            if str(r["status"] or "") != STATUS_COMPLETED:
                g_obj["active_ids"].append(tid)
            task_groups.setdefault(tid, []).append(g_obj)

        links_map: dict[int, set[int]] = {}
        for g_obj in groups.values():
            tids = g_obj["task_ids"]
            g_obj["tasks_count"] = len(tids)
            g_obj["active_count"] = len(g_obj["active_ids"])
            if len(tids) >= 2:
                for a in tids:
                    s = links_map.setdefault(a, set())
                    for b in tids:
                        if b != a:
                            s.add(b)

        links_map_sorted: dict[int, list[int]] = {k: sorted(v) for k, v in links_map.items()}
        groups_list = list(groups.values())
        return {
            "groups": groups,
            "groups_list": groups_list,
            "task_groups": task_groups,
            "links_map": links_map_sorted,
        }

    def get_link_groups(self) -> list[dict[str, Any]]:
        """Возвращает список всех общих задач (массивов связок) с составом дел."""
        return self.get_task_groups_full()["groups_list"]

    def get_groups_for_task(self, task_id: int) -> list[dict[str, Any]]:
        """Возвращает список общих задач, в которые входит указанная карточка."""
        return list(self.get_task_groups_full()["task_groups"].get(int(task_id), ()))

    def create_link_group(
        self,
        title: str,
        basis: str = "",
        task_ids: Optional[list[int]] = None,
        color_idx: Optional[int] = None,
    ) -> int:
        """Создаёт новую общую задачу (массив) и включает в неё выбранные карточки (v6.9)."""
        clean_title = (title or "").strip()
        if not clean_title:
            raise ValueError("Укажите заголовок общей задачи.")
        clean_basis = (basis or "").strip()
        ts = now_ru_str()
        clean_tids = sorted({int(x) for x in (task_ids or [])})
        with self._connect() as conn:
            if color_idx is None:
                used_cnt = int(conn.execute("SELECT COUNT(*) FROM task_link_groups").fetchone()[0])
                c_idx = used_cnt % LINK_GROUP_COLOR_COUNT
            else:
                c_idx = int(color_idx) % LINK_GROUP_COLOR_COUNT
            cur = conn.execute(
                "INSERT INTO task_link_groups (title, basis, color_idx, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (clean_title, clean_basis, c_idx, ts, ts),
            )
            gid = int(cur.lastrowid)
            for tid in clean_tids:
                row = conn.execute(
                    "SELECT id FROM tasks WHERE id = ? AND COALESCE(deleted_at, '') = ''", (tid,)
                ).fetchone()
                if row is not None:
                    conn.execute(
                        "INSERT OR IGNORE INTO task_group_members (group_id, task_id, added_at) VALUES (?, ?, ?)",
                        (gid, tid, ts),
                    )
                    conn.execute(
                        "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                        (tid, f"Задача включена в общую задачу «{clean_title}».", ts),
                    )
            return gid

    def update_link_group(
        self,
        group_id: int,
        title: str,
        basis: str = "",
        task_ids: Optional[list[int]] = None,
        color_idx: Optional[int] = None,
    ) -> bool:
        """Обновляет название, основание, цвет и (опционально) состав карточек общей задачи (v6.9)."""
        gid = int(group_id)
        clean_title = (title or "").strip()
        if not clean_title:
            raise ValueError("Укажите заголовок общей задачи.")
        clean_basis = (basis or "").strip()
        ts = now_ru_str()
        with self._connect() as conn:
            exists = conn.execute("SELECT id, color_idx FROM task_link_groups WHERE id = ?", (gid,)).fetchone()
            if exists is None:
                return False
            new_cidx = (int(color_idx) % LINK_GROUP_COLOR_COUNT) if color_idx is not None else int(exists["color_idx"] or 0)
            conn.execute(
                "UPDATE task_link_groups SET title = ?, basis = ?, color_idx = ?, updated_at = ? WHERE id = ?",
                (clean_title, clean_basis, new_cidx, ts, gid),
            )
            if task_ids is not None:
                want_set = {int(x) for x in task_ids}
                cur_rows = conn.execute(
                    "SELECT task_id FROM task_group_members WHERE group_id = ?", (gid,)
                ).fetchall()
                cur_set = {int(r["task_id"]) for r in cur_rows}
                for rem_tid in sorted(cur_set - want_set):
                    conn.execute(
                        "DELETE FROM task_group_members WHERE group_id = ? AND task_id = ?",
                        (gid, rem_tid),
                    )
                for add_tid in sorted(want_set - cur_set):
                    t_ok = conn.execute(
                        "SELECT id FROM tasks WHERE id = ? AND COALESCE(deleted_at, '') = ''", (add_tid,)
                    ).fetchone()
                    if t_ok is not None:
                        conn.execute(
                            "INSERT OR IGNORE INTO task_group_members (group_id, task_id, added_at) VALUES (?, ?, ?)",
                            (gid, add_tid, ts),
                        )
            return True

    def delete_link_group(self, group_id: int) -> bool:
        """Удаляет общую задачу (сами карточки дел остаются нетронутыми)."""
        gid = int(group_id)
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM task_link_groups WHERE id = ?", (gid,))
            return cur.rowcount > 0

    def set_task_groups_for_task(self, task_id: int, group_ids: list[int]) -> None:
        """Задаёт точный список общих задач, в которые входит указанная карточка (многие-ко-многим, v6.9)."""
        tid = int(task_id)
        want = {int(g) for g in group_ids}
        ts = now_ru_str()
        with self._connect() as conn:
            t_ok = conn.execute(
                "SELECT id FROM tasks WHERE id = ? AND COALESCE(deleted_at, '') = ''", (tid,)
            ).fetchone()
            if t_ok is None:
                raise ValueError("Задача не найдена.")
            cur_rows = conn.execute(
                "SELECT group_id FROM task_group_members WHERE task_id = ?", (tid,)
            ).fetchall()
            cur_set = {int(r["group_id"]) for r in cur_rows}
            for rem_g in sorted(cur_set - want):
                conn.execute(
                    "DELETE FROM task_group_members WHERE group_id = ? AND task_id = ?",
                    (rem_g, tid),
                )
            for add_g in sorted(want - cur_set):
                g_row = conn.execute(
                    "SELECT id, title FROM task_link_groups WHERE id = ?", (add_g,)
                ).fetchone()
                if g_row is not None:
                    conn.execute(
                        "INSERT OR IGNORE INTO task_group_members (group_id, task_id, added_at) VALUES (?, ?, ?)",
                        (add_g, tid, ts),
                    )
                    g_ttl = str(g_row["title"] or "").strip() or f"#{add_g}"
                    conn.execute(
                        "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                        (tid, f"Задача включена в общую задачу «{g_ttl}».", ts),
                    )

    def add_task_to_group(self, group_id: int, task_id: int) -> bool:
        """Добавляет карточку задачи в указанную общую задачу."""
        gid, tid = int(group_id), int(task_id)
        ts = now_ru_str()
        with self._connect() as conn:
            g_row = conn.execute("SELECT id, title FROM task_link_groups WHERE id = ?", (gid,)).fetchone()
            t_row = conn.execute(
                "SELECT id FROM tasks WHERE id = ? AND COALESCE(deleted_at, '') = ''", (tid,)
            ).fetchone()
            if g_row is None or t_row is None:
                return False
            cur = conn.execute(
                "INSERT OR IGNORE INTO task_group_members (group_id, task_id, added_at) VALUES (?, ?, ?)",
                (gid, tid, ts),
            )
            if cur.rowcount > 0:
                g_ttl = str(g_row["title"] or "").strip() or f"#{gid}"
                conn.execute(
                    "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                    (tid, f"Задача включена в общую задачу «{g_ttl}».", ts),
                )
                return True
            return False

    def remove_task_from_group(self, group_id: int, task_id: int) -> bool:
        """Исключает карточку задачи из указанной общей задачи."""
        gid, tid = int(group_id), int(task_id)
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM task_group_members WHERE group_id = ? AND task_id = ?",
                (gid, tid),
            )
            return cur.rowcount > 0

    def get_task_links_map(self) -> dict[int, list[int]]:
        """Возвращает карту соседних задач по общим задачам (обратная совместимость)."""
        return self.get_task_groups_full()["links_map"]

    def get_linked_tasks(self, task_id: int) -> list[dict[str, Any]]:
        """Возвращает список соседних задач, разделяющих хотя бы одну общую задачу с task_id."""
        tid = int(task_id)
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT DISTINCT
                    t.id, t.title, t.status, t.priority, t.category, t.deadline
                FROM task_group_members m1
                INNER JOIN task_group_members m2 ON m2.group_id = m1.group_id AND m2.task_id != m1.task_id
                INNER JOIN tasks t ON t.id = m2.task_id
                WHERE m1.task_id = ?
                  AND COALESCE(t.deleted_at, '') = ''
                ORDER BY t.id ASC
                """,
                (tid,),
            ).fetchall()
        res: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["deadline_ru"] = format_iso_to_ru(d.get("deadline") or "")
            d["is_completed"] = d.get("status") == STATUS_COMPLETED
            res.append(d)
        return res

    def add_task_link(
        self,
        task_id_a: int,
        task_id_b: int,
        relation_note: str = "",
        group_title: Optional[str] = None,
        group_basis: Optional[str] = None,
        group_id: Optional[int] = None,
    ) -> bool:
        """Обёртка обратной совместимости: добавляет пару задач в указанную или новую общую задачу."""
        a, b = int(task_id_a), int(task_id_b)
        if a == b:
            raise ValueError("Нельзя связать задачу саму с собой.")
        if group_id is not None:
            r1 = self.add_task_to_group(group_id, a)
            r2 = self.add_task_to_group(group_id, b)
            return r1 or r2
        ttl = (group_title or "").strip() or f"Общая задача (#{min(a, b)}, #{max(a, b)})"
        self.create_link_group(title=ttl, basis=(group_basis or relation_note or "").strip(), task_ids=[a, b])
        return True

    def remove_task_link(self, task_id_a: int, task_id_b: int) -> bool:
        """Обёртка обратной совместимости: удаляет legacy-запись из task_links."""
        a, b = int(task_id_a), int(task_id_b)
        lo, hi = (a, b) if a < b else (b, a)
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM task_links WHERE task_id_1 = ? AND task_id_2 = ?", (lo, hi)
            )
            return cur.rowcount > 0

    def add_attachment_bytes(
        self,
        task_id: int,
        filename: str,
        raw_bytes: bytes,
    ) -> dict[str, Any]:
        """Сохраняет переданные байты (например, скриншот из буфера обмена) как вложение задачи."""
        if not raw_bytes:
            raise ValueError("Нет данных для сохранения вложения.")
        dest_dir = self.get_task_attachments_dir(task_id, ensure_exists=True)
        raw_base = os.path.basename((filename or "screenshot.png").replace("\\", "/").strip())
        safe_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", raw_base).strip(" .")
        if not safe_name or safe_name in (".", ".."):
            safe_name = "screenshot.png"
        stem, ext = os.path.splitext(safe_name)
        if not stem.strip(" ._"):
            stem = "attachment"
            safe_name = f"{stem}{ext}"
        candidate_name = safe_name
        dest_path = os.path.join(dest_dir, candidate_name)
        if os.path.exists(dest_path):
            ts_suffix = datetime.now().strftime("%Y%m%d_%H%M%S")
            candidate_name = f"{stem}_{ts_suffix}{ext}"
            dest_path = os.path.join(dest_dir, candidate_name)
            counter = 1
            while os.path.exists(dest_path):
                candidate_name = f"{stem}_{ts_suffix}_{counter}{ext}"
                dest_path = os.path.join(dest_dir, candidate_name)
                counter += 1

        with open(dest_path, "wb") as out_f:
            out_f.write(raw_bytes)

        rel_path = os.path.relpath(dest_path, self.base_dir).replace("\\", "/")
        added_at = now_ru_str()
        extracted_txt_b, _stb = extract_document_text(dest_path)
        try:
            f_size_b = int(os.path.getsize(dest_path))
            f_mtime_b = float(os.path.getmtime(dest_path))
            f_sha_b = _sha256_file(dest_path)
        except OSError:
            f_size_b, f_mtime_b, f_sha_b = 0, 0.0, ""
        with self._connect() as conn:
            t_meta_b = conn.execute("SELECT category, entity_ref FROM tasks WHERE id = ?", (task_id,)).fetchone()
            t_cat_b = str(t_meta_b["category"] or "") if t_meta_b else ""
            t_ent_b = str(t_meta_b["entity_ref"] or "").strip() if t_meta_b else ""
            auto_dt_b = guess_doc_type(candidate_name, extracted_txt_b, t_cat_b)
            req_b = extract_legal_requisites(candidate_name, extracted_txt_b)
            auto_tags_b = self._normalize_tags_str(", ".join(req_b["suggested_tags"]))
            cur = conn.execute(
                """
                INSERT INTO attachments (
                    task_id, filename, rel_path, added_at,
                    doc_type, addressee, doc_number, doc_date, tags,
                    file_size, sha256,
                    content_text, indexed_mtime, indexed_size
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task_id, candidate_name, rel_path, added_at,
                    auto_dt_b, t_ent_b, req_b["doc_number"], req_b["doc_date"], auto_tags_b,
                    f_size_b, f_sha_b,
                    extracted_txt_b, f_mtime_b, f_size_b,
                ),
            )
            att_id = int(cur.lastrowid)
            conn.execute(
                "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                (task_id, f"Прикреплен документ из буфера: «{candidate_name}».", added_at),
            )
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )
        return {
            "id": att_id,
            "task_id": task_id,
            "filename": candidate_name,
            "rel_path": rel_path,
            "abs_path": dest_path,
            "added_at": added_at,
            "exists": True,
        }

    # -------------------------------------------------------------------------
    # Документы и вложения (attachments)
    # -------------------------------------------------------------------------

    def get_task_attachments_dir(self, task_id: int, ensure_exists: bool = True) -> str:
        """Возвращает полный путь к папке вложений конкретной задачи."""
        folder = os.path.join(self.attachments_dir, f"task_{task_id}")
        if ensure_exists:
            os.makedirs(folder, exist_ok=True)
        return folder

    def resolve_attachment_path(self, rel_path: str) -> str:
        """Собирает абсолютный путь к файлу из относительного пути, хранящегося в БД."""
        normalized_parts = [part for part in rel_path.replace("\\", "/").split("/") if part]
        return os.path.normpath(os.path.join(self.base_dir, *normalized_parts))

    def get_attachments(self, task_id: int) -> list[dict[str, Any]]:
        """Возвращает список вложений задачи с динамически вычисленным полным путем."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, task_id, filename, rel_path, added_at
                FROM attachments
                WHERE task_id = ?
                ORDER BY id DESC
                """,
                (task_id,),
            ).fetchall()

        result: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            abs_path = self.resolve_attachment_path(item["rel_path"])
            item["abs_path"] = abs_path
            item["exists"] = os.path.isfile(abs_path)
            result.append(item)
        return result

    def add_attachment(self, task_id: int, source_file_path: str) -> dict[str, Any]:
        """
        Копирует файл в attachments/task_<task_id>/ (с добавлением суффикса времени
        при совпадении имени) и сохраняет в БД строго относительный путь.
        """
        if not os.path.isfile(source_file_path):
            raise FileNotFoundError(f"Файл не найден: {source_file_path}")

        dest_dir = self.get_task_attachments_dir(task_id, ensure_exists=True)
        original_name = os.path.basename(source_file_path)
        stem, ext = os.path.splitext(original_name)

        candidate_name = original_name
        dest_path = os.path.join(dest_dir, candidate_name)

        if os.path.exists(dest_path):
            ts_suffix = datetime.now().strftime("%Y%m%d_%H%M%S")
            candidate_name = f"{stem}_{ts_suffix}{ext}"
            dest_path = os.path.join(dest_dir, candidate_name)
            counter = 1
            while os.path.exists(dest_path):
                candidate_name = f"{stem}_{ts_suffix}_{counter}{ext}"
                dest_path = os.path.join(dest_dir, candidate_name)
                counter += 1

        shutil.copy2(source_file_path, dest_path)

        rel_path = os.path.relpath(dest_path, self.base_dir).replace("\\", "/")
        added_at = now_ru_str()

        extracted_txt, _st = extract_document_text(dest_path)
        try:
            f_size = int(os.path.getsize(dest_path))
            f_mtime = float(os.path.getmtime(dest_path))
            f_sha = _sha256_file(dest_path)
        except OSError:
            f_size, f_mtime, f_sha = 0, 0.0, ""

        with self._connect() as conn:
            t_meta = conn.execute(
                "SELECT category, entity_ref FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
            t_cat = str(t_meta["category"] or "") if t_meta else ""
            t_ent = str(t_meta["entity_ref"] or "").strip() if t_meta else ""
            auto_doc_type = guess_doc_type(candidate_name, extracted_txt, t_cat)
            req_info = extract_legal_requisites(candidate_name, extracted_txt)
            auto_tags = self._normalize_tags_str(", ".join(req_info["suggested_tags"]))

            cursor = conn.execute(
                """
                INSERT INTO attachments (
                    task_id, filename, rel_path, added_at,
                    doc_type, addressee, doc_number, doc_date, tags,
                    file_size, sha256,
                    content_text, indexed_mtime, indexed_size
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task_id, candidate_name, rel_path, added_at,
                    auto_doc_type, t_ent, req_info["doc_number"], req_info["doc_date"], auto_tags,
                    f_size, f_sha,
                    extracted_txt, f_mtime, f_size,
                ),
            )
            att_id = int(cursor.lastrowid)
            conn.execute(
                "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                (task_id, f"Прикреплен документ: «{candidate_name}».", added_at),
            )
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )

        return {
            "id": att_id,
            "task_id": task_id,
            "filename": candidate_name,
            "rel_path": rel_path,
            "abs_path": dest_path,
            "added_at": added_at,
            "doc_type": auto_doc_type,
            "addressee": t_ent,
            "file_size": f_size,
            "sha256": f_sha,
            "exists": True,
        }

    def delete_attachment(self, attachment_id: int) -> bool:
        """Удаляет запись вложения из БД и удаляет физический файл с диска."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT task_id, filename, rel_path FROM attachments WHERE id = ?",
                (attachment_id,),
            ).fetchone()
            if row is None:
                return False

            task_id = int(row["task_id"])
            filename = row["filename"]
            abs_path = self.resolve_attachment_path(row["rel_path"])

            conn.execute("DELETE FROM attachments WHERE id = ?", (attachment_id,))
            now_str = now_ru_str()
            conn.execute(
                "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                (task_id, f"Удален документ: «{filename}».", now_str),
            )
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )

        if os.path.isfile(abs_path):
            try:
                os.remove(abs_path)
            except OSError:
                pass
        return True

    # -------------------------------------------------------------------------
    # Раздел «Библиотека» — единое хранилище, индексация, каталогизация и Досье (v5.2)
    # -------------------------------------------------------------------------

    def get_library_attachments_dir(self, ensure_exists: bool = True) -> str:
        """Возвращает папку самостоятельных документов Библиотеки (attachments/library/)."""
        folder = os.path.join(self.attachments_dir, "library")
        if ensure_exists:
            os.makedirs(folder, exist_ok=True)
        return folder

    def get_charter_attachments_dir(self, ensure_exists: bool = True) -> str:
        """Возвращает выделенную подпапку Уставного фонда (attachments/library/charter/)."""
        folder = os.path.join(self.attachments_dir, "library", "charter")
        if ensure_exists:
            os.makedirs(folder, exist_ok=True)
        return folder

    @staticmethod
    def _normalize_tags_str(raw_tags: Optional[str]) -> str:
        """Приводит строку тегов к аккуратному виду без дубликатов: «аренда, бти, 2026»."""
        if not raw_tags:
            return ""
        seen: set[str] = set()
        cleaned: list[str] = []
        for part in re.split(r"[,;\n]+", str(raw_tags)):
            t = " ".join(part.split()).strip().lstrip("#")
            if not t:
                continue
            cf = t.casefold()
            if cf not in seen:
                seen.add(cf)
                cleaned.append(t)
        return ", ".join(cleaned)

    def add_library_document(
        self,
        source_file_path: str,
        doc_type: str = "",
        addressee: str = "",
        doc_number: str = "",
        doc_date: str = "",
        summary: str = "",
        tags: str = "",
        is_favorite: bool = False,
        charter_section: str = "",
        doc_status: str = "",
        auto_charter: bool = False,
    ) -> dict[str, Any]:
        """
        Добавляет самостоятельный документ (без привязки к задаче: устав, приказы,
        реквизиты, доверенности, типовые формы) в attachments/library/ (или
        attachments/library/charter/ для документов Уставного фонда) с индексацией текста.
        """
        if not source_file_path or not os.path.isfile(source_file_path):
            raise FileNotFoundError(f"Файл не найден: {source_file_path}")

        iso_doc_date = parse_date_to_iso(doc_date) if (doc_date or "").strip() else ""
        clean_charter_in = " ".join((charter_section or "").split()).strip()
        is_charter_target = bool(clean_charter_in) or bool(auto_charter)
        dest_dir = (
            self.get_charter_attachments_dir(ensure_exists=True)
            if is_charter_target
            else self.get_library_attachments_dir(ensure_exists=True)
        )
        original_name = os.path.basename(source_file_path)
        stem, ext = os.path.splitext(original_name)
        candidate_name = original_name
        dest_path = os.path.join(dest_dir, candidate_name)
        if os.path.exists(dest_path):
            ts_suffix = datetime.now().strftime("%Y%m%d_%H%M%S")
            candidate_name = f"{stem}_{ts_suffix}{ext}"
            dest_path = os.path.join(dest_dir, candidate_name)
            counter = 1
            while os.path.exists(dest_path):
                candidate_name = f"{stem}_{ts_suffix}_{counter}{ext}"
                dest_path = os.path.join(dest_dir, candidate_name)
                counter += 1

        shutil.copy2(source_file_path, dest_path)
        rel_path = os.path.relpath(dest_path, self.base_dir).replace("\\", "/")
        added_at = now_ru_str()
        updated_at = now_ru_sec_str()

        extracted_txt, _st = extract_document_text(dest_path)
        try:
            f_size = int(os.path.getsize(dest_path))
            f_mtime = float(os.path.getmtime(dest_path))
            f_sha = _sha256_file(dest_path)
        except OSError:
            f_size, f_mtime, f_sha = 0, 0.0, ""

        req_lib = extract_legal_requisites(candidate_name, extracted_txt)
        clean_type = (doc_type or "").strip() or guess_doc_type(candidate_name, extracted_txt)
        clean_addr = " ".join((addressee or "").split()).strip()
        clean_num = " ".join((doc_number or "").split()).strip() or req_lib["doc_number"]
        if not iso_doc_date and req_lib["doc_date"]:
            iso_doc_date = req_lib["doc_date"]
        clean_sum = (summary or "").strip()
        merged_tag_parts = [tags] if (tags or "").strip() else []
        if req_lib["suggested_tags"]:
            merged_tag_parts.extend(req_lib["suggested_tags"])
        clean_tags = self._normalize_tags_str(", ".join(merged_tag_parts))
        fav_flag = 1 if is_favorite else 0

        eff_charter = clean_charter_in
        if not eff_charter and auto_charter:
            eff_charter = guess_charter_section(candidate_name, extracted_txt, clean_type, clean_addr) or "Прочие уставные"
        clean_status = " ".join((doc_status or "").split()).strip()
        if not clean_status and eff_charter:
            clean_status = guess_doc_status(candidate_name, extracted_txt, is_charter=True)

        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO library_documents (
                    filename, rel_path, added_at, doc_type, addressee,
                    doc_number, doc_date, summary, tags, is_favorite,
                    file_size, sha256, content_text, indexed_mtime, indexed_size, updated_at,
                    charter_section, doc_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    candidate_name, rel_path, added_at, clean_type, clean_addr,
                    clean_num, iso_doc_date, clean_sum, clean_tags, fav_flag,
                    f_size, f_sha, extracted_txt, f_mtime, f_size, updated_at,
                    eff_charter, clean_status,
                ),
            )
            lib_id = int(cur.lastrowid)

        return self.get_library_document("library", lib_id) or {
            "uid": f"lib:{lib_id}",
            "source": "library",
            "doc_id": lib_id,
            "filename": candidate_name,
            "rel_path": rel_path,
            "abs_path": dest_path,
            "exists": True,
        }

    def _hydrate_library_row(
        self,
        row_dict: dict[str, Any],
        source: str,
        sha_counts: Optional[dict[str, int]] = None,
        needle_low: str = "",
    ) -> dict[str, Any]:
        doc_id = int(row_dict["id"])
        abs_path = self.resolve_attachment_path(row_dict["rel_path"])
        exists = os.path.isfile(abs_path)
        f_size = int(row_dict.get("file_size") or 0)
        if exists and f_size <= 0:
            try:
                f_size = int(os.path.getsize(abs_path))
            except OSError:
                f_size = 0

        sha = str(row_dict.get("sha256") or "").strip()
        dup_cnt = int((sha_counts or {}).get(sha, 0)) if sha else 0
        doc_date_iso = str(row_dict.get("doc_date") or "").strip()
        added_at = str(row_dict.get("added_at") or "").strip()
        added_iso = extract_date_iso(added_at)
        year_str = (doc_date_iso[:4] if len(doc_date_iso) >= 4 else (added_iso[:4] if len(added_iso) >= 4 else ""))

        raw_addr_str = str(row_dict.get("addressee") or "").strip()
        raw_addr_tokens = parse_entity_refs(raw_addr_str)
        if source == "task":
            task_ref_tokens = parse_entity_refs(str(row_dict.get("task_entity_ref") or ""))
            if not raw_addr_tokens:
                eff_addr_tokens = task_ref_tokens
            elif (
                task_ref_tokens
                and len(raw_addr_tokens) < len(task_ref_tokens)
                and {t.casefold() for t in raw_addr_tokens}.issubset({t.casefold() for t in task_ref_tokens})
            ):
                # Вложение ранее унаследовало прежнего контрагента задачи до добавления новых — подхватываем актуальный состав задачи (v5.9)
                eff_addr_tokens = task_ref_tokens
            else:
                eff_addr_tokens = raw_addr_tokens
        else:
            eff_addr_tokens = raw_addr_tokens
        eff_addressee = format_entity_refs(eff_addr_tokens)

        content_text = str(row_dict.get("content_text") or "")
        snippet = ""
        match_in_text = False
        if needle_low and content_text and needle_low in content_text.casefold():
            match_in_text = True
            snippet = self._make_search_snippet(content_text, needle_low, max_len=150)

        ext = os.path.splitext(row_dict["filename"])[1].lower()
        indexed_sz = int(row_dict.get("indexed_size") if row_dict.get("indexed_size") is not None else -1)

        return {
            "uid": f"{'lib' if source == 'library' else 'att'}:{doc_id}",
            "source": source,
            "doc_id": doc_id,
            "task_id": int(row_dict["task_id"]) if source == "task" and row_dict.get("task_id") is not None else None,
            "task_title": str(row_dict.get("task_title") or "") if source == "task" else "",
            "task_category": str(row_dict.get("task_category") or "") if source == "task" else "Общие документы",
            "task_status": str(row_dict.get("task_status") or "") if source == "task" else "",
            "task_entity_ref": str(row_dict.get("task_entity_ref") or "") if source == "task" else "",
            "filename": str(row_dict["filename"]),
            "ext": ext,
            "ext_group": classify_file_ext_group(row_dict["filename"]),
            "rel_path": str(row_dict["rel_path"]),
            "abs_path": abs_path,
            "exists": exists,
            "added_at": added_at,
            "added_at_sort": extract_datetime_sort_key(added_at),
            "added_date_ru": format_iso_to_ru(added_iso),
            "doc_type": str(row_dict.get("doc_type") or "").strip(),
            "addressee": eff_addressee,
            "addressees_list": eff_addr_tokens,
            "raw_addressee": raw_addr_str,
            "doc_number": str(row_dict.get("doc_number") or "").strip(),
            "doc_date": doc_date_iso,
            "doc_date_ru": format_iso_to_ru(doc_date_iso),
            "year": year_str,
            "summary": str(row_dict.get("summary") or "").strip(),
            "tags": str(row_dict.get("tags") or "").strip(),
            "tags_list": [t.strip() for t in str(row_dict.get("tags") or "").split(",") if t.strip()],
            "is_favorite": bool(row_dict.get("is_favorite") or 0),
            "charter_section": str(row_dict.get("charter_section") or "").strip(),
            "is_charter": bool(str(row_dict.get("charter_section") or "").strip()),
            "doc_status": str(row_dict.get("doc_status") or "").strip(),
            "file_size": f_size,
            "file_size_label": format_file_size(f_size) if f_size > 0 else ("0 Б" if exists else "—"),
            "sha256": sha,
            "is_duplicate": dup_cnt > 1,
            "duplicate_count": dup_cnt,
            "is_indexed": indexed_sz >= 0,
            "has_text": bool(content_text.strip()),
            "text_length": len(content_text),
            "content_text": content_text,
            "match_in_text": match_in_text,
            "snippet": snippet,
        }

    def _fetch_all_library_raw_rows(self, conn: sqlite3.Connection) -> tuple[list[tuple[str, dict[str, Any]]], dict[str, int]]:
        att_rows = conn.execute(
            """
            SELECT a.*,
                   t.title AS task_title,
                   t.category AS task_category,
                   t.status AS task_status,
                   t.entity_ref AS task_entity_ref
            FROM attachments a
            INNER JOIN tasks t ON t.id = a.task_id
            WHERE COALESCE(t.deleted_at, '') = ''
            """
        ).fetchall()
        lib_rows = conn.execute("SELECT * FROM library_documents").fetchall()

        combined: list[tuple[str, dict[str, Any]]] = []
        sha_counts: dict[str, int] = {}
        for r in att_rows:
            d = dict(r)
            combined.append(("task", d))
            sh = str(d.get("sha256") or "").strip()
            if sh:
                sha_counts[sh] = sha_counts.get(sh, 0) + 1
        for r in lib_rows:
            d = dict(r)
            combined.append(("library", d))
            sh = str(d.get("sha256") or "").strip()
            if sh:
                sha_counts[sh] = sha_counts.get(sh, 0) + 1
        return combined, sha_counts

    def get_library_document(self, source: str, doc_id: int) -> Optional[dict[str, Any]]:
        """Возвращает полную карточку одного документа Библиотеки (source='task'|'library')."""
        src_norm = "library" if str(source).strip().lower() in ("library", "lib") else "task"
        with self._connect() as conn:
            combined, sha_counts = self._fetch_all_library_raw_rows(conn)
            for s, d in combined:
                if s == src_norm and int(d["id"]) == int(doc_id):
                    return self._hydrate_library_row(d, s, sha_counts=sha_counts)
        return None

    def get_library_documents(
        self,
        search_query: str = "",
        search_scope: str = "all",
        doc_type: str = "",
        addressee: str = "",
        task_category: str = "",
        tag: str = "",
        ext_group: str = "",
        year: str = "",
        source_filter: str = "all",
        only_favorites: bool = False,
        only_duplicates: bool = False,
        only_missing: bool = False,
        only_missing_requisites: bool = False,
        only_scans_no_text: bool = False,
        only_charter: bool = False,
        charter_section: str = "",
        doc_status: str = "",
        sort_by: str = "added_desc",
    ) -> list[dict[str, Any]]:
        """
        Возвращает отфильтрованный и отсортированный список всех документов Библиотеки
        (вложения всех активных задач + самостоятельные документы из attachments/library/).
        """
        needle_low = (search_query or "").strip().casefold()
        scope = (search_scope or "all").strip().lower()

        with self._connect() as conn:
            combined, sha_counts = self._fetch_all_library_raw_rows(conn)

        items: list[dict[str, Any]] = []
        for s, raw_d in combined:
            if source_filter == "task" and s != "task":
                continue
            if source_filter == "library" and s != "library":
                continue

            item = self._hydrate_library_row(raw_d, s, sha_counts=sha_counts, needle_low=needle_low)

            if only_favorites and not item["is_favorite"]:
                continue
            if only_duplicates and not item["is_duplicate"]:
                continue
            if only_missing and item["exists"]:
                continue
            if only_missing_requisites and (item["doc_number"] and item["doc_date"]):
                continue
            if only_scans_no_text and not (item["exists"] and item["ext"] == ".pdf" and not item["has_text"]):
                continue
            if only_charter and not item["is_charter"]:
                continue

            if charter_section and charter_section != "Все":
                if item["charter_section"] != charter_section:
                    continue

            if doc_status and doc_status != "Все":
                if doc_status == "Без статуса":
                    if item["doc_status"]:
                        continue
                elif item["doc_status"] != doc_status:
                    continue

            if doc_type and doc_type != "Все":
                if doc_type == "Без вида":
                    if item["doc_type"]:
                        continue
                elif item["doc_type"] != doc_type:
                    continue

            if addressee and addressee != "Все":
                if addressee == "Без адресата":
                    if item["addressees_list"]:
                        continue
                else:
                    addr_cf = addressee.casefold()
                    if addr_cf not in {a.casefold() for a in item["addressees_list"]}:
                        continue

            if task_category and task_category != "Все":
                if item["task_category"] != task_category:
                    continue

            if tag and tag != "Все":
                if tag.casefold() not in {t.casefold() for t in item["tags_list"]}:
                    continue

            if ext_group and ext_group != "Все":
                if item["ext_group"] != ext_group:
                    continue

            if year and year != "Все":
                if item["year"] != str(year):
                    continue

            if needle_low:
                meta_hay = " ".join(
                    [
                        item["filename"],
                        item["doc_type"],
                        item["addressee"],
                        item["doc_number"],
                        item["doc_date_ru"],
                        item["summary"],
                        item["tags"],
                        item["charter_section"],
                        item["doc_status"],
                        item["task_title"],
                        item["task_category"],
                        f"#{item['task_id']}" if item["task_id"] else "",
                    ]
                ).casefold()
                in_meta = needle_low in meta_hay
                in_content = bool(item["match_in_text"])
                if scope == "meta" and not in_meta:
                    continue
                if scope == "content" and not in_content:
                    continue
                if scope == "all" and not (in_meta or in_content):
                    continue

            items.append(item)

        if sort_by == "added_asc":
            items.sort(key=lambda x: (x["added_at_sort"], x["filename"].casefold()))
        elif sort_by == "name_asc":
            items.sort(key=lambda x: (x["filename"].casefold(), x["added_at_sort"]))
        elif sort_by == "name_desc":
            items.sort(key=lambda x: (x["filename"].casefold(), x["added_at_sort"]), reverse=True)
        elif sort_by == "doc_date_desc":
            items.sort(key=lambda x: (x["doc_date"] or "0000-00-00", x["added_at_sort"]), reverse=True)
        elif sort_by == "size_desc":
            items.sort(key=lambda x: (x["file_size"], x["added_at_sort"]), reverse=True)
        elif sort_by == "task_asc":
            items.sort(key=lambda x: (0 if x["task_id"] is not None else 1, x["task_id"] or 0, x["filename"].casefold()))
        elif sort_by == "dup_group":
            items.sort(key=lambda x: (0 if x["is_duplicate"] else 1, x["sha256"] or "~", x["added_at_sort"]))
        else:
            items.sort(key=lambda x: (x["added_at_sort"], x["doc_id"]), reverse=True)

        return items

    def get_library_facets(self) -> dict[str, Any]:
        """Подсчитывает живые счётчики каталогов («полок») Библиотеки для левой панели навигации."""
        all_docs = self.get_library_documents()
        by_doc_type: dict[str, int] = {}
        by_addressee: dict[str, int] = {}
        addr_canon_by_cf: dict[str, str] = {}
        by_category: dict[str, int] = {}
        by_tag: dict[str, int] = {}
        by_ext_group: dict[str, int] = {}
        by_year: dict[str, int] = {}
        by_charter_section: dict[str, int] = {sec: 0 for sec in CHARTER_SECTIONS}
        by_doc_status: dict[str, int] = {st: 0 for st in DOC_STATUSES}

        from_tasks = 0
        standalone = 0
        favorites = 0
        charter_total = 0
        charter_active = 0
        charter_archived = 0
        charter_draft = 0
        duplicates = 0
        missing = 0
        missing_requisites = 0
        scans_no_text = 0
        unindexed = 0
        total_size = 0
        dup_shas: dict[str, list[int]] = {}

        for it in all_docs:
            f_sz = int(it["file_size"] or 0)
            total_size += f_sz
            if it["source"] == "task":
                from_tasks += 1
            else:
                standalone += 1
            if it["is_favorite"]:
                favorites += 1
            c_sec = it["charter_section"]
            c_st = it["doc_status"]
            if c_sec:
                charter_total += 1
                by_charter_section[c_sec] = by_charter_section.get(c_sec, 0) + 1
                if c_st == "Архивный":
                    charter_archived += 1
                elif c_st == "Проект":
                    charter_draft += 1
                else:
                    charter_active += 1
            if c_st:
                by_doc_status[c_st] = by_doc_status.get(c_st, 0) + 1
            if it["is_duplicate"]:
                duplicates += 1
                if it["sha256"]:
                    dup_shas.setdefault(it["sha256"], []).append(f_sz)
            if not it["exists"]:
                missing += 1
            if not (it["doc_number"] and it["doc_date"]):
                missing_requisites += 1
            if it["exists"] and it["ext"] == ".pdf" and not it["has_text"]:
                scans_no_text += 1
            if it["exists"] and not it["is_indexed"]:
                unindexed += 1

            dt_key = it["doc_type"] or "Без вида"
            by_doc_type[dt_key] = by_doc_type.get(dt_key, 0) + 1

            addr_tokens = it.get("addressees_list") or []
            if not addr_tokens:
                by_addressee["Без адресата"] = by_addressee.get("Без адресата", 0) + 1
            else:
                seen_doc_addr: set[str] = set()
                for a_tok in addr_tokens:
                    a_cf = a_tok.casefold()
                    if a_cf in seen_doc_addr:
                        continue
                    seen_doc_addr.add(a_cf)
                    canon_a = addr_canon_by_cf.setdefault(a_cf, a_tok)
                    by_addressee[canon_a] = by_addressee.get(canon_a, 0) + 1

            cat_key = it["task_category"] or "Общие документы"
            by_category[cat_key] = by_category.get(cat_key, 0) + 1

            eg_key = it["ext_group"] or "Прочее"
            by_ext_group[eg_key] = by_ext_group.get(eg_key, 0) + 1

            if it["year"]:
                by_year[it["year"]] = by_year.get(it["year"], 0) + 1

            for tg in it["tags_list"]:
                by_tag[tg] = by_tag.get(tg, 0) + 1

        dup_groups_cnt = len(dup_shas)
        dup_extra_bytes = sum(sum(szs[1:]) for szs in dup_shas.values() if len(szs) > 1)

        return {
            "total": len(all_docs),
            "from_tasks": from_tasks,
            "standalone": standalone,
            "favorites": favorites,
            "charter_total": charter_total,
            "charter_active": charter_active,
            "charter_archived": charter_archived,
            "charter_draft": charter_draft,
            "by_charter_section": [(k, by_charter_section[k]) for k in by_charter_section],
            "by_doc_status": [(k, by_doc_status[k]) for k in by_doc_status],
            "duplicates": duplicates,
            "duplicate_groups": dup_groups_cnt,
            "duplicate_extra_bytes": dup_extra_bytes,
            "duplicate_extra_label": format_file_size(dup_extra_bytes),
            "missing": missing,
            "missing_requisites": missing_requisites,
            "scans_no_text": scans_no_text,
            "unindexed": unindexed,
            "total_size": total_size,
            "total_size_label": format_file_size(total_size),
            "by_doc_type": sorted(by_doc_type.items(), key=lambda kv: (-kv[1], kv[0].casefold())),
            "by_addressee": sorted(by_addressee.items(), key=lambda kv: (-kv[1], kv[0].casefold())),
            "by_category": sorted(by_category.items(), key=lambda kv: (-kv[1], kv[0].casefold())),
            "by_tag": sorted(by_tag.items(), key=lambda kv: (-kv[1], kv[0].casefold())),
            "by_ext_group": sorted(by_ext_group.items(), key=lambda kv: (-kv[1], kv[0].casefold())),
            "by_year": sorted(by_year.items(), key=lambda kv: kv[0], reverse=True),
        }

    def index_document(self, source: str, doc_id: int, force: bool = False) -> dict[str, Any]:
        """Индексирует один документ (вычисляет SHA-256, размер и извлекает текст для поиска/предпросмотра)."""
        src_norm = "library" if str(source).strip().lower() in ("library", "lib") else "task"
        tbl = "library_documents" if src_norm == "library" else "attachments"

        with self._connect() as conn:
            row = conn.execute(
                f"SELECT id, filename, rel_path, file_size, sha256, indexed_mtime, indexed_size, doc_type FROM {tbl} WHERE id = ?",
                (int(doc_id),),
            ).fetchone()
            if row is None:
                return {"status": "not_found", "chars": 0}
            abs_path = self.resolve_attachment_path(row["rel_path"])
            if not os.path.isfile(abs_path):
                return {"status": "missing", "chars": 0}

            try:
                st = os.stat(abs_path)
                cur_size = int(st.st_size)
                cur_mtime = float(st.st_mtime)
            except OSError:
                return {"status": "error", "chars": 0}

            if (
                not force
                and int(row["indexed_size"]) == cur_size
                and abs(float(row["indexed_mtime"] or 0.0) - cur_mtime) < 1.0
                and str(row["sha256"] or "").strip()
            ):
                return {"status": "cached", "chars": 0}

            text, ex_status = extract_document_text(abs_path)
            sha = _sha256_file(abs_path)
            new_doc_type = str(row["doc_type"] or "").strip()
            if not new_doc_type:
                t_cat = ""
                if src_norm == "task":
                    tr = conn.execute(
                        "SELECT t.category FROM tasks t INNER JOIN attachments a ON a.task_id = t.id WHERE a.id = ?",
                        (int(doc_id),),
                    ).fetchone()
                    if tr:
                        t_cat = str(tr["category"] or "")
                new_doc_type = guess_doc_type(row["filename"], text, t_cat)

            conn.execute(
                f"""
                UPDATE {tbl}
                SET file_size = ?, sha256 = ?, content_text = ?,
                    indexed_mtime = ?, indexed_size = ?, doc_type = ?
                WHERE id = ?
                """,
                (cur_size, sha, text, cur_mtime, cur_size, new_doc_type, int(doc_id)),
            )
            return {"status": ex_status, "chars": len(text), "sha256": sha}

    def index_all_library_documents(
        self,
        force: bool = False,
        progress_callback: Optional[Callable[[float, str], None]] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> dict[str, int]:
        """Индексирует все документы Библиотеки (задач + общие) с прогрессом и поддержкой отмены."""
        with self._connect() as conn:
            combined, _sha = self._fetch_all_library_raw_rows(conn)

        total = len(combined)
        stats = {
            "total": total,
            "indexed": 0,
            "cached": 0,
            "with_text": 0,
            "missing": 0,
            "no_pypdf": 0,
            "errors": 0,
        }
        if total == 0:
            if progress_callback:
                progress_callback(1.0, "В библиотеке пока нет документов.")
            return stats

        for idx, (src, row_d) in enumerate(combined, start=1):
            _check_sync_cancel(cancel_event)
            fname = str(row_d.get("filename") or "")
            if progress_callback:
                progress_callback((idx - 1) / max(1, total), f"Индексация ({idx}/{total}): {fname}")
            res = self.index_document(src, int(row_d["id"]), force=force)
            st = res.get("status", "")
            if st == "cached":
                stats["cached"] += 1
            elif st == "missing":
                stats["missing"] += 1
            elif st == "no_pypdf":
                stats["no_pypdf"] += 1
                stats["indexed"] += 1
            elif st == "error":
                stats["errors"] += 1
            else:
                stats["indexed"] += 1
                if int(res.get("chars") or 0) > 0:
                    stats["with_text"] += 1

        if progress_callback:
            progress_callback(1.0, f"Индексация завершена: обработано {total} файл(ов).")
        return stats

    def update_library_document_meta(
        self,
        source: str,
        doc_id: int,
        doc_type: Optional[str] = None,
        addressee: Optional[str] = None,
        doc_number: Optional[str] = None,
        doc_date: Optional[str] = None,
        summary: Optional[str] = None,
        tags: Optional[str] = None,
        is_favorite: Optional[bool] = None,
        charter_section: Optional[str] = None,
        doc_status: Optional[str] = None,
    ) -> bool:
        """Обновляет каталожные метаданные документа Библиотеки (вид, адресат, №/дата, теги, заметка, избранное)."""
        src_norm = "library" if str(source).strip().lower() in ("library", "lib") else "task"
        tbl = "library_documents" if src_norm == "library" else "attachments"

        sets: list[str] = []
        params: list[Any] = []
        if doc_type is not None:
            sets.append("doc_type = ?")
            params.append(" ".join(doc_type.split()).strip())
        if addressee is not None:
            sets.append("addressee = ?")
            params.append(format_entity_refs(parse_entity_refs(addressee)))
        if doc_number is not None:
            sets.append("doc_number = ?")
            params.append(" ".join(doc_number.split()).strip())
        if doc_date is not None:
            iso_d = parse_date_to_iso(doc_date) if doc_date.strip() else ""
            sets.append("doc_date = ?")
            params.append(iso_d)
        if summary is not None:
            sets.append("summary = ?")
            params.append(summary.strip())
        if tags is not None:
            sets.append("tags = ?")
            params.append(self._normalize_tags_str(tags))
        if is_favorite is not None:
            sets.append("is_favorite = ?")
            params.append(1 if is_favorite else 0)
        if charter_section is not None:
            sets.append("charter_section = ?")
            params.append(" ".join(charter_section.split()).strip())
        if doc_status is not None:
            sets.append("doc_status = ?")
            params.append(" ".join(doc_status.split()).strip())
        if not sets:
            return False
        if src_norm == "library":
            sets.append("updated_at = ?")
            params.append(now_ru_sec_str())

        params.append(int(doc_id))
        with self._connect() as conn:
            cur = conn.execute(f"UPDATE {tbl} SET {', '.join(sets)} WHERE id = ?", params)
            return cur.rowcount > 0

    def toggle_library_document_favorite(self, source: str, doc_id: int) -> Optional[bool]:
        """Переключает статус «Избранное» у документа Библиотеки."""
        doc = self.get_library_document(source, doc_id)
        if doc is None:
            return None
        new_fav = not bool(doc["is_favorite"])
        self.update_library_document_meta(source, doc_id, is_favorite=new_fav)
        return new_fav

    def bulk_update_library_documents_meta(
        self,
        items: list[tuple[str, int]],
        doc_type: Optional[str] = None,
        addressee: Optional[str] = None,
        add_tags: Optional[str] = None,
        remove_tag: Optional[str] = None,
        is_favorite: Optional[bool] = None,
        charter_section: Optional[str] = None,
        doc_status: Optional[str] = None,
    ) -> int:
        """Массово обновляет вид, адресата, теги или избранное для выбранных документов Библиотеки."""
        updated = 0
        add_list = [t.strip() for t in self._normalize_tags_str(add_tags).split(",") if t.strip()] if add_tags else []
        rem_cf = (remove_tag or "").strip().lstrip("#").casefold()

        for src, did in items:
            doc = self.get_library_document(src, did)
            if doc is None:
                continue
            new_tags_val: Optional[str] = None
            if add_list or rem_cf:
                cur_tags = list(doc["tags_list"])
                if rem_cf:
                    cur_tags = [t for t in cur_tags if t.casefold() != rem_cf]
                cur_tags.extend(add_list)
                new_tags_val = self._normalize_tags_str(", ".join(cur_tags))

            ok = self.update_library_document_meta(
                src,
                did,
                doc_type=doc_type,
                addressee=addressee,
                tags=new_tags_val,
                is_favorite=is_favorite,
                charter_section=charter_section,
                doc_status=doc_status,
            )
            if ok:
                updated += 1
        return updated

    def delete_library_document(self, source: str, doc_id: int) -> bool:
        """Удаляет документ Библиотеки (для вложения задачи делегирует в delete_attachment)."""
        src_norm = "library" if str(source).strip().lower() in ("library", "lib") else "task"
        if src_norm == "task":
            return self.delete_attachment(int(doc_id))

        with self._connect() as conn:
            row = conn.execute(
                "SELECT rel_path FROM library_documents WHERE id = ?",
                (int(doc_id),),
            ).fetchone()
            if row is None:
                return False
            abs_path = self.resolve_attachment_path(row["rel_path"])
            conn.execute("DELETE FROM library_documents WHERE id = ?", (int(doc_id),))

        if os.path.isfile(abs_path):
            try:
                os.remove(abs_path)
            except OSError:
                pass
        return True

    def copy_library_document_to_task(
        self,
        source: str,
        doc_id: int,
        target_task_id: int,
    ) -> dict[str, Any]:
        """
        Копирует документ из Библиотеки (общий или из другой задачи) в указанную задачу
        с сохранением вида документа, адресата, реквизитов, тегов и аннотации.
        """
        doc = self.get_library_document(source, doc_id)
        if doc is None:
            raise ValueError("Выбранный документ не найден в Библиотеке.")
        if not doc["exists"]:
            raise FileNotFoundError(f"Файл отсутствует на диске:\n{doc['abs_path']}")
        target_task = self.get_task_by_id(int(target_task_id))
        if target_task is None:
            raise ValueError(f"Целевая задача #{target_task_id} не найдена.")

        new_att = self.add_attachment(int(target_task_id), doc["abs_path"])
        self.update_library_document_meta(
            "task",
            int(new_att["id"]),
            doc_type=doc["doc_type"] or new_att.get("doc_type") or "",
            addressee=doc["addressee"] or target_task.get("entity_ref") or "",
            doc_number=doc["doc_number"],
            doc_date=doc["doc_date"],
            summary=doc["summary"],
            tags=doc["tags"],
            charter_section=doc.get("charter_section", ""),
            doc_status=doc.get("doc_status", ""),
        )
        return new_att

    def auto_classify_library_documents(
        self,
        only_empty: bool = True,
        reset_charter: bool = False,
    ) -> dict[str, int]:
        """
        Автоматически классифицирует документы Библиотеки и извлекает юридические реквизиты (v5.3–v5.7):
          - назначает Вид документа по имени, тексту и категории задачи;
          - строго определяет подраздел «Уставного фонда» и статус действия;
          - при reset_charter=True очищает ошибочные попадания в «Уставной фонд» (кроме файлов,
            физически сохранённых пользователем в attachments/library/charter/) и заново классифицирует;
          - подтягивает пустой Адресат из задачи;
          - парсит № документа, дату документа, кадастровые номера и номера судебных дел (в теги).
        """
        docs = self.get_library_documents()
        classified = 0
        addr_filled = 0
        numbers_filled = 0
        dates_filled = 0
        tags_enriched = 0
        charter_classified = 0
        charter_cleared = 0

        for it in docs:
            cur_dt = (it["doc_type"] or "").strip()
            need_dt = ((not cur_dt) or (cur_dt == "Прочее")) if only_empty else True
            new_dt: Optional[str] = None
            if need_dt:
                guessed = guess_doc_type(it["filename"], it["content_text"], it["task_category"])
                if guessed and guessed != cur_dt:
                    new_dt = guessed

            new_addr: Optional[str] = None
            if it["source"] == "task" and it["task_entity_ref"]:
                raw_t = parse_entity_refs(it["raw_addressee"])
                task_t = parse_entity_refs(it["task_entity_ref"])
                if not raw_t or (
                    len(raw_t) < len(task_t)
                    and {x.casefold() for x in raw_t}.issubset({x.casefold() for x in task_t})
                ):
                    new_addr = format_entity_refs(task_t)

            req = extract_legal_requisites(it["filename"], it["content_text"])
            new_num: Optional[str] = None
            if req["doc_number"] and ((not it["doc_number"]) if only_empty else req["doc_number"] != it["doc_number"]):
                new_num = req["doc_number"]

            new_date: Optional[str] = None
            if req["doc_date"] and ((not it["doc_date"]) if only_empty else req["doc_date"] != it["doc_date"]):
                new_date = req["doc_date"]

            new_tags: Optional[str] = None
            if req["suggested_tags"]:
                cur_cf = {t.casefold() for t in it["tags_list"]}
                missing_t = [t for t in req["suggested_tags"] if t.casefold() not in cur_cf]
                if missing_t:
                    new_tags = self._normalize_tags_str(", ".join([*it["tags_list"], *missing_t]))

            eff_dt_for_charter = new_dt if new_dt is not None else cur_dt
            eff_addr_for_charter = new_addr if new_addr is not None else it["addressee"]
            cur_charter = (it.get("charter_section") or "").strip()
            in_charter_dir = "/library/charter/" in str(it.get("rel_path") or "").replace("\\", "/")
            new_charter: Optional[str] = None
            cur_status = (it.get("doc_status") or "").strip()
            new_status: Optional[str] = None

            if reset_charter:
                g_ch = guess_charter_section(
                    it["filename"], it["content_text"], eff_dt_for_charter, eff_addr_for_charter
                )
                if in_charter_dir and not g_ch:
                    g_ch = cur_charter or "Прочие уставные"
                if g_ch != cur_charter:
                    new_charter = g_ch
                if not g_ch and cur_status:
                    new_status = ""
            elif (not cur_charter) if only_empty else True:
                g_ch = guess_charter_section(
                    it["filename"], it["content_text"], eff_dt_for_charter, eff_addr_for_charter
                )
                if g_ch and g_ch != cur_charter:
                    new_charter = g_ch

            eff_charter_after = new_charter if new_charter is not None else cur_charter
            if eff_charter_after and not cur_status and new_status is None:
                new_status = guess_doc_status(it["filename"], it["content_text"], is_charter=True)

            if any(x is not None for x in (new_dt, new_addr, new_num, new_date, new_tags, new_charter, new_status)):
                self.update_library_document_meta(
                    it["source"],
                    it["doc_id"],
                    doc_type=new_dt,
                    addressee=new_addr,
                    doc_number=new_num,
                    doc_date=new_date,
                    tags=new_tags,
                    charter_section=new_charter,
                    doc_status=new_status,
                )
                if new_dt is not None:
                    classified += 1
                if new_addr is not None:
                    addr_filled += 1
                if new_num is not None:
                    numbers_filled += 1
                if new_date is not None:
                    dates_filled += 1
                if new_tags is not None:
                    tags_enriched += 1
                if new_charter is not None:
                    if new_charter:
                        charter_classified += 1
                    elif cur_charter:
                        charter_cleared += 1

        return {
            "classified": classified,
            "addressee_filled": addr_filled,
            "numbers_filled": numbers_filled,
            "dates_filled": dates_filled,
            "tags_enriched": tags_enriched,
            "charter_classified": charter_classified,
            "charter_cleared": charter_cleared,
            "total": len(docs),
        }

    # -------------------------------------------------------------------------
    # v5.7: Закреплённые подборки («Мои подборки») и поиск прошлой редакции (Diff)
    # -------------------------------------------------------------------------

    def get_library_saved_collections(self) -> list[dict[str, Any]]:
        """Возвращает сохранённые пользовательские подборки фильтров Библиотеки («Мои подборки»)."""
        raw = self.get_setting("library_saved_collections", "").strip()
        if not raw:
            return []
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            return []
        if not isinstance(data, list):
            return []
        out: list[dict[str, Any]] = []
        for it in data:
            if isinstance(it, dict) and str(it.get("name") or "").strip():
                out.append(it)
        return out

    def save_library_saved_collections(self, collections: list[dict[str, Any]]) -> None:
        """Сохраняет список пользовательских подборок Библиотеки в таблицу settings."""
        clean = [it for it in (collections or []) if isinstance(it, dict) and str(it.get("name") or "").strip()]
        self.set_setting("library_saved_collections", json.dumps(clean, ensure_ascii=False))

    def get_other_active_charter_docs(
        self,
        charter_section: str,
        exclude_uid: str = "",
    ) -> list[dict[str, Any]]:
        """Возвращает другие действующие документы в указанном подразделе Уставного фонда (для автоархивации редакций)."""
        if not charter_section:
            return []
        docs = self.get_library_documents(
            charter_section=charter_section,
            doc_status="Действующий",
            sort_by="doc_date_desc",
        )
        return [d for d in docs if d["uid"] != exclude_uid]

    def find_previous_edition(self, source: str, doc_id: int) -> Optional[dict[str, Any]]:
        """
        Подбирает наиболее вероятную предыдущую редакцию выбранного документа для быстрого Diff-сравнения (v5.7):
          1. В том же подразделе Уставного фонда (приоритет: Архивные, затем по дате документа/добавления);
          2. Резервно — среди документов того же Вида документа со схожим названием.
        """
        cur = self.get_library_document(source, doc_id)
        if cur is None:
            return None
        cur_uid = cur["uid"]
        cur_ch = cur.get("charter_section") or ""
        cur_dt = cur.get("doc_type") or ""
        cur_date_key = cur.get("doc_date") or cur.get("added_at_sort") or ""
        cur_stem = os.path.splitext(cur.get("filename") or "")[0].casefold()

        def _is_text_comparable(d: dict[str, Any]) -> bool:
            return bool(d.get("exists")) and d.get("ext") not in IMAGE_PREVIEW_EXTS and d.get("ext_group") != "Архивы"

        candidates: list[dict[str, Any]] = []
        if cur_ch:
            pool = self.get_library_documents(charter_section=cur_ch, sort_by="doc_date_desc")
            candidates = [d for d in pool if d["uid"] != cur_uid and _is_text_comparable(d)]

        if not candidates and cur_dt:
            pool = self.get_library_documents(doc_type=cur_dt, sort_by="doc_date_desc")
            candidates = [d for d in pool if d["uid"] != cur_uid and _is_text_comparable(d)]

        if not candidates:
            return None

        def _rank(d: dict[str, Any]) -> tuple[int, int, float, tuple[int, ...]]:
            d_st = d.get("doc_status") or ""
            # Если текущий — Действующий/Проект, предпочитаем Архивный; иначе любой другой
            if cur.get("doc_status") in ("Действующий", "Проект", ""):
                st_pref = 0 if d_st == "Архивный" else 1
            else:
                st_pref = 0 if d_st == "Действующий" else 1
            d_key = d.get("doc_date") or d.get("added_at_sort") or ""
            older_pref = 0 if (cur_date_key and d_key and d_key < cur_date_key) else 1
            d_stem = os.path.splitext(d.get("filename") or "")[0].casefold()
            sim = difflib.SequenceMatcher(None, cur_stem, d_stem).ratio()
            neg_date = tuple(-ord(ch) for ch in d_key.ljust(19, "\x00")[:19]) if d_key else (0,)
            return (st_pref, older_pref, -round(sim, 3), neg_date)

        candidates.sort(key=_rank)
        return candidates[0]

    def rename_library_document(
        self,
        source: str,
        doc_id: int,
        new_filename: str,
    ) -> dict[str, Any]:
        """
        Переименовывает файл документа на диске и в БД с сохранением всех метаданных, тегов и индекса (v5.3).
        Для вложения задачи автоматически добавляет запись о переименовании в журнал задачи.
        """
        doc = self.get_library_document(source, doc_id)
        if doc is None:
            raise ValueError("Выбранный документ не найден в Библиотеке.")
        if not doc["exists"]:
            raise FileNotFoundError(f"Файл отсутствует на диске:\n{doc['abs_path']}")

        raw_new = os.path.basename((new_filename or "").replace("\\", "/").strip())
        safe_new = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", raw_new).strip(" .")
        if not safe_new or safe_new in (".", ".."):
            raise ValueError("Введите корректное новое имя файла.")

        old_name = doc["filename"]
        old_ext = os.path.splitext(old_name)[1]
        new_stem, new_ext = os.path.splitext(safe_new)
        if not new_ext and old_ext:
            safe_new = f"{safe_new}{old_ext}"
            new_stem = os.path.splitext(safe_new)[0]
        if not new_stem.strip(" ._"):
            raise ValueError("Имя файла не может быть пустым.")
        if safe_new == old_name:
            return doc

        old_abs = doc["abs_path"]
        parent_dir = os.path.dirname(old_abs)
        new_abs = os.path.join(parent_dir, safe_new)
        same_ci = os.path.normcase(old_abs) == os.path.normcase(new_abs)

        if not same_ci and os.path.exists(new_abs):
            raise FileExistsError(f"Файл с именем «{safe_new}» уже существует в папке:\n{parent_dir}")

        if same_ci:
            # Безопасная смена регистра имени файла в Windows через временное имя
            tmp_abs = os.path.join(parent_dir, f"._lp_ren_{secrets.token_hex(4)}_{safe_new}")
            os.rename(old_abs, tmp_abs)
            try:
                os.rename(tmp_abs, new_abs)
            except Exception:
                os.rename(tmp_abs, old_abs)
                raise
        else:
            os.rename(old_abs, new_abs)

        new_rel = os.path.relpath(new_abs, self.base_dir).replace("\\", "/")
        src_norm = "library" if doc["source"] == "library" else "task"
        tbl = "library_documents" if src_norm == "library" else "attachments"
        ts_now = now_ru_str()
        ts_sec = now_ru_sec_str()

        with self._connect() as conn:
            if src_norm == "library":
                conn.execute(
                    "UPDATE library_documents SET filename = ?, rel_path = ?, updated_at = ? WHERE id = ?",
                    (safe_new, new_rel, ts_sec, int(doc_id)),
                )
            else:
                conn.execute(
                    "UPDATE attachments SET filename = ?, rel_path = ? WHERE id = ?",
                    (safe_new, new_rel, int(doc_id)),
                )
                if doc["task_id"] is not None:
                    conn.execute(
                        "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                        (int(doc["task_id"]), f"Переименован документ: «{old_name}» -> «{safe_new}».", ts_now),
                    )
                    conn.execute(
                        "UPDATE tasks SET updated_at = ? WHERE id = ?",
                        (ts_sec, int(doc["task_id"])),
                    )

        return self.get_library_document(src_norm, int(doc_id)) or doc

    def relink_library_document(
        self,
        source: str,
        doc_id: int,
        new_source_file_path: str,
    ) -> dict[str, Any]:
        """
        Перепривязывает отсутствующий (или перемещённый) файл документа Библиотеки к новому файлу на диске (v5.4):
          - копирует выбранный файл в attachments/task_<id>/ или attachments/library/;
          - обновляет filename, rel_path, размер, SHA-256 и текстовый индекс;
          - полностью сохраняет вид документа, адресата, №/дату, теги, аннотацию и статус Избранного;
          - для вложений задач добавляет запись в журнал хода работы.
        """
        doc = self.get_library_document(source, doc_id)
        if doc is None:
            raise ValueError("Выбранный документ не найден в Библиотеке.")
        if not new_source_file_path or not os.path.isfile(new_source_file_path):
            raise FileNotFoundError(f"Указанный файл не найден на диске:\n{new_source_file_path}")

        src_norm = "library" if doc["source"] == "library" else "task"
        dest_dir = (
            (
                self.get_charter_attachments_dir(ensure_exists=True)
                if doc.get("is_charter")
                else self.get_library_attachments_dir(ensure_exists=True)
            )
            if src_norm == "library"
            else self.get_task_attachments_dir(int(doc["task_id"]), ensure_exists=True)
        )
        old_name = doc["filename"]
        orig_new_name = os.path.basename(new_source_file_path)
        stem, ext = os.path.splitext(orig_new_name)

        if _same_path(os.path.dirname(new_source_file_path), dest_dir):
            candidate_name = orig_new_name
            dest_path = os.path.abspath(new_source_file_path)
        else:
            candidate_name = orig_new_name
            dest_path = os.path.join(dest_dir, candidate_name)
            if os.path.exists(dest_path) and not _same_path(dest_path, new_source_file_path):
                ts_suffix = datetime.now().strftime("%Y%m%d_%H%M%S")
                candidate_name = f"{stem}_{ts_suffix}{ext}"
                dest_path = os.path.join(dest_dir, candidate_name)
                cnt = 1
                while os.path.exists(dest_path):
                    candidate_name = f"{stem}_{ts_suffix}_{cnt}{ext}"
                    dest_path = os.path.join(dest_dir, candidate_name)
                    cnt += 1
            if not _same_path(dest_path, new_source_file_path):
                shutil.copy2(new_source_file_path, dest_path)

        rel_path = os.path.relpath(dest_path, self.base_dir).replace("\\", "/")
        extracted_txt, _st = extract_document_text(dest_path)
        try:
            f_size = int(os.path.getsize(dest_path))
            f_mtime = float(os.path.getmtime(dest_path))
            f_sha = _sha256_file(dest_path)
        except OSError:
            f_size, f_mtime, f_sha = 0, 0.0, ""

        ts_now = now_ru_str()
        ts_sec = now_ru_sec_str()
        with self._connect() as conn:
            if src_norm == "library":
                conn.execute(
                    """
                    UPDATE library_documents
                    SET filename = ?, rel_path = ?, file_size = ?, sha256 = ?,
                        content_text = ?, indexed_mtime = ?, indexed_size = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (candidate_name, rel_path, f_size, f_sha, extracted_txt, f_mtime, f_size, ts_sec, int(doc_id)),
                )
            else:
                conn.execute(
                    """
                    UPDATE attachments
                    SET filename = ?, rel_path = ?, file_size = ?, sha256 = ?,
                        content_text = ?, indexed_mtime = ?, indexed_size = ?
                    WHERE id = ?
                    """,
                    (candidate_name, rel_path, f_size, f_sha, extracted_txt, f_mtime, f_size, int(doc_id)),
                )
                if doc["task_id"] is not None:
                    conn.execute(
                        "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                        (int(doc["task_id"]), f"Перепривязан файл документа: «{old_name}» -> «{candidate_name}».", ts_now),
                    )
                    conn.execute(
                        "UPDATE tasks SET updated_at = ? WHERE id = ?",
                        (ts_sec, int(doc["task_id"])),
                    )

        return self.get_library_document(src_norm, int(doc_id)) or doc

    def get_library_duplicate_groups(self) -> list[dict[str, Any]]:
        """
        Группирует дубликаты Библиотеки по точному совпадению SHA-256 (v5.4) для Мастера очистки дубликатов.
        Внутри каждой группы сначала идут вложения задач (приоритет сохранения), затем общие документы Библиотеки.
        """
        dups = self.get_library_documents(only_duplicates=True, sort_by="dup_group")
        grouped: dict[str, list[dict[str, Any]]] = {}
        for d in dups:
            sha = d.get("sha256") or ""
            if not sha:
                continue
            grouped.setdefault(sha, []).append(d)

        groups: list[dict[str, Any]] = []
        for sha, items in grouped.items():
            if len(items) < 2:
                continue
            items.sort(
                key=lambda x: (
                    0 if x["exists"] else 1,
                    0 if x["source"] == "task" else 1,
                    0 if (x["doc_number"] or x["summary"] or x["is_favorite"]) else 1,
                    x["added_at_sort"],
                    x["doc_id"],
                )
            )
            f_sz = max(int(x["file_size"] or 0) for x in items)
            reclaim = sum(int(x["file_size"] or 0) for x in items[1:])
            standalone_extra = sum(1 for x in items[1:] if x["source"] == "library")
            groups.append(
                {
                    "sha256": sha,
                    "sha_short": sha[:12],
                    "count": len(items),
                    "file_size": f_sz,
                    "file_size_label": format_file_size(f_sz),
                    "reclaimable_bytes": reclaim,
                    "reclaimable_label": format_file_size(reclaim),
                    "standalone_extra_count": standalone_extra,
                    "primary_name": items[0]["filename"],
                    "docs": items,
                }
            )
        groups.sort(key=lambda g: (-g["reclaimable_bytes"], -g["count"], g["primary_name"].casefold()))
        return groups

    @staticmethod
    def _highlight_inline_diff(old_line: str, new_line: str) -> tuple[str, str]:
        """Выполняет внутристроковое сравнение по словам и возвращает (old_html, new_html) с подсветкой."""
        tok_re = re.compile(r"\w+|\s+|[^\w\s]+")
        a_toks = tok_re.findall(old_line)
        b_toks = tok_re.findall(new_line)
        sm = difflib.SequenceMatcher(None, a_toks, b_toks, autojunk=False)
        old_parts: list[str] = []
        new_parts: list[str] = []
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            a_seg = html.escape("".join(a_toks[i1:i2]))
            b_seg = html.escape("".join(b_toks[j1:j2]))
            if tag == "equal":
                old_parts.append(a_seg)
                new_parts.append(b_seg)
            elif tag == "delete":
                old_parts.append(f'<del class="w-del">{a_seg}</del>')
            elif tag == "insert":
                new_parts.append(f'<ins class="w-ins">{b_seg}</ins>')
            elif tag == "replace":
                if a_seg:
                    old_parts.append(f'<del class="w-del">{a_seg}</del>')
                if b_seg:
                    new_parts.append(f'<ins class="w-ins">{b_seg}</ins>')
        return "".join(old_parts), "".join(new_parts)

    def compare_library_documents(
        self,
        doc_a_ref: tuple[str, int],
        doc_b_ref: tuple[str, int],
        output_html_path: str,
    ) -> dict[str, Any]:
        """
        Сравнивает две редакции документа из Библиотеки (DOCX, ODT, PDF, XLSX, RTF, TXT, HTML)
        на базе встроенного difflib и формирует наглядный интерактивный HTML-отчёт с подсветкой
        удалённых и добавленных фрагментов (v5.3).
        """
        doc_a = self.get_library_document(doc_a_ref[0], int(doc_a_ref[1]))
        doc_b = self.get_library_document(doc_b_ref[0], int(doc_b_ref[1]))
        if doc_a is None or doc_b is None:
            raise ValueError("Один из выбранных для сравнения документов не найден.")

        def _get_doc_text(d: dict[str, Any]) -> str:
            if not d["is_indexed"] and d["exists"]:
                self.index_document(d["source"], d["doc_id"], force=False)
                refreshed = self.get_library_document(d["source"], d["doc_id"])
                if refreshed is not None:
                    d.update(refreshed)
            txt = (d.get("content_text") or "").strip()
            if not txt and d["exists"]:
                ext_txt, _st = extract_document_text(d["abs_path"])
                txt = ext_txt.strip()
            return txt

        txt_a = _get_doc_text(doc_a)
        txt_b = _get_doc_text(doc_b)
        if not txt_a:
            raise ValueError(
                f"Не удалось извлечь текст из первого документа «{doc_a['filename']}» "
                "(возможно, это графический скан без текстового слоя или бинарный файл)."
            )
        if not txt_b:
            raise ValueError(
                f"Не удалось извлечь текст из второго документа «{doc_b['filename']}» "
                "(возможно, это графический скан без текстового слоя или бинарный файл)."
            )

        lines_a = [ln.rstrip() for ln in txt_a.replace("\r\n", "\n").replace("\r", "\n").splitlines()]
        lines_b = [ln.rstrip() for ln in txt_b.replace("\r\n", "\n").replace("\r", "\n").splitlines()]

        matcher = difflib.SequenceMatcher(None, lines_a, lines_b, autojunk=False)
        similarity_pct = round(matcher.ratio() * 100.0, 1)

        side_rows: list[str] = []
        unified_rows: list[str] = []
        added_cnt = 0
        removed_cnt = 0
        changed_cnt = 0
        equal_cnt = 0

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                for off in range(i2 - i1):
                    la_num = i1 + off + 1
                    lb_num = j1 + off + 1
                    esc = html.escape(lines_a[i1 + off]) or "&nbsp;"
                    equal_cnt += 1
                    side_rows.append(
                        f'<tr class="row-eq">'
                        f'<td class="ln">{la_num}</td><td class="code">{esc}</td>'
                        f'<td class="ln">{lb_num}</td><td class="code">{esc}</td></tr>'
                    )
                    unified_rows.append(
                        f'<tr class="row-eq"><td class="ln">{la_num}</td><td class="ln">{lb_num}</td>'
                        f'<td class="sign">&nbsp;</td><td class="code">{esc}</td></tr>'
                    )
            elif tag == "delete":
                for off in range(i2 - i1):
                    la_num = i1 + off + 1
                    esc = html.escape(lines_a[i1 + off]) or "&nbsp;"
                    removed_cnt += 1
                    side_rows.append(
                        f'<tr class="row-del">'
                        f'<td class="ln">{la_num}</td><td class="code c-del">{esc}</td>'
                        f'<td class="ln"></td><td class="code c-empty"></td></tr>'
                    )
                    unified_rows.append(
                        f'<tr class="row-del"><td class="ln">{la_num}</td><td class="ln"></td>'
                        f'<td class="sign s-del">&minus;</td><td class="code c-del">{esc}</td></tr>'
                    )
            elif tag == "insert":
                for off in range(j2 - j1):
                    lb_num = j1 + off + 1
                    esc = html.escape(lines_b[j1 + off]) or "&nbsp;"
                    added_cnt += 1
                    side_rows.append(
                        f'<tr class="row-ins">'
                        f'<td class="ln"></td><td class="code c-empty"></td>'
                        f'<td class="ln">{lb_num}</td><td class="code c-ins">{esc}</td></tr>'
                    )
                    unified_rows.append(
                        f'<tr class="row-ins"><td class="ln"></td><td class="ln">{lb_num}</td>'
                        f'<td class="sign s-ins">+</td><td class="code c-ins">{esc}</td></tr>'
                    )
            elif tag == "replace":
                max_len = max(i2 - i1, j2 - j1)
                for off in range(max_len):
                    has_a = (i1 + off) < i2
                    has_b = (j1 + off) < j2
                    if has_a and has_b:
                        la_num = i1 + off + 1
                        lb_num = j1 + off + 1
                        old_h, new_h = self._highlight_inline_diff(lines_a[i1 + off], lines_b[j1 + off])
                        changed_cnt += 1
                        side_rows.append(
                            f'<tr class="row-chg">'
                            f'<td class="ln">{la_num}</td><td class="code c-del">{old_h or "&nbsp;"}</td>'
                            f'<td class="ln">{lb_num}</td><td class="code c-ins">{new_h or "&nbsp;"}</td></tr>'
                        )
                        unified_rows.append(
                            f'<tr class="row-chg"><td class="ln">{la_num}</td><td class="ln"></td>'
                            f'<td class="sign s-del">&minus;</td><td class="code c-del">{old_h or "&nbsp;"}</td></tr>'
                        )
                        unified_rows.append(
                            f'<tr class="row-chg"><td class="ln"></td><td class="ln">{lb_num}</td>'
                            f'<td class="sign s-ins">+</td><td class="code c-ins">{new_h or "&nbsp;"}</td></tr>'
                        )
                    elif has_a:
                        la_num = i1 + off + 1
                        esc = html.escape(lines_a[i1 + off]) or "&nbsp;"
                        removed_cnt += 1
                        side_rows.append(
                            f'<tr class="row-del">'
                            f'<td class="ln">{la_num}</td><td class="code c-del">{esc}</td>'
                            f'<td class="ln"></td><td class="code c-empty"></td></tr>'
                        )
                        unified_rows.append(
                            f'<tr class="row-del"><td class="ln">{la_num}</td><td class="ln"></td>'
                            f'<td class="sign s-del">&minus;</td><td class="code c-del">{esc}</td></tr>'
                        )
                    elif has_b:
                        lb_num = j1 + off + 1
                        esc = html.escape(lines_b[j1 + off]) or "&nbsp;"
                        added_cnt += 1
                        side_rows.append(
                            f'<tr class="row-ins">'
                            f'<td class="ln"></td><td class="code c-empty"></td>'
                            f'<td class="ln">{lb_num}</td><td class="code c-ins">{esc}</td></tr>'
                        )
                        unified_rows.append(
                            f'<tr class="row-ins"><td class="ln"></td><td class="ln">{lb_num}</td>'
                            f'<td class="sign s-ins">+</td><td class="code c-ins">{esc}</td></tr>'
                        )

        identical = (added_cnt == 0 and removed_cnt == 0 and changed_cnt == 0)
        gen_at = now_ru_str()

        def _meta_line(d: dict[str, Any]) -> str:
            parts = [d["file_size_label"], f"добавлен {d['added_at']}"]
            if d["doc_number"]:
                parts.append(f"№ {d['doc_number']}")
            if d["doc_date_ru"]:
                parts.append(f"от {d['doc_date_ru']}")
            if d["task_id"] is not None:
                parts.append(f"Задача #{d['task_id']}")
            else:
                parts.append("Библиотека (общий)")
            return " • ".join(parts)

        identical_banner = (
            '<div class="same-banner">Текстовое содержимое обеих редакций полностью совпадает (отличий не обнаружено).</div>'
            if identical
            else ""
        )

        report_html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>Сравнение редакций — {html.escape(doc_a['filename'])} vs {html.escape(doc_b['filename'])}</title>
<style>
@page {{ size: A4 landscape; margin: 10mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 12.5px; color: #0f172a; background: #f1f5f9; margin: 0; padding: 16px; }}
.sheet {{ max-width: 1480px; margin: 0 auto; background: #fff; border: 1px solid #dbe2ea; border-radius: 10px; padding: 18px 22px; box-shadow: 0 4px 20px rgba(15,23,42,.06); }}
.hdr {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; border-bottom: 2px solid #121824; padding-bottom: 12px; margin-bottom: 14px; flex-wrap: wrap; }}
h1 {{ margin: 0 0 4px 0; font-size: 19px; color: #121824; }}
.sub {{ color: #475569; font-size: 11.5px; }}
.toolbar {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
.btn {{ border: 1px solid #cbd5e1; background: #f8fafc; color: #1e293b; border-radius: 7px; padding: 7px 12px; font-size: 12px; font-weight: 600; cursor: pointer; }}
.btn:hover {{ background: #e2e8f0; }}
.btn.active {{ background: #1C2536; color: #F8F6F0; border-color: #121824; }}
.btn-print {{ background: #1d4ed8; color: #fff; border-color: #1e40af; }}
.btn-print:hover {{ background: #1e40af; }}
.files-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px; }}
.fbox {{ border: 1px solid #dbe2ea; border-radius: 8px; padding: 10px 12px; background: #f8fafc; }}
.fbox.left {{ border-left: 4px solid #dc2626; }}
.fbox.right {{ border-left: 4px solid #16a34a; }}
.flbl {{ font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: .5px; color: #64748b; }}
.fname {{ font-size: 13.5px; font-weight: 700; color: #0f172a; margin: 2px 0; word-break: break-word; }}
.fmeta {{ font-size: 11px; color: #475569; }}
.kpi {{ display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 14px; }}
.pill {{ padding: 5px 11px; border-radius: 7px; font-size: 12px; font-weight: 700; border: 1px solid transparent; }}
.p-sim {{ background: #e8f1fc; color: #1e40af; border-color: #9ebce4; }}
.p-ins {{ background: #dcfce7; color: #166534; border-color: #86efac; }}
.p-del {{ background: #fee2e2; color: #991b1b; border-color: #fca5a5; }}
.p-chg {{ background: #fef3c7; color: #92400e; border-color: #fcd34d; }}
.p-eq  {{ background: #f1f5f9; color: #475569; border-color: #cbd5e1; }}
.same-banner {{ background: #dcfce7; color: #166534; border: 1px solid #86efac; border-radius: 8px; padding: 10px 14px; font-weight: 600; margin-bottom: 12px; }}
table.diff {{ width: 100%; border-collapse: collapse; table-layout: fixed; font-family: "Segoe UI", Arial, sans-serif; }}
table.diff th {{ background: #1C2536; color: #F8F6F0; padding: 7px 9px; text-align: left; font-size: 11px; border: 1px solid #121824; }}
table.diff td {{ border: 1px solid #e2e8f0; padding: 5px 8px; vertical-align: top; word-wrap: break-word; white-space: pre-wrap; line-height: 1.45; }}
td.ln {{ width: 42px; text-align: right; color: #94a3b8; background: #f8fafc; font-size: 11px; user-select: none; font-family: Consolas, monospace; }}
td.sign {{ width: 24px; text-align: center; font-weight: 700; user-select: none; }}
td.s-del {{ background: #fee2e2; color: #b91c1c; }}
td.s-ins {{ background: #dcfce7; color: #15803d; }}
td.c-del {{ background: #fef2f2; }}
td.c-ins {{ background: #f0fdf4; }}
td.c-empty {{ background: #f8fafc; }}
del.w-del {{ background: #fecaca; color: #7f1d1d; text-decoration: line-through; padding: 0 2px; border-radius: 3px; }}
ins.w-ins {{ background: #bbf7d0; color: #14532d; text-decoration: none; font-weight: 700; padding: 0 2px; border-radius: 3px; }}
body.only-diff tr.row-eq {{ display: none; }}
#tbl-unified {{ display: none; }}
body.mode-unified #tbl-side {{ display: none; }}
body.mode-unified #tbl-unified {{ display: table; }}
.foot {{ margin-top: 14px; font-size: 10.5px; color: #64748b; display: flex; justify-content: space-between; }}
@media print {{ body {{ background: #fff; padding: 0; }} .sheet {{ border: none; box-shadow: none; padding: 0; }} .toolbar {{ display: none; }} del.w-del, ins.w-ins, td.c-del, td.c-ins {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }} }}
</style>
</head>
<body>
<div class="sheet">
  <div class="hdr">
    <div>
      <h1>Сравнение двух редакций документа (Diff)</h1>
      <div class="sub">Юридический планер v{html.escape(APP_VERSION)} — Библиотека документов • Сформировано: {html.escape(gen_at)}</div>
    </div>
    <div class="toolbar">
      <button id="btn-side" class="btn active" onclick="setMode('side')">Бок о бок</button>
      <button id="btn-uni" class="btn" onclick="setMode('unified')">Единая лента</button>
      <button id="btn-only" class="btn" onclick="toggleOnlyDiff()">Только отличия</button>
      <button class="btn btn-print" onclick="window.print()">Печать / PDF</button>
    </div>
  </div>

  <div class="files-grid">
    <div class="fbox left">
      <div class="flbl">Редакция 1 (исходная / база)</div>
      <div class="fname">{html.escape(doc_a['filename'])}</div>
      <div class="fmeta">{html.escape(_meta_line(doc_a))}</div>
    </div>
    <div class="fbox right">
      <div class="flbl">Редакция 2 (новая / сравниваемая)</div>
      <div class="fname">{html.escape(doc_b['filename'])}</div>
      <div class="fmeta">{html.escape(_meta_line(doc_b))}</div>
    </div>
  </div>

  <div class="kpi">
    <span class="pill p-sim">Сходство текста: {similarity_pct:.1f}%</span>
    <span class="pill p-chg">Изменено строк/абзацев: {changed_cnt}</span>
    <span class="pill p-ins">Добавлено: +{added_cnt}</span>
    <span class="pill p-del">Удалено: &minus;{removed_cnt}</span>
    <span class="pill p-eq">Без изменений: {equal_cnt}</span>
  </div>
  {identical_banner}

  <table id="tbl-side" class="diff">
    <thead>
      <tr>
        <th style="width:42px">№</th>
        <th>Редакция 1: {html.escape(doc_a['filename'])}</th>
        <th style="width:42px">№</th>
        <th>Редакция 2: {html.escape(doc_b['filename'])}</th>
      </tr>
    </thead>
    <tbody>
      {"".join(side_rows)}
    </tbody>
  </table>

  <table id="tbl-unified" class="diff">
    <thead>
      <tr>
        <th style="width:42px">Р1</th>
        <th style="width:42px">Р2</th>
        <th style="width:24px">&plusmn;</th>
        <th>Единая лента изменений</th>
      </tr>
    </thead>
    <tbody>
      {"".join(unified_rows)}
    </tbody>
  </table>

  <div class="foot">
    <span>Юридический планер v{html.escape(APP_VERSION)} — Сравнение редакций (difflib)</span>
    <span>&copy; {html.escape(DEVELOPER_COPYRIGHT)}</span>
  </div>
</div>
<script>
function setMode(m) {{
  document.body.classList.toggle('mode-unified', m === 'unified');
  document.getElementById('btn-side').classList.toggle('active', m === 'side');
  document.getElementById('btn-uni').classList.toggle('active', m === 'unified');
}}
function toggleOnlyDiff() {{
  var on = document.body.classList.toggle('only-diff');
  document.getElementById('btn-only').classList.toggle('active', on);
}}
</script>
</body>
</html>"""

        abs_out = os.path.abspath(output_html_path)
        os.makedirs(os.path.dirname(abs_out), exist_ok=True)
        with open(abs_out, "w", encoding="utf-8") as f:
            f.write(report_html)

        return {
            "path": abs_out,
            "doc_a_name": doc_a["filename"],
            "doc_b_name": doc_b["filename"],
            "similarity_pct": similarity_pct,
            "added_blocks": added_cnt,
            "removed_blocks": removed_cnt,
            "changed_blocks": changed_cnt,
            "equal_blocks": equal_cnt,
            "identical": identical,
        }

    def _build_dossier_inventory_html(
        self,
        entries: list[dict[str, Any]],
        dossier_title: str,
    ) -> str:
        generated_at = now_ru_str()
        total_sz = sum(int(e["doc"]["file_size"] or 0) for e in entries)
        rows_html: list[str] = []
        for idx, entry in enumerate(entries, start=1):
            d = entry["doc"]
            src_str = f"Задача #{d['task_id']}: {d['task_title']}" if d["task_id"] else "Библиотека (общий)"
            req_parts = [p for p in (f"№ {d['doc_number']}" if d["doc_number"] else "", d["doc_date_ru"]) if p]
            rows_html.append(
                f"<tr>"
                f"<td style='text-align:center;font-weight:700'>{idx}</td>"
                f"<td><strong>{html.escape(entry['export_name'])}</strong>"
                + (f"<div class='sub'>{html.escape(d['summary'])}</div>" if d["summary"] else "")
                + "</td>"
                f"<td>{html.escape(d['doc_type'] or '—')}</td>"
                f"<td>{html.escape(d['addressee'] or '—')}</td>"
                f"<td>{html.escape(' от '.join(req_parts) if req_parts else '—')}</td>"
                f"<td>{html.escape(src_str)}</td>"
                f"<td style='text-align:right;white-space:nowrap'>{html.escape(d['file_size_label'])}</td>"
                f"</tr>"
            )
        return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>{html.escape(dossier_title)} — Опись документов</title>
<style>
@page {{ size: A4 landscape; margin: 12mm; }}
body {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 12px; color: #0f172a; margin: 0; padding: 18px; background: #f8fafc; }}
.sheet {{ max-width: 1320px; margin: 0 auto; background: #fff; border: 1px solid #dbe2ea; border-radius: 10px; padding: 20px 24px; }}
.hdr {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #121824; padding-bottom: 10px; margin-bottom: 14px; }}
h1 {{ margin: 0 0 4px 0; font-size: 19px; color: #121824; }}
.meta {{ color: #475569; font-size: 11.5px; }}
.btn {{ background: #1d4ed8; color: #fff; border: none; border-radius: 7px; padding: 8px 14px; font-weight: 600; cursor: pointer; }}
table {{ width: 100%; border-collapse: collapse; }}
th {{ background: #1C2536; color: #F8F6F0; padding: 8px 9px; text-align: left; border: 1px solid #121824; font-size: 11px; }}
td {{ padding: 7px 9px; border: 1px solid #dbe2ea; vertical-align: top; }}
tbody tr:nth-child(even) {{ background: #f8fafc; }}
.sub {{ color: #475569; font-size: 11px; margin-top: 3px; }}
.foot {{ margin-top: 14px; font-size: 10.5px; color: #64748b; display: flex; justify-content: space-between; }}
@media print {{ body {{ background: #fff; padding: 0; }} .sheet {{ border: none; padding: 0; }} .btn {{ display: none; }} }}
</style>
</head>
<body>
<div class="sheet">
  <div class="hdr">
    <div>
      <h1>Опись документов — {html.escape(dossier_title)}</h1>
      <div class="meta">Сформировано: {html.escape(generated_at)} &nbsp;|&nbsp; Документов: {len(entries)} &nbsp;|&nbsp; Общий объём: {html.escape(format_file_size(total_sz))}</div>
    </div>
    <button class="btn" onclick="window.print()">Печать / PDF</button>
  </div>
  <table>
    <thead>
      <tr>
        <th style="width:38px">№</th>
        <th>Имя файла и аннотация</th>
        <th style="width:160px">Вид документа</th>
        <th style="width:180px">Адресат / Контрагент</th>
        <th style="width:140px">Реквизиты</th>
        <th style="width:220px">Источник / Задача</th>
        <th style="width:85px">Размер</th>
      </tr>
    </thead>
    <tbody>
      {"".join(rows_html)}
    </tbody>
  </table>
  <div class="foot">
    <span>Юридический планер v{html.escape(APP_VERSION)} — Раздел «Библиотека»</span>
    <span>&copy; {html.escape(DEVELOPER_COPYRIGHT)}</span>
  </div>
</div>
</body>
</html>"""

    def _build_dossier_inventory_xlsx(
        self,
        entries: list[dict[str, Any]],
        dossier_title: str,
        xlsx_path: str,
    ) -> bool:
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        except ImportError:
            return False

        _xlsx_illegal_re = re.compile(r"[\x00-\x08\x0e-\x1f\x7f]")

        def _clean_cell_str(text: Any) -> str:
            s = str(text if text is not None else "")
            s = s.replace("\x0b", " ").replace("\x0c", " ")
            return _xlsx_illegal_re.sub("", s)

        wb = Workbook()
        ws = wb.active
        ws.title = "Опись документов"
        ws.merge_cells("A1:H1")
        ws["A1"] = _clean_cell_str(f"ОПИСЬ ДОКУМЕНТОВ — {dossier_title.upper()}")
        ws["A1"].data_type = "s"
        ws["A1"].font = Font(name="Segoe UI", size=13, bold=True, color="FFFFFF")
        ws["A1"].fill = PatternFill("solid", fgColor="1C2536")
        ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[1].height = 28

        ws.merge_cells("A2:H2")
        ws["A2"] = f"Юридический планер v{APP_VERSION} • Сформировано: {now_ru_str()} • Документов: {len(entries)}"
        ws["A2"].data_type = "s"
        ws["A2"].font = Font(name="Segoe UI", size=9.5, bold=True, color="1E3A5F")
        ws["A2"].fill = PatternFill("solid", fgColor="E8F1FC")
        ws["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[2].height = 20

        headers = [
            ("№", 6), ("Файл в досье", 36), ("Вид документа", 24),
            ("Адресат / Контрагент", 26), ("№ и дата документа", 20),
            ("Теги / Заметка", 28), ("Источник / Задача", 30), ("Размер", 12),
        ]
        thin = Side(border_style="thin", color="C5D3E6")
        bd = Border(left=thin, right=thin, top=thin, bottom=thin)
        ws.row_dimensions[4].height = 24
        for c_i, (h_txt, w_val) in enumerate(headers, start=1):
            cell = ws.cell(row=4, column=c_i, value=h_txt)
            cell.font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1E3A5F")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = bd
            ws.column_dimensions[chr(64 + c_i)].width = w_val

        for idx, entry in enumerate(entries, start=1):
            r = 4 + idx
            d = entry["doc"]
            src_str = f"Задача #{d['task_id']}: {d['task_title']}" if d["task_id"] else "Библиотека (общий)"
            req_s = " от ".join([p for p in (f"№ {d['doc_number']}" if d["doc_number"] else "", d["doc_date_ru"]) if p]) or "—"
            note_s = " | ".join([p for p in (d["tags"], d["summary"]) if p]) or "—"
            row_vals = [
                idx, entry["export_name"], d["doc_type"] or "—",
                d["addressee"] or "—", req_s, note_s, src_str, d["file_size_label"],
            ]
            bg = "F8FAFC" if (idx % 2 == 0) else "FFFFFF"
            for c_i, v in enumerate(row_vals, start=1):
                safe_v = _clean_cell_str(v) if isinstance(v, str) else v
                c = ws.cell(row=r, column=c_i, value=safe_v)
                if isinstance(safe_v, str):
                    c.data_type = "s"
                c.font = Font(name="Segoe UI", size=9.5, color="0F172A")
                c.fill = PatternFill("solid", fgColor=bg)
                c.border = bd
                c.alignment = Alignment(
                    horizontal="center" if c_i in (1, 8) else "left",
                    vertical="center",
                    wrap_text=True,
                )
            ws.row_dimensions[r].height = 24

        ws.freeze_panes = "A5"
        wb.save(xlsx_path)
        return True

    def export_dossier(
        self,
        items: list[tuple[str, int]],
        output_path: str,
        mode: str = "zip",
        dossier_title: str = "Досье документов",
        merge_pdf: bool = False,
    ) -> dict[str, Any]:
        """
        Собирает выбранные документы в единый пакет «Досье» (.zip архив, папку или единый объединённый PDF)
        с автоматической печатной описью (Опись_документов.html и Опись_документов.xlsx)
        и опциональной склейкой всех PDF и сканов в «Досье_объединённое.pdf» (v5.4).
        """
        if not items:
            raise ValueError("Выберите хотя бы один документ для сборки досье.")

        entries: list[dict[str, Any]] = []
        used_names: set[str] = set()
        skipped_missing: list[str] = []

        for src, did in items:
            doc = self.get_library_document(src, did)
            if doc is None:
                continue
            if not doc["exists"]:
                skipped_missing.append(doc["filename"])
                continue
            prefix = f"{len(entries) + 1:02d}_"
            base_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", doc["filename"]).strip(" .") or f"doc_{did}"
            candidate = prefix + base_name
            stem, ext = os.path.splitext(candidate)
            cnt = 1
            while candidate.casefold() in used_names:
                candidate = f"{stem}_{cnt}{ext}"
                cnt += 1
            used_names.add(candidate.casefold())
            entries.append({"doc": doc, "export_name": candidate})

        if not entries:
            raise ValueError("Ни один из выбранных файлов не найден на диске.")

        abs_out = os.path.abspath(output_path)
        entry_paths = [e["doc"]["abs_path"] for e in entries]

        if mode == "pdf":
            mres = merge_documents_to_pdf(entry_paths, abs_out)
            return {
                "path": mres["path"],
                "files_count": mres["merged_files"],
                "skipped_missing": skipped_missing,
                "inventory_html": "",
                "merged_pdf_path": mres["path"],
                "merged_pdf_pages": mres["total_pages"],
                "merged_pdf_files": mres["merged_files"],
                "merged_pdf_skipped": mres["skipped_files"],
            }

        inv_html = self._build_dossier_inventory_html(entries, dossier_title)
        merged_pdf_pages = 0
        merged_pdf_files = 0
        merged_pdf_skipped: list[str] = []
        merged_pdf_path = ""

        if mode == "folder":
            os.makedirs(abs_out, exist_ok=True)
            for e in entries:
                shutil.copy2(e["doc"]["abs_path"], os.path.join(abs_out, e["export_name"]))
            html_out = os.path.join(abs_out, "Опись_документов.html")
            with open(html_out, "w", encoding="utf-8") as hf:
                hf.write(inv_html)
            xlsx_out = os.path.join(abs_out, "Опись_документов.xlsx")
            self._build_dossier_inventory_xlsx(entries, dossier_title, xlsx_out)
            if merge_pdf:
                pdf_out = os.path.join(abs_out, "Досье_объединённое.pdf")
                try:
                    mres = merge_documents_to_pdf(entry_paths, pdf_out)
                    merged_pdf_path = mres["path"]
                    merged_pdf_pages = mres["total_pages"]
                    merged_pdf_files = mres["merged_files"]
                    merged_pdf_skipped = mres["skipped_files"]
                except ValueError:
                    merged_pdf_skipped = [os.path.basename(p) for p in entry_paths]
            return {
                "path": abs_out,
                "files_count": len(entries),
                "skipped_missing": skipped_missing,
                "inventory_html": html_out,
                "merged_pdf_path": merged_pdf_path,
                "merged_pdf_pages": merged_pdf_pages,
                "merged_pdf_files": merged_pdf_files,
                "merged_pdf_skipped": merged_pdf_skipped,
            }

        os.makedirs(os.path.dirname(abs_out), exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp_d:
            html_tmp = os.path.join(tmp_d, "Опись_документов.html")
            with open(html_tmp, "w", encoding="utf-8") as hf:
                hf.write(inv_html)
            xlsx_tmp = os.path.join(tmp_d, "Опись_документов.xlsx")
            has_xlsx = self._build_dossier_inventory_xlsx(entries, dossier_title, xlsx_tmp)
            pdf_tmp = os.path.join(tmp_d, "Досье_объединённое.pdf")
            has_merged_pdf = False
            if merge_pdf:
                try:
                    mres = merge_documents_to_pdf(entry_paths, pdf_tmp)
                    has_merged_pdf = os.path.isfile(pdf_tmp)
                    merged_pdf_pages = mres["total_pages"]
                    merged_pdf_files = mres["merged_files"]
                    merged_pdf_skipped = mres["skipped_files"]
                except ValueError:
                    merged_pdf_skipped = [os.path.basename(p) for p in entry_paths]

            with zipfile.ZipFile(abs_out, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.write(html_tmp, arcname="Опись_документов.html", compress_type=zipfile.ZIP_DEFLATED)
                if has_xlsx and os.path.isfile(xlsx_tmp):
                    zf.write(xlsx_tmp, arcname="Опись_документов.xlsx", compress_type=zipfile.ZIP_DEFLATED)
                if has_merged_pdf:
                    zf.write(pdf_tmp, arcname="Досье_объединённое.pdf", compress_type=zipfile.ZIP_STORED)
                for e in entries:
                    zf.write(
                        e["doc"]["abs_path"],
                        arcname=f"Документы/{e['export_name']}",
                        compress_type=_zip_compress_type_for_file(e["doc"]["abs_path"]),
                    )
        return {
            "path": abs_out,
            "files_count": len(entries),
            "skipped_missing": skipped_missing,
            "inventory_html": "",
            "merged_pdf_path": "Досье_объединённое.pdf" if merged_pdf_pages > 0 else "",
            "merged_pdf_pages": merged_pdf_pages,
            "merged_pdf_files": merged_pdf_files,
            "merged_pdf_skipped": merged_pdf_skipped,
        }

    # -------------------------------------------------------------------------
    # Журнал хода работы (logs)
    # -------------------------------------------------------------------------

    def get_logs(self, task_id: int) -> list[dict[str, Any]]:
        """Возвращает хронологическую ленту записей по задаче (новые сверху)."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, task_id, note, created_at
                FROM logs
                WHERE task_id = ?
                ORDER BY id DESC
                """,
                (task_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_logs_count(self, task_id: int) -> int:
        """Возвращает количество записей в журнале задачи без загрузки текстов."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM logs WHERE task_id = ?",
                (task_id,),
            ).fetchone()
            return int(row["cnt"]) if row else 0

    def add_log(self, task_id: int, note: str) -> dict[str, Any]:
        """Добавляет новую запись в журнал хода работы с меткой ДД.ММ.ГГГГ ЧЧ:ММ."""
        clean_note = note.strip()
        if not strip_rich_markup(clean_note).strip():
            raise ValueError("Текст записи в журнал не может быть пустым.")

        created_at = now_ru_str()
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO logs (task_id, note, created_at) VALUES (?, ?, ?)",
                (task_id, clean_note, created_at),
            )
            log_id = int(cursor.lastrowid)
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )

        return {
            "id": log_id,
            "task_id": task_id,
            "note": clean_note,
            "created_at": created_at,
        }

    def update_log(self, log_id: int, note: str) -> Optional[int]:
        """Обновляет текст записи журнала хода работы. Возвращает task_id задачи."""
        clean_note = note.strip()
        if not strip_rich_markup(clean_note).strip():
            raise ValueError("Текст записи в журнал не может быть пустым.")

        with self._connect() as conn:
            row = conn.execute(
                "SELECT task_id FROM logs WHERE id = ?",
                (log_id,),
            ).fetchone()
            if row is None:
                return None
            task_id = int(row["task_id"])
            conn.execute(
                "UPDATE logs SET note = ? WHERE id = ?",
                (clean_note, log_id),
            )
            conn.execute(
                "UPDATE tasks SET updated_at = ? WHERE id = ?",
                (now_ru_sec_str(), task_id),
            )
            return task_id

    def delete_log(self, log_id: int) -> bool:
        """Удаляет запись из журнала хода работы и обновляет метку последнего изменения задачи."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT task_id FROM logs WHERE id = ?",
                (log_id,),
            ).fetchone()
            cursor = conn.execute("DELETE FROM logs WHERE id = ?", (log_id,))
            if cursor.rowcount > 0 and row is not None:
                conn.execute(
                    "UPDATE tasks SET updated_at = ? WHERE id = ?",
                    (now_ru_sec_str(), int(row["task_id"])),
                )
            return cursor.rowcount > 0

    # -------------------------------------------------------------------------
    # Экспорт отчетов (CSV для Excel и HTML для печати)
    # -------------------------------------------------------------------------

    def export_to_csv(
        self,
        output_path: str,
        tasks: Optional[list[dict[str, Any]]] = None,
    ) -> str:
        """
        Выгружает задачи в CSV с кодировкой utf-8-sig и разделителем ';',
        чтобы кириллица и столбцы сразу корректно открывались в российском Excel.
        """
        records = tasks if tasks is not None else self.get_tasks()
        headers = [
            "ID",
            "Приоритет",
            "Дедлайн",
            "Осталось дней",
            "Категория",
            "Задача",
            "Контрагент / Дело / Объект",
            "Статус",
            "Этапы",
            "Вложений",
            "Описание / Правовая позиция",
            "Создано",
            "Обновлено",
        ]

        _csv_ctrl_re = re.compile(r"[\x00-\x08\x0e-\x1f\x7f]")

        def _clean_csv_val(val: Any) -> Any:
            if not isinstance(val, str):
                return val
            return _csv_ctrl_re.sub("", val.replace("\x0b", "\n").replace("\x0c", "\n"))

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, mode="w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f, delimiter=";", quoting=csv.QUOTE_MINIMAL)
            writer.writerow(headers)
            for item in records:
                days_val = ""
                if item.get("days_left") is not None:
                    if item.get("is_completed"):
                        days_val = "Выполнено"
                    elif item["days_left"] < 0:
                        days_val = f"Просрочено на {abs(item['days_left'])} дн."
                    elif item["days_left"] == 0:
                        days_val = "Сегодня"
                    else:
                        days_val = str(item["days_left"])

                writer.writerow(
                    [
                        _clean_csv_val(v)
                        for v in (
                            item["id"],
                            item["priority"],
                            item.get("deadline_ru", ""),
                            days_val,
                            item["category"],
                            item["title"],
                            item.get("entity_ref", ""),
                            item["status"],
                            format_subtasks_progress_text(
                                item.get("subtasks_done", 0),
                                item.get("subtasks_total", 0),
                            ),
                            item.get("attachments_count", 0),
                            strip_rich_markup(item.get("description") or "").replace("\r\n", "\n"),
                            item.get("created_at", ""),
                            item.get("updated_at_display") or item.get("updated_at", ""),
                        )
                    ]
                )

        return os.path.abspath(output_path)

    def export_to_xlsx(
        self,
        output_path: str,
        tasks: Optional[list[dict[str, Any]]] = None,
        report_title: str = "Управленческий отчёт — Реестр задач юрисконсульта",
        filter_summary: str = "Все задачи",
    ) -> str:
        """
        Формирует полноценную книгу Microsoft Excel (.xlsx) — «Управленческий отчёт с дашбордом»
        в едином нейтрально-пастельном дизайн-коде Юридического планера:
          - Лист 1 «Сводка»: шапка, 6 пастельных KPI-карточек (живые формулы Excel + база),
            сводные таблицы по категориям и статусам, 2 нативные диаграммы Excel;
          - Лист 2 «Реестр задач»: 8-цветная пастель строк как в карточках левой панели планера,
            сигнальные подсветки просрочки/горящих сроков, семантические бейджи приоритета и статуса,
            текстовый формат колонки «Этапы» («5 из 6», без превращения в даты), числовой «Прогресс %»,
            автофильтр, закреплённая шапка и готовая печать A4 альбомный;
          - Лист 3 «Этапы и журнал»: подробная расшифровка всех этапов с комментариями к выполнению
            и последних записей журнала хода работы в тон пастельным карточкам задач.
        """
        try:
            from openpyxl import Workbook
            from openpyxl.chart import BarChart, DoughnutChart, Reference
            from openpyxl.chart.label import DataLabel, DataLabelList
            from openpyxl.chart.series import DataPoint
            from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
            from openpyxl.utils import get_column_letter
        except ImportError as exc:
            raise RuntimeError(
                "Для экспорта в формат Excel (.xlsx) требуется библиотека openpyxl.\n"
                "Установите её командой: pip install openpyxl (или пересоберите .exe через build_exe.bat)."
            ) from exc

        records = tasks if tasks is not None else self.get_tasks()
        stats = self.get_dashboard_stats()
        generated_at = now_ru_str()
        task_ids = [int(t["id"]) for t in records]

        subtasks_map: dict[int, list[dict[str, Any]]] = {tid: [] for tid in task_ids}
        logs_map: dict[int, list[dict[str, Any]]] = {tid: [] for tid in task_ids}

        if task_ids:
            placeholders = ",".join("?" for _ in task_ids)
            with self._connect() as conn:
                sub_rows = conn.execute(
                    f"""
                    SELECT task_id, title, is_done, position, COALESCE(comment, '') AS comment,
                           COALESCE(deadline, '') AS deadline
                    FROM subtasks
                    WHERE task_id IN ({placeholders})
                    ORDER BY position ASC, id ASC
                    """,
                    task_ids,
                ).fetchall()
                for srow in sub_rows:
                    subtasks_map[int(srow["task_id"])].append(dict(srow))

                log_rows = conn.execute(
                    f"""
                    SELECT task_id, note, created_at
                    FROM logs
                    WHERE task_id IN ({placeholders})
                    ORDER BY id DESC
                    """,
                    task_ids,
                ).fetchall()
                for lrow in log_rows:
                    tid = int(lrow["task_id"])
                    if len(logs_map[tid]) < 5:
                        logs_map[tid].append(dict(lrow))

        wb = Workbook()
        ws_dash = wb.active
        ws_dash.title = "Сводка"
        ws_reg = wb.create_sheet(title="Реестр задач")
        ws_det = wb.create_sheet(title="Этапы и журнал")

        ws_dash.sheet_properties.tabColor = "1D4ED8"
        ws_reg.sheet_properties.tabColor = "0E7490"
        ws_det.sheet_properties.tabColor = "6D28D9"

        # -----------------------------------------------------------------
        # Общие стили в дизайн-коде Юридического планера
        # -----------------------------------------------------------------
        FONT_NAME = "Segoe UI"

        def _fill(hex_color: str) -> PatternFill:
            return PatternFill(start_color=hex_color, end_color=hex_color, fill_type="solid")

        def _border(color: str = "C5D3E6", style: str = "thin") -> Border:
            s = Side(border_style=style, color=color)
            return Border(left=s, right=s, top=s, bottom=s)

        _xlsx_illegal_re = re.compile(r"[\x00-\x08\x0e-\x1f\x7f]")

        def _clean_xlsx_str(text: Any) -> str:
            """Удаляет управляющие символы XML (из Word/PDF), чтобы openpyxl не выбрасывал IllegalCharacterError."""
            s = str(text if text is not None else "")
            s = s.replace("\x0b", "\n").replace("\x0c", "\n")
            return _xlsx_illegal_re.sub("", s)

        def _set_text_cell(ws_obj: Any, r_idx: int, c_idx: int, val: Any) -> Any:
            """Записывает ячейку Excel, очищая управляющие символы и гарантируя текстовый тип (защита от #ИМЯ?)."""
            safe_val = _clean_xlsx_str(val) if isinstance(val, str) else val
            cell_obj = ws_obj.cell(row=r_idx, column=c_idx, value=safe_val)
            if isinstance(safe_val, str):
                cell_obj.data_type = "s"
            return cell_obj

        def _estimate_row_height(texts_and_widths: list[tuple[str, float]], min_h: float = 24.0, max_h: float = 135.0, line_h: float = 14.5) -> float:
            max_lines = 1
            for txt, col_w in texts_and_widths:
                if not txt:
                    continue
                eff_chars = max(8, int(col_w * 0.92))
                lines_cnt = 0
                for para in str(txt).splitlines() or [""]:
                    if not para:
                        lines_cnt += 1
                    else:
                        lines_cnt += max(1, (len(para) + eff_chars - 1) // eff_chars)
                if lines_cnt > max_lines:
                    max_lines = lines_cnt
            return min(max_h, max(min_h, max_lines * line_h + 10.0))

        def _task_pastel_colors(item: dict[str, Any], row_idx: int) -> tuple[str, str, str]:
            """Возвращает (bg_hex, border_hex, text_hex) в стиле 8-цветных карточек планера."""
            if item.get("is_completed"):
                return "F1F5F9", "CBD5E1", "64748B"
            if item.get("is_frozen"):
                return "E7F4FC", "96C7E8", "0F172A"
            if item.get("is_postponed"):
                return "F4ECE2", "CEB59A", "0F172A"
            if item.get("is_overdue"):
                return "FCECEF", "E6B5BE", "0F172A"
            if item.get("is_burning"):
                return "FBF3E4", "E2C89D", "0F172A"
            bg_hex, bd_hex = EXCEL_TASK_PASTEL_PALETTE[row_idx % len(EXCEL_TASK_PASTEL_PALETTE)]
            return bg_hex, bd_hex, "0F172A"

        prio_badge_styles: dict[str, tuple[str, str]] = {
            PRIORITY_PROCEDURAL: ("EDE9FE", "5B21B6"),
            "Высокий": ("FEE2E2", "B91C1C"),
            "Средний": ("DBEAFE", "1E40AF"),
            "Низкий": ("E2E8F0", "334155"),
        }
        status_badge_styles: dict[str, tuple[str, str]] = {
            STATUS_COMPLETED: ("DCFCE7", "15803D"),
            STATUS_IN_PROGRESS: ("DBEAFE", "1D4ED8"),
            STATUS_APPROVAL: ("CFFAFE", "0E7490"),
            STATUS_WAITING: ("FFE5C4", "9A3412"),
            STATUS_FROZEN: ("E0F2FE", "0369A1"),
            STATUS_POSTPONED: ("E2E8F0", "475569"),
            "Новая": ("E0E7FF", "3730A3"),
        }
        for _nm, _ck in self.get_directory_color_map("priority").items():
            if _nm not in prio_badge_styles and _ck in DIRECTORY_BADGE_COLOR_MAP:
                _cs = DIRECTORY_BADGE_COLOR_MAP[_ck]
                prio_badge_styles[_nm] = (_cs["light_bg"].lstrip("#").upper(), _cs["light_fg"].lstrip("#").upper())
        for _nm, _ck in self.get_directory_color_map("status").items():
            if _nm not in status_badge_styles and _ck in DIRECTORY_BADGE_COLOR_MAP:
                _cs = DIRECTORY_BADGE_COLOR_MAP[_ck]
                status_badge_styles[_nm] = (_cs["light_bg"].lstrip("#").upper(), _cs["light_fg"].lstrip("#").upper())

        live_categories: list[str] = list(self.get_directory_names("category"))
        for _rec in records:
            _rcat = str(_rec.get("category") or "").strip()
            if _rcat and _rcat not in live_categories:
                live_categories.append(_rcat)
        if not live_categories:
            live_categories = list(CATEGORIES)

        live_statuses: list[str] = list(self.get_directory_names("status"))
        for _rec in records:
            _rst = str(_rec.get("status") or "").strip()
            if _rst and _rst not in live_statuses:
                live_statuses.append(_rst)
        if not live_statuses:
            live_statuses = list(STATUSES)

        fill_navy = _fill("142238")
        fill_head = _fill("1E3A5F")
        fill_sub_blue = _fill("E8F1FC")
        fill_sub_lav = _fill("F1EBFA")
        fill_total = _fill("DCE8F8")

        font_banner = Font(name=FONT_NAME, size=14, bold=True, color="FFFFFF")
        font_subbanner = Font(name=FONT_NAME, size=9.5, bold=True, color="1E3A5F")
        font_th = Font(name=FONT_NAME, size=10, bold=True, color="FFFFFF")
        font_sec_hdr = Font(name=FONT_NAME, size=11, bold=True, color="142238")
        font_total = Font(name=FONT_NAME, size=10, bold=True, color="0F172A")
        font_footer = Font(name=FONT_NAME, size=9, italic=True, color="64748B")

        align_left = Alignment(horizontal="left", vertical="center", wrap_text=True)
        align_left_top = Alignment(horizontal="left", vertical="top", wrap_text=True)
        align_center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        align_right = Alignment(horizontal="right", vertical="center", wrap_text=True)

        # =================================================================
        # ЛИСТ 2: «Реестр задач» (заполняем первым, чтобы знать точный диапазон для формул Сводки)
        # =================================================================
        reg_cols: list[tuple[str, float, str]] = [
            ("ID", 7.5, "center"),
            ("Приоритет", 21.0, "center"),
            ("Дедлайн", 13.0, "center"),
            ("Статус срока", 19.0, "center"),
            ("Категория", 23.0, "left"),
            ("Наименование задачи", 38.0, "left"),
            ("Контрагент / Дело / Объект", 28.0, "left"),
            ("Статус", 17.5, "center"),
            ("Этапы", 12.0, "center"),
            ("Прогресс", 11.5, "center"),
            ("Файлов", 9.5, "center"),
            ("Описание / Правовая позиция", 46.0, "left"),
            ("Создана", 16.5, "center"),
            ("Изменена", 16.5, "center"),
            ("Общие задачи / Связки", 32.0, "left"),
        ]
        n_reg_cols = len(reg_cols)
        last_reg_col_ltr = get_column_letter(n_reg_cols)

        # Шапка листа «Реестр задач»
        ws_reg.merge_cells(f"A1:{last_reg_col_ltr}1")
        c_r1 = ws_reg["A1"]
        c_r1.value = "РЕЕСТР ЗАДАЧ ЮРИСКОНСУЛЬТА"
        c_r1.font = font_banner
        c_r1.fill = fill_navy
        c_r1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws_reg.row_dimensions[1].height = 30

        ws_reg.merge_cells(f"A2:{last_reg_col_ltr}2")
        c_r2 = ws_reg["A2"]
        safe_report_title = _clean_xlsx_str(report_title)
        safe_filter_summary = _clean_xlsx_str(filter_summary)
        c_r2.value = (
            f"Юридический планер v{APP_VERSION}  •  Сформировано: {generated_at}  •  "
            f"Выборка: {safe_filter_summary}  •  Задач в отчёте: {len(records)}"
        )
        c_r2.font = font_subbanner
        c_r2.fill = fill_sub_blue
        c_r2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws_reg.row_dimensions[2].height = 22
        ws_reg.row_dimensions[3].height = 8

        # Заголовки таблицы (строка 4)
        ws_reg.row_dimensions[4].height = 28
        head_border = _border("142238", "thin")
        for col_idx, (col_title, col_w, _anc) in enumerate(reg_cols, start=1):
            cell = ws_reg.cell(row=4, column=col_idx, value=col_title)
            cell.font = font_th
            cell.fill = fill_head
            cell.alignment = align_center
            cell.border = head_border
            ws_reg.column_dimensions[get_column_letter(col_idx)].width = col_w

        groups_full_xl = self.get_task_groups_full()
        xl_task_groups = groups_full_xl["task_groups"]
        task_palette_by_id: dict[int, tuple[str, str, str]] = {}
        reg_start_row = 5
        cur_row = reg_start_row

        if records:
            for idx, item in enumerate(records):
                tid = int(item["id"])
                row_bg, row_bd, row_fg = _task_pastel_colors(item, idx)
                task_palette_by_id[tid] = (row_bg, row_bd, row_fg)

                # Форматированный статус срока (единый стандарт для формул на Сводке)
                dl_status = "Без срока"
                dl_fg = row_fg
                dl_bold = False
                if item.get("is_completed"):
                    dl_status = "Выполнено"
                    dl_fg = "15803D"
                elif item.get("is_frozen"):
                    dl_status = "Заморожен" if item.get("deadline_ru") else "Заморожена"
                    dl_fg = "0B647D"
                elif item.get("is_postponed_due"):
                    dl_status = "Отложен (пора вернуться)"
                    dl_fg = "6B4423"
                    dl_bold = True
                elif item.get("is_postponed"):
                    dl_status = "Отложен" if item.get("deadline_ru") else "Отложена"
                    dl_fg = "475569"
                elif item.get("days_left") is not None:
                    d_left = int(item["days_left"])
                    if d_left < 0:
                        dl_status = f"Просрочено ({abs(d_left)} дн.)"
                        dl_fg = "BE123C"
                        dl_bold = True
                    elif d_left == 0:
                        dl_status = "Горит (сегодня)"
                        dl_fg = "B45309"
                        dl_bold = True
                    elif d_left <= 3:
                        dl_status = f"Горит (+{d_left} дн.)"
                        dl_fg = "B45309"
                        dl_bold = True
                    else:
                        dl_status = f"Осталось {d_left} дн."

                done_cnt = int(item.get("subtasks_done") or 0)
                tot_cnt = int(item.get("subtasks_total") or 0)
                stages_text = format_subtasks_progress_text(done_cnt, tot_cnt)
                prog_val: Any = (done_cnt / tot_cnt) if tot_cnt > 0 else "—"
                desc_clean = strip_rich_markup(item.get("description") or "").replace("\r\n", "\n").strip()
                upd_clean = item.get("updated_at_display") or item.get("updated_at") or "—"
                created_clean = item.get("created_at") or "—"

                row_values: list[Any] = [
                    tid,
                    item["priority"],
                    item.get("deadline_ru") or "—",
                    dl_status,
                    item["category"],
                    item["title"],
                    item.get("entity_ref") or "—",
                    item["status"],
                    stages_text,
                    prog_val,
                    int(item.get("attachments_count") or 0),
                    desc_clean or "—",
                    created_clean,
                    upd_clean,
                    (
                        "; ".join(
                            (
                                (g["title"] or f"Общая задача #{g['id']}")
                                + f" ({g['tasks_count']})"
                                + (f" — {g['basis']}" if (len(xl_task_groups.get(tid, [])) == 1 and g.get("basis")) else "")
                            )
                            for g in xl_task_groups.get(tid, [])
                        )
                        if xl_task_groups.get(tid)
                        else "—"
                    ),
                ]

                row_fill = _fill(row_bg)
                row_border = _border(row_bd, "thin")

                for col_idx, val in enumerate(row_values, start=1):
                    cell = _set_text_cell(ws_reg, cur_row, col_idx, val)
                    cell.fill = row_fill
                    cell.border = row_border
                    anc = reg_cols[col_idx - 1][2]
                    cell.alignment = align_center if anc == "center" else align_left_top
                    cell.font = Font(name=FONT_NAME, size=9.5, color=row_fg)

                    if col_idx == 1:  # ID
                        cell.font = Font(name=FONT_NAME, size=10, bold=True, color="1E40AF" if not item.get("is_completed") else "64748B")
                        cell.number_format = "0"
                    elif col_idx == 2:  # Приоритет
                        p_bg, p_fg = prio_badge_styles.get(item["priority"], (row_bg, row_fg))
                        cell.fill = _fill(p_bg)
                        cell.font = Font(name=FONT_NAME, size=9, bold=True, color=p_fg)
                    elif col_idx == 3:  # Дедлайн
                        cell.number_format = "@"
                        if dl_bold:
                            cell.font = Font(name=FONT_NAME, size=9.5, bold=True, color=dl_fg)
                    elif col_idx == 4:  # Статус срока
                        cell.font = Font(name=FONT_NAME, size=9, bold=dl_bold, color=dl_fg)
                    elif col_idx == 6:  # Наименование задачи
                        cell.font = Font(
                            name=FONT_NAME,
                            size=10,
                            bold=True,
                            strike=bool(item.get("is_completed")),
                            color=row_fg,
                        )
                    elif col_idx == 8:  # Статус
                        s_bg, s_fg = status_badge_styles.get(item["status"], (row_bg, row_fg))
                        cell.fill = _fill(s_bg)
                        cell.font = Font(name=FONT_NAME, size=9, bold=True, color=s_fg)
                    elif col_idx == 9:  # Этапы — СТРОГО текстовый формат «5 из 6» (никогда не дата!)
                        cell.number_format = "@"
                        cell.font = Font(name=FONT_NAME, size=9.5, bold=True, color="1E3A5F" if tot_cnt > 0 else "64748B")
                    elif col_idx == 10:  # Прогресс %
                        if isinstance(prog_val, float):
                            cell.number_format = "0%"
                            if prog_val >= 1.0:
                                cell.fill = _fill("DCFCE7")
                                cell.font = Font(name=FONT_NAME, size=9.5, bold=True, color="15803D")
                            elif prog_val > 0.0:
                                cell.fill = _fill("DBEAFE")
                                cell.font = Font(name=FONT_NAME, size=9.5, bold=True, color="1D4ED8")
                            else:
                                cell.fill = _fill("FEF3C7")
                                cell.font = Font(name=FONT_NAME, size=9.5, bold=True, color="92400E")
                        else:
                            cell.number_format = "@"
                            cell.font = Font(name=FONT_NAME, size=9.5, color="64748B")
                    elif col_idx == 11:  # Файлов
                        cell.number_format = "0"
                    elif col_idx in (13, 14):  # Создана / Изменена
                        cell.number_format = "@"
                        cell.font = Font(name=FONT_NAME, size=9, color="475569")
                    elif col_idx == 15:  # Общие задачи / Связки
                        cell.number_format = "@"
                        if xl_task_groups.get(tid):
                            cell.fill = _fill("E0F2FE")
                            cell.font = Font(name=FONT_NAME, size=9, bold=True, color="0B586E")
                        else:
                            cell.alignment = align_center
                            cell.font = Font(name=FONT_NAME, size=9, color="94A3B8")

                ws_reg.row_dimensions[cur_row].height = _estimate_row_height(
                    [
                        (str(item["category"]), reg_cols[4][1]),
                        (str(item["title"]), reg_cols[5][1]),
                        (str(item.get("entity_ref") or ""), reg_cols[6][1]),
                        (desc_clean, reg_cols[11][1]),
                    ],
                    min_h=28.0,
                    max_h=140.0,
                )
                cur_row += 1
            reg_end_row = cur_row - 1
        else:
            ws_reg.merge_cells(f"A{reg_start_row}:{last_reg_col_ltr}{reg_start_row}")
            empty_c = ws_reg.cell(row=reg_start_row, column=1, value="Нет задач по выбранным условиям фильтрации.")
            empty_c.font = Font(name=FONT_NAME, size=10, italic=True, color="64748B")
            empty_c.alignment = align_center
            ws_reg.row_dimensions[reg_start_row].height = 30
            reg_end_row = reg_start_row
            cur_row = reg_start_row + 1

        # Итоговая строка листа «Реестр задач»
        tot_row = cur_row
        tot_border = Border(
            top=Side(border_style="medium", color="1E3A5F"),
            bottom=Side(border_style="medium", color="1E3A5F"),
            left=Side(border_style="thin", color="9EBCE4"),
            right=Side(border_style="thin", color="9EBCE4"),
        )
        for col_idx in range(1, n_reg_cols + 1):
            c = ws_reg.cell(row=tot_row, column=col_idx)
            c.fill = fill_total
            c.border = tot_border
            c.font = font_total
            c.alignment = align_center

        ws_reg.cell(row=tot_row, column=1, value="ИТОГО").alignment = align_center
        ws_reg.cell(
            row=tot_row,
            column=6,
            value=(f'=COUNTA(A{reg_start_row}:A{reg_end_row})&" задач(и) в выборке"' if records else "0 задач"),
        ).alignment = align_left
        if records:
            c_avg_prog = ws_reg.cell(
                row=tot_row,
                column=10,
                value=f"=IFERROR(AVERAGE(J{reg_start_row}:J{reg_end_row}),0)",
            )
            c_avg_prog.number_format = "0%"
            c_sum_files = ws_reg.cell(
                row=tot_row,
                column=11,
                value=f"=SUM(K{reg_start_row}:K{reg_end_row})",
            )
            c_sum_files.number_format = "0"
        ws_reg.row_dimensions[tot_row].height = 25

        # Автофильтр, закрепление шапки и настройки печати листа «Реестр задач»
        ws_reg.auto_filter.ref = f"A4:{last_reg_col_ltr}{reg_end_row}"
        ws_reg.freeze_panes = "A5"
        ws_reg.views.sheetView[0].showGridLines = True
        ws_reg.page_setup.orientation = ws_reg.ORIENTATION_LANDSCAPE
        ws_reg.page_setup.paperSize = ws_reg.PAPERSIZE_A4
        ws_reg.sheet_properties.pageSetUpPr.fitToPage = True
        ws_reg.page_setup.fitToWidth = 1
        ws_reg.page_setup.fitToHeight = 0
        ws_reg.print_title_rows = "1:4"

        # =================================================================
        # ЛИСТ 1: «Сводка» (Управленческий дашборд v6.7: 8 KPI в 2×4, 2 сводные таблицы, 2 чистые диаграммы)
        # =================================================================
        ws_dash.views.sheetView[0].showGridLines = False
        # Ширина левого блока B:H ≈ 81.8 симв. (~16.05 см), зазор I ≈ 3.5 симв., правый блок J:P ≈ 81.8 симв. (~16.05 см)
        dash_col_widths = {
            "A": 2.5,
            "B": 15.5, "C": 14.0, "D": 12.5,
            "E": 1.8,
            "F": 13.0, "G": 13.0, "H": 12.0,
            "I": 3.5,
            "J": 15.5, "K": 14.0, "L": 12.5,
            "M": 1.8,
            "N": 13.0, "O": 13.0, "P": 12.0,
            "Q": 2.5,
        }
        for col_l, cw in dash_col_widths.items():
            ws_dash.column_dimensions[col_l].width = cw

        # Заголовочный баннер дашборда (B2:P3)
        ws_dash.row_dimensions[1].height = 8
        ws_dash.merge_cells("B2:P2")
        c_d1 = ws_dash["B2"]
        c_d1.value = f"⚖  {safe_report_title.upper()}"
        c_d1.font = Font(name=FONT_NAME, size=15, bold=True, color="FFFFFF")
        c_d1.fill = fill_navy
        c_d1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws_dash.row_dimensions[2].height = 34

        ws_dash.merge_cells("B3:P3")
        c_d2 = ws_dash["B3"]
        c_d2.value = (
            f"Юридический планер v{APP_VERSION}   •   Сформировано: {generated_at}   •   "
            f"Выборка: {safe_filter_summary}   •   В отчёте задач: {len(records)} (всего в базе: {stats['total']})"
        )
        c_d2.font = font_subbanner
        c_d2.fill = fill_sub_blue
        c_d2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws_dash.row_dimensions[3].height = 22
        ws_dash.row_dimensions[4].height = 10

        # 8 контрастных KPI-карточек (2 ряда по 4 карточки: строки 5–7 и 9–11, точный порядок и палитра планера v6.6–v6.7)
        reg_rng_a = f"'Реестр задач'!$A${reg_start_row}:$A${reg_end_row}"
        reg_rng_b = f"'Реестр задач'!$B${reg_start_row}:$B${reg_end_row}"
        reg_rng_d = f"'Реестр задач'!$D${reg_start_row}:$D${reg_end_row}"
        reg_rng_e = f"'Реестр задач'!$E${reg_start_row}:$E${reg_end_row}"
        reg_rng_h = f"'Реестр задач'!$H${reg_start_row}:$H${reg_end_row}"

        kpi_cards_spec = [
            # Ряд 1 (строки 5–7): Всего, В работе, Горит (<= 3 дн.), Процессуальный срок
            (
                5, 2, 4, "ВСЕГО",
                (f'=COUNTIFS({reg_rng_a},"<>",{reg_rng_h},"<>{STATUS_COMPLETED}")' if records else 0),
                f"Незавершённых в базе: {stats['active']}",
                "E4E9F0", "0F172A", "475569", "1E293B",
            ),
            (
                5, 6, 8, "В РАБОТЕ",
                (f'=COUNTIF({reg_rng_h},"{STATUS_IN_PROGRESS}")' if records else 0),
                f"Всего в базе: {stats['in_progress']}",
                "CFE3FF", "1D4ED8", "2563EB", "1E3A8A",
            ),
            (
                5, 10, 12, "ГОРИТ (<= 3 ДН.)",
                (f'=COUNTIF({reg_rng_d},"Горит*")' if records else 0),
                f"Всего в базе: {stats['burning']}",
                "FFD6DB", "B91C1C", "DC2626", "881337",
            ),
            (
                5, 14, 16, "ПРОЦЕССУАЛЬНЫЙ СРОК",
                (f'=COUNTIFS({reg_rng_b},"{PRIORITY_PROCEDURAL}",{reg_rng_h},"<>{STATUS_COMPLETED}")' if records else 0),
                f"Всего в базе: {stats['procedural']}",
                "EAD8FF", "6D28D9", "7C3AED", "4C1D95",
            ),
            # Ряд 2 (строки 9–11): Ожидание ответа, Заморожена, Отложена, Выполнено
            (
                9, 2, 4, "ОЖИДАНИЕ ОТВЕТА",
                (f'=COUNTIF({reg_rng_h},"{STATUS_WAITING}")' if records else 0),
                f"Всего в базе: {stats['waiting']}",
                "FFEFB0", "92400E", "D97706", "78350F",
            ),
            (
                9, 6, 8, "ЗАМОРОЖЕНА",
                (f'=COUNTIF({reg_rng_h},"{STATUS_FROZEN}")' if records else 0),
                f"Всего в базе: {stats['frozen']}",
                "C2F4F8", "0B647D", "0891B2", "164E63",
            ),
            (
                9, 10, 12, "ОТЛОЖЕНА",
                (f'=COUNTIF({reg_rng_h},"{STATUS_POSTPONED}")' if records else 0),
                f"Всего в базе: {stats['postponed']}",
                "EFE3D5", "6B4423", "9A6F47", "4A2E16",
            ),
            (
                9, 14, 16, "ВЫПОЛНЕНО",
                (f'=COUNTIF({reg_rng_h},"{STATUS_COMPLETED}")' if records else 0),
                f"Всего в базе: {stats['completed']}",
                "C6F6D5", "166534", "16A34A", "14532D",
            ),
        ]

        for r_top in (5, 9):
            ws_dash.row_dimensions[r_top].height = 20
            ws_dash.row_dimensions[r_top + 1].height = 32
            ws_dash.row_dimensions[r_top + 2].height = 18
        ws_dash.row_dimensions[8].height = 8
        ws_dash.row_dimensions[12].height = 12

        for r_top, c1, c2, lbl_t, formula_val, sub_txt, bg_h, acc_h, bd_h, ttl_h in kpi_cards_spec:
            l1, l2 = get_column_letter(c1), get_column_letter(c2)
            r_mid = r_top + 1
            r_bot = r_top + 2
            ws_dash.merge_cells(f"{l1}{r_top}:{l2}{r_top}")
            ws_dash.merge_cells(f"{l1}{r_mid}:{l2}{r_mid}")
            ws_dash.merge_cells(f"{l1}{r_bot}:{l2}{r_bot}")

            card_fill = _fill(bg_h)
            side_top = Side(border_style="thick", color=acc_h)
            side_bd = Side(border_style="thin", color=bd_h)

            for r_i in (r_top, r_mid, r_bot):
                for cc in range(c1, c2 + 1):
                    cell = ws_dash.cell(row=r_i, column=cc)
                    cell.fill = card_fill
                    cell.border = Border(
                        top=side_top if r_i == r_top else None,
                        bottom=side_bd if r_i == r_bot else None,
                        left=side_bd if cc == c1 else None,
                        right=side_bd if cc == c2 else None,
                    )

            ct = ws_dash.cell(row=r_top, column=c1, value=lbl_t)
            ct.font = Font(name=FONT_NAME, size=9, bold=True, color=ttl_h)
            ct.alignment = Alignment(horizontal="left", vertical="center", indent=1)

            cv = ws_dash.cell(row=r_mid, column=c1, value=formula_val)
            cv.font = Font(name=FONT_NAME, size=22, bold=True, color=acc_h)
            cv.alignment = Alignment(horizontal="left", vertical="center", indent=1)
            cv.number_format = "0"

            cs = ws_dash.cell(row=r_bot, column=c1, value=sub_txt)
            cs.font = Font(name=FONT_NAME, size=8.5, color="475569")
            cs.alignment = Alignment(horizontal="left", vertical="center", indent=1)

        # Сводная таблица 1 (слева, B13:H...): Распределение задач по категориям
        tbl_sec_row = 13
        tbl_hdr_row = 14
        ws_dash.merge_cells(f"B{tbl_sec_row}:H{tbl_sec_row}")
        c_t1 = ws_dash[f"B{tbl_sec_row}"]
        c_t1.value = "РАСПРЕДЕЛЕНИЕ ЗАДАЧ ПО КАТЕГОРИЯМ (В ОТЧЁТЕ)"
        c_t1.font = font_sec_hdr
        c_t1.fill = fill_sub_blue
        c_t1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws_dash.row_dimensions[tbl_sec_row].height = 24

        ws_dash.merge_cells(f"B{tbl_hdr_row}:E{tbl_hdr_row}")
        cat_headers = [
            (2, "Категория"),
            (6, "Всего"),
            (7, "В работе"),
            (8, "Доля"),
        ]
        for cc in range(2, 9):
            cell = ws_dash.cell(row=tbl_hdr_row, column=cc)
            cell.fill = fill_head
            cell.border = head_border
        for cc, txt in cat_headers:
            cell = ws_dash.cell(row=tbl_hdr_row, column=cc, value=txt)
            cell.font = font_th
            cell.alignment = align_left if cc == 2 else align_center
        ws_dash.row_dimensions[tbl_hdr_row].height = 24

        # Предвычисляем фактические счётчики (регистронезависимо, как COUNTIF в Excel) для скрытия нулевых подписей
        cat_counts_actual: dict[str, int] = {}
        st_counts_actual: dict[str, int] = {}
        for _rec in records:
            _cn = str(_rec.get("category") or "").strip().casefold()
            cat_counts_actual[_cn] = cat_counts_actual.get(_cn, 0) + 1
            _sn = str(_rec.get("status") or "").strip().casefold()
            st_counts_actual[_sn] = st_counts_actual.get(_sn, 0) + 1

        cat_start_row = tbl_hdr_row + 1
        cat_tot_r = cat_start_row + len(live_categories)
        for idx, cat_name in enumerate(live_categories):
            rr = cat_start_row + idx
            ws_dash.row_dimensions[rr].height = 22
            ws_dash.merge_cells(f"B{rr}:E{rr}")
            p_bg, p_bd = EXCEL_TASK_PASTEL_PALETTE[idx % len(EXCEL_TASK_PASTEL_PALETTE)]
            r_fill = _fill(p_bg)
            r_bd = _border(p_bd, "thin")

            for cc in range(2, 9):
                c = ws_dash.cell(row=rr, column=cc)
                c.fill = r_fill
                c.border = r_bd
                c.font = Font(name=FONT_NAME, size=9.5, color="0F172A")

            c_name = _set_text_cell(ws_dash, rr, 2, cat_name)
            c_name.font = Font(name=FONT_NAME, size=9.5, bold=True, color="0F172A")
            c_name.alignment = align_left

            c_cnt = ws_dash.cell(
                row=rr, column=6,
                value=(f'=COUNTIF({reg_rng_e},B{rr})' if records else 0),
            )
            c_cnt.alignment = align_center
            c_cnt.number_format = "0"
            c_cnt.font = Font(name=FONT_NAME, size=10, bold=True, color="1E3A5F")

            c_inprog = ws_dash.cell(
                row=rr, column=7,
                value=(f'=COUNTIFS({reg_rng_e},B{rr},{reg_rng_h},"{STATUS_IN_PROGRESS}")' if records else 0),
            )
            c_inprog.alignment = align_center
            c_inprog.number_format = "0"

            c_pct = ws_dash.cell(
                row=rr, column=8,
                value=f"=IFERROR(F{rr}/$F${cat_tot_r},0)",
            )
            c_pct.alignment = align_center
            c_pct.number_format = "0%"

        cat_end_row = cat_start_row + len(live_categories) - 1
        cat_tot_row = cat_end_row + 1
        ws_dash.row_dimensions[cat_tot_row].height = 24
        ws_dash.merge_cells(f"B{cat_tot_row}:E{cat_tot_row}")
        for cc in range(2, 9):
            c = ws_dash.cell(row=cat_tot_row, column=cc)
            c.fill = fill_total
            c.border = tot_border
            c.font = font_total
            c.alignment = align_center
        ws_dash.cell(row=cat_tot_row, column=2, value="Итого по категориям").alignment = align_left
        ws_dash.cell(row=cat_tot_row, column=6, value=f"=SUM(F{cat_start_row}:F{cat_end_row})").number_format = "0"
        ws_dash.cell(row=cat_tot_row, column=7, value=f"=SUM(G{cat_start_row}:G{cat_end_row})").number_format = "0"
        ws_dash.cell(row=cat_tot_row, column=8, value=f"=IFERROR(SUM(H{cat_start_row}:H{cat_end_row}),0)").number_format = "0%"

        # Сводная таблица 2 (справа, J13:P...): Распределение задач по статусам
        ws_dash.merge_cells(f"J{tbl_sec_row}:P{tbl_sec_row}")
        c_t2 = ws_dash[f"J{tbl_sec_row}"]
        c_t2.value = "РАСПРЕДЕЛЕНИЕ ЗАДАЧ ПО СТАТУСАМ (В ОТЧЁТЕ)"
        c_t2.font = font_sec_hdr
        c_t2.fill = fill_sub_lav
        c_t2.alignment = Alignment(horizontal="left", vertical="center", indent=1)

        ws_dash.merge_cells(f"J{tbl_hdr_row}:N{tbl_hdr_row}")
        for cc in range(10, 17):
            cell = ws_dash.cell(row=tbl_hdr_row, column=cc)
            cell.fill = fill_head
            cell.border = head_border
        ws_dash.cell(row=tbl_hdr_row, column=10, value="Статус").font = font_th
        ws_dash.cell(row=tbl_hdr_row, column=10).alignment = align_left
        ws_dash.cell(row=tbl_hdr_row, column=15, value="Задач").font = font_th
        ws_dash.cell(row=tbl_hdr_row, column=15).alignment = align_center
        ws_dash.cell(row=tbl_hdr_row, column=16, value="Доля").font = font_th
        ws_dash.cell(row=tbl_hdr_row, column=16).alignment = align_center

        st_start_row = tbl_hdr_row + 1
        st_tot_r = st_start_row + len(live_statuses)
        for idx, st_name in enumerate(live_statuses):
            rr = st_start_row + idx
            if ws_dash.row_dimensions[rr].height is None:
                ws_dash.row_dimensions[rr].height = 22
            ws_dash.merge_cells(f"J{rr}:N{rr}")
            s_bg, s_fg = status_badge_styles.get(st_name, ("EEF4FC", "0F172A"))
            r_fill = _fill(s_bg)
            r_bd = _border("C5D3E6", "thin")

            for cc in range(10, 17):
                c = ws_dash.cell(row=rr, column=cc)
                c.fill = r_fill
                c.border = r_bd
                c.font = Font(name=FONT_NAME, size=9.5, bold=True, color=s_fg)

            c_sn = _set_text_cell(ws_dash, rr, 10, st_name)
            c_sn.alignment = align_left

            c_sc = ws_dash.cell(
                row=rr, column=15,
                value=(f'=COUNTIF({reg_rng_h},J{rr})' if records else 0),
            )
            c_sc.alignment = align_center
            c_sc.number_format = "0"

            c_sp = ws_dash.cell(
                row=rr, column=16,
                value=f"=IFERROR(O{rr}/$O${st_tot_r},0)",
            )
            c_sp.alignment = align_center
            c_sp.number_format = "0%"

        st_end_row = st_start_row + len(live_statuses) - 1
        st_tot_row = st_end_row + 1
        ws_dash.row_dimensions[st_tot_row].height = 24
        ws_dash.merge_cells(f"J{st_tot_row}:N{st_tot_row}")
        for cc in range(10, 17):
            c = ws_dash.cell(row=st_tot_row, column=cc)
            c.fill = fill_total
            c.border = tot_border
            c.font = font_total
            c.alignment = align_center
        ws_dash.cell(row=st_tot_row, column=10, value="Итого по статусам").alignment = align_left
        ws_dash.cell(row=st_tot_row, column=15, value=f"=SUM(O{st_start_row}:O{st_end_row})").number_format = "0"
        ws_dash.cell(row=st_tot_row, column=16, value=f"=IFERROR(SUM(P{st_start_row}:P{st_end_row}),0)").number_format = "0%"

        # 2 чистые нативные диаграммы Excel, точно вписанные в ширину B:H и J:P (~15.7 см каждая)
        chart_anchor_row = max(cat_tot_row, st_tot_row) + 2

        # Диаграмма 1: Горизонтальная гистограмма по категориям (слева направо, категории слева сверху вниз)
        bar_chart = BarChart()
        bar_chart.type = "bar"
        bar_chart.style = 2
        bar_chart.title = "Количество задач по категориям"
        bar_chart.title.overlay = False
        bar_chart.legend = None
        bar_chart.gapWidth = 65
        # В openpyxl для type="bar": x_axis = вертикальная ось категорий (слева), y_axis = горизонтальная ось значений (внизу)!
        bar_chart.x_axis.delete = False
        bar_chart.x_axis.axPos = "l"
        bar_chart.x_axis.scaling.orientation = "maxMin"
        bar_chart.x_axis.crosses = "max"
        bar_chart.x_axis.tickLblPos = "low"
        bar_chart.y_axis.delete = False
        bar_chart.y_axis.axPos = "b"
        bar_chart.y_axis.scaling.orientation = "minMax"
        bar_chart.y_axis.scaling.min = 0
        bar_chart.y_axis.tickLblPos = "low"
        bar_chart.y_axis.number_format = "0"
        max_cat_cnt = max(cat_counts_actual.values(), default=0)
        if 0 < max_cat_cnt <= 10:
            bar_chart.y_axis.majorUnit = 1
        elif 10 < max_cat_cnt <= 24:
            bar_chart.y_axis.majorUnit = 2

        bar_data = Reference(ws_dash, min_col=6, min_row=tbl_hdr_row, max_row=cat_end_row)
        bar_cats = Reference(ws_dash, min_col=2, min_row=cat_start_row, max_row=cat_end_row)
        bar_chart.add_data(bar_data, titles_from_data=True)
        bar_chart.set_categories(bar_cats)
        bar_chart.width = 15.7
        bar_chart.height = 10.6
        if bar_chart.series:
            s0 = bar_chart.series[0]
            s0.graphicalProperties.solidFill = "2563EB"
            s0.graphicalProperties.line.solidFill = "1E40AF"
            s0.dLbls = DataLabelList()
            s0.dLbls.showVal = True
            s0.dLbls.showCatName = False
            s0.dLbls.showSerName = False
            s0.dLbls.showPercent = False
            s0.dLbls.showLegendKey = False
            s0.dLbls.showLeaderLines = False
            s0.dLbls.dLblPos = "outEnd"
            s0.dLbls.numFmt = '#,##0;;""'
            s0.dLbls.dLbl = [
                DataLabel(
                    idx=p_idx,
                    showVal=False,
                    showCatName=False,
                    showSerName=False,
                    showPercent=False,
                    showLegendKey=False,
                    showLeaderLines=False,
                )
                for p_idx, c_nm in enumerate(live_categories)
                if cat_counts_actual.get(c_nm.strip().casefold(), 0) == 0
            ]
            bar_colors = ["2563EB", "D97706", "1E824C", "6D48C7", "EA580C", "0E7490", "4F46E5", "BE185D"]
            for p_idx in range(len(live_categories)):
                hex_c = bar_colors[p_idx % len(bar_colors)]
                pt = DataPoint(idx=p_idx)
                pt.graphicalProperties.solidFill = hex_c
                pt.graphicalProperties.line.solidFill = hex_c
                s0.data_points.append(pt)
        ws_dash.add_chart(bar_chart, f"B{chart_anchor_row}")

        # Диаграмма 2: Кольцевая диаграмма по статусам (горизонтальная легенда внизу без обрезания, без нулей!)
        doughnut = DoughnutChart()
        doughnut.title = "Структура задач по статусам"
        doughnut.title.overlay = False
        doughnut.holeSize = 54
        doughnut.legend.position = "b"
        doughnut.legend.overlay = False
        st_data = Reference(ws_dash, min_col=15, min_row=tbl_hdr_row, max_row=st_end_row)
        st_cats = Reference(ws_dash, min_col=10, min_row=st_start_row, max_row=st_end_row)
        doughnut.add_data(st_data, titles_from_data=True)
        doughnut.set_categories(st_cats)
        doughnut.width = 15.7
        doughnut.height = 10.6
        if doughnut.series:
            ds0 = doughnut.series[0]
            ds0.dLbls = DataLabelList()
            ds0.dLbls.showVal = True
            ds0.dLbls.showPercent = True
            ds0.dLbls.showCatName = False
            ds0.dLbls.showSerName = False
            ds0.dLbls.showLegendKey = False
            ds0.dLbls.showLeaderLines = False
            ds0.dLbls.separator = " • "
            ds0.dLbls.dLbl = [
                DataLabel(
                    idx=p_idx,
                    showVal=False,
                    showPercent=False,
                    showCatName=False,
                    showSerName=False,
                    showLegendKey=False,
                    showLeaderLines=False,
                )
                for p_idx, s_nm in enumerate(live_statuses)
                if st_counts_actual.get(s_nm.strip().casefold(), 0) == 0
            ]
            status_color_by_name = {
                "новая": "4F46E5",
                STATUS_IN_PROGRESS.casefold(): "2563EB",
                STATUS_APPROVAL.casefold(): "0891B2",
                STATUS_WAITING.casefold(): "D97706",
                STATUS_FROZEN.casefold(): "06B6D4",
                STATUS_POSTPONED.casefold(): "9A6F47",
                STATUS_COMPLETED.casefold(): "16A34A",
            }
            fallback_st_colors = ["6366F1", "2563EB", "0891B2", "D97706", "06B6D4", "9A6F47", "16A34A", "BE185D", "7C3AED"]
            for p_idx, s_nm in enumerate(live_statuses):
                hex_c = status_color_by_name.get(s_nm.strip().casefold(), fallback_st_colors[p_idx % len(fallback_st_colors)])
                pt = DataPoint(idx=p_idx)
                pt.graphicalProperties.solidFill = hex_c
                ds0.data_points.append(pt)
        ws_dash.add_chart(doughnut, f"J{chart_anchor_row}")

        # Подвал дашборда
        footer_row = chart_anchor_row + 21
        ws_dash.merge_cells(f"B{footer_row}:P{footer_row}")
        c_ft = ws_dash.cell(
            row=footer_row,
            column=2,
            value=f"Юридический планер v{APP_VERSION}   •   © Разработчик: {DEVELOPER_COPYRIGHT}",
        )
        c_ft.font = font_footer
        c_ft.alignment = align_right

        ws_dash.print_area = f"A1:Q{footer_row}"
        ws_dash.page_setup.orientation = ws_dash.ORIENTATION_LANDSCAPE
        ws_dash.page_setup.paperSize = ws_dash.PAPERSIZE_A4
        ws_dash.sheet_properties.pageSetUpPr.fitToPage = True
        ws_dash.page_setup.fitToWidth = 1
        ws_dash.page_setup.fitToHeight = 1

        # =================================================================
        # ЛИСТ 3: «Этапы и журнал» (расшифровка этапов с комментариями + последние записи журнала)
        # =================================================================
        det_cols: list[tuple[str, float, str]] = [
            ("ID задачи", 11.0, "center"),
            ("Наименование задачи", 34.0, "left"),
            ("№ этапа", 10.0, "center"),
            ("Статус этапа", 16.0, "center"),
            ("Содержание этапа", 46.0, "left"),
            ("Комментарий к выполнению", 38.0, "left"),
        ]
        n_det_cols = len(det_cols)
        last_det_col = get_column_letter(n_det_cols)

        ws_det.merge_cells(f"A1:{last_det_col}1")
        c_dt1 = ws_det["A1"]
        c_dt1.value = "ЭТАПЫ ВЫПОЛНЕНИЯ И ХОД РАБОТЫ ПО ЗАДАЧАМ"
        c_dt1.font = font_banner
        c_dt1.fill = fill_navy
        c_dt1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws_det.row_dimensions[1].height = 30

        ws_det.merge_cells(f"A2:{last_det_col}2")
        c_dt2 = ws_det["A2"]
        c_dt2.value = (
            f"Подробная расшифровка этапов, комментариев и последних записей журнала   •   "
            f"Сформировано: {generated_at}   •   Выборка: {safe_filter_summary}"
        )
        c_dt2.font = Font(name=FONT_NAME, size=9.5, bold=True, color="4C228A")
        c_dt2.fill = fill_sub_lav
        c_dt2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws_det.row_dimensions[2].height = 22
        ws_det.row_dimensions[3].height = 8

        # Секция А: Промежуточные этапы
        ws_det.merge_cells(f"A4:{last_det_col}4")
        c_sa = ws_det["A4"]
        c_sa.value = "1. ПРОМЕЖУТОЧНЫЕ ЭТАПЫ И КОММЕНТАРИИ К ВЫПОЛНЕНИЮ"
        c_sa.font = font_sec_hdr
        c_sa.fill = fill_sub_blue
        c_sa.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws_det.row_dimensions[4].height = 23

        ws_det.row_dimensions[5].height = 26
        for col_idx, (col_title, col_w, _anc) in enumerate(det_cols, start=1):
            c = ws_det.cell(row=5, column=col_idx, value=col_title)
            c.font = font_th
            c.fill = fill_head
            c.alignment = align_center
            c.border = head_border
            ws_det.column_dimensions[get_column_letter(col_idx)].width = col_w

        det_row = 6
        any_subtasks = False
        for idx, item in enumerate(records):
            tid = int(item["id"])
            subs = subtasks_map.get(tid, [])
            if not subs:
                continue
            any_subtasks = True
            t_bg, t_bd, t_fg = task_palette_by_id.get(tid, _task_pastel_colors(item, idx))
            r_fill = _fill(t_bg)
            r_bd = _border(t_bd, "thin")

            for s_idx, sub in enumerate(subs, start=1):
                is_done_s = bool(sub.get("is_done"))
                st_dl_ru = format_iso_to_ru(sub.get("deadline") or "")
                st_title = strip_rich_markup(sub.get("title") or "").replace("\r\n", "\n").strip()
                if st_dl_ru:
                    st_title = f"[Срок: {st_dl_ru}] {st_title}"
                st_comm = strip_rich_markup(sub.get("comment") or "").replace("\r\n", "\n").strip()

                sub_st_txt = (
                    "☑ Выполнен"
                    if is_done_s
                    else ("❄ Заморожен" if item.get("is_frozen") else ("⏸ Отложен" if item.get("is_postponed") else "☐ В работе"))
                )
                vals = [
                    tid,
                    item["title"],
                    s_idx,
                    sub_st_txt,
                    st_title,
                    st_comm or "—",
                ]
                for col_idx, val in enumerate(vals, start=1):
                    c = _set_text_cell(ws_det, det_row, col_idx, val)
                    c.fill = r_fill
                    c.border = r_bd
                    anc = det_cols[col_idx - 1][2]
                    c.alignment = align_center if anc == "center" else align_left_top
                    c.font = Font(name=FONT_NAME, size=9.5, color=t_fg)

                    if col_idx == 1:
                        c.font = Font(name=FONT_NAME, size=9.5, bold=True, color="1E40AF")
                        c.number_format = "0"
                    elif col_idx == 2:
                        c.font = Font(name=FONT_NAME, size=9.5, bold=True, color=t_fg)
                    elif col_idx == 3:
                        c.number_format = "0"
                        c.font = Font(name=FONT_NAME, size=9.5, bold=True, color="334155")
                    elif col_idx == 4:
                        if is_done_s:
                            c.fill = _fill("DCFCE7")
                            c.font = Font(name=FONT_NAME, size=9, bold=True, color="15803D")
                        elif item.get("is_frozen"):
                            c.fill = _fill("C2F4F8")
                            c.font = Font(name=FONT_NAME, size=9, bold=True, color="0B647D")
                        elif item.get("is_postponed"):
                            c.fill = _fill("EFE3D5")
                            c.font = Font(name=FONT_NAME, size=9, bold=True, color="6B4423")
                        else:
                            c.fill = _fill("DBEAFE")
                            c.font = Font(name=FONT_NAME, size=9, bold=True, color="1D4ED8")
                    elif col_idx == 5 and is_done_s:
                        c.font = Font(name=FONT_NAME, size=9.5, strike=True, color="64748B")
                    elif col_idx == 6:
                        if st_comm:
                            c.fill = _fill("FBF5E6")
                            c.border = _border("E0B354", "thin")
                            c.font = Font(name=FONT_NAME, size=9.5, color="78350F")
                        else:
                            c.alignment = align_center
                            c.font = Font(name=FONT_NAME, size=9, color="94A3B8")

                ws_det.row_dimensions[det_row].height = _estimate_row_height(
                    [
                        (item["title"], det_cols[1][1]),
                        (st_title, det_cols[4][1]),
                        (st_comm, det_cols[5][1]),
                    ],
                    min_h=24.0,
                    max_h=120.0,
                )
                det_row += 1

        if not any_subtasks:
            ws_det.merge_cells(f"A{det_row}:{last_det_col}{det_row}")
            c_no_sub = ws_det.cell(row=det_row, column=1, value="По задачам в текущей выборке этапы ещё не добавлены.")
            c_no_sub.font = Font(name=FONT_NAME, size=9.5, italic=True, color="64748B")
            c_no_sub.alignment = align_center
            ws_det.row_dimensions[det_row].height = 26
            det_row += 1

        # Секция Б: Последние записи журнала хода работы (до 5 последних по каждой задаче)
        det_row += 1
        ws_det.merge_cells(f"A{det_row}:{last_det_col}{det_row}")
        c_sb = ws_det.cell(
            row=det_row,
            column=1,
            value="2. ПОСЛЕДНИЕ ЗАПИСИ ЖУРНАЛА ХОДА РАБОТЫ (ДО 5 ПОСЛЕДНИХ ПО КАЖДОЙ ЗАДАЧЕ)",
        )
        c_sb.font = font_sec_hdr
        c_sb.fill = fill_sub_lav
        c_sb.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws_det.row_dimensions[det_row].height = 23
        det_row += 1

        ws_det.row_dimensions[det_row].height = 25
        ws_det.merge_cells(f"E{det_row}:F{det_row}")
        for col_idx in range(1, n_det_cols + 1):
            c = ws_det.cell(row=det_row, column=col_idx)
            c.fill = fill_head
            c.border = head_border
            c.font = font_th
            c.alignment = align_center
        ws_det.cell(row=det_row, column=1, value="ID задачи")
        ws_det.cell(row=det_row, column=2, value="Наименование задачи")
        ws_det.cell(row=det_row, column=3, value="№")
        ws_det.cell(row=det_row, column=4, value="Дата и время")
        ws_det.cell(row=det_row, column=5, value="Запись журнала хода работы")
        det_row += 1

        any_logs = False
        for idx, item in enumerate(records):
            tid = int(item["id"])
            t_logs = logs_map.get(tid, [])
            if not t_logs:
                continue
            any_logs = True
            t_bg, t_bd, t_fg = task_palette_by_id.get(tid, _task_pastel_colors(item, idx))
            r_fill = _fill(t_bg)
            r_bd = _border(t_bd, "thin")

            for l_idx, l_entry in enumerate(t_logs, start=1):
                note_clean = strip_rich_markup(l_entry.get("note") or "").replace("\r\n", "\n").strip()
                ws_det.merge_cells(f"E{det_row}:F{det_row}")
                for col_idx in range(1, n_det_cols + 1):
                    c = ws_det.cell(row=det_row, column=col_idx)
                    c.fill = r_fill
                    c.border = r_bd
                    c.font = Font(name=FONT_NAME, size=9.5, color=t_fg)

                c1 = ws_det.cell(row=det_row, column=1, value=tid)
                c1.alignment = align_center
                c1.number_format = "0"
                c1.font = Font(name=FONT_NAME, size=9.5, bold=True, color="1E40AF")

                c2 = _set_text_cell(ws_det, det_row, 2, item["title"])
                c2.alignment = align_left_top
                c2.font = Font(name=FONT_NAME, size=9.5, bold=True, color=t_fg)

                c3 = ws_det.cell(row=det_row, column=3, value=l_idx)
                c3.alignment = align_center
                c3.number_format = "0"

                c4 = ws_det.cell(row=det_row, column=4, value=l_entry.get("created_at") or "—")
                c4.alignment = align_center
                c4.number_format = "@"
                c4.font = Font(name=FONT_NAME, size=9, bold=True, color="1D4ED8")

                c5 = _set_text_cell(ws_det, det_row, 5, note_clean)
                c5.alignment = align_left_top

                ws_det.row_dimensions[det_row].height = _estimate_row_height(
                    [
                        (item["title"], det_cols[1][1]),
                        (note_clean, det_cols[4][1] + det_cols[5][1]),
                    ],
                    min_h=24.0,
                    max_h=120.0,
                )
                det_row += 1

        if not any_logs:
            ws_det.merge_cells(f"A{det_row}:{last_det_col}{det_row}")
            c_no_log = ws_det.cell(row=det_row, column=1, value="Записи журнала по задачам текущей выборки отсутствуют.")
            c_no_log.font = Font(name=FONT_NAME, size=9.5, italic=True, color="64748B")
            c_no_log.alignment = align_center
            ws_det.row_dimensions[det_row].height = 26

        ws_det.freeze_panes = "A6"
        ws_det.page_setup.orientation = ws_det.ORIENTATION_LANDSCAPE
        ws_det.page_setup.paperSize = ws_det.PAPERSIZE_A4
        ws_det.sheet_properties.pageSetUpPr.fitToPage = True
        ws_det.page_setup.fitToWidth = 1
        ws_det.page_setup.fitToHeight = 0
        ws_det.print_title_rows = "1:5"

        abs_out = os.path.abspath(output_path)
        os.makedirs(os.path.dirname(abs_out), exist_ok=True)
        wb.save(abs_out)
        return abs_out

    def export_to_html(
        self,
        output_path: str,
        tasks: Optional[list[dict[str, Any]]] = None,
        report_title: str = "Реестр задач юрисконсульта",
        filter_summary: str = "Все задачи",
    ) -> str:
        """
        Формирует наглядный HTML-отчет, оптимизированный для печати из браузера (A4).
        Включает сводку по срокам, этапы и последнюю запись из журнала по каждой задаче.
        """
        records = tasks if tasks is not None else self.get_tasks()
        stats = self.get_dashboard_stats()
        generated_at = now_ru_str()

        task_ids = [t["id"] for t in records]
        subtasks_map: dict[int, list[dict[str, Any]]] = {tid: [] for tid in task_ids}
        latest_log_map: dict[int, dict[str, Any]] = {}

        if task_ids:
            placeholders = ",".join("?" for _ in task_ids)
            with self._connect() as conn:
                sub_rows = conn.execute(
                    f"""
                    SELECT task_id, title, is_done, COALESCE(comment, '') AS comment,
                           COALESCE(deadline, '') AS deadline
                    FROM subtasks
                    WHERE task_id IN ({placeholders})
                    ORDER BY position ASC, id ASC
                    """,
                    task_ids,
                ).fetchall()
                for srow in sub_rows:
                    subtasks_map[int(srow["task_id"])].append(dict(srow))

                log_rows = conn.execute(
                    f"""
                    SELECT l.task_id, l.note, l.created_at
                    FROM logs l
                    INNER JOIN (
                        SELECT task_id, MAX(id) AS max_id
                        FROM logs
                        WHERE task_id IN ({placeholders})
                        GROUP BY task_id
                    ) latest ON latest.max_id = l.id
                    """,
                    task_ids,
                ).fetchall()
                for lrow in log_rows:
                    latest_log_map[int(lrow["task_id"])] = dict(lrow)

        html_groups_full = self.get_task_groups_full()
        html_task_groups = html_groups_full["task_groups"]
        rows_html: list[str] = []
        for t in records:
            row_class = ""
            badge_deadline = ""
            if t.get("is_completed"):
                row_class = "row-done"
            elif t.get("is_overdue"):
                row_class = "row-overdue"
                badge_deadline = f'<div class="tag tag-danger">Просрочено: {abs(t["days_left"])} дн.</div>'
            elif t.get("is_burning"):
                row_class = "row-burning"
                if t["days_left"] == 0:
                    badge_deadline = '<div class="tag tag-warn">Сегодня</div>'
                else:
                    badge_deadline = f'<div class="tag tag-warn">Осталось: {t["days_left"]} дн.</div>'
            elif t.get("is_frozen") and t.get("deadline_ru"):
                badge_deadline = '<div class="tag tag-neutral" style="background:#c2f4f8;color:#0b647d;">Заморожен</div>'
            elif t.get("is_postponed_due"):
                badge_deadline = '<div class="tag tag-warn" style="background:#efe3d5;color:#6b4423;">Пора вернуться</div>'
            elif t.get("is_postponed") and t.get("deadline_ru"):
                badge_deadline = '<div class="tag tag-neutral">Отложен</div>'

            prio_cls = "tag-crit" if t["priority"] == PRIORITY_PROCEDURAL else "tag-neutral"

            details_parts: list[str] = []
            _t_grps = html_task_groups.get(int(t["id"]), [])
            if _t_grps:
                _g_badges = " ".join(
                    f'<span class="tag tag-neutral" style="background:#d2f1f6;color:#0b586e;margin-right:4px;">'
                    + f'🔗 {html.escape(g["title"] or ("Общая задача #" + str(g["id"])))} ({g["tasks_count"]})</span>'
                    for g in _t_grps
                )
                details_parts.append(f'<div style="margin-bottom:4px;">{_g_badges}</div>')
            if t.get("description"):
                desc_safe = render_rich_text_to_html(t["description"])
                details_parts.append(f'<div class="desc-text">{desc_safe}</div>')

            task_subs = subtasks_map.get(t["id"], [])
            if task_subs:
                sub_items_list: list[str] = []
                for sub_idx, s in enumerate(task_subs, start=1):
                    comment_html = ""
                    if (s.get("comment") or "").strip():
                        comment_html = (
                            '<div class="sub-comment">'
                            f'<strong>Комментарий:</strong> {render_rich_text_to_html(s["comment"])}'
                            "</div>"
                        )
                    sub_dl_ru = format_iso_to_ru(s.get("deadline") or "")
                    sub_dl_badge = (
                        f' <span class="tag tag-neutral">до {html.escape(sub_dl_ru)}</span>'
                        if sub_dl_ru
                        else ""
                    )
                    sub_items_list.append(
                        f'<li class="{"sub-done" if s["is_done"] else ""}">'
                        f'{"&#9745;" if s["is_done"] else "&#9744;"} <strong>{sub_idx}.</strong> '
                        f'{render_rich_text_to_html(s["title"])}{sub_dl_badge}{comment_html}</li>'
                    )
                details_parts.append(f'<ul class="sub-list">{"".join(sub_items_list)}</ul>')

            last_log = latest_log_map.get(t["id"])
            if last_log:
                log_safe = render_rich_text_to_html(last_log["note"])
                details_parts.append(
                    f'<div class="last-log"><strong>Последняя запись ({html.escape(last_log["created_at"])}):</strong> '
                    f'{log_safe}</div>'
                )

            details_html = "".join(details_parts) if details_parts else '<span class="muted">—</span>'

            rows_html.append(
                f"""
                <tr class="{row_class}">
                    <td class="col-id">{t['id']}</td>
                    <td class="col-deadline">
                        <strong>{html.escape(t.get('deadline_ru') or '—')}</strong>
                        {badge_deadline}
                    </td>
                    <td class="col-prio">
                        <span class="tag {prio_cls}">{html.escape(t['priority'])}</span>
                        <div class="cat-label">{html.escape(t['category'])}</div>
                    </td>
                    <td class="col-main">
                        <div class="task-title">{html.escape(t['title'])}</div>
                        {f'<div class="entity-ref">Объект / Дело: {html.escape(t["entity_ref"])}</div>' if t.get("entity_ref") else ''}
                        {details_html}
                    </td>
                    <td class="col-status">
                        <div><strong>{html.escape(t['status'])}</strong></div>
                        <div class="muted">Создана: {html.escape(t.get('created_date_ru') or '—')}</div>
                        <div class="muted">Этапы: {html.escape(t.get('subtasks_label', '—'))}</div>
                        <div class="muted">Файлы: {int(t.get('attachments_count', 0))}</div>
                    </td>
                </tr>
                """
            )

        table_body = (
            "\n".join(rows_html)
            if rows_html
            else '<tr><td colspan="5" style="text-align:center; padding:24px; color:#64748b;">Нет задач по выбранным условиям.</td></tr>'
        )

        document_html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(report_title)} — {html.escape(generated_at)}</title>
    <style>
        @page {{
            size: A4 landscape;
            margin: 11mm;
        }}
        * {{
            box-sizing: border-box;
        }}
        body {{
            font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
            font-size: 12px;
            color: #0f172a;
            background: #f1f5f9;
            margin: 0;
            padding: 20px;
            line-height: 1.45;
        }}
        .sheet {{
            max-width: 1380px;
            margin: 0 auto;
            background: #ffffff;
            border: 1px solid #dbe2ea;
            border-radius: 12px;
            padding: 22px 24px;
            box-shadow: 0 8px 28px rgba(15, 23, 42, 0.08);
        }}
        .header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            border-bottom: 2px solid #0f172a;
            padding-bottom: 14px;
            margin-bottom: 16px;
        }}
        .brand-row {{
            display: flex;
            align-items: center;
            gap: 12px;
        }}
        .brand-badge {{
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: linear-gradient(135deg, #0f172a, #1e3a5f);
            border: 1.5px solid #d4af37;
            color: #fbbf24;
            font-size: 18px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}
        .header h1 {{
            margin: 0 0 3px 0;
            font-size: 20px;
            font-weight: 700;
            color: #0f172a;
            letter-spacing: -0.2px;
        }}
        .meta {{
            color: #475569;
            font-size: 11.5px;
        }}
        .header-actions {{
            display: flex;
            gap: 8px;
            flex-shrink: 0;
        }}
        .print-btn {{
            background: linear-gradient(135deg, #2563eb, #1d4ed8);
            color: #ffffff;
            border: none;
            border-radius: 8px;
            padding: 9px 16px;
            font-size: 12.5px;
            font-weight: 600;
            cursor: pointer;
            box-shadow: 0 2px 8px rgba(37, 99, 235, 0.28);
        }}
        .print-btn:hover {{
            background: linear-gradient(135deg, #1d4ed8, #1e40af);
        }}
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
            gap: 10px;
            margin-bottom: 16px;
        }}
        .kpi-card {{
            border: 1.5px solid #475569;
            border-top: 5px solid #0f172a;
            border-radius: 8px;
            padding: 9px 11px;
            background: #e4e9f0;
        }}
        .kpi-card .kpi-label {{
            font-size: 9.5px;
            font-weight: 700;
            color: #1e293b;
            text-transform: uppercase;
            letter-spacing: 0.4px;
        }}
        .kpi-card .kpi-val {{
            font-size: 20px;
            font-weight: 700;
            margin-top: 2px;
            color: #0f172a;
        }}
        .kpi-inprog {{ background: #cfe3ff; border-color: #2563eb; border-top-color: #1d4ed8; }}
        .kpi-inprog .kpi-label {{ color: #1e3a8a; }}
        .kpi-inprog .kpi-val {{ color: #1d4ed8; }}
        .kpi-warn {{ background: #ffd6db; border-color: #dc2626; border-top-color: #b91c1c; }}
        .kpi-warn .kpi-label {{ color: #881337; }}
        .kpi-warn .kpi-val {{ color: #b91c1c; }}
        .kpi-danger {{ background: #ffd6db; border-color: #dc2626; border-top-color: #b91c1c; }}
        .kpi-danger .kpi-label {{ color: #881337; }}
        .kpi-danger .kpi-val {{ color: #b91c1c; }}
        .kpi-crit {{ background: #ead8ff; border-color: #7c3aed; border-top-color: #6d28d9; }}
        .kpi-crit .kpi-label {{ color: #4c1d95; }}
        .kpi-crit .kpi-val {{ color: #6d28d9; }}
        .kpi-info {{ background: #c2f4f8; border-color: #0891b2; border-top-color: #0b647d; }}
        .kpi-info .kpi-label {{ color: #164e63; }}
        .kpi-info .kpi-val {{ color: #0b647d; }}
        .kpi-wait {{ background: #ffefb0; border-color: #d97706; border-top-color: #92400e; }}
        .kpi-wait .kpi-label {{ color: #78350f; }}
        .kpi-wait .kpi-val {{ color: #92400e; }}
        .kpi-frozen {{ background: #c2f4f8; border-color: #0891b2; border-top-color: #0b647d; }}
        .kpi-frozen .kpi-label {{ color: #164e63; }}
        .kpi-frozen .kpi-val {{ color: #0b647d; }}
        .kpi-postponed {{ background: #efe3d5; border-color: #9a6f47; border-top-color: #6b4423; }}
        .kpi-postponed .kpi-label {{ color: #4a2e16; }}
        .kpi-postponed .kpi-val {{ color: #6b4423; }}
        .kpi-done {{ background: #c6f6d5; border-color: #16a34a; border-top-color: #166534; }}
        .kpi-done .kpi-label {{ color: #14532d; }}
        .kpi-done .kpi-val {{ color: #166534; }}
        table {{
            width: 100%;
            border-collapse: collapse;
            border-radius: 8px;
            overflow: hidden;
        }}
        th {{
            background: #142238;
            color: #f8fafc;
            text-align: left;
            padding: 9px 10px;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.25px;
            border: 1px solid #1e293b;
        }}
        td {{
            padding: 9px 10px;
            border: 1px solid #dbe2ea;
            vertical-align: top;
        }}
        tr {{
            page-break-inside: avoid;
        }}
        tbody tr:nth-child(even) {{
            background-color: #fafcff;
        }}
        .row-overdue {{
            background-color: #fef2f2 !important;
        }}
        .row-burning {{
            background-color: #fffbeb !important;
        }}
        .row-done {{
            background-color: #f8fafc !important;
            color: #64748b;
        }}
        .col-id {{ width: 42px; text-align: center; font-weight: 700; color: #334155; }}
        .col-deadline {{ width: 118px; }}
        .col-prio {{ width: 160px; }}
        .col-status {{ width: 135px; }}
        .task-title {{
            font-weight: 700;
            font-size: 13px;
            margin-bottom: 4px;
            color: #0f172a;
        }}
        .row-done .task-title {{ color: #64748b; text-decoration: line-through; }}
        .entity-ref {{
            font-size: 11.5px;
            color: #1d4ed8;
            margin-bottom: 5px;
            font-weight: 600;
        }}
        .desc-text {{
            margin-bottom: 6px;
            line-height: 1.42;
        }}
        .sub-list {{
            margin: 5px 0 6px 0;
            padding-left: 16px;
            list-style: none;
        }}
        .sub-list li {{
            margin-bottom: 3px;
        }}
        .sub-done {{
            color: #64748b;
            text-decoration: line-through;
        }}
        .sub-comment {{
            margin: 3px 0 4px 18px;
            padding: 4px 8px;
            font-size: 11px;
            color: #78350f;
            background: #fffbeb;
            border-left: 3px solid #f59e0b;
            border-radius: 0 4px 4px 0;
            text-decoration: none;
            display: block;
        }}
        .last-log {{
            font-size: 11px;
            background: #f1f5f9;
            border-left: 3px solid #2563eb;
            border-radius: 0 5px 5px 0;
            padding: 5px 8px;
            margin-top: 5px;
        }}
        .cat-label {{
            font-size: 11px;
            color: #475569;
            margin-top: 5px;
        }}
        .tag {{
            display: inline-block;
            padding: 2px 7px;
            border-radius: 5px;
            font-size: 10px;
            font-weight: 700;
            margin-top: 3px;
        }}
        .tag-danger {{ background: #fee2e2; color: #991b1b; }}
        .tag-warn {{ background: #fef3c7; color: #92400e; }}
        .tag-crit {{ background: #ede9fe; color: #5b21b6; }}
        .tag-neutral {{ background: #e2e8f0; color: #334155; }}
        .muted {{ color: #64748b; font-size: 11px; }}
        .footer {{
            margin-top: 16px;
            padding-top: 10px;
            border-top: 1px solid #dbe2ea;
            display: flex;
            justify-content: space-between;
            font-size: 10.5px;
            color: #64748b;
        }}
        @media print {{
            body {{ background: #ffffff; padding: 0; }}
            .sheet {{ border: none; border-radius: 0; padding: 0; box-shadow: none; max-width: none; }}
            .print-btn {{ display: none; }}
            .brand-badge, th, .kpi-card, .tag, .row-overdue, .row-burning {{
                -webkit-print-color-adjust: exact;
                print-color-adjust: exact;
            }}
        }}
    </style>
</head>
<body>
    <div class="sheet">
        <div class="header">
            <div class="brand-row">
                <div class="brand-badge">&#9878;</div>
                <div>
                    <h1>{html.escape(report_title)}</h1>
                    <div class="meta">Юридический планер v{html.escape(APP_VERSION)} &nbsp;|&nbsp; Сформировано: {html.escape(generated_at)} &nbsp;|&nbsp; Выборка: {html.escape(filter_summary)} &nbsp;|&nbsp; В отчете задач: {len(records)}</div>
                </div>
            </div>
            <div class="header-actions">
                <button class="print-btn" onclick="window.print()">Печать / Сохранить в PDF</button>
            </div>
        </div>

        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Всего</div>
                <div class="kpi-val">{stats['active']}</div>
            </div>
            <div class="kpi-card kpi-inprog">
                <div class="kpi-label">В работе</div>
                <div class="kpi-val">{stats['in_progress']}</div>
            </div>
            <div class="kpi-card kpi-warn">
                <div class="kpi-label">Горит (&le; 3 дн.)</div>
                <div class="kpi-val">{stats['burning']}</div>
            </div>
            <div class="kpi-card kpi-crit">
                <div class="kpi-label">Процессуальный срок</div>
                <div class="kpi-val">{stats['procedural']}</div>
            </div>
            <div class="kpi-card kpi-wait">
                <div class="kpi-label">Ожидание ответа</div>
                <div class="kpi-val">{stats['waiting']}</div>
            </div>
            <div class="kpi-card kpi-frozen">
                <div class="kpi-label">Заморожена</div>
                <div class="kpi-val">{stats['frozen']}</div>
            </div>
            <div class="kpi-card kpi-postponed">
                <div class="kpi-label">Отложена</div>
                <div class="kpi-val">{stats['postponed']}</div>
            </div>
            <div class="kpi-card kpi-done">
                <div class="kpi-label">Выполнено</div>
                <div class="kpi-val">{stats['completed']}</div>
            </div>
        </div>

        <table>
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Дедлайн</th>
                    <th>Приоритет / Категория</th>
                    <th>Задача, правовая позиция, этапы и ход работы</th>
                    <th>Статус</th>
                </tr>
            </thead>
            <tbody>
                {table_body}
            </tbody>
        </table>
        <div class="footer">
            <span>Юридический планер v{html.escape(APP_VERSION)}</span>
            <span>&copy; Разработчик: {html.escape(DEVELOPER_COPYRIGHT)}</span>
        </div>
    </div>
</body>
</html>
"""

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, mode="w", encoding="utf-8") as f:
            f.write(document_html)

        return os.path.abspath(output_path)

    def export_task_to_html(
        self,
        output_path: str,
        task_id: int,
        report_title: str = "Карточка задачи",
    ) -> str:
        """
        Формирует печатную карточку одной задачи для доклада руководству (HTML, A4 портрет).
        Включает все реквизиты карточки (номер, категорию, приоритет, статус, дедлайн,
        объект/дело, даты), описание и правовую позицию, полный список этапов с
        комментариями, перечень вложений и всю историю журнала хода работы.
        Дизайн и цветовая логика соответствуют общему реестру задач (export_to_html).
        """
        task = self.get_task_by_id(task_id)
        if task is None:
            raise ValueError(f"Задача с ID {task_id} не найдена.")

        subtasks = self.get_subtasks(task_id)
        attachments = self.get_attachments(task_id)
        logs_newest_first = self.get_logs(task_id)
        logs_chrono = list(reversed(logs_newest_first))
        generated_at = now_ru_str()

        done_cnt = sum(1 for s in subtasks if s.get("is_done"))
        total_cnt = len(subtasks)

        # Метка дедлайна — по тем же правилам, что и в общем реестре задач
        badge_deadline = ""
        if task.get("is_completed"):
            badge_deadline = '<span class="tag tag-neutral">Выполнена</span>'
        elif task.get("is_overdue"):
            badge_deadline = (
                f'<span class="tag tag-danger">Просрочено: {abs(task["days_left"])} дн.</span>'
            )
        elif task.get("is_burning"):
            if task["days_left"] == 0:
                badge_deadline = '<span class="tag tag-warn">Сегодня</span>'
            else:
                badge_deadline = f'<span class="tag tag-warn">Осталось: {task["days_left"]} дн.</span>'
        elif task.get("is_frozen") and task.get("deadline_ru"):
            badge_deadline = '<span class="tag tag-neutral" style="background:#c2f4f8;color:#0b647d;">Заморожен</span>'
        elif task.get("is_postponed_due"):
            badge_deadline = '<span class="tag tag-warn" style="background:#efe3d5;color:#6b4423;">Пора вернуться</span>'
        elif task.get("is_postponed") and task.get("deadline_ru"):
            badge_deadline = '<span class="tag tag-neutral">Отложен</span>'

        prio_cls = "tag-crit" if task["priority"] == PRIORITY_PROCEDURAL else "tag-neutral"

        # --- Таблица реквизитов карточки ---
        info_pairs: list[tuple[str, str]] = [
            ("Номер (ID)", f'<strong>#{task["id"]}</strong>'),
            ("Категория", html.escape(task["category"])),
            (
                "Приоритет",
                f'<span class="tag {prio_cls}">{html.escape(task["priority"])}</span>',
            ),
            ("Статус", f'<strong>{html.escape(task["status"])}</strong>'),
            (
                "Дедлайн",
                (
                    f'<strong>{html.escape(task.get("deadline_ru") or "—")}</strong>'
                    + (f' {badge_deadline}' if badge_deadline else "")
                ),
            ),
            ("Объект / Дело / Контрагент", html.escape(task.get("entity_ref") or "")),
            ("Создана", html.escape(task.get("created_at") or "—")),
            ("Обновлена", html.escape(task.get("updated_at_display") or task.get("updated_at") or "—")),
            (
                "Этапы",
                (
                    f"Выполнено {done_cnt} из {total_cnt}"
                    if total_cnt
                    else "Этапы не заведены"
                ),
            ),
            ("Вложений", str(len(attachments))),
        ]
        info_table = "".join(
            f'<tr><th class="info-label">{lbl}</th><td>{val}</td></tr>'
            for lbl, val in info_pairs
            if val
        )

        # --- Описание / правовая позиция ---
        desc_html = render_rich_text_to_html(task.get("description") or "")
        description_block = (
            f'<div class="section"><h2>Описание / Правовая позиция</h2>'
            f'<div class="desc-text">{desc_html}</div></div>'
            if desc_html
            else ""
        )

        # --- Этапы с комментариями ---
        sub_parts: list[str] = []
        for sub_idx, s in enumerate(subtasks, start=1):
            comment_html = ""
            if (s.get("comment") or "").strip():
                comment_html = (
                    '<div class="sub-comment"><strong>Комментарий к выполнению:</strong> '
                    f'{render_rich_text_to_html(s["comment"])}</div>'
                )
            sub_dl_ru = s.get("deadline_ru") or format_iso_to_ru(s.get("deadline") or "")
            sub_dl_badge = ""
            if sub_dl_ru:
                dl_tag_cls = "tag-danger" if s.get("is_overdue") else ("tag-warn" if s.get("is_burning") else "tag-neutral")
                sub_dl_badge = f' <span class="tag {dl_tag_cls}">срок: {html.escape(sub_dl_ru)}</span>'
            sub_parts.append(
                f'<li class="{"sub-done" if s["is_done"] else ""}">'
                f'{"&#9745;" if s["is_done"] else "&#9744;"} <strong>{sub_idx}.</strong> '
                f'{render_rich_text_to_html(s["title"])}{sub_dl_badge}{comment_html}</li>'
            )
        subtasks_block = (
            f'<div class="section"><h2>Этапы выполнения ({done_cnt} из {total_cnt})</h2>'
            f'<ul class="sub-list">{"".join(sub_parts)}</ul></div>'
            if subtasks
            else ""
        )

        # --- Общие задачи / Массивы (многие-ко-многим, v6.9) ---
        card_groups = self.get_groups_for_task(task_id)
        grp_blocks_html: list[str] = []
        if card_groups:
            all_sib_ids = sorted({tid_s for g in card_groups for tid_s in g["task_ids"] if tid_s != int(task_id)})
            sib_map: dict[int, dict[str, Any]] = {}
            if all_sib_ids:
                ph_s = ",".join("?" for _ in all_sib_ids)
                with self._connect() as conn:
                    for sr in conn.execute(
                        f"SELECT id, title, status FROM tasks WHERE id IN ({ph_s}) AND COALESCE(deleted_at, '') = ''",
                        all_sib_ids,
                    ).fetchall():
                        sib_map[int(sr["id"])] = dict(sr)
            for cg in card_groups:
                gt_s = html.escape(cg["title"] or f"Общая задача #{cg['id']}")
                gb_s = (
                    f'<div class="muted" style="margin-top:3px;"><strong>Основание:</strong> {html.escape(cg["basis"])}</div>'
                    if cg.get("basis")
                    else ""
                )
                sib_lis = [
                    f'<li><strong>#{sid}</strong> {html.escape(sib_map[sid]["title"])}'
                    f' <span class="tag tag-neutral">{html.escape(sib_map[sid]["status"])}</span></li>'
                    for sid in cg["task_ids"]
                    if sid != int(task_id) and sid in sib_map
                ]
                sib_ul = f'<ul class="file-list" style="margin-top:6px;">{"".join(sib_lis)}</ul>' if sib_lis else ""
                grp_blocks_html.append(
                    f'<div style="background:#eef8fa;border-left:4px solid #0e7490;padding:8px 11px;'
                    f'border-radius:0 6px 6px 0;margin-bottom:8px;">'
                    f'<div><strong>🔗 {gt_s} ({cg["tasks_count"]} дел)</strong></div>{gb_s}{sib_ul}</div>'
                )
        linked_block = (
            f'<div class="section"><h2>Общие задачи / Связки ({len(card_groups)})</h2>'
            f'{"".join(grp_blocks_html)}</div>'
            if grp_blocks_html
            else ""
        )

        # --- Вложения ---
        att_parts: list[str] = [
            f'<li>{html.escape(a["filename"])}'
            f'<span class="muted"> — добавлен {html.escape(a.get("added_at") or "")}</span></li>'
            for a in attachments
        ]
        attachments_block = (
            f'<div class="section"><h2>Прикрепленные документы ({len(attachments)})</h2>'
            f'<ul class="file-list">{"".join(att_parts)}</ul></div>'
            if attachments
            else ""
        )

        # --- Журнал хода работы (в хронологическом порядке) ---
        log_parts: list[str] = [
            f'<div class="log-entry">'
            f'<div class="log-date">{html.escape(l["created_at"])}</div>'
            f'<div class="log-note">{render_rich_text_to_html(l["note"])}</div>'
            f"</div>"
            for l in logs_chrono
        ]
        logs_block = (
            f'<div class="section"><h2>Журнал хода работы ({len(logs_chrono)})</h2>'
            f'<div class="log-list">{"".join(log_parts)}</div></div>'
            if logs_chrono
            else ""
        )

        document_html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(report_title)} №{task["id"]} — {html.escape(generated_at)}</title>
    <style>
        @page {{
            size: A4 portrait;
            margin: 14mm;
        }}
        * {{
            box-sizing: border-box;
        }}
        body {{
            font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
            font-size: 12px;
            color: #0f172a;
            background: #f1f5f9;
            margin: 0;
            padding: 20px;
            line-height: 1.45;
        }}
        .sheet {{
            max-width: 900px;
            margin: 0 auto;
            background: #ffffff;
            border: 1px solid #dbe2ea;
            border-radius: 12px;
            padding: 22px 26px;
            box-shadow: 0 8px 28px rgba(15, 23, 42, 0.08);
        }}
        .header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            border-bottom: 2px solid #0f172a;
            padding-bottom: 14px;
            margin-bottom: 14px;
        }}
        .brand-row {{
            display: flex;
            align-items: center;
            gap: 12px;
        }}
        .brand-badge {{
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: linear-gradient(135deg, #0f172a, #1e3a5f);
            border: 1.5px solid #d4af37;
            color: #fbbf24;
            font-size: 18px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}
        .header h1 {{
            margin: 0 0 3px 0;
            font-size: 19px;
            font-weight: 700;
            color: #0f172a;
            letter-spacing: -0.2px;
        }}
        .meta {{
            color: #475569;
            font-size: 11.5px;
        }}
        .header-actions {{
            flex-shrink: 0;
        }}
        .print-btn {{
            background: linear-gradient(135deg, #2563eb, #1d4ed8);
            color: #ffffff;
            border: none;
            border-radius: 8px;
            padding: 9px 16px;
            font-size: 12.5px;
            font-weight: 600;
            cursor: pointer;
            box-shadow: 0 2px 8px rgba(37, 99, 235, 0.28);
        }}
        .print-btn:hover {{
            background: linear-gradient(135deg, #1d4ed8, #1e40af);
        }}
        .task-heading {{
            font-size: 16px;
            font-weight: 700;
            color: #0f172a;
            margin: 0 0 4px 0;
            line-height: 1.35;
        }}
        .task-entity {{
            font-size: 12.5px;
            color: #1d4ed8;
            font-weight: 600;
            margin-bottom: 12px;
        }}
        table.info-table {{
            width: 100%;
            border-collapse: collapse;
            border-radius: 8px;
            overflow: hidden;
            margin-bottom: 14px;
        }}
        .info-table td {{
            padding: 6px 10px;
            border: 1px solid #dbe2ea;
            vertical-align: middle;
        }}
        .info-label {{
            width: 218px;
            background: #eef3fa;
            color: #1e293b;
            text-align: left;
            padding: 6px 10px;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.25px;
            border: 1px solid #dbe2ea;
            vertical-align: middle;
        }}
        .section {{
            margin-top: 14px;
        }}
        .section h2 {{
            font-size: 13px;
            font-weight: 700;
            color: #142238;
            margin: 0 0 6px 0;
            padding: 4px 10px;
            background: #eef3fa;
            border-left: 4px solid #2563eb;
            border-radius: 0 5px 5px 0;
        }}
        .desc-text {{
            line-height: 1.45;
            padding: 2px 2px 0 2px;
        }}
        .sub-list {{
            margin: 0;
            padding-left: 16px;
            list-style: none;
        }}
        .sub-list li {{
            margin-bottom: 5px;
        }}
        .sub-done {{
            color: #64748b;
            text-decoration: line-through;
        }}
        .sub-comment {{
            margin: 4px 0 6px 18px;
            padding: 5px 9px;
            font-size: 11.5px;
            color: #78350f;
            background: #fffbeb;
            border-left: 3px solid #f59e0b;
            border-radius: 0 4px 4px 0;
            text-decoration: none;
            display: block;
        }}
        .file-list {{
            margin: 0;
            padding-left: 18px;
        }}
        .file-list li {{
            margin-bottom: 3px;
        }}
        .log-list {{
            margin-top: 2px;
        }}
        .log-entry {{
            padding: 6px 10px;
            border-left: 3px solid #2563eb;
            background: #f6f9fd;
            border-radius: 0 5px 5px 0;
            margin-bottom: 6px;
        }}
        .log-date {{
            font-size: 11px;
            font-weight: 700;
            color: #1d4ed8;
            margin-bottom: 2px;
        }}
        .log-note {{
            font-size: 12px;
        }}
        .tag {{
            display: inline-block;
            padding: 2px 7px;
            border-radius: 5px;
            font-size: 10px;
            font-weight: 700;
        }}
        .tag-danger {{ background: #fee2e2; color: #991b1b; }}
        .tag-warn {{ background: #fef3c7; color: #92400e; }}
        .tag-crit {{ background: #ede9fe; color: #5b21b6; }}
        .tag-neutral {{ background: #e2e8f0; color: #334155; }}
        .muted {{ color: #64748b; font-size: 11px; }}
        .footer {{
            margin-top: 16px;
            padding-top: 10px;
            border-top: 1px solid #dbe2ea;
            display: flex;
            justify-content: space-between;
            font-size: 10.5px;
            color: #64748b;
        }}
        @media print {{
            body {{ background: #ffffff; padding: 0; }}
            .sheet {{ border: none; border-radius: 0; padding: 0; box-shadow: none; max-width: none; }}
            .print-btn {{ display: none; }}
            .brand-badge, .section h2, .tag, .info-label, .sub-comment, .log-entry {{
                -webkit-print-color-adjust: exact;
                print-color-adjust: exact;
            }}
            .section {{ page-break-inside: avoid; }}
            .log-entry, .sub-list li {{ page-break-inside: avoid; }}
        }}
    </style>
</head>
<body>
    <div class="sheet">
        <div class="header">
            <div class="brand-row">
                <div class="brand-badge">&#9878;</div>
                <div>
                    <h1>{html.escape(report_title)} — задача #{task["id"]}</h1>
                    <div class="meta">Юридический планер v{html.escape(APP_VERSION)} &nbsp;|&nbsp; Сформировано: {html.escape(generated_at)}</div>
                </div>
            </div>
            <div class="header-actions">
                <button class="print-btn" onclick="window.print()">Печать / Сохранить в PDF</button>
            </div>
        </div>

        <div class="task-heading">{html.escape(task["title"])}</div>
        {f'<div class="task-entity">Объект / Дело: {html.escape(task["entity_ref"])}</div>' if task.get("entity_ref") else ''}

        <table class="info-table">
            {info_table}
        </table>

        {description_block}
        {subtasks_block}
        {linked_block}
        {attachments_block}
        {logs_block}

        <div class="footer">
            <span>Юридический планер v{html.escape(APP_VERSION)}</span>
            <span>&copy; Разработчик: {html.escape(DEVELOPER_COPYRIGHT)}</span>
        </div>
    </div>
</body>
</html>
"""

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, mode="w", encoding="utf-8") as f:
            f.write(document_html)

        return os.path.abspath(output_path)

    # -------------------------------------------------------------------------
    # Полное резервное копирование (.zip)
    # -------------------------------------------------------------------------

    # -------------------------------------------------------------------------
    # Универсальная «Статистика работы / Итоги периода» (v7.0–v7.1)
    # -------------------------------------------------------------------------

    @staticmethod
    def _parse_any_ts_to_date(raw: Any) -> Optional[date]:
        """Разбирает русскую дату/время (ДД.ММ.ГГГГ[ ЧЧ:ММ]) или ISO (ГГГГ-ММ-ДД) в date."""
        s = str(raw or "").strip()
        if not s:
            return None
        token = s.split()[0].strip()
        for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(token, fmt).date()
            except ValueError:
                continue
        return None

    def get_available_stats_years(self, ref_date: Optional[date] = None) -> list[int]:
        """Возвращает отсортированный по убыванию список всех лет, за которые есть записи в БД (плюс текущий год)."""
        today = ref_date if ref_date is not None else date.today()
        years: set[int] = {today.year}
        with self._connect() as conn:
            for row in conn.execute(
                "SELECT created_at, updated_at FROM tasks WHERE COALESCE(deleted_at, '') = ''"
            ).fetchall():
                for col in ("created_at", "updated_at"):
                    d = self._parse_any_ts_to_date(row[col])
                    if d is not None and 2000 <= d.year <= 2100:
                        years.add(d.year)
            for row in conn.execute(
                "SELECT l.created_at FROM logs l INNER JOIN tasks t ON t.id = l.task_id WHERE COALESCE(t.deleted_at, '') = ''"
            ).fetchall():
                d = self._parse_any_ts_to_date(row["created_at"])
                if d is not None and 2000 <= d.year <= 2100:
                    years.add(d.year)
        return sorted(years, reverse=True)

    def get_period_wrapped_stats(
        self,
        period_key: str = "year",
        ref_date: Optional[date] = None,
        year_override: Optional[int] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        category_filter: str = "",
        group_id_filter: Optional[int] = None,
    ) -> dict[str, Any]:
        """
        Универсальный расчёт статистики работы за любой период и срез (v7.1):
          - period_key: "year" | "prev_year" | "quarter" | "month" | "all" | "custom"
          - year_override: конкретный календарный год для period_key="year" (например, 2025, 2026, 2027)
          - date_from / date_to: произвольный диапазон дат (ДД.ММ.ГГГГ или ГГГГ-ММ-ДД) для period_key="custom"
          - category_filter: срез по категории (пусто / "Все" / "Все категории" — без фильтра)
          - group_id_filter: срез по конкретной Общей задаче (group_id > 0)
        """
        today = ref_date if ref_date is not None else date.today()
        p_key = str(period_key or "year").strip().lower()
        if p_key not in ("year", "prev_year", "quarter", "month", "all", "custom"):
            p_key = "year"

        month_names_ru = (
            "", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
            "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
        )
        month_short_ru = (
            "", "Янв", "Фев", "Мар", "Апр", "Май", "Июн",
            "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек",
        )

        available_years = self.get_available_stats_years(ref_date=today)
        selected_year = int(year_override) if year_override is not None else (
            today.year - 1 if p_key == "prev_year" else today.year
        )

        start_d: Optional[date] = None
        end_d: Optional[date] = None
        if p_key in ("year", "prev_year"):
            y = selected_year
            start_d, end_d = date(y, 1, 1), date(y, 12, 31)
            period_label = f"Статистика за {y} год"
            date_range_label = f"01.01.{y} — 31.12.{y}"
        elif p_key == "quarter":
            q = (today.month - 1) // 3 + 1
            q_start_m = (q - 1) * 3 + 1
            q_end_m = q_start_m + 2
            start_d = date(today.year, q_start_m, 1)
            end_d = date(today.year, 12, 31) if q_end_m == 12 else (date(today.year, q_end_m + 1, 1) - timedelta(days=1))
            period_label = f"Статистика за {q}-й квартал {today.year}"
            date_range_label = f"{start_d.strftime('%d.%m.%Y')} — {end_d.strftime('%d.%m.%Y')}"
        elif p_key == "month":
            start_d = date(today.year, today.month, 1)
            end_d = date(today.year, 12, 31) if today.month == 12 else (date(today.year, today.month + 1, 1) - timedelta(days=1))
            period_label = f"Статистика: {month_names_ru[today.month]} {today.year}"
            date_range_label = f"{start_d.strftime('%d.%m.%Y')} — {end_d.strftime('%d.%m.%Y')}"
        elif p_key == "custom":
            d_from_p = self._parse_any_ts_to_date(date_from)
            d_to_p = self._parse_any_ts_to_date(date_to)
            if d_from_p is None and d_to_p is None:
                start_d, end_d = date(today.year, 1, 1), today
            elif d_from_p is not None and d_to_p is None:
                start_d, end_d = d_from_p, max(d_from_p, today)
            elif d_from_p is None and d_to_p is not None:
                start_d, end_d = min(d_to_p, date(d_to_p.year, 1, 1)), d_to_p
            else:
                start_d, end_d = (d_from_p, d_to_p) if d_from_p <= d_to_p else (d_to_p, d_from_p)
            period_label = "Статистика за период"
            date_range_label = f"{start_d.strftime('%d.%m.%Y')} — {end_d.strftime('%d.%m.%Y')}"
        else:
            period_label = "Статистика за всё время"
            date_range_label = "Вся история базы данных"

        cat_clean = (category_filter or "").strip()
        if cat_clean in ("", "Все", "Все категории"):
            cat_clean = ""
        grp_filter_id: Optional[int] = int(group_id_filter) if (group_id_filter is not None and int(group_id_filter) > 0) else None

        groups_full = self.get_task_groups_full()
        all_groups = groups_full["groups_list"]
        groups_by_id = groups_full["groups"]
        allowed_group_tids: Optional[set[int]] = None
        grp_filter_title = ""
        if grp_filter_id is not None and grp_filter_id in groups_by_id:
            g_sel = groups_by_id[grp_filter_id]
            allowed_group_tids = set(g_sel["task_ids"])
            grp_filter_title = g_sel["title"] or f"Общая задача #{grp_filter_id}"
        else:
            grp_filter_id = None

        slice_parts: list[str] = []
        if cat_clean:
            slice_parts.append(f"Категория: {cat_clean}")
        if grp_filter_title:
            slice_parts.append(f"Общая задача: «{grp_filter_title}»")
        slice_label = " • ".join(slice_parts)

        def _in_range(d_val: Optional[date]) -> bool:
            if p_key == "all":
                return True
            if d_val is None:
                return False
            if start_d is not None and d_val < start_d:
                return False
            if end_d is not None and d_val > end_d:
                return False
            return True

        with self._connect() as conn:
            t_rows = conn.execute(
                "SELECT id, title, category, priority, status, entity_ref, deadline, created_at, updated_at FROM tasks WHERE COALESCE(deleted_at, '') = ''"
            ).fetchall()
            sub_rows = conn.execute(
                "SELECT s.task_id, s.is_done FROM subtasks s INNER JOIN tasks t ON t.id = s.task_id WHERE COALESCE(t.deleted_at, '') = ''"
            ).fetchall()
            log_rows = conn.execute(
                "SELECT l.task_id, l.created_at FROM logs l INNER JOIN tasks t ON t.id = l.task_id WHERE COALESCE(t.deleted_at, '') = ''"
            ).fetchall()
            att_rows = conn.execute(
                "SELECT a.task_id, a.added_at FROM attachments a INNER JOIN tasks t ON t.id = a.task_id WHERE COALESCE(t.deleted_at, '') = ''"
            ).fetchall()
            lib_rows = conn.execute("SELECT id, added_at FROM library_documents").fetchall()

        # Фильтруем задачи по активным срезам (категория / общая задача)
        filtered_t_rows = []
        allowed_tids: set[int] = set()
        for tr in t_rows:
            tid = int(tr["id"])
            if cat_clean and (str(tr["category"] or "").strip() != cat_clean):
                continue
            if allowed_group_tids is not None and tid not in allowed_group_tids:
                continue
            filtered_t_rows.append(tr)
            allowed_tids.add(tid)

        sub_by_task: dict[int, tuple[int, int]] = {}
        for sr in sub_rows:
            tid = int(sr["task_id"])
            if tid not in allowed_tids:
                continue
            dn, tot = sub_by_task.get(tid, (0, 0))
            sub_by_task[tid] = (dn + (1 if int(sr["is_done"] or 0) == 1 else 0), tot + 1)

        # Построение корзин графика динамики (адаптивно под любой период и произвольный диапазон дат!)
        buckets: list[dict[str, Any]] = []
        bucket_idx_by_month: dict[int, int] = {}
        bucket_idx_by_ym: dict[tuple[int, int], int] = {}
        custom_spans: list[tuple[date, date]] = []

        if p_key in ("year", "prev_year"):
            chart_year = selected_year
            for m_i in range(1, 13):
                bucket_idx_by_month[m_i] = len(buckets)
                buckets.append({"label": month_short_ru[m_i], "full_label": f"{month_names_ru[m_i]} {chart_year}", "created": 0, "completed": 0, "logs": 0, "score": 0})
        elif p_key == "quarter":
            q = (today.month - 1) // 3 + 1
            for m_i in range((q - 1) * 3 + 1, (q - 1) * 3 + 4):
                bucket_idx_by_month[m_i] = len(buckets)
                buckets.append({"label": month_short_ru[m_i], "full_label": f"{month_names_ru[m_i]} {today.year}", "created": 0, "completed": 0, "logs": 0, "score": 0})
        elif p_key == "month":
            for w_i in range(1, 6):
                buckets.append({"label": f"Нед {w_i}", "full_label": f"{w_i}-я неделя ({month_names_ru[today.month]})", "created": 0, "completed": 0, "logs": 0, "score": 0})
        elif p_key == "custom" and start_d is not None and end_d is not None:
            span_days = max(1, (end_d - start_d).days + 1)
            if span_days <= 45:
                # До 6 равных интервалов с датами (например, по неделям или дням)
                n_bins = min(6, span_days)
                bin_len = max(1, (span_days + n_bins - 1) // n_bins)
                cur = start_d
                while cur <= end_d:
                    nxt = min(end_d, cur + timedelta(days=bin_len - 1))
                    custom_spans.append((cur, nxt))
                    lbl_s = cur.strftime("%d.%m") if cur == nxt else f"{cur.strftime('%d.%m')}–{nxt.strftime('%d.%m')}"
                    buckets.append({"label": lbl_s, "full_label": f"{cur.strftime('%d.%m.%Y')} — {nxt.strftime('%d.%m.%Y')}", "created": 0, "completed": 0, "logs": 0, "score": 0})
                    cur = nxt + timedelta(days=1)
            else:
                # Помесячно (до 12 последних месяцев в выбранном диапазоне)
                ym_list: list[tuple[int, int]] = []
                cy, cm = start_d.year, start_d.month
                while (cy, cm) <= (end_d.year, end_d.month):
                    ym_list.append((cy, cm))
                    cm += 1
                    if cm > 12:
                        cm = 1
                        cy += 1
                if len(ym_list) > 12:
                    ym_list = ym_list[-12:]
                for idx_b, (by, bm) in enumerate(ym_list):
                    bucket_idx_by_ym[(by, bm)] = idx_b
                    lbl_m = month_short_ru[bm] if start_d.year == end_d.year else f"{month_short_ru[bm]} {str(by)[2:]}"
                    buckets.append({"label": lbl_m, "full_label": f"{month_names_ru[bm]} {by}", "created": 0, "completed": 0, "logs": 0, "score": 0})
        else:
            all_month_keys: list[tuple[int, int]] = []
            cy, cm = today.year, today.month
            for _ in range(12):
                all_month_keys.append((cy, cm))
                cm -= 1
                if cm == 0:
                    cm = 12
                    cy -= 1
            all_month_keys.reverse()
            for idx_b, (by, bm) in enumerate(all_month_keys):
                bucket_idx_by_ym[(by, bm)] = idx_b
                buckets.append({"label": f"{month_short_ru[bm]} {str(by)[2:]}", "full_label": f"{month_names_ru[bm]} {by}", "created": 0, "completed": 0, "logs": 0, "score": 0})

        def _bucket_for_date(d_val: Optional[date]) -> Optional[int]:
            if d_val is None or not buckets:
                return None
            if p_key in ("year", "prev_year", "quarter"):
                return bucket_idx_by_month.get(d_val.month)
            if p_key == "month":
                return min(4, max(0, (d_val.day - 1) // 7))
            if p_key == "custom" and custom_spans:
                for i_sp, (s1, s2) in enumerate(custom_spans):
                    if s1 <= d_val <= s2:
                        return i_sp
                return None
            return bucket_idx_by_ym.get((d_val.year, d_val.month))

        tasks_created = 0
        tasks_completed = 0
        tasks_active_now = 0
        tasks_in_progress_now = 0
        tasks_frozen_now = 0
        tasks_postponed_now = 0
        procedural_completed = 0
        touched_task_ids: set[int] = set()
        active_dates: set[date] = set()
        has_prev_year_data = (today.year - 1) in available_years
        cat_stats: dict[str, list[int]] = {}
        cp_counts: dict[str, int] = {}

        for tr in filtered_t_rows:
            tid = int(tr["id"])
            st_val = str(tr["status"] or "")
            st_cf = st_val.strip().casefold()
            is_done = st_cf == STATUS_COMPLETED.casefold()
            c_date = self._parse_any_ts_to_date(tr["created_at"])
            u_date = self._parse_any_ts_to_date(tr["updated_at"]) or c_date

            if not is_done:
                tasks_active_now += 1
                if st_cf == STATUS_IN_PROGRESS.casefold():
                    tasks_in_progress_now += 1
                elif st_cf == STATUS_FROZEN.casefold():
                    tasks_frozen_now += 1
                elif st_cf == STATUS_POSTPONED.casefold():
                    tasks_postponed_now += 1

            created_in = _in_range(c_date)
            completed_in = is_done and _in_range(u_date)
            updated_in = _in_range(u_date)

            if created_in:
                tasks_created += 1
                if c_date is not None:
                    active_dates.add(c_date)
                    bi = _bucket_for_date(c_date)
                    if bi is not None:
                        buckets[bi]["created"] += 1
            if completed_in:
                tasks_completed += 1
                if str(tr["priority"] or "") == PRIORITY_PROCEDURAL:
                    procedural_completed += 1
                if u_date is not None:
                    active_dates.add(u_date)
                    bi = _bucket_for_date(u_date)
                    if bi is not None:
                        buckets[bi]["completed"] += 1

            if created_in or completed_in or updated_in:
                touched_task_ids.add(tid)
                cat_nm = str(tr["category"] or "Прочее").strip() or "Прочее"
                cs = cat_stats.setdefault(cat_nm, [0, 0])
                cs[0] += 1
                if completed_in:
                    cs[1] += 1
                ent_raw = str(tr["entity_ref"] or "").strip()
                if ent_raw:
                    for part in ent_raw.split(";"):
                        cp_nm = part.strip()
                        if cp_nm:
                            cp_counts[cp_nm] = cp_counts.get(cp_nm, 0) + 1

        logs_count = 0
        for lr in log_rows:
            tid_l = int(lr["task_id"])
            if tid_l not in allowed_tids:
                continue
            ld = self._parse_any_ts_to_date(lr["created_at"])
            if _in_range(ld):
                logs_count += 1
                touched_task_ids.add(tid_l)
                if ld is not None:
                    active_dates.add(ld)
                    bi = _bucket_for_date(ld)
                    if bi is not None:
                        buckets[bi]["logs"] += 1

        attachments_added = 0
        for ar in att_rows:
            if int(ar["task_id"]) not in allowed_tids:
                continue
            ad = self._parse_any_ts_to_date(ar["added_at"])
            if _in_range(ad):
                attachments_added += 1
                if ad is not None:
                    active_dates.add(ad)

        # Библиотека документов — общеучрежденческий архив (включается, если не задан узкий срез по категории/связке)
        library_docs_added = 0
        if not cat_clean and grp_filter_id is None:
            for ldr in lib_rows:
                ld_d = self._parse_any_ts_to_date(ldr["added_at"])
                if _in_range(ld_d):
                    library_docs_added += 1
                    if ld_d is not None:
                        active_dates.add(ld_d)

        subtasks_done = 0
        subtasks_total = 0
        for tid in touched_task_ids:
            dn, tot = sub_by_task.get(tid, (0, 0))
            subtasks_done += dn
            subtasks_total += tot

        for b in buckets:
            b["score"] = b["completed"] * 4 + b["created"] * 2 + b["logs"]

        peak_bucket = max(buckets, key=lambda b: (b["score"], b["completed"], b["logs"])) if buckets else None
        if peak_bucket is not None and peak_bucket["score"] <= 0:
            peak_bucket = None

        sorted_days = sorted(active_dates)
        best_streak = 0
        cur_streak = 0
        prev_d: Optional[date] = None
        for d_cur in sorted_days:
            if prev_d is not None and (d_cur - prev_d).days == 1:
                cur_streak += 1
            else:
                cur_streak = 1
            if cur_streak > best_streak:
                best_streak = cur_streak
            prev_d = d_cur

        relevant_groups = [
            g for g in all_groups
            if (grp_filter_id is None or int(g["id"]) == grp_filter_id)
            and (not cat_clean or any(t_id in allowed_tids for t_id in g["task_ids"]))
        ]
        groups_total = len(relevant_groups)
        groups_completed = sum(1 for g in relevant_groups if g["tasks_count"] > 0 and g["active_count"] == 0)
        groups_active = sum(1 for g in relevant_groups if g["active_count"] > 0)
        top_groups = sorted([g for g in relevant_groups if g["tasks_count"] > 0], key=lambda g: (-g["tasks_count"], g["id"]))[:4]

        top_categories = sorted([(k, v[0], v[1]) for k, v in cat_stats.items()], key=lambda x: (-x[1], -x[2], x[0].casefold()))[:4]
        top_counterparties = sorted(cp_counts.items(), key=lambda x: (-x[1], x[0].casefold()))[:4]

        docs_total = attachments_added + library_docs_added
        total_touched = len(touched_task_ids)
        completion_rate_pct = int(round((tasks_completed / total_touched) * 100)) if total_touched > 0 else 0

        if procedural_completed >= 2:
            badge_title = "Страж процессуальных сроков"
            badge_note = f"Безупречно закрыто дел с процессуальными сроками: {procedural_completed}."
        elif groups_total >= 2 and groups_completed >= 1:
            badge_title = "Архитектор правовых массивов"
            badge_note = f"Системная работа с общими задачами: полностью доведено до результата {groups_completed} из {groups_total}."
        elif subtasks_done >= 15:
            badge_title = "Мастер пошаговой реализации"
            badge_note = f"Завершено {subtasks_done} промежуточных этапов — каждый сложный вопрос разобран по полочкам."
        elif docs_total >= 15:
            badge_title = "Хранитель правового архива"
            badge_note = f"Сформирован и подшит массив из {docs_total} документов и материалов дел."
        elif tasks_completed >= 5:
            badge_title = "Мастер закрытия поручений"
            badge_note = f"Успешно доведено до статуса «Выполнена» {tasks_completed} правовых задач."
        elif logs_count >= 20:
            badge_title = "Летописец юридической практики"
            badge_note = f"Зафиксировано {logs_count} записей в журнале хода работы — ни одна деталь не потеряна."
        else:
            badge_title = "Надёжный правовой курс"
            badge_note = "Все поручения, сроки и документы собраны в единой системе и находятся под контролем."

        return {
            "period_key": p_key, "period_label": period_label, "date_range_label": date_range_label,
            "date_from_ru": start_d.strftime("%d.%m.%Y") if start_d else "",
            "date_to_ru": end_d.strftime("%d.%m.%Y") if end_d else "",
            "year_num": today.year, "selected_year": selected_year, "available_years": available_years,
            "has_prev_year_data": has_prev_year_data,
            "category_filter": cat_clean, "group_id_filter": grp_filter_id, "slice_label": slice_label,
            "tasks_created": tasks_created, "tasks_completed": tasks_completed, "tasks_touched": total_touched,
            "tasks_active_now": tasks_active_now, "tasks_in_progress_now": tasks_in_progress_now,
            "tasks_frozen_now": tasks_frozen_now, "tasks_postponed_now": tasks_postponed_now,
            "completion_rate_pct": completion_rate_pct, "subtasks_done": subtasks_done, "subtasks_total": subtasks_total,
            "logs_count": logs_count, "attachments_added": attachments_added, "library_docs_added": library_docs_added,
            "docs_total": docs_total, "groups_total": groups_total, "groups_completed": groups_completed,
            "groups_active": groups_active, "top_groups": top_groups, "top_categories": top_categories,
            "top_counterparties": top_counterparties, "buckets": buckets, "peak_bucket": peak_bucket,
            "active_days_count": len(active_dates), "best_streak_days": best_streak,
            "procedural_completed": procedural_completed, "badge_title": badge_title, "badge_note": badge_note,
            "generated_at": now_ru_str(),
        }

    def export_wrapped_to_html(
        self,
        file_path: str,
        period_key: str = "year",
        ref_date: Optional[date] = None,
        *,
        year_override: Optional[int] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        category_filter: str = "",
        group_id_filter: Optional[int] = None,
        festive_mode: bool = False,
    ) -> str:
        """
        Формирует автономный HTML-отчёт (A4) по статистике работы (v7.1):
          - festive_mode=False (по умолчанию): строгая деловая управленческая справка без снега и поздравлений;
          - festive_mode=True: праздничная новогодняя открытка с гирляндой и отключаемым снегопадом.
        """
        stats = self.get_period_wrapped_stats(
            period_key=period_key,
            ref_date=ref_date,
            year_override=year_override,
            date_from=date_from,
            date_to=date_to,
            category_filter=category_filter,
            group_id_filter=group_id_filter,
        )
        buckets = stats["buckets"]
        peak = stats["peak_bucket"]

        svg_w, svg_h = 840, 196
        n_b = max(1, len(buckets))
        max_score = max([int(b["score"]) for b in buckets] + [1])
        pad_l, pad_r, pad_t, pad_b = 26, 20, 28, 38
        plot_w = svg_w - pad_l - pad_r
        plot_h = svg_h - pad_t - pad_b
        step = plot_w / n_b
        bar_w = max(16, min(46, step * 0.56))
        svg_bars: list[str] = [
            f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{svg_w - pad_r}" y2="{pad_t + plot_h}" stroke="#cbd5e1" stroke-width="1.5"/>'
        ]
        for idx_b, b in enumerate(buckets):
            sc_v = int(b["score"])
            bh = max(4.0, (sc_v / max_score) * plot_h) if sc_v > 0 else 3.0
            bx = pad_l + idx_b * step + (step - bar_w) / 2.0
            by = pad_t + plot_h - bh
            is_peak = (peak is not None and b is peak)
            fill_c = "url(#gradPeak)" if is_peak else ("url(#gradBar)" if sc_v > 0 else "#e2e8f0")
            lbl_clean = html.escape(b["label"].replace("\n", " "))
            if is_peak:
                svg_bars.append(
                    f'<text x="{bx + bar_w/2:.1f}" y="{max(14, by - 8):.1f}" text-anchor="middle" '
                    f'font-size="11" font-weight="700" fill="#b45309">★ {sc_v}</text>'
                )
            elif sc_v > 0:
                svg_bars.append(
                    f'<text x="{bx + bar_w/2:.1f}" y="{max(14, by - 6):.1f}" text-anchor="middle" '
                    f'font-size="10" font-weight="600" fill="#334155">{sc_v}</text>'
                )
            tip_b = html.escape(f"{b['full_label']}: выполнено {b['completed']}, создано {b['created']}, записей журнала {b['logs']}")
            svg_bars.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="5" fill="{fill_c}"><title>{tip_b}</title></rect>')
            svg_bars.append(
                f'<text x="{bx + bar_w/2:.1f}" y="{pad_t + plot_h + 18:.1f}" text-anchor="middle" '
                f'font-size="10" font-weight="{"700" if is_peak else "500"}" fill="{"#0f172a" if is_peak else "#64748b"}">{lbl_clean}</text>'
            )

        chart_svg = (
            f'<svg viewBox="0 0 {svg_w} {svg_h}" width="100%" height="196" xmlns="http://www.w3.org/2000/svg">'
            '<defs>'
            '<linearGradient id="gradBar" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#2563eb"/><stop offset="100%" stop-color="#60a5fa"/></linearGradient>'
            '<linearGradient id="gradPeak" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#d97706"/><stop offset="100%" stop-color="#fbbf24"/></linearGradient>'
            '</defs>' + "".join(svg_bars) + "</svg>"
        )

        max_cat = max([c[1] for c in stats["top_categories"]] + [1])
        cat_rows_html = "".join(
            f'<div class="bar-row"><div class="bar-meta"><span>{html.escape(nm)}</span><strong>{tot} дел (закр.: {dn})</strong></div>'
            f'<div class="bar-track"><div class="bar-fill" style="width:{max(8, int(round(tot/max_cat*100)))}%;"></div></div></div>'
            for nm, tot, dn in stats["top_categories"]
        ) or '<p class="muted">За выбранный период активности по категориям нет.</p>'

        max_cp = max([c[1] for c in stats["top_counterparties"]] + [1])
        cp_rows_html = "".join(
            f'<div class="bar-row"><div class="bar-meta"><span>{html.escape(nm)}</span><strong>{cnt}</strong></div>'
            f'<div class="bar-track"><div class="bar-fill bar-teal" style="width:{max(8, int(round(cnt/max_cp*100)))}%;"></div></div></div>'
            for nm, cnt in stats["top_counterparties"]
        ) or '<p class="muted">Контрагенты и объекты за этот период не указаны.</p>'

        grp_pills_html = "".join(
            f'<span class="grp-pill">🔗 {html.escape(g["title"] or ("Общая задача #" + str(g["id"])))} <strong>({g["tasks_count"]})</strong></span>'
            for g in stats["top_groups"]
        ) or '<span class="muted">Общие задачи в выбранном срезе не представлены.</span>'

        peak_html = (
            f'Пик продуктивности: <strong>{html.escape(peak["full_label"])}</strong> '
            f'(выполнено дел: {peak["completed"]}, создано: {peak["created"]}, записей журнала: {peak["logs"]})'
            if peak is not None else "Активность за выбранный период не зафиксирована."
        )

        slice_html = (
            f'<div style="margin-top:6px;font-size:12.5px;color:#fde68a;"><strong>Срез:</strong> {html.escape(stats["slice_label"])}</div>'
            if stats["slice_label"] else ""
        )

        if festive_mode:
            body_bg = "linear-gradient(160deg, #e0f2fe 0%, #f1f5f9 45%, #fef3c7 100%)"
            hero_bg = "linear-gradient(135deg, #0b2239 0%, #164e63 52%, #14532d 100%)"
            hero_stripe = "repeating-linear-gradient(90deg, #16a34a 0 26px, #dc2626 26px 52px, #fbbf24 52px 78px, #38bdf8 78px 104px)"
            h1_prefix = "🎄 "
            doc_subtitle = f"LegalPlanner Wrapped • Период: {stats['date_range_label']} • Сформировано: {stats['generated_at']}"
            snow_canvas_html = '<canvas class="snow-canvas" id="wrappedSnow"></canvas>'
            snow_btn_html = '<button class="tbtn" id="btnSnow" onclick="toggleSnow()">❄ Снег: Вкл</button>'
            footer_text = f"Юридический планер (Задачник юрисконсульта) v{APP_VERSION} • LegalPlanner Wrapped • С наступающим Новым годом! 🎄"
            snow_script = """<script>
(function() {
    var cv = document.getElementById("wrappedSnow");
    if (!cv || !cv.getContext) return;
    var ctx = cv.getContext("2d"); var flakes = [];
    function resize() { cv.width = window.innerWidth; cv.height = window.innerHeight; }
    resize(); window.addEventListener("resize", resize);
    for (var i = 0; i < 48; i++) { flakes.push({ x: Math.random() * cv.width, y: Math.random() * cv.height, r: 1.5 + Math.random() * 2.8, vy: 0.6 + Math.random() * 1.1, vx: (Math.random() - 0.5) * 0.5 }); }
    function tick() {
        if (!document.body.classList.contains("snow-off")) {
            ctx.clearRect(0, 0, cv.width, cv.height); ctx.fillStyle = "rgba(255,255,255,0.78)";
            for (var i = 0; i < flakes.length; i++) {
                var f = flakes[i]; f.y += f.vy; f.x += f.vx + Math.sin(f.y * 0.015) * 0.35;
                if (f.y > cv.height + 6) { f.y = -6; f.x = Math.random() * cv.width; }
                if (f.x > cv.width + 6) f.x = -6; if (f.x < -6) f.x = cv.width + 6;
                ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2); ctx.fill();
            }
        }
        requestAnimationFrame(tick);
    }
    tick();
    window.toggleSnow = function() {
        document.body.classList.toggle("snow-off");
        var b = document.getElementById("btnSnow");
        if (b) b.textContent = document.body.classList.contains("snow-off") ? "❄ Снег: Выкл" : "❄ Снег: Вкл";
    };
})();
</script>"""
        else:
            body_bg = "#eef2f6"
            hero_bg = "linear-gradient(135deg, #0f172a 0%, #1e3a5f 60%, #1e40af 100%)"
            hero_stripe = "linear-gradient(90deg, #2563eb, #0ea5e9, #10b981)"
            h1_prefix = ""
            doc_subtitle = f"Управленческая справка • Период: {stats['date_range_label']} • Сформировано: {stats['generated_at']}"
            snow_canvas_html = ""
            snow_btn_html = ""
            footer_text = f"Юридический планер (Задачник юрисконсульта) v{APP_VERSION} • Аналитический отчёт по статистике работы"
            snow_script = ""

        html_doc = f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>{html.escape(h1_prefix + stats['period_label'])} — Юридический планер v{APP_VERSION}</title>
    <style>
        @page {{ size: A4 portrait; margin: 12mm; }}
        * {{ box-sizing: border-box; }}
        body {{ margin: 0; padding: 24px 16px 40px; font-family: "Segoe UI", Arial, sans-serif; color: #0f172a; background: {body_bg}; min-height: 100vh; }}
        .snow-canvas {{ position: fixed; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 50; }}
        body.snow-off .snow-canvas {{ display: none; }}
        .wrap {{ position: relative; z-index: 2; max-width: 900px; margin: 0 auto; background: rgba(255, 255, 255, 0.98); border: 1px solid #cbd5e1; border-radius: 16px; box-shadow: 0 14px 36px rgba(15, 23, 42, 0.10); overflow: hidden; }}
        .hero {{ position: relative; background: {hero_bg}; color: #ffffff; padding: 26px 30px 22px; }}
        .hero::before {{ content: ""; position: absolute; top: 0; left: 0; right: 0; height: 5px; background: {hero_stripe}; }}
        .hero-top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; }}
        .hero h1 {{ margin: 0 0 6px; font-size: 25px; letter-spacing: -0.3px; }}
        .hero-sub {{ margin: 0; font-size: 13px; color: #cbd5e1; }}
        .ver-pill {{ background: rgba(255, 255, 255, 0.15); border: 1px solid rgba(255, 255, 255, 0.42); color: #ffffff; padding: 5px 13px; border-radius: 999px; font-size: 12px; font-weight: 700; }}
        .badge-banner {{ margin-top: 14px; padding: 11px 15px; border-radius: 10px; background: rgba(255, 255, 255, 0.10); border: 1px solid rgba(255, 255, 255, 0.24); display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }}
        .badge-title {{ font-size: 15px; font-weight: 800; color: #fde68a; }}
        .badge-note {{ font-size: 12.5px; color: #f8fafc; margin-top: 2px; }}
        .toolbar {{ display: flex; gap: 8px; justify-content: flex-end; align-items: center; padding: 10px 24px; background: #f8fafc; border-bottom: 1px solid #e2e8f0; }}
        .tbtn {{ border: 1px solid #cbd5e1; background: #ffffff; color: #0f172a; border-radius: 8px; padding: 6px 12px; font-size: 12px; font-weight: 700; cursor: pointer; }}
        .tbtn:hover {{ background: #eff6ff; border-color: #60a5fa; }}
        .tbtn-primary {{ background: #2563eb; border-color: #1d4ed8; color: #ffffff; }}
        .tbtn-primary:hover {{ background: #1d4ed8; }}
        .content {{ padding: 20px 26px 24px; }}
        .kpi-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 18px; }}
        .kpi {{ border-radius: 11px; padding: 13px 15px; border: 1px solid #cbd5e1; border-top: 4px solid #2563eb; background: #f8fafc; }}
        .kpi-val {{ font-size: 27px; font-weight: 800; line-height: 1.1; color: #0f172a; }}
        .kpi-lbl {{ font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.4px; color: #475569; margin-bottom: 4px; }}
        .kpi-sub {{ font-size: 11.5px; color: #64748b; margin-top: 4px; }}
        .k-green {{ background: #ecfdf5; border-color: #a7f3d0; border-top-color: #16a34a; }} .k-green .kpi-val {{ color: #15803d; }}
        .k-blue {{ background: #eff6ff; border-color: #bfdbfe; border-top-color: #2563eb; }} .k-blue .kpi-val {{ color: #1d4ed8; }}
        .k-violet {{ background: #f5f3ff; border-color: #ddd6fe; border-top-color: #7c3aed; }} .k-violet .kpi-val {{ color: #6d28d9; }}
        .k-amber {{ background: #fffbeb; border-color: #fde68a; border-top-color: #d97706; }} .k-amber .kpi-val {{ color: #b45309; }}
        .k-teal {{ background: #ecfeff; border-color: #a5f3fc; border-top-color: #0e7490; }} .k-teal .kpi-val {{ color: #0e7490; }}
        .k-rose {{ background: #fff1f2; border-color: #fecdd3; border-top-color: #e11d48; }} .k-rose .kpi-val {{ color: #be123c; }}
        .card {{ border: 1px solid #e2e8f0; border-radius: 11px; padding: 14px 18px; background: #ffffff; margin-bottom: 14px; }}
        .card h2 {{ margin: 0 0 8px; font-size: 14.5px; color: #0f172a; }}
        .peak-line {{ font-size: 12.5px; color: #475569; margin: 0 0 8px; }}
        .cols-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 14px; }}
        .bar-row {{ margin-bottom: 8px; }}
        .bar-meta {{ display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 3px; gap: 8px; }}
        .bar-track {{ height: 8px; border-radius: 999px; background: #e2e8f0; overflow: hidden; }}
        .bar-fill {{ height: 100%; border-radius: 999px; background: linear-gradient(90deg, #2563eb, #60a5fa); }}
        .bar-teal {{ background: linear-gradient(90deg, #0e7490, #22d3ee); }}
        .grp-pill {{ display: inline-block; margin: 3px 6px 3px 0; padding: 4px 10px; border-radius: 999px; background: #e0f2fe; border: 1px solid #7dd3fc; color: #075985; font-size: 12px; }}
        .muted {{ color: #64748b; font-size: 12.5px; }}
        .footer {{ text-align: center; padding: 12px 20px 14px; font-size: 11.5px; color: #64748b; border-top: 1px solid #e2e8f0; background: #f8fafc; }}
        @media print {{
            body {{ background: #ffffff; padding: 0; }}
            .snow-canvas, .toolbar {{ display: none !important; }}
            .wrap {{ box-shadow: none; border: none; }}
            .hero, .kpi, .bar-fill, .grp-pill {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
        }}
    </style>
</head>
<body>
{snow_canvas_html}
<div class="wrap">
    <header class="hero">
        <div class="hero-top">
            <div>
                <h1>{html.escape(h1_prefix + stats['period_label'])}</h1>
                <p class="hero-sub">{html.escape(doc_subtitle)}</p>
                {slice_html}
            </div>
            <div class="ver-pill">Юридический планер v{APP_VERSION}</div>
        </div>
        <div class="badge-banner">
            <div>
                <div class="badge-title">★ {html.escape(stats['badge_title'])}</div>
                <div class="badge-note">{html.escape(stats['badge_note'])}</div>
            </div>
            <div style="font-size:12.5px;color:#e0f2fe;">Закрытие: <strong>{stats['completion_rate_pct']}%</strong> &nbsp;•&nbsp; Сейчас в работе: <strong>{stats['tasks_active_now']}</strong></div>
        </div>
    </header>
    <div class="toolbar">
        {snow_btn_html}
        <button class="tbtn tbtn-primary" onclick="window.print()">Печать / PDF (A4)</button>
    </div>
    <main class="content">
        <div class="kpi-grid">
            <div class="kpi k-green"><div class="kpi-lbl">Выполнено дел</div><div class="kpi-val">{stats['tasks_completed']}</div><div class="kpi-sub">Создано новых: {stats['tasks_created']} • Проц. сроков: {stats['procedural_completed']}</div></div>
            <div class="kpi k-blue"><div class="kpi-lbl">Закрыто этапов</div><div class="kpi-val">{stats['subtasks_done']}</div><div class="kpi-sub">Из {stats['subtasks_total']} этапов по делам периода</div></div>
            <div class="kpi k-violet"><div class="kpi-lbl">Записей в журнале</div><div class="kpi-val">{stats['logs_count']}</div><div class="kpi-sub">Хронология действий и переговоров</div></div>
            <div class="kpi k-amber"><div class="kpi-lbl">Документов и файлов</div><div class="kpi-val">{stats['docs_total']}</div><div class="kpi-sub">Вложений: {stats['attachments_added']} • Библиотека: {stats['library_docs_added']}</div></div>
            <div class="kpi k-teal"><div class="kpi-lbl">Общие задачи (массивы)</div><div class="kpi-val">{stats['groups_total']}</div><div class="kpi-sub">Завершено полностью: {stats['groups_completed']} • Активных: {stats['groups_active']}</div></div>
            <div class="kpi k-rose"><div class="kpi-lbl">Активных рабочих дней</div><div class="kpi-val">{stats['active_days_count']}</div><div class="kpi-sub">Лучшая серия подряд: {stats['best_streak_days']} дн.</div></div>
        </div>
        <div class="card"><h2>Динамика активности по периоду</h2><p class="peak-line">{peak_html}</p>{chart_svg}</div>
        <div class="cols-2">
            <div class="card" style="margin-bottom:0;"><h2>Топ категорий дел</h2>{cat_rows_html}</div>
            <div class="card" style="margin-bottom:0;"><h2>Топ контрагентов и объектов</h2>{cp_rows_html}</div>
        </div>
        <div class="card" style="margin-top:14px;margin-bottom:0;"><h2>Крупнейшие общие задачи (массивы связок)</h2><div>{grp_pills_html}</div></div>
    </main>
    <div class="footer">{html.escape(footer_text)}</div>
</div>
{snow_script}
</body>
</html>
"""
        with open(file_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(html_doc)
        return file_path

    def create_backup(self, custom_zip_path: Optional[str] = None) -> str:
        """
        Создает полный .zip бэкап (консистентный снимок legal_planner.db + вся папка attachments/)
        в директорию backups/ (или по указанному пути).
        Возвращает абсолютный путь к созданному архиву.
        """
        os.makedirs(self.backups_dir, exist_ok=True)

        if custom_zip_path:
            zip_path = os.path.abspath(custom_zip_path)
            os.makedirs(os.path.dirname(zip_path), exist_ok=True)
        else:
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            zip_path = os.path.join(self.backups_dir, f"legal_planner_backup_{stamp}.zip")

        with tempfile.TemporaryDirectory() as tmp_dir:
            snapshot_db_path = os.path.join(tmp_dir, self.db_filename)

            src_conn = sqlite3.connect(self.db_path, timeout=15.0)
            dst_conn = sqlite3.connect(snapshot_db_path)
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
                src_conn.close()

            with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.write(snapshot_db_path, arcname=self.db_filename, compress_type=zipfile.ZIP_DEFLATED)

                if os.path.isdir(self.attachments_dir):
                    for root, _dirs, files in os.walk(self.attachments_dir):
                        for filename in files:
                            full_file_path = os.path.join(root, filename)
                            arc_path = os.path.relpath(full_file_path, self.base_dir).replace("\\", "/")
                            zf.write(
                                full_file_path,
                                arcname=arc_path,
                                compress_type=_zip_compress_type_for_file(full_file_path),
                            )

        # Автоматическая очистка старых архивов в backups/, если включена пользователем
        if _same_path(os.path.dirname(zip_path), self.backups_dir):
            try:
                self.run_auto_backup_cleanup(folder_path=self.backups_dir)
            except Exception:
                pass

        return zip_path

    # -------------------------------------------------------------------------
    # Управление архивами резервных копий (ручная и автоматическая очистка backups/)
    # -------------------------------------------------------------------------

    def get_backup_cleanup_settings(self) -> dict[str, Any]:
        """Возвращает настройки автоматической очистки папки backups/ из таблицы settings."""
        enabled_raw = self.get_setting("backup_auto_cleanup_enabled", "0").strip().lower()
        enabled = enabled_raw in ("1", "true", "yes", "on")

        def _parse_nonneg(key: str, default_val: int) -> int:
            raw = self.get_setting(key, str(default_val)).strip()
            try:
                val = int(raw)
                return max(0, val)
            except ValueError:
                return default_val

        keep_count = _parse_nonneg("backup_keep_count", DEFAULT_BACKUP_KEEP_COUNT)
        max_age_days = _parse_nonneg("backup_max_age_days", DEFAULT_BACKUP_MAX_AGE_DAYS)
        return {
            "enabled": enabled,
            "keep_count": keep_count,
            "max_age_days": max_age_days,
        }

    def save_backup_cleanup_settings(
        self,
        enabled: bool,
        keep_count: int,
        max_age_days: int,
    ) -> dict[str, Any]:
        """Сохраняет параметры автоматической очистки папки backups/ в локальную БД."""
        clean_keep = max(0, int(keep_count))
        clean_days = max(0, int(max_age_days))
        self.set_setting("backup_auto_cleanup_enabled", "1" if enabled else "0")
        self.set_setting("backup_keep_count", str(clean_keep))
        self.set_setting("backup_max_age_days", str(clean_days))
        return {
            "enabled": bool(enabled),
            "keep_count": clean_keep,
            "max_age_days": clean_days,
        }

    @staticmethod
    def _classify_backup_filename(filename: str) -> tuple[str, str]:
        """Определяет тип резервной копии по имени .zip файла."""
        lower = filename.lower()
        if lower.startswith("legal_planner_backup_"):
            return "manual", "Ручной бэкап"
        if lower.startswith("pre_sync_safety_"):
            return "safety_sync", "Страховочный (перенос)"
        if lower.startswith("pre_restore_safety_"):
            return "safety_restore", "Страховочный (восстановление)"
        return "other", "Архив .zip"

    def list_backups(self, folder_path: Optional[str] = None) -> list[dict[str, Any]]:
        """
        Возвращает список всех .zip архивов в папке backups/ (от самых новых к старым)
        с датой, возрастом в днях, типом и размером.
        """
        target_dir = os.path.abspath(folder_path) if folder_path else self.backups_dir
        if not os.path.isdir(target_dir):
            return []

        now_ts = datetime.now().timestamp()
        items: list[dict[str, Any]] = []
        for fname in os.listdir(target_dir):
            if not fname.lower().endswith(".zip"):
                continue
            full_path = os.path.join(target_dir, fname)
            if not os.path.isfile(full_path):
                continue
            try:
                st = os.stat(full_path)
                mtime = float(st.st_mtime)
                size_bytes = int(st.st_size)
            except OSError:
                continue

            age_days = max(0, int((now_ts - mtime) // 86400))
            kind, kind_label = self._classify_backup_filename(fname)
            items.append(
                {
                    "filename": fname,
                    "abs_path": os.path.abspath(full_path),
                    "size_bytes": size_bytes,
                    "size_label": format_file_size(size_bytes),
                    "mtime": mtime,
                    "created_str": datetime.fromtimestamp(mtime).strftime("%d.%m.%Y %H:%M:%S"),
                    "age_days": age_days,
                    "kind": kind,
                    "kind_label": kind_label,
                }
            )

        items.sort(key=lambda x: (x["mtime"], x["filename"]), reverse=True)
        return items

    def get_backups_summary(self, folder_path: Optional[str] = None) -> dict[str, Any]:
        """Возвращает краткую сводку по папке backups/: количество архивов и общий размер."""
        items = self.list_backups(folder_path=folder_path)
        total_bytes = sum(x["size_bytes"] for x in items)
        return {
            "count": len(items),
            "total_bytes": total_bytes,
            "total_label": format_file_size(total_bytes),
        }

    def delete_backup_files(
        self,
        file_paths: list[str],
        allowed_dir: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Безопасно удаляет выбранные .zip архивы строго внутри разрешенной папки backups/.
        """
        target_dir = os.path.abspath(allowed_dir) if allowed_dir else os.path.abspath(self.backups_dir)
        deleted_files: list[str] = []
        freed_bytes = 0
        errors: list[str] = []

        for raw_path in file_paths:
            abs_p = os.path.abspath(raw_path)
            if not abs_p.lower().endswith(".zip"):
                errors.append(f"{os.path.basename(abs_p)}: разрешено удалять только .zip архивы.")
                continue
            if not _same_path(os.path.dirname(abs_p), target_dir):
                errors.append(f"{os.path.basename(abs_p)}: файл находится вне папки backups/.")
                continue
            if not os.path.isfile(abs_p):
                continue
            try:
                sz = os.path.getsize(abs_p)
                os.remove(abs_p)
                deleted_files.append(os.path.basename(abs_p))
                freed_bytes += int(sz)
            except OSError as exc:
                errors.append(f"{os.path.basename(abs_p)}: {exc}")

        return {
            "deleted_count": len(deleted_files),
            "deleted_files": deleted_files,
            "freed_bytes": freed_bytes,
            "freed_label": format_file_size(freed_bytes),
            "errors": errors,
        }

    def cleanup_old_backups(
        self,
        keep_count: Optional[int] = None,
        max_age_days: Optional[int] = None,
        folder_path: Optional[str] = None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        """
        Удаляет старые архивы .zip в папке backups/ по заданным правилам:
          - keep_count > 0: оставляет не более keep_count самых свежих архивов;
          - max_age_days > 0: удаляет архивы старше max_age_days дней
            (при этом всегда сохраняет минимум 1 самый свежий архив для безопасности).
        """
        cfg = self.get_backup_cleanup_settings()
        eff_keep = cfg["keep_count"] if keep_count is None else max(0, int(keep_count))
        eff_days = cfg["max_age_days"] if max_age_days is None else max(0, int(max_age_days))

        target_dir = os.path.abspath(folder_path) if folder_path else self.backups_dir
        backups = self.list_backups(folder_path=target_dir)
        if len(backups) <= 1 or (eff_keep == 0 and eff_days == 0):
            return {
                "deleted_count": 0,
                "deleted_files": [],
                "freed_bytes": 0,
                "freed_label": format_file_size(0),
                "remaining_count": len(backups),
                "errors": [],
            }

        now_ts = datetime.now().timestamp()
        max_age_sec = eff_days * 86400
        to_delete: list[dict[str, Any]] = []

        for idx, item in enumerate(backups):
            # Самый свежий архив (idx == 0) при автоматической/правильной очистке всегда сохраняем
            if idx == 0:
                continue
            exceeds_count = eff_keep > 0 and idx >= eff_keep
            exceeds_age = eff_days > 0 and (now_ts - item["mtime"]) > max_age_sec
            if exceeds_count or exceeds_age:
                to_delete.append(item)

        if dry_run:
            freed = sum(x["size_bytes"] for x in to_delete)
            return {
                "deleted_count": len(to_delete),
                "deleted_files": [x["filename"] for x in to_delete],
                "freed_bytes": freed,
                "freed_label": format_file_size(freed),
                "remaining_count": len(backups) - len(to_delete),
                "errors": [],
            }

        res = self.delete_backup_files(
            [x["abs_path"] for x in to_delete],
            allowed_dir=target_dir,
        )
        res["remaining_count"] = max(0, len(backups) - res["deleted_count"])
        return res

    def run_auto_backup_cleanup(self, folder_path: Optional[str] = None) -> dict[str, Any]:
        """Запускает автоматическую очистку старых архивов backups/, если опция включена."""
        cfg = self.get_backup_cleanup_settings()
        if not cfg["enabled"]:
            return {
                "deleted_count": 0,
                "deleted_files": [],
                "freed_bytes": 0,
                "freed_label": format_file_size(0),
                "remaining_count": len(self.list_backups(folder_path=folder_path)),
                "errors": [],
            }
        return self.cleanup_old_backups(
            keep_count=cfg["keep_count"],
            max_age_days=cfg["max_age_days"],
            folder_path=folder_path,
            dry_run=False,
        )

    def migrate_database_to(
        self,
        target_db_path: str,
        copy_attachments: bool = True,
    ) -> str:
        """
        Создает консистентную копию текущей базы данных (и опционально папки attachments/)
        по новому пути target_db_path. Возвращает абсолютный путь к новому файлу БД.
        """
        cleaned = (target_db_path or "").strip()
        if not cleaned:
            raise ValueError("Не указан целевой путь к файлу базы данных.")

        if not os.path.splitext(cleaned)[1]:
            cleaned += ".db"

        target_abs = os.path.abspath(cleaned)
        if _same_path(target_abs, self.db_path):
            raise ValueError("Выбран тот же файл базы данных, который уже используется сейчас.")

        target_dir = os.path.dirname(target_abs)
        os.makedirs(target_dir, exist_ok=True)

        self.checkpoint()

        # Удаляем возможные старые WAL/SHM-хвосты по целевому пути перед записью копии
        for suffix in ("-wal", "-shm"):
            stale = target_abs + suffix
            if os.path.isfile(stale):
                try:
                    os.remove(stale)
                except OSError:
                    pass

        src_conn = sqlite3.connect(self.db_path, timeout=15.0)
        dst_conn = sqlite3.connect(target_abs, timeout=15.0)
        try:
            src_conn.backup(dst_conn)
        finally:
            dst_conn.close()
            src_conn.close()

        if copy_attachments and os.path.isdir(self.attachments_dir):
            target_att_dir = os.path.join(target_dir, self.ATTACHMENTS_DIRNAME)
            if not _same_path(self.attachments_dir, target_att_dir):
                shutil.copytree(self.attachments_dir, target_att_dir, dirs_exist_ok=True)

        return target_abs

    @staticmethod
    def _is_safe_zip_member(member_name: str) -> bool:
        """Проверяет имя элемента ZIP-архива на отсутствие path traversal (Zip Slip)."""
        normalized = member_name.replace("\\", "/")
        if not normalized or normalized.startswith("/"):
            return False
        if ":" in normalized.split("/")[0]:
            return False
        parts = [p for p in normalized.split("/") if p]
        if any(part == ".." for part in parts):
            return False
        return True

    def inspect_backup(self, zip_path: str) -> dict[str, Any]:
        """
        Проверяет .zip архив резервной копии и возвращает сводку его содержимого:
        имя файла БД в архиве, число задач, этапов и прикрепленных файлов.
        При некорректном архиве выбрасывает ValueError.
        """
        if not zip_path or not os.path.isfile(zip_path):
            raise ValueError(f"Файл резервной копии не найден:\n{zip_path}")
        if not zipfile.is_zipfile(zip_path):
            raise ValueError("Выбранный файл не является корректным ZIP-архивом.")

        with zipfile.ZipFile(zip_path, mode="r") as zf:
            infos = zf.infolist()
            if not infos:
                raise ValueError("Выбранный ZIP-архив пуст.")

            db_candidates: list[str] = []
            attachment_members: list[str] = []

            for info in infos:
                name = info.filename
                if not self._is_safe_zip_member(name):
                    raise ValueError(
                        f"Обнаружен небезопасный путь внутри архива: {name}"
                    )
                if info.is_dir():
                    continue
                norm_name = name.replace("\\", "/").lstrip("./")
                if "/" not in norm_name and norm_name.lower().endswith(
                    (".db", ".sqlite", ".sqlite3")
                ):
                    db_candidates.append(name)
                elif norm_name.startswith(f"{self.ATTACHMENTS_DIRNAME}/"):
                    attachment_members.append(name)

            if not db_candidates:
                raise ValueError(
                    "В корне архива не найден файл базы данных (.db).\n"
                    "Выберите архив, созданный кнопкой «Бэкап (.zip)»."
                )

            # Предпочитаем стандартное имя legal_planner.db или имя текущей БД
            db_member = db_candidates[0]
            for preferred in (self.db_filename, self.DB_FILENAME):
                for cand in db_candidates:
                    if cand.replace("\\", "/").lower() == preferred.lower():
                        db_member = cand
                        break

            with tempfile.TemporaryDirectory() as tmp_dir:
                extracted_db = os.path.join(tmp_dir, "check_backup.db")
                with zf.open(db_member, "r") as src_f, open(extracted_db, "wb") as dst_f:
                    shutil.copyfileobj(src_f, dst_f)

                validate_sqlite_file(extracted_db)

                conn = sqlite3.connect(extracted_db, timeout=10.0)
                try:
                    tables = {
                        row[0]
                        for row in conn.execute(
                            "SELECT name FROM sqlite_master WHERE type = 'table'"
                        ).fetchall()
                    }
                    if "tasks" not in tables:
                        raise ValueError(
                            "Файл базы данных в архиве не принадлежит приложению «Юридический планер» (отсутствует таблица tasks)."
                        )
                    tasks_count, trash_count, subtasks_count = _count_db_tasks(conn, tables)
                finally:
                    conn.close()

        return {
            "zip_path": os.path.abspath(zip_path),
            "db_member": db_member,
            "tasks_count": tasks_count,
            "trash_count": trash_count,
            "subtasks_count": subtasks_count,
            "attachments_files_count": len(attachment_members),
        }

    def restore_from_backup(
        self,
        zip_path: str,
        create_safety_backup: bool = True,
    ) -> dict[str, Any]:
        """
        Восстанавливает текущую базу данных и папку attachments/ из .zip бэкапа.
        Перед заменой данных автоматически создает страховочный бэкап текущего состояния
        в backups/pre_restore_safety_<timestamp>.zip.
        """
        info = self.inspect_backup(zip_path)
        db_member = info["db_member"]

        safety_backup_path: Optional[str] = None
        if create_safety_backup and os.path.isfile(self.db_path):
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safety_zip = os.path.join(
                self.backups_dir, f"pre_restore_safety_{stamp}.zip"
            )
            safety_backup_path = self.create_backup(custom_zip_path=safety_zip)

        with tempfile.TemporaryDirectory() as tmp_dir:
            staged_db = os.path.join(tmp_dir, "restored.db")
            staged_attachments = os.path.join(tmp_dir, self.ATTACHMENTS_DIRNAME)
            os.makedirs(staged_attachments, exist_ok=True)

            with zipfile.ZipFile(zip_path, mode="r") as zf:
                with zf.open(db_member, "r") as src_f, open(staged_db, "wb") as dst_f:
                    shutil.copyfileobj(src_f, dst_f)

                att_prefix = f"{self.ATTACHMENTS_DIRNAME}/"
                for member in zf.infolist():
                    if member.is_dir():
                        continue
                    norm_name = member.filename.replace("\\", "/").lstrip("./")
                    if not norm_name.startswith(att_prefix):
                        continue
                    rel_sub = norm_name[len(att_prefix):]
                    if not rel_sub:
                        continue
                    parts = [p for p in rel_sub.split("/") if p]
                    target_file = os.path.normpath(
                        os.path.join(staged_attachments, *parts)
                    )
                    if (
                        os.path.commonpath(
                            [os.path.abspath(staged_attachments), os.path.abspath(target_file)]
                        )
                        != os.path.abspath(staged_attachments)
                    ):
                        raise ValueError(
                            f"Обнаружен небезопасный путь вложения в архиве: {member.filename}"
                        )
                    os.makedirs(os.path.dirname(target_file), exist_ok=True)
                    with zf.open(member, "r") as src_f, open(target_file, "wb") as dst_f:
                        shutil.copyfileobj(src_f, dst_f)

            # 1. Безопасная замена папки attachments/ с возможностью отката при блокировке файла в Windows
            rollback_att_dir = os.path.join(
                self.base_dir,
                f"_attachments_rollback_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            )
            moved_old_attachments = False
            try:
                if os.path.isdir(self.attachments_dir):
                    os.rename(self.attachments_dir, rollback_att_dir)
                    moved_old_attachments = True
                shutil.copytree(staged_attachments, self.attachments_dir)
            except OSError as exc:
                if os.path.isdir(self.attachments_dir):
                    shutil.rmtree(self.attachments_dir, ignore_errors=True)
                if moved_old_attachments and os.path.isdir(rollback_att_dir):
                    try:
                        os.rename(rollback_att_dir, self.attachments_dir)
                    except OSError:
                        pass
                raise RuntimeError(
                    "Не удалось заменить папку вложений attachments/.\n"
                    "Убедитесь, что ни один прикрепленный файл (Word, Excel, PDF) из этой папки сейчас не открыт, и повторите попытку.\n\n"
                    f"Системная ошибка: {exc}"
                ) from exc

            # 2. Атомарная замена файла базы данных через SQLite Online Backup API
            try:
                self.checkpoint()
                for suffix in ("-wal", "-shm"):
                    stale = self.db_path + suffix
                    if os.path.isfile(stale):
                        try:
                            os.remove(stale)
                        except OSError:
                            pass

                src_conn = sqlite3.connect(staged_db, timeout=15.0)
                dst_conn = sqlite3.connect(self.db_path, timeout=15.0)
                try:
                    src_conn.backup(dst_conn)
                finally:
                    dst_conn.close()
                    src_conn.close()

                # Обеспечиваем актуальность схемы (например, таблицу settings для старых бэкапов)
                self._init_database()
                self.checkpoint()
            except Exception:
                # Откатываем папку attachments/, если запись БД не удалась
                if os.path.isdir(self.attachments_dir):
                    shutil.rmtree(self.attachments_dir, ignore_errors=True)
                if moved_old_attachments and os.path.isdir(rollback_att_dir):
                    try:
                        os.rename(rollback_att_dir, self.attachments_dir)
                    except OSError:
                        pass
                raise
            finally:
                if moved_old_attachments and os.path.isdir(rollback_att_dir):
                    shutil.rmtree(rollback_att_dir, ignore_errors=True)

        return {
            "restored_tasks": info["tasks_count"],
            "restored_subtasks": info["subtasks_count"],
            "restored_files": info["attachments_files_count"],
            "safety_backup_path": safety_backup_path,
            "db_path": self.db_path,
        }

    # -------------------------------------------------------------------------
    # Двусторонний перенос программы и актуальных данных (ПК <-> Внешний носитель)
    # -------------------------------------------------------------------------

    @staticmethod
    def _copy_file_with_progress(
        src_path: str,
        dst_path: str,
        on_chunk: Optional[Callable[[int], None]] = None,
        chunk_size: int = 512 * 1024,
        cancel_event: Optional[threading.Event] = None,
    ) -> int:
        """Копирует файл блоками с сохранением метаданных, прогрессом и поддержкой отмены."""
        _check_sync_cancel(cancel_event)
        os.makedirs(os.path.dirname(os.path.abspath(dst_path)), exist_ok=True)
        total_written = 0
        with open(src_path, "rb") as src_f, open(dst_path, "wb") as dst_f:
            while True:
                _check_sync_cancel(cancel_event)
                buf = src_f.read(chunk_size)
                if not buf:
                    break
                dst_f.write(buf)
                n = len(buf)
                total_written += n
                if on_chunk is not None:
                    on_chunk(n)
        try:
            shutil.copystat(src_path, dst_path)
        except OSError:
            pass
        return total_written

    @staticmethod
    def _collect_dir_files(dir_path: str) -> list[tuple[str, str, int]]:
        """Возвращает список (full_path, rel_path, size_bytes) для всех файлов в папке."""
        items: list[tuple[str, str, int]] = []
        if not os.path.isdir(dir_path):
            return items
        for root, _dirs, files in os.walk(dir_path):
            for fname in files:
                full = os.path.join(root, fname)
                rel = os.path.relpath(full, dir_path)
                try:
                    size = os.path.getsize(full)
                except OSError:
                    size = 0
                items.append((full, rel, size))
        return items

    def _create_safety_backup_for_folder(
        self,
        folder_path: str,
        progress_callback: Optional[Callable[[float, str], None]] = None,
        progress_start: float = 0.0,
        progress_end: float = 0.12,
    ) -> Optional[str]:
        """
        Создает страховочный .zip бэкап существующей БД и папки attachments/
        внутри указанной целевой папки перед её перезаписью.
        """
        existing_db = find_db_file_in_folder(folder_path)
        if not existing_db or not os.path.isfile(existing_db):
            return None

        if progress_callback:
            progress_callback(progress_start, "Создание страховочного бэкапа целевой папки...")

        target_backups = os.path.join(folder_path, self.BACKUPS_DIRNAME)
        os.makedirs(target_backups, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safety_zip = os.path.join(target_backups, f"pre_sync_safety_{stamp}.zip")

        target_att_dir = os.path.join(folder_path, self.ATTACHMENTS_DIRNAME)
        att_files = self._collect_dir_files(target_att_dir)
        total_steps = max(1, len(att_files) + 1)

        with tempfile.TemporaryDirectory() as tmp_dir:
            snap_name = os.path.basename(existing_db)
            snap_db = os.path.join(tmp_dir, snap_name)
            try:
                src_conn = sqlite3.connect(existing_db, timeout=15.0)
                dst_conn = sqlite3.connect(snap_db)
                try:
                    src_conn.backup(dst_conn)
                finally:
                    dst_conn.close()
                    src_conn.close()
            except sqlite3.Error:
                shutil.copy2(existing_db, snap_db)

            with zipfile.ZipFile(safety_zip, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.write(snap_db, arcname=snap_name, compress_type=zipfile.ZIP_DEFLATED)
                if progress_callback:
                    ratio = progress_start + (progress_end - progress_start) * (1 / total_steps)
                    progress_callback(ratio, "Страховочный бэкап: архивирование вложений...")

                for idx, (full, _rel, _sz) in enumerate(att_files, start=2):
                    arc = os.path.relpath(full, folder_path).replace("\\", "/")
                    zf.write(full, arcname=arc, compress_type=_zip_compress_type_for_file(full))
                    if progress_callback:
                        ratio = progress_start + (progress_end - progress_start) * (idx / total_steps)
                        progress_callback(
                            ratio,
                            f"Страховочный бэкап ({idx - 1}/{len(att_files)}): {os.path.basename(full)}",
                        )

        try:
            self.run_auto_backup_cleanup(folder_path=target_backups)
        except Exception:
            pass

        return safety_zip

    def _mirror_directory_safely(
        self,
        src_dir: str,
        dst_dir: str,
        rollback_parent: str,
        on_chunk: Optional[Callable[[int, str, int, int], None]] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> int:
        """
        Безопасно синхронизирует (зеркалирует) папку вложений src_dir -> dst_dir
        с пофайловым прогрессом и возможностью отката при блокировке файла.
        Возвращает количество скопированных файлов.
        """
        os.makedirs(rollback_parent, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        rollback_dir = os.path.join(rollback_parent, f"_att_sync_rollback_{stamp}")
        moved_old = False
        src_files = self._collect_dir_files(src_dir)
        total_files = len(src_files)

        try:
            if os.path.isdir(dst_dir):
                os.rename(dst_dir, rollback_dir)
                moved_old = True

            os.makedirs(dst_dir, exist_ok=True)
            if os.path.isdir(src_dir):
                # Сохраняем структуру подпапок (включая пустые)
                for root, dirs, _files in os.walk(src_dir):
                    rel_root = os.path.relpath(root, src_dir)
                    for dname in dirs:
                        target_sub = (
                            os.path.join(dst_dir, dname)
                            if rel_root == "."
                            else os.path.join(dst_dir, rel_root, dname)
                        )
                        os.makedirs(target_sub, exist_ok=True)

                for idx, (full_src, rel_path, _sz) in enumerate(src_files, start=1):
                    full_dst = os.path.join(dst_dir, rel_path)
                    fname = os.path.basename(full_src)
                    if on_chunk is not None:
                        on_chunk(0, fname, idx, total_files)
                    self._copy_file_with_progress(
                        full_src,
                        full_dst,
                        on_chunk=(
                            (lambda n, fn=fname, i=idx, tf=total_files: on_chunk(n, fn, i, tf))
                            if on_chunk is not None
                            else None
                        ),
                        cancel_event=cancel_event,
                    )
        except SyncCancelledError:
            if os.path.isdir(dst_dir):
                shutil.rmtree(dst_dir, ignore_errors=True)
            if moved_old and os.path.isdir(rollback_dir):
                try:
                    os.rename(rollback_dir, dst_dir)
                except OSError:
                    pass
            raise
        except OSError as exc:
            if os.path.isdir(dst_dir):
                shutil.rmtree(dst_dir, ignore_errors=True)
            if moved_old and os.path.isdir(rollback_dir):
                try:
                    os.rename(rollback_dir, dst_dir)
                except OSError:
                    pass
            raise RuntimeError(
                f"Не удалось обновить папку вложений:\n{dst_dir}\n\n"
                "Убедитесь, что ни один прикрепленный файл (Word, Excel, PDF) в этой папке сейчас не открыт, и повторите попытку.\n\n"
                f"Системная ошибка: {exc}"
            ) from exc
        finally:
            if moved_old and os.path.isdir(rollback_dir):
                shutil.rmtree(rollback_dir, ignore_errors=True)

        return total_files

    def export_portable_to_folder(
        self,
        target_dir: str,
        include_program: bool = True,
        include_backups: bool = False,
        create_safety_backup: bool = True,
        progress_callback: Optional[Callable[[float, str], None]] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> dict[str, Any]:
        """
        Полностью переносит программу (LegalPlanner.exe + руководство) и актуальные данные
        (legal_planner.db через SQLite Backup API + attachments/) в целевую папку на внешнем
        носителе (флешке, внешнем HDD/SSD) или на другом компьютере с отображением прогресса.
        """
        def _emit(ratio: float, msg: str) -> None:
            if progress_callback is not None:
                progress_callback(max(0.0, min(1.0, ratio)), msg)

        cleaned = (target_dir or "").strip()
        if not cleaned:
            raise ValueError("Укажите папку назначения на внешнем носителе или компьютере.")

        target_abs = os.path.abspath(cleaned)
        app_base = os.path.abspath(get_base_dir())

        if _is_nested_or_same_path(target_abs, self.base_dir) or _is_nested_or_same_path(
            target_abs, app_base
        ):
            raise ValueError(
                "Папка назначения совпадает с текущей рабочей папкой программы или вложена в неё.\n"
                "Выберите другую папку (например, на флешке, внешнем диске или в другом каталоге)."
            )

        _emit(0.01, "Подготовка к переносу и фиксация базы данных...")
        os.makedirs(target_abs, exist_ok=True)
        self.checkpoint()

        # 1. Страховочный бэкап, если в папке назначения уже лежит база данных (0.02 -> 0.14)
        safety_backup_path: Optional[str] = None
        if create_safety_backup:
            safety_backup_path = self._create_safety_backup_for_folder(
                target_abs,
                progress_callback=progress_callback,
                progress_start=0.02,
                progress_end=0.14,
            )

        # Собираем план копирования для точного расчета прогресса по байтам (0.14 -> 0.96)
        program_files_plan: list[tuple[str, str]] = []
        if include_program:
            if getattr(sys, "frozen", False):
                exe_src = os.path.abspath(sys.executable)
                program_files_plan.append((exe_src, os.path.join(target_abs, os.path.basename(exe_src))))
            else:
                for fname in ("main.py", "database.py", APP_ICON_FILENAME, "build_exe.bat"):
                    src_f = os.path.join(app_base, fname)
                    if os.path.isfile(src_f):
                        program_files_plan.append((src_f, os.path.join(target_abs, fname)))

            for guide_dir in (app_base, self.base_dir):
                guide_src = os.path.join(guide_dir, GUIDE_FILENAME)
                if os.path.isfile(guide_src):
                    program_files_plan.append((guide_src, os.path.join(target_abs, GUIDE_FILENAME)))
                    break

        att_files_plan = self._collect_dir_files(self.attachments_dir)

        target_backups_dir = os.path.join(target_abs, self.BACKUPS_DIRNAME)
        os.makedirs(target_backups_dir, exist_ok=True)
        backup_files_plan: list[tuple[str, str]] = []
        if include_backups and os.path.isdir(self.backups_dir):
            for fname in sorted(os.listdir(self.backups_dir)):
                if fname.lower().endswith(".zip"):
                    src_zip = os.path.join(self.backups_dir, fname)
                    dst_zip = os.path.join(target_backups_dir, fname)
                    if os.path.isfile(src_zip) and not os.path.exists(dst_zip):
                        backup_files_plan.append((src_zip, dst_zip))

        def _safe_size(p: str) -> int:
            try:
                return max(1, os.path.getsize(p))
            except OSError:
                return 1

        db_size = _safe_size(self.db_path)
        total_bytes = (
            sum(_safe_size(s) for s, _d in program_files_plan)
            + db_size
            + sum(max(1, sz) for _f, _r, sz in att_files_plan)
            + sum(_safe_size(s) for s, _d in backup_files_plan)
        )
        total_bytes = max(1, total_bytes)
        copied_bytes = 0

        def _advance(delta: int, label: str) -> None:
            nonlocal copied_bytes
            copied_bytes = min(total_bytes, copied_bytes + delta)
            ratio = 0.14 + 0.82 * (copied_bytes / total_bytes)
            _emit(ratio, label)

        # 2. Копирование файлов программы
        copied_program_files: list[str] = []
        for src_f, dst_f in program_files_plan:
            fname = os.path.basename(src_f)
            _advance(0, f"Копирование программы: {fname}...")
            try:
                self._copy_file_with_progress(
                    src_f,
                    dst_f,
                    on_chunk=lambda n, fn=fname: _advance(n, f"Копирование программы: {fn}"),
                    cancel_event=cancel_event,
                )
                copied_program_files.append(fname)
            except OSError as exc:
                raise RuntimeError(
                    f"Не удалось скопировать файл программы в:\n{dst_f}\n\n"
                    "Вероятно, программа уже запущена из папки назначения. Закройте её и повторите попытку.\n\n"
                    f"Системная ошибка: {exc}"
                ) from exc

        # 3. Копирование актуальной БД через SQLite Online Backup API
        _advance(0, "Копирование базы данных (SQLite)...")
        target_db_path = os.path.join(target_abs, self.DB_FILENAME)
        for suffix in ("-wal", "-shm"):
            stale = target_db_path + suffix
            if os.path.isfile(stale):
                try:
                    os.remove(stale)
                except OSError:
                    pass

        db_reported = 0

        def _on_db_backup(_status: int, remaining: int, total: int) -> None:
            nonlocal db_reported
            if total > 0:
                frac = max(0.0, min(1.0, (total - remaining) / total))
                target_rep = int(db_size * frac)
                delta = max(0, target_rep - db_reported)
                db_reported += delta
                _advance(delta, "Копирование базы данных (SQLite)...")

        src_conn = sqlite3.connect(self.db_path, timeout=15.0)
        dst_conn = sqlite3.connect(target_db_path, timeout=15.0)
        try:
            src_conn.backup(dst_conn, pages=64, progress=_on_db_backup)
            dst_conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        finally:
            dst_conn.close()
            src_conn.close()

        if db_reported < db_size:
            _advance(db_size - db_reported, "База данных скопирована.")

        # 4. Синхронизация папки attachments/
        _check_sync_cancel(cancel_event)
        target_att_dir = os.path.join(target_abs, self.ATTACHMENTS_DIRNAME)
        attachments_count = self._mirror_directory_safely(
            self.attachments_dir,
            target_att_dir,
            target_abs,
            on_chunk=lambda n, fn, idx, tot: _advance(
                n, f"Копирование вложений ({idx}/{tot}): {fn}"
            ),
            cancel_event=cancel_event,
        )

        # 5. Копирование архивов backups/ (если отмечено)
        for idx, (src_zip, dst_zip) in enumerate(backup_files_plan, start=1):
            _check_sync_cancel(cancel_event)
            zname = os.path.basename(src_zip)
            _advance(0, f"Копирование архива backups ({idx}/{len(backup_files_plan)}): {zname}")
            self._copy_file_with_progress(
                src_zip,
                dst_zip,
                on_chunk=lambda n, zn=zname, i=idx, tot=len(backup_files_plan): _advance(
                    n, f"Копирование архива backups ({i}/{tot}): {zn}"
                ),
                cancel_event=cancel_event,
            )

        # 6. Финализация портативного конфига на внешнем носителе
        _emit(0.98, "Проверка портативных настроек...")
        target_cfg = os.path.join(target_abs, CONFIG_FILENAME)
        if os.path.isfile(target_cfg):
            try:
                with open(target_cfg, "r", encoding="utf-8") as cf:
                    cfg_data = json.load(cf)
                if isinstance(cfg_data, dict) and cfg_data.get("db_path"):
                    cfg_data["db_path"] = ""
                    with open(target_cfg, "w", encoding="utf-8") as cf:
                        json.dump(cfg_data, cf, ensure_ascii=False, indent=2)
            except (OSError, ValueError, TypeError):
                pass

        stats = self.get_dashboard_stats()
        _emit(1.0, "Перенос успешно завершен.")
        return {
            "target_dir": target_abs,
            "db_path": target_db_path,
            "tasks_count": stats["total"],
            "attachments_count": attachments_count,
            "copied_program_files": copied_program_files,
            "safety_backup_path": safety_backup_path,
        }

    def import_data_from_folder(
        self,
        source_dir: str,
        create_safety_backup: bool = True,
        progress_callback: Optional[Callable[[float, str], None]] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> dict[str, Any]:
        """
        Переносит актуальные данные (БД и папку attachments/) из указанной папки
        (например, с внешнего носителя) в текущую рабочую базу данных на этом компьютере
        с отображением прогресса. Перед заменой создает страховочный .zip бэкап.
        """
        def _emit(ratio: float, msg: str) -> None:
            if progress_callback is not None:
                progress_callback(max(0.0, min(1.0, ratio)), msg)

        cleaned = (source_dir or "").strip()
        if not cleaned or not os.path.isdir(cleaned):
            raise ValueError(f"Папка-источник не найдена:\n{cleaned}")

        source_abs = os.path.abspath(cleaned)
        if _is_nested_or_same_path(source_abs, self.base_dir):
            raise ValueError(
                "Выбрана текущая рабочая папка программы.\n"
                "Укажите папку на внешнем носителе или другую папку-источник."
            )

        _emit(0.02, "Проверка данных на внешнем носителе...")
        src_info = inspect_planner_folder(source_abs)
        if not src_info["has_db"]:
            err = src_info.get("error") or "В выбранной папке не найдена корректная база данных Юридического планера."
            raise ValueError(err)

        source_db_path = src_info["db_path"]
        source_att_dir = os.path.join(source_abs, self.ATTACHMENTS_DIRNAME)

        # 1. Страховочный бэкап текущего состояния на этом ПК (0.04 -> 0.18)
        safety_backup_path: Optional[str] = None
        if create_safety_backup and os.path.isfile(self.db_path):
            _emit(0.05, "Создание страховочного бэкапа текущей базы ПК...")
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safety_zip = os.path.join(
                self.backups_dir, f"pre_sync_safety_{stamp}.zip"
            )
            safety_backup_path = self.create_backup(custom_zip_path=safety_zip)
            _emit(0.18, "Страховочный бэкап создан.")

        # 2. Снимаем консистентный снимок БД источника во временную папку (0.18 -> 0.30)
        with tempfile.TemporaryDirectory() as tmp_dir:
            _emit(0.20, "Чтение базы данных с внешнего носителя...")
            staged_db = os.path.join(tmp_dir, "incoming.db")

            def _on_stage_backup(_status: int, remaining: int, total: int) -> None:
                if total > 0:
                    frac = max(0.0, min(1.0, (total - remaining) / total))
                    _emit(0.20 + 0.10 * frac, "Чтение базы данных с внешнего носителя...")

            src_conn = sqlite3.connect(source_db_path, timeout=15.0)
            tmp_conn = sqlite3.connect(staged_db, timeout=15.0)
            try:
                src_conn.backup(tmp_conn, pages=64, progress=_on_stage_backup)
            finally:
                tmp_conn.close()
                src_conn.close()

            # 3. Заменяем папку attachments/ с побайтовым прогрессом (0.30 -> 0.85)
            att_files = self._collect_dir_files(source_att_dir)
            total_att_bytes = max(1, sum(max(1, sz) for _f, _r, sz in att_files))
            copied_att_bytes = 0

            def _on_att_chunk(n: int, fn: str, idx: int, tot: int) -> None:
                nonlocal copied_att_bytes
                copied_att_bytes = min(total_att_bytes, copied_att_bytes + n)
                ratio = 0.30 + 0.55 * (copied_att_bytes / total_att_bytes)
                _emit(ratio, f"Перенос вложений ({idx}/{tot}): {fn}")

            _check_sync_cancel(cancel_event)
            _emit(0.30, "Перенос файлов вложений (attachments)...")
            attachments_count = self._mirror_directory_safely(
                source_att_dir,
                self.attachments_dir,
                self.base_dir,
                on_chunk=_on_att_chunk,
                cancel_event=cancel_event,
            )

            # 4. Заменяем текущую БД через SQLite Backup API (0.85 -> 0.98)
            _emit(0.86, "Обновление локальной базы данных...")
            self.checkpoint()
            for suffix in ("-wal", "-shm"):
                stale = self.db_path + suffix
                if os.path.isfile(stale):
                    try:
                        os.remove(stale)
                    except OSError:
                        pass

            def _on_apply_backup(_status: int, remaining: int, total: int) -> None:
                if total > 0:
                    frac = max(0.0, min(1.0, (total - remaining) / total))
                    _emit(0.86 + 0.10 * frac, "Запись актуальной базы данных на ПК...")

            in_conn = sqlite3.connect(staged_db, timeout=15.0)
            dst_conn = sqlite3.connect(self.db_path, timeout=15.0)
            try:
                in_conn.backup(dst_conn, pages=64, progress=_on_apply_backup)
            finally:
                dst_conn.close()
                in_conn.close()

            _emit(0.97, "Проверка целостности и обновление схемы...")
            self._init_database()
            self.checkpoint()

        _emit(1.0, "Данные успешно перенесены на компьютер.")
        return {
            "source_dir": source_abs,
            "source_db_path": source_db_path,
            "restored_tasks": src_info["tasks_count"],
            "restored_subtasks": src_info["subtasks_count"],
            "restored_files": attachments_count,
            "safety_backup_path": safety_backup_path,
            "db_path": self.db_path,
        }

    # -------------------------------------------------------------------------
    # Прямой перенос данных в облако (Яндекс.Диск REST API — инкрементальный + 2 МБ чанки + авто-откат 512 КБ)
    # -------------------------------------------------------------------------

    def export_to_yandex_disk(
        self,
        token: str,
        remote_folder: str = YANDEX_DISK_DEFAULT_FOLDER,
        progress_callback: Optional[Callable[[float, str], None]] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> dict[str, Any]:
        """
        Надёжный инкрементальный перенос данных на Яндекс.Диск:
          1. Сравнивает локальные вложения (SHA-256 + размер) с облачным манифестом;
          2. Файлы <= 2 МБ отправляются напрямую в attachments/, файлы > 2 МБ автоматически
             режутся на части по 2 МБ (_chunks/<hash>/part_XXXX.part) в 2 потока;
          3. При потере ответа HTTP 201 после отправки всех байт проверяет факт сохранения
             на Яндекс.Диске через API; если сеть/файрвол режет 2-МБ PUT — автоматически
             дробит проблемный блок на части по 512 КБ и докачивает их последовательно;
          4. Периодически сохраняет контрольную точку докачки и в финале публикует манифест.
        """
        def _emit(ratio: float, msg: str) -> None:
            if progress_callback is not None:
                progress_callback(max(0.0, min(1.0, ratio)), msg)

        t_start = time.monotonic()
        norm_folder = normalize_yandex_disk_folder(remote_folder)
        base_prefix = norm_folder.rstrip("/")

        _check_sync_cancel(cancel_event)
        _emit(0.02, "Фиксация базы данных и проверка локальных файлов...")
        self.checkpoint()

        local_info = inspect_planner_folder(self.base_dir)
        tasks_count = int(local_info["tasks_count"])
        subtasks_count = int(local_info["subtasks_count"])

        local_manifest = _build_attachments_manifest(
            self.attachments_dir, self.base_dir, cancel_event=cancel_event
        )
        attachments_count = len(local_manifest)

        _emit(0.06, f"Сверка с Яндекс.Диском ({norm_folder})...")
        folder_cache: set[str] = set()
        folder_cache_lock = threading.Lock()
        _yandex_ensure_remote_folder(
            token,
            norm_folder,
            created_cache=folder_cache,
            cache_lock=folder_cache_lock,
            cancel_event=cancel_event,
        )

        remote_meta = _yandex_read_json(token, f"{base_prefix}/{YANDEX_DISK_META_JSON}") or {}
        partial_meta = _yandex_read_json(token, f"{base_prefix}/{YANDEX_DISK_PARTIAL_JSON}") or {}

        remote_att_map: dict[str, dict[str, Any]] = {}
        if remote_meta.get("format") == "incremental_v2" and isinstance(
            remote_meta.get("attachments"), dict
        ):
            remote_att_map.update(remote_meta["attachments"])
        if isinstance(partial_meta.get("attachments"), dict):
            remote_att_map.update(partial_meta["attachments"])

        # Карта уже загруженных частей (из основного манифеста и из чекпоинта докачки)
        remote_chunks_map: dict[str, dict[str, Any]] = {}
        for rec in remote_att_map.values():
            if isinstance(rec, dict) and rec.get("chunked") and isinstance(rec.get("chunks"), list):
                for ch in rec["chunks"]:
                    if isinstance(ch, dict) and ch.get("path"):
                        remote_chunks_map[str(ch["path"])] = {
                            "size": int(ch.get("size", -1)),
                            "sha256": str(ch.get("sha256", "")),
                        }
        if isinstance(partial_meta.get("chunks"), dict):
            for cpath, cinfo in partial_meta["chunks"].items():
                if isinstance(cinfo, dict):
                    remote_chunks_map[str(cpath)] = {
                        "size": int(cinfo.get("size", -1)),
                        "sha256": str(cinfo.get("sha256", "")),
                    }

        # Формируем финальный манифест и плоскую очередь элементарных передач (каждая <= 2 МБ)
        final_att_meta: dict[str, dict[str, Any]] = {}
        transfer_units: list[dict[str, Any]] = []
        queued_remote_keys: set[str] = set()
        skipped_files = 0
        changed_files_count = 0

        for rel_p, info in sorted(local_manifest.items()):
            f_size = int(info["size"])
            f_sha = str(info["sha256"])
            rem = remote_att_map.get(rel_p)
            is_same_file = (
                isinstance(rem, dict)
                and int(rem.get("size", -1)) == f_size
                and str(rem.get("sha256", "")) == f_sha
            )

            if f_size > YANDEX_DISK_CHUNK_SIZE_BYTES:
                if is_same_file and rem.get("chunked") and isinstance(rem.get("chunks"), list):
                    final_att_meta[rel_p] = {
                        "size": f_size,
                        "sha256": f_sha,
                        "chunked": True,
                        "chunks": list(rem["chunks"]),
                    }
                    skipped_files += 1
                    continue

                if is_same_file and not rem.get("chunked"):
                    final_att_meta[rel_p] = {"size": f_size, "sha256": f_sha}
                    skipped_files += 1
                    continue

                chunks = _compute_file_chunks(
                    info["abs_path"],
                    f_sha,
                    chunk_size=YANDEX_DISK_CHUNK_SIZE_BYTES,
                    cancel_event=cancel_event,
                )
                clean_chunks = [
                    {"path": ch["path"], "size": int(ch["size"]), "sha256": str(ch["sha256"])}
                    for ch in chunks
                ]
                final_att_meta[rel_p] = {
                    "size": f_size,
                    "sha256": f_sha,
                    "chunked": True,
                    "chunks": clean_chunks,
                }
                changed_files_count += 1
                total_ch = len(chunks)
                fname = os.path.basename(rel_p)
                for ch in chunks:
                    cpath = ch["path"]
                    rem_ch = remote_chunks_map.get(cpath)
                    if (
                        isinstance(rem_ch, dict)
                        and int(rem_ch.get("size", -1)) == int(ch["size"])
                        and str(rem_ch.get("sha256", "")) == str(ch["sha256"])
                    ):
                        continue
                    if cpath in queued_remote_keys:
                        continue
                    queued_remote_keys.add(cpath)
                    transfer_units.append(
                        {
                            "kind": "chunk",
                            "key": cpath,
                            "rel_p": rel_p,
                            "file_sha256": f_sha,
                            "chunk_index": int(ch["index"]),
                            "remote_rel": cpath,
                            "abs_path": info["abs_path"],
                            "offset": int(ch["offset"]),
                            "size": int(ch["size"]),
                            "sha256": str(ch["sha256"]),
                            "display": f"{fname} [часть {ch['index'] + 1}/{total_ch}]",
                        }
                    )
            else:
                final_att_meta[rel_p] = {"size": f_size, "sha256": f_sha}
                if is_same_file and not rem.get("chunked"):
                    skipped_files += 1
                else:
                    changed_files_count += 1
                    transfer_units.append(
                        {
                            "kind": "file",
                            "key": rel_p,
                            "rel_p": rel_p,
                            "file_sha256": f_sha,
                            "chunk_index": 0,
                            "remote_rel": rel_p,
                            "abs_path": info["abs_path"],
                            "offset": 0,
                            "size": f_size,
                            "sha256": f_sha,
                            "display": os.path.basename(rel_p),
                        }
                    )

        # Сначала обычные файлы (по возрастанию размера -> мгновенный прогресс и чекпоинт),
        # затем последовательно 2-МБ части крупных файлов.
        transfer_units.sort(
            key=lambda u: (0 if u["kind"] == "file" else 1, int(u["size"]), u["remote_rel"])
        )

        # Готовим компактный архив только с БД (обычно 50–500 КБ)
        with tempfile.TemporaryDirectory() as tmp_dir:
            _check_sync_cancel(cancel_event)
            _emit(0.10, "Снятие снимка базы данных (SQLite)...")
            snap_db_path = os.path.join(tmp_dir, self.DB_FILENAME)
            db_zip_path = os.path.join(tmp_dir, YANDEX_DISK_DB_ZIP)

            src_conn = sqlite3.connect(self.db_path, timeout=15.0)
            dst_conn = sqlite3.connect(snap_db_path)
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
                src_conn.close()

            with zipfile.ZipFile(db_zip_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.write(snap_db_path, arcname=self.DB_FILENAME, compress_type=zipfile.ZIP_DEFLATED)

            db_zip_size = os.path.getsize(db_zip_path)
            total_units_bytes = sum(int(u["size"]) for u in transfer_units)
            total_transfer_bytes = max(1, total_units_bytes + db_zip_size)
            total_units = len(transfer_units)

            # 1. Подготавливаем папки на Яндекс.Диске для всех отправляемых файлов и чанков
            if transfer_units:
                _emit(
                    0.12,
                    f"Подготовка папок для {total_units} элементов ({format_file_size(total_units_bytes)})...",
                )
                needed_dirs = sorted(
                    {
                        f"{base_prefix}/{os.path.dirname(u['remote_rel']).replace(chr(92), '/')}"
                        for u in transfer_units
                        if os.path.dirname(u["remote_rel"])
                    }
                )
                for rdir in needed_dirs:
                    _check_sync_cancel(cancel_event)
                    _yandex_ensure_remote_folder(
                        token,
                        rdir,
                        created_cache=folder_cache,
                        cache_lock=folder_cache_lock,
                        cancel_event=cancel_event,
                    )

            # 2. Загрузка в 2 потока (каждый элемент <= 2 МБ + проверка 201 + авто-откат на 512 КБ)
            uploaded_map_lock = threading.Lock()
            uploaded_partial_files: dict[str, dict[str, Any]] = dict(remote_att_map)
            uploaded_partial_chunks: dict[str, dict[str, Any]] = dict(remote_chunks_map)
            in_flight_sent: dict[str, int] = {}
            completed_bytes = 0
            completed_units = 0
            last_checkpoint_units = 0
            last_checkpoint_ts = time.monotonic()
            transfer_started_at = time.monotonic()
            prefer_small_chunks = False

            def _emit_transfer_progress(status_note: Optional[str] = None) -> None:
                with uploaded_map_lock:
                    cur_bytes = completed_bytes + sum(in_flight_sent.values())
                    done_u = completed_units
                elapsed = max(0.25, time.monotonic() - transfer_started_at)
                speed_str = f"{format_file_size(int(cur_bytes / elapsed))}/с"
                frac = max(0.0, min(1.0, cur_bytes / total_transfer_bytes))
                ratio = 0.14 + 0.76 * frac
                if status_note:
                    _emit(ratio, status_note)
                else:
                    _emit(
                        ratio,
                        f"Яндекс.Диск ({done_u}/{total_units}): "
                        f"{format_file_size(cur_bytes)} / {format_file_size(total_transfer_bytes)} • {speed_str}",
                    )

            def _upload_with_adaptive_fallback(unit: dict[str, Any], short_disp: str) -> Optional[list[dict[str, Any]]]:
                """
                Загружает элемент (<= 2 МБ). Если 2 попытки не прошли по таймауту/сети и сервер
                подтвердил, что файл не сохранился, автоматически дробит этот элемент на 512-КБ
                подчасти и переключает остальные крупные блоки на 512 КБ без повторных таймаутов.
                """
                nonlocal prefer_small_chunks
                ukey = unit["key"]
                remote_path = f"{base_prefix}/{unit['remote_rel']}"
                unit_size = int(unit["size"])
                can_subsplit = unit_size > YANDEX_DISK_FALLBACK_CHUNK_SIZE
                with uploaded_map_lock:
                    skip_large_put = prefer_small_chunks and can_subsplit

                def _on_chunk(sent_so_far: int, _tot: int) -> None:
                    with uploaded_map_lock:
                        in_flight_sent[ukey] = sent_so_far
                    _emit_transfer_progress()

                def _on_waiting() -> None:
                    with uploaded_map_lock:
                        done_u = completed_units
                        active_cnt = len(in_flight_sent)
                    if done_u >= total_units - 1 or active_cnt <= 1:
                        _emit_transfer_progress(
                            f"Подтверждение Яндекс.Диска ({done_u}/{total_units}): {short_disp}..."
                        )

                def _on_verifying() -> None:
                    with uploaded_map_lock:
                        done_u = completed_units
                    _emit_transfer_progress(
                        f"Проверка сохранения ({done_u}/{total_units}): {short_disp}..."
                    )

                def _on_retry(next_attempt: int, max_att: int, _err: Exception) -> None:
                    with uploaded_map_lock:
                        in_flight_sent[ukey] = 0
                    _emit_transfer_progress(
                        f"Повтор загрузки ({next_attempt}/{max_att}): {short_disp}..."
                    )

                if not skip_large_put:
                    try:
                        _yandex_upload_local_file(
                            token,
                            remote_path,
                            unit["abs_path"],
                            on_chunk=_on_chunk,
                            on_waiting_response=_on_waiting,
                            on_verifying=_on_verifying,
                            on_retry=_on_retry,
                            cancel_event=cancel_event,
                            max_attempts=2 if can_subsplit else 3,
                            offset=int(unit["offset"]),
                            length=unit_size,
                            expected_sha256=str(unit["sha256"]),
                        )
                        return None
                    except Exception as exc:
                        if (
                            isinstance(exc, SyncCancelledError)
                            or (cancel_event is not None and cancel_event.is_set())
                            or (not can_subsplit)
                            or (not _is_retryable_yandex_error(exc))
                        ):
                            raise
                    with uploaded_map_lock:
                        prefer_small_chunks = True

                # Адаптивный откат на 512 КБ подчасти (для сетей/файрволов с жёстким лимитом PUT)
                _emit_transfer_progress(
                    f"Дробление на 512 КБ ({short_disp})..."
                )
                sub_prefix = (
                    f"part_{int(unit['chunk_index']):04d}_sub"
                    if unit["kind"] == "chunk"
                    else "file_sub"
                )
                sub_chunks = _compute_file_chunks(
                    unit["abs_path"],
                    str(unit["file_sha256"]),
                    chunk_size=YANDEX_DISK_FALLBACK_CHUNK_SIZE,
                    cancel_event=cancel_event,
                    start_offset=int(unit["offset"]),
                    total_length=unit_size,
                    name_prefix=sub_prefix,
                )
                chunk_dir_remote = f"{base_prefix}/{YANDEX_DISK_CHUNKS_DIR}/{str(unit['file_sha256'])[:16]}"
                _yandex_ensure_remote_folder(
                    token,
                    chunk_dir_remote,
                    created_cache=folder_cache,
                    cache_lock=folder_cache_lock,
                    cancel_event=cancel_event,
                )

                sub_sent_done = 0
                for s_idx, sch in enumerate(sub_chunks, start=1):
                    _check_sync_cancel(cancel_event)
                    sch_remote = f"{base_prefix}/{sch['path']}"
                    rem_sub = remote_chunks_map.get(sch["path"])
                    if (
                        isinstance(rem_sub, dict)
                        and int(rem_sub.get("size", -1)) == int(sch["size"])
                        and str(rem_sub.get("sha256", "")) == str(sch["sha256"])
                    ):
                        sub_sent_done += int(sch["size"])
                        with uploaded_map_lock:
                            in_flight_sent[ukey] = sub_sent_done
                        _emit_transfer_progress()
                        continue

                    def _on_sub_chunk(s_so_far: int, _t: int, base_s: int = sub_sent_done) -> None:
                        with uploaded_map_lock:
                            in_flight_sent[ukey] = base_s + s_so_far
                        _emit_transfer_progress()

                    def _on_sub_retry(na: int, ma: int, _e: Exception, si: int = s_idx) -> None:
                        _emit_transfer_progress(
                            f"Повтор 512 КБ ({si}/{len(sub_chunks)}, поп. {na}/{ma}): {short_disp}..."
                        )

                    _yandex_upload_local_file(
                        token,
                        sch_remote,
                        unit["abs_path"],
                        on_chunk=_on_sub_chunk,
                        on_verifying=_on_verifying,
                        on_retry=_on_sub_retry,
                        cancel_event=cancel_event,
                        max_attempts=3,
                        offset=int(sch["offset"]),
                        length=int(sch["size"]),
                        expected_sha256=str(sch["sha256"]),
                    )
                    sub_sent_done += int(sch["size"])
                    with uploaded_map_lock:
                        in_flight_sent[ukey] = sub_sent_done
                        uploaded_partial_chunks[sch["path"]] = {
                            "size": int(sch["size"]),
                            "sha256": str(sch["sha256"]),
                        }
                    _emit_transfer_progress()

                return [
                    {"path": sch["path"], "size": int(sch["size"]), "sha256": str(sch["sha256"])}
                    for sch in sub_chunks
                ]

            def _upload_unit(unit: dict[str, Any]) -> None:
                nonlocal completed_bytes, completed_units, last_checkpoint_units, last_checkpoint_ts
                _check_sync_cancel(cancel_event)
                ukey = unit["key"]
                disp = unit["display"]
                short_disp = disp if len(disp) <= 36 else (disp[:33] + "...")

                try:
                    fallback_sub_chunks = _upload_with_adaptive_fallback(unit, short_disp)
                finally:
                    with uploaded_map_lock:
                        in_flight_sent.pop(ukey, None)

                need_flush = False
                snap_payload: Optional[dict[str, Any]] = None
                now_mono = time.monotonic()
                with uploaded_map_lock:
                    completed_bytes += int(unit["size"])
                    completed_units += 1

                    if fallback_sub_chunks is not None:
                        # Подменяем в финальном манифесте все ссылки на этот элемент на его 512-КБ подчасти
                        if unit["kind"] == "chunk":
                            for meta_entry in final_att_meta.values():
                                if meta_entry.get("chunked") and isinstance(meta_entry.get("chunks"), list):
                                    if any(ch["path"] == unit["remote_rel"] for ch in meta_entry["chunks"]):
                                        new_list: list[dict[str, Any]] = []
                                        for existing_ch in meta_entry["chunks"]:
                                            if existing_ch["path"] == unit["remote_rel"]:
                                                new_list.extend(fallback_sub_chunks)
                                            else:
                                                new_list.append(existing_ch)
                                        meta_entry["chunks"] = new_list
                        else:
                            meta_entry = final_att_meta[unit["rel_p"]]
                            meta_entry["chunked"] = True
                            meta_entry["chunks"] = list(fallback_sub_chunks)
                    elif unit["kind"] == "chunk":
                        uploaded_partial_chunks[unit["remote_rel"]] = {
                            "size": int(unit["size"]),
                            "sha256": str(unit["sha256"]),
                        }
                    else:
                        uploaded_partial_files[unit["rel_p"]] = {
                            "size": int(unit["size"]),
                            "sha256": str(unit["sha256"]),
                        }

                    if (
                        completed_units < total_units
                        and (
                            completed_units - last_checkpoint_units >= 10
                            or (now_mono - last_checkpoint_ts) >= 15.0
                        )
                    ):
                        last_checkpoint_units = completed_units
                        last_checkpoint_ts = now_mono
                        need_flush = True
                        snap_payload = {
                            "attachments": dict(uploaded_partial_files),
                            "chunks": dict(uploaded_partial_chunks),
                        }

                _emit_transfer_progress()

                if need_flush and snap_payload is not None:
                    try:
                        _yandex_write_json(
                            token,
                            f"{base_prefix}/{YANDEX_DISK_PARTIAL_JSON}",
                            snap_payload,
                            cancel_event=cancel_event,
                        )
                    except Exception:
                        pass

            if transfer_units:
                _emit(
                    0.14,
                    f"Загрузка {total_units} частей/файлов ({format_file_size(total_units_bytes)}) в {YANDEX_DISK_MAX_WORKERS} потока...",
                )
                pool = concurrent.futures.ThreadPoolExecutor(
                    max_workers=min(YANDEX_DISK_MAX_WORKERS, total_units)
                )
                pool_failed = False
                try:
                    futures = [pool.submit(_upload_unit, u) for u in transfer_units]
                    for fut in concurrent.futures.as_completed(futures):
                        fut.result()
                except Exception:
                    pool_failed = True
                    abort_sync_cancel(cancel_event)
                    for f_item in futures:
                        f_item.cancel()
                    pool.shutdown(wait=False, cancel_futures=True)
                    if completed_units > 0:
                        try:
                            with uploaded_map_lock:
                                snap = {
                                    "attachments": dict(uploaded_partial_files),
                                    "chunks": dict(uploaded_partial_chunks),
                                }
                            _yandex_write_json(
                                token,
                                f"{base_prefix}/{YANDEX_DISK_PARTIAL_JSON}",
                                snap,
                            )
                        except Exception:
                            pass
                    raise
                finally:
                    if not pool_failed:
                        pool.shutdown(wait=True)

            # 3. Загрузка компактного архива базы данных (legal_planner_db.zip)
            _check_sync_cancel(cancel_event)
            _emit(
                0.91,
                f"Загрузка базы данных ({format_file_size(db_zip_size)}) на Яндекс.Диск...",
            )
            remote_db_zip = f"{base_prefix}/{YANDEX_DISK_DB_ZIP}"
            _yandex_upload_local_file(
                token,
                remote_db_zip,
                db_zip_path,
                cancel_event=cancel_event,
                expected_sha256=_sha256_file(db_zip_path, cancel_event=cancel_event),
            )

            # 4. Атомарная публикация итогового манифеста (точка фиксации облачной копии)
            _emit(0.95, "Обновление метаданных облачной копии...")
            now_ts = max(float(local_info.get("last_updated_ts") or 0.0), datetime.now().timestamp())
            total_all_bytes = db_zip_size + sum(int(v["size"]) for v in local_manifest.values())
            meta_payload = {
                "format": "incremental_v2",
                "app_version": APP_VERSION,
                "tasks_count": tasks_count,
                "subtasks_count": subtasks_count,
                "attachments_count": attachments_count,
                "db_zip_size_bytes": db_zip_size,
                "total_size_bytes": total_all_bytes,
                "updated_at_ts": now_ts,
                "updated_at_str": datetime.fromtimestamp(now_ts).strftime("%d.%m.%Y %H:%M:%S"),
                "attachments": final_att_meta,
            }
            _yandex_write_json(
                token,
                f"{base_prefix}/{YANDEX_DISK_META_JSON}",
                meta_payload,
                cancel_event=cancel_event,
            )

        # 5. Best-effort очистка устаревших файлов/чанков (включая хвосты из partial_meta)
        active_remote_paths: set[str] = set()
        for rel_p, meta_rec in final_att_meta.items():
            if meta_rec.get("chunked"):
                for ch in meta_rec.get("chunks", []):
                    active_remote_paths.add(str(ch["path"]))
            else:
                active_remote_paths.add(rel_p)

        obsolete_set: set[str] = set()
        for old_rel, old_rec in remote_att_map.items():
            if isinstance(old_rec, dict) and old_rec.get("chunked"):
                for ch in old_rec.get("chunks", []):
                    cp = str(ch.get("path", ""))
                    if cp and cp not in active_remote_paths:
                        obsolete_set.add(cp)
            else:
                if old_rel not in active_remote_paths:
                    obsolete_set.add(old_rel)
        for old_cp in remote_chunks_map.keys():
            if old_cp and old_cp not in active_remote_paths:
                obsolete_set.add(old_cp)

        obsolete_remote_paths = sorted(obsolete_set)
        if obsolete_remote_paths:
            _emit(0.98, f"Очистка устаревших файлов в облаке ({len(obsolete_remote_paths)})...")
            for old_rel in obsolete_remote_paths:
                _yandex_delete_resource(token, f"{base_prefix}/{old_rel}")
        if partial_meta or last_checkpoint_units > 0:
            _yandex_delete_resource(token, f"{base_prefix}/{YANDEX_DISK_PARTIAL_JSON}")

        elapsed_sec = round(time.monotonic() - t_start, 1)
        _emit(1.0, f"Данные отправлены на Яндекс.Диск за {elapsed_sec} сек.")
        return {
            "remote_folder": norm_folder,
            "remote_zip_path": remote_db_zip,
            "tasks_count": tasks_count,
            "subtasks_count": subtasks_count,
            "attachments_count": attachments_count,
            "uploaded_files": changed_files_count,
            "skipped_files": skipped_files,
            "deleted_files": len(obsolete_remote_paths),
            "uploaded_bytes_label": format_file_size(total_units_bytes + db_zip_size),
            "zip_size_bytes": total_all_bytes,
            "zip_size_label": format_file_size(total_all_bytes),
            "elapsed_sec": elapsed_sec,
        }

    def import_from_yandex_disk(
        self,
        token: str,
        remote_folder: str = YANDEX_DISK_DEFAULT_FOLDER,
        create_safety_backup: bool = True,
        progress_callback: Optional[Callable[[float, str], None]] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> dict[str, Any]:
        """
        Скачивает актуальную копию с Яндекс.Диска и безопасно обновляет локальную БД и attachments/.
        Поддерживает:
          - Быструю инкрементальную загрузку (обычные файлы + автоматическая склейка 8-МБ частей);
          - Обратную совместимость со старым монолитным архивом legal_planner_cloud.zip.
        """
        def _emit(ratio: float, msg: str) -> None:
            if progress_callback is not None:
                progress_callback(max(0.0, min(1.0, ratio)), msg)

        _check_sync_cancel(cancel_event)
        norm_folder = normalize_yandex_disk_folder(remote_folder)
        base_prefix = norm_folder.rstrip("/")

        _emit(0.03, "Чтение метаданных облачной копии на Яндекс.Диске...")
        meta = _yandex_read_json(token, f"{base_prefix}/{YANDEX_DISK_META_JSON}")

        # --- Ветка 1: Быстрая инкрементальная загрузка (incremental_v2, включая чанки) ---
        if meta and meta.get("format") == "incremental_v2":
            remote_att_map: dict[str, dict[str, Any]] = (
                meta.get("attachments") if isinstance(meta.get("attachments"), dict) else {}
            )
            remote_db_zip = f"{base_prefix}/{YANDEX_DISK_DB_ZIP}"

            with tempfile.TemporaryDirectory() as tmp_dir:
                local_db_zip = os.path.join(tmp_dir, YANDEX_DISK_DB_ZIP)
                staged_db = os.path.join(tmp_dir, "restored.db")
                staged_att = os.path.join(tmp_dir, self.ATTACHMENTS_DIRNAME)
                staged_chunks_root = os.path.join(tmp_dir, "_dl_chunks")
                os.makedirs(staged_att, exist_ok=True)
                os.makedirs(staged_chunks_root, exist_ok=True)

                _emit(0.08, "Скачивание базы данных с Яндекс.Диска...")
                try:
                    _yandex_download_remote_file(
                        token, remote_db_zip, local_db_zip, cancel_event=cancel_event
                    )
                except FileNotFoundError:
                    raise ValueError(
                        f"В папке «{norm_folder}» на Яндекс.Диске не найден файл базы ({YANDEX_DISK_DB_ZIP})."
                    )

                with zipfile.ZipFile(local_db_zip, mode="r") as zf:
                    db_members = [
                        m.filename for m in zf.infolist()
                        if not m.is_dir() and m.filename.lower().endswith((".db", ".sqlite", ".sqlite3"))
                    ]
                    if not db_members:
                        raise ValueError("В облачном архиве базы данных отсутствует файл .db.")
                    with zf.open(db_members[0], "r") as sf, open(staged_db, "wb") as df:
                        shutil.copyfileobj(sf, df)

                validate_sqlite_file(staged_db)
                chk_conn = sqlite3.connect(staged_db, timeout=10.0)
                try:
                    tables = {
                        r[0]
                        for r in chk_conn.execute(
                            "SELECT name FROM sqlite_master WHERE type = 'table'"
                        ).fetchall()
                    }
                    if "tasks" not in tables:
                        raise ValueError("Облачная БД не содержит таблицу tasks.")
                    restored_tasks, _restored_trash, restored_subtasks = _count_db_tasks(chk_conn, tables)
                finally:
                    chk_conn.close()

                _emit(0.14, "Сверка локальных вложений с облаком...")
                local_manifest = _build_attachments_manifest(
                    self.attachments_dir, self.base_dir, cancel_event=cancel_event
                )

                dl_units: list[dict[str, Any]] = []
                chunked_assemblies: list[dict[str, Any]] = []
                reused_local = 0
                downloaded_logical_files = 0

                for rel_p, rinfo in sorted(remote_att_map.items()):
                    if not isinstance(rinfo, dict) or not self._is_safe_zip_member(rel_p):
                        continue
                    norm_rel = rel_p.replace("\\", "/").lstrip("./")
                    if not norm_rel.startswith(f"{self.ATTACHMENTS_DIRNAME}/"):
                        continue
                    sub_rel = norm_rel[len(self.ATTACHMENTS_DIRNAME) + 1:]
                    if not sub_rel:
                        continue
                    dst_staged = os.path.normpath(
                        os.path.join(staged_att, *[p for p in sub_rel.split("/") if p])
                    )
                    if (
                        os.path.commonpath([os.path.abspath(staged_att), os.path.abspath(dst_staged)])
                        != os.path.abspath(staged_att)
                    ):
                        continue

                    linfo = local_manifest.get(norm_rel)
                    if (
                        linfo is not None
                        and int(linfo["size"]) == int(rinfo.get("size", -1))
                        and str(linfo["sha256"]) == str(rinfo.get("sha256", ""))
                        and os.path.isfile(linfo["abs_path"])
                    ):
                        os.makedirs(os.path.dirname(dst_staged), exist_ok=True)
                        shutil.copy2(linfo["abs_path"], dst_staged)
                        reused_local += 1
                        continue

                    downloaded_logical_files += 1
                    if rinfo.get("chunked") and isinstance(rinfo.get("chunks"), list) and rinfo["chunks"]:
                        part_local_paths: list[tuple[str, str]] = []
                        for c_idx, ch in enumerate(rinfo["chunks"]):
                            c_remote = str(ch.get("path", "")).replace("\\", "/").lstrip("/")
                            if not c_remote or not self._is_safe_zip_member(c_remote):
                                raise ValueError(f"Некорректный путь части файла в манифесте: {c_remote}")
                            c_local = os.path.join(
                                staged_chunks_root,
                                f"file_{downloaded_logical_files:04d}_part_{c_idx:04d}.bin",
                            )
                            part_local_paths.append((c_local, str(ch.get("sha256", ""))))
                            dl_units.append(
                                {
                                    "key": f"{c_remote}#{downloaded_logical_files}_{c_idx}",
                                    "remote_rel": c_remote,
                                    "dst": c_local,
                                    "size": int(ch.get("size", 0)),
                                }
                            )
                        chunked_assemblies.append(
                            {
                                "dst": dst_staged,
                                "expected_sha256": str(rinfo.get("sha256", "")),
                                "parts": part_local_paths,
                            }
                        )
                    else:
                        dl_units.append(
                            {
                                "key": norm_rel,
                                "remote_rel": norm_rel,
                                "dst": dst_staged,
                                "size": int(rinfo.get("size", 0)),
                            }
                        )

                total_dl_bytes = max(1, sum(max(1, int(u["size"])) for u in dl_units))
                total_dl_units = len(dl_units)
                dl_lock = threading.Lock()
                in_flight_dl: dict[str, int] = {}
                done_dl_bytes = 0
                done_dl_units = 0
                dl_start = time.monotonic()

                def _emit_dl_progress() -> None:
                    with dl_lock:
                        cur_b = done_dl_bytes + sum(in_flight_dl.values())
                        cur_u = done_dl_units
                    elapsed = max(0.25, time.monotonic() - dl_start)
                    speed_str = f"{format_file_size(int(cur_b / elapsed))}/с"
                    frac = max(0.0, min(1.0, cur_b / total_dl_bytes))
                    _emit(
                        0.18 + 0.60 * frac,
                        f"Скачивание ({cur_u}/{total_dl_units}): "
                        f"{format_file_size(cur_b)} / {format_file_size(total_dl_bytes)} • {speed_str}",
                    )

                def _download_unit(unit: dict[str, Any]) -> None:
                    nonlocal done_dl_bytes, done_dl_units
                    _check_sync_cancel(cancel_event)
                    ukey = unit["key"]
                    remote_f = f"{base_prefix}/{unit['remote_rel']}"

                    def _on_c(rec: int, _tot: int) -> None:
                        with dl_lock:
                            in_flight_dl[ukey] = rec
                        _emit_dl_progress()

                    try:
                        n_bytes = _yandex_download_remote_file(
                            token,
                            remote_f,
                            unit["dst"],
                            on_chunk=_on_c,
                            cancel_event=cancel_event,
                        )
                    finally:
                        with dl_lock:
                            in_flight_dl.pop(ukey, None)

                    with dl_lock:
                        done_dl_bytes += max(n_bytes, int(unit["size"]))
                        done_dl_units += 1
                    _emit_dl_progress()

                if dl_units:
                    dl_units.sort(key=lambda u: (-int(u["size"]), u["remote_rel"]))
                    _emit(
                        0.18,
                        f"Скачивание {total_dl_units} частей/файлов (уже актуально локально: {reused_local})...",
                    )
                    dl_pool = concurrent.futures.ThreadPoolExecutor(
                        max_workers=min(YANDEX_DISK_MAX_WORKERS, total_dl_units)
                    )
                    dl_failed = False
                    try:
                        futures = [dl_pool.submit(_download_unit, u) for u in dl_units]
                        for fut in concurrent.futures.as_completed(futures):
                            fut.result()
                    except Exception:
                        dl_failed = True
                        abort_sync_cancel(cancel_event)
                        for f_item in futures:
                            f_item.cancel()
                        dl_pool.shutdown(wait=False, cancel_futures=True)
                        raise
                    finally:
                        if not dl_failed:
                            dl_pool.shutdown(wait=True)

                # Сборка и проверка контрольных сумм крупных файлов из 8-МБ частей
                if chunked_assemblies:
                    _emit(0.80, f"Сборка крупных файлов ({len(chunked_assemblies)})...")
                    for asm in chunked_assemblies:
                        _check_sync_cancel(cancel_event)
                        os.makedirs(os.path.dirname(asm["dst"]), exist_ok=True)
                        full_h = hashlib.sha256()
                        with open(asm["dst"], "wb") as out_f:
                            for part_path, expected_part_sha in asm["parts"]:
                                part_h = hashlib.sha256()
                                with open(part_path, "rb") as pf:
                                    while True:
                                        buf = pf.read(512 * 1024)
                                        if not buf:
                                            break
                                        out_f.write(buf)
                                        part_h.update(buf)
                                        full_h.update(buf)
                                if expected_part_sha and part_h.hexdigest() != expected_part_sha:
                                    raise RuntimeError(
                                        f"Нарушена целостность части файла «{os.path.basename(asm['dst'])}». Повторите загрузку."
                                    )
                        if asm["expected_sha256"] and full_h.hexdigest() != asm["expected_sha256"]:
                            raise RuntimeError(
                                f"Нарушена контрольная сумма собранного файла «{os.path.basename(asm['dst'])}». Повторите загрузку."
                            )

                _check_sync_cancel(cancel_event)
                safety_backup_path: Optional[str] = None
                if create_safety_backup and os.path.isfile(self.db_path):
                    _emit(0.84, "Создание страховочного бэкапа текущей базы ПК...")
                    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    safety_zip = os.path.join(self.backups_dir, f"pre_restore_safety_{stamp}.zip")
                    safety_backup_path = self.create_backup(custom_zip_path=safety_zip)

                _emit(0.90, "Обновление локальных вложений и базы данных...")
                self._mirror_directory_safely(staged_att, self.attachments_dir, self.base_dir)

                self.checkpoint()
                for suffix in ("-wal", "-shm"):
                    stale = self.db_path + suffix
                    if os.path.isfile(stale):
                        try:
                            os.remove(stale)
                        except OSError:
                            pass

                in_conn = sqlite3.connect(staged_db, timeout=15.0)
                dst_conn = sqlite3.connect(self.db_path, timeout=15.0)
                try:
                    in_conn.backup(dst_conn)
                finally:
                    dst_conn.close()
                    in_conn.close()

                self._init_database()
                self.checkpoint()

            _emit(1.0, "Данные успешно загружены с Яндекс.Диска.")
            return {
                "remote_folder": norm_folder,
                "remote_zip_path": remote_db_zip,
                "restored_tasks": restored_tasks,
                "restored_subtasks": restored_subtasks,
                "restored_files": reused_local + downloaded_logical_files,
                "downloaded_files": downloaded_logical_files,
                "reused_files": reused_local,
                "safety_backup_path": safety_backup_path,
                "db_path": self.db_path,
            }

        # --- Ветка 2: Обратная совместимость со старым монолитным legal_planner_cloud.zip ---
        remote_zip_path = f"{base_prefix}/{YANDEX_DISK_CLOUD_ZIP}"
        _emit(0.06, "Запрос ссылки на скачивание архива с Яндекс.Диска...")
        with tempfile.TemporaryDirectory() as tmp_dir:
            downloaded_zip = os.path.join(tmp_dir, YANDEX_DISK_CLOUD_ZIP)
            dl_start = time.monotonic()

            def _on_dl_chunk(received: int, total: int) -> None:
                elapsed = max(0.25, time.monotonic() - dl_start)
                spd = f"{format_file_size(int(received / elapsed))}/с"
                if total > 0:
                    frac = max(0.0, min(1.0, received / total))
                    _emit(
                        0.10 + 0.62 * frac,
                        f"Скачивание: {format_file_size(received)} / {format_file_size(total)} • {spd}",
                    )
                else:
                    _emit(0.45, f"Скачивание: {format_file_size(received)} • {spd}")

            try:
                _yandex_download_remote_file(
                    token,
                    remote_zip_path,
                    downloaded_zip,
                    on_chunk=_on_dl_chunk,
                    cancel_event=cancel_event,
                )
            except FileNotFoundError:
                raise ValueError(
                    f"В папке «{norm_folder}» на Яндекс.Диске ещё нет сохранённой копии."
                )

            _emit(0.75, "Проверка целостности скачанного архива...")
            self.inspect_backup(downloaded_zip)

            _emit(0.82, "Создание страховочного бэкапа и обновление локальной базы...")
            restored = self.restore_from_backup(
                downloaded_zip,
                create_safety_backup=create_safety_backup,
            )

        _emit(1.0, "Данные успешно загружены с Яндекс.Диска.")
        restored["remote_folder"] = norm_folder
        restored["remote_zip_path"] = remote_zip_path
        return restored
