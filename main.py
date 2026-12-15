# -*- coding: utf-8 -*-
"""
Графический интерфейс приложения «Юридический планер / Задачник юрисконсульта».
Стек: CustomTkinter + стилизованный ttk.Treeview + стандартная библиотека Python.
"""

from __future__ import annotations

import base64
import calendar
import io
import math
import os
import queue
import random
import subprocess
import sys
import tempfile
import textwrap
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from datetime import date, datetime, timedelta
from tkinter import filedialog, font as tkfont, messagebox, ttk
from typing import Any, Callable, Optional

import customtkinter as ctk

try:
    from PIL import Image as _PILImage, ImageDraw as _PILImageDraw, ImageGrab as _PILImageGrab
except ImportError:
    _PILImage = None
    _PILImageDraw = None
    _PILImageGrab = None

from database import (
    APP_ICON_FILENAME,
    APP_VERSION,
    CATEGORIES,
    DATE_FORMAT_RU,
    DEVELOPER_COPYRIGHT,
    DIRECTORY_BADGE_COLOR_MAP,
    DIRECTORY_BADGE_COLORS,
    GUIDE_FILENAME,
    HIGHLIGHT_COLORS,
    PRIORITIES,
    PRIORITY_PROCEDURAL,
    PRIORITY_WEIGHTS,
    STATUS_APPROVAL,
    STATUS_COMPLETED,
    STATUS_IN_PROGRESS,
    STATUSES,
    YANDEX_DISK_DEFAULT_FOLDER,
    DatabaseManager,
    SyncCancelledError,
    abort_sync_cancel,
    add_business_days_ru,
    is_ru_non_working_day,
    format_file_size,
    get_base_dir,
    get_default_db_path,
    get_resource_path,
    inspect_planner_folder,
    list_available_drives,
    list_cloud_folders,
    load_configured_db_path,
    load_sync_target_dir,
    load_yandex_disk_config,
    normalize_yandex_disk_folder,
    parse_date_to_iso,
    parse_rich_text,
    save_configured_db_path,
    save_sync_target_dir,
    save_yandex_disk_config,
    serialize_rich_runs,
    strip_rich_markup,
    validate_sqlite_file,
    yandex_disk_inspect_folder,
)


# =============================================================================
# Константы локализации и палитры оформления (Темная / Светлая темы)
# =============================================================================

RUSSIAN_MONTHS: tuple[str, ...] = (
    "",
    "Январь",
    "Февраль",
    "Март",
    "Апрель",
    "Май",
    "Июнь",
    "Июль",
    "Август",
    "Сентябрь",
    "Октябрь",
    "Ноябрь",
    "Декабрь",
)

RUSSIAN_MONTHS_GENITIVE: tuple[str, ...] = (
    "",
    "января",
    "февраля",
    "марта",
    "апреля",
    "мая",
    "июня",
    "июля",
    "августа",
    "сентября",
    "октября",
    "ноября",
    "декабря",
)

RUSSIAN_WEEKDAYS: tuple[str, ...] = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")

# Явные кортежи цветов (Светлая, Темная) для панелей, вкладок и прокручиваемых областей
# (устраняют баг CustomTkinter с зависанием темного фона у CTkLabel при смене темы).
APP_BG: tuple[str, str] = ("#e6edf6", "#0b1018")
SURFACE_BG: tuple[str, str] = ("#f8fafd", "#131a26")
SURFACE_BORDER: tuple[str, str] = ("#c5d3e6", "#253247")
SCROLL_BG: tuple[str, str] = ("#ecf1f8", "#0e141f")
INPUT_BG: tuple[str, str] = ("#ffffff", "#0f1520")
INPUT_BORDER: tuple[str, str] = ("#b2c3d9", "#2f3f59")
DIVIDER_BG: tuple[str, str] = ("#d0dceb", "#222e42")
LABEL_TEXT_COLOR: tuple[str, str] = ("#0f172a", "#e6edf3")

THEME_PALETTES: dict[str, dict[str, str]] = {
    "Dark": {
        "app_bg": "#0b1018",
        "surface_bg": "#131a26",
        "surface_border": "#253247",
        "divider_bg": "#222e42",
        "status_bg": "#0f1520",
        "input_bg": "#0f1520",
        "input_border": "#2f3f59",
        "tree_bg": "#121925",
        "tree_fg": "#e6edf3",
        "tree_field_bg": "#121925",
        "tree_sel_bg": "#1e3a63",
        "tree_sel_fg": "#f8fafc",
        "tree_head_bg": "#192334",
        "tree_head_fg": "#cbd5e1",
        "tree_head_active": "#24324a",
        "row_overdue_bg": "#38141c",
        "row_overdue_fg": "#fecdd3",
        "row_burning_bg": "#36260d",
        "row_burning_fg": "#fde68a",
        "row_done_bg": "#101620",
        "row_done_fg": "#72829b",
        "row_alt_bg": "#162030",
        "card_bg": "#161f2e",
        "card_hover_bg": "#1d293c",
        "card_border": "#27354b",
        "card_hover_border": "#3b4f6e",
        "card_active_border": "#60a5fa",
        "card_active_bg": "#1a2b44",
        "muted_text": "#93a3ba",
        "scroll_bg": "#0e141f",
        "label_fg": "#e6edf3",
        "log_bg": "#182233",
        "item_bg": "#182233",
        "item_border": "#2c3d57",
        "comment_bg": "#282115",
        "comment_border": "#b45309",
        "comment_title": "#fbbf24",
        "comment_fg": "#fef3c7",
        "tab_seg_bg": "#0d131d",
        "tab_sel_bg": "#23467a",
        "tab_sel_hover": "#2c5694",
        "tab_unsel_bg": "#172132",
        "tab_unsel_hover": "#213047",
        "tab_text": "#f1f5f9",
        "opt_fg": "#172132",
        "opt_btn": "#23324a",
        "opt_btn_hover": "#2f4260",
        "opt_text": "#e6edf3",
        "opt_border": "#2f3f59",
        "opt_dropdown_fg": "#182233",
        "opt_dropdown_hover": "#23467a",
        "opt_dropdown_text": "#f8fafc",
        "menu_bg": "#182233",
        "menu_fg": "#e6edf3",
        "menu_active_bg": "#23467a",
        "menu_active_fg": "#ffffff",
    },
    "Light": {
        "app_bg": "#e6edf6",
        "surface_bg": "#f8fafd",
        "surface_border": "#c5d3e6",
        "divider_bg": "#d0dceb",
        "status_bg": "#dde6f3",
        "input_bg": "#ffffff",
        "input_border": "#b2c3d9",
        "tree_bg": "#ffffff",
        "tree_fg": "#0f172a",
        "tree_field_bg": "#ffffff",
        "tree_sel_bg": "#d5e6fc",
        "tree_sel_fg": "#0f295c",
        "tree_head_bg": "#eaf0f8",
        "tree_head_fg": "#1e293b",
        "tree_head_active": "#dbe6f5",
        "row_overdue_bg": "#fde2e2",
        "row_overdue_fg": "#991b1b",
        "row_burning_bg": "#fef3c7",
        "row_burning_fg": "#92400e",
        "row_done_bg": "#f6f8fb",
        "row_done_fg": "#8494aa",
        "row_alt_bg": "#f3f7fc",
        "card_bg": "#f8fafd",
        "card_hover_bg": "#eef4fc",
        "card_border": "#c5d3e6",
        "card_hover_border": "#89a5ca",
        "card_active_border": "#2563eb",
        "card_active_bg": "#e4effd",
        "muted_text": "#475569",
        "scroll_bg": "#ecf1f8",
        "label_fg": "#0f172a",
        "log_bg": "#ffffff",
        "item_bg": "#ffffff",
        "item_border": "#c5d3e6",
        "comment_bg": "#fbf5e6",
        "comment_border": "#e0b354",
        "comment_title": "#9a5b0c",
        "comment_fg": "#78350f",
        "tab_seg_bg": "#d8e3f2",
        "tab_sel_bg": "#bfd7fb",
        "tab_sel_hover": "#accaf8",
        "tab_unsel_bg": "#eef3fa",
        "tab_unsel_hover": "#e1ebf8",
        "tab_text": "#0f295c",
        "opt_fg": "#ffffff",
        "opt_btn": "#e4edf8",
        "opt_btn_hover": "#cfe0f6",
        "opt_text": "#0f172a",
        "opt_border": "#b2c3d9",
        "opt_dropdown_fg": "#ffffff",
        "opt_dropdown_hover": "#e8f1fc",
        "opt_dropdown_text": "#0f172a",
        "menu_bg": "#ffffff",
        "menu_fg": "#0f172a",
        "menu_active_bg": "#d5e6fc",
        "menu_active_fg": "#0f295c",
    },
}


# 8 спокойных, реально различимых нейтрально-пастельных оттенков карточек реестра
# Формат элемента: (фон_карточки, цвет_рамки). Соседние оттенки подобраны для максимального контраста.
TASK_CARD_PASTEL_PALETTES: dict[str, tuple[tuple[str, str], ...]] = {
    "Light": (
        ("#e8f1fc", "#9ebce4"),  # 1. Небесно-голубой
        ("#f8f0e2", "#dcc39b"),  # 2. Тёплый песочный
        ("#e7f5ed", "#9ecfb6"),  # 3. Мятно-шалфейный
        ("#f1ebfa", "#c3afe2"),  # 4. Пыльно-лавандовый
        ("#faeee6", "#e3ba9f"),  # 5. Персиково-кремовый
        ("#e5f4f6", "#9acbd2"),  # 6. Бирюзово-дымчатый
        ("#f1f5e5", "#c2ce9b"),  # 7. Оливково-льняной
        ("#f8ebf0", "#ddb0c2"),  # 8. Пудрово-розовый
    ),
    "Dark": (
        ("#172438", "#304a6e"),  # 1. Глубокий небесно-синий
        ("#2b2318", "#55442e"),  # 2. Тёплый песочно-графитовый
        ("#162923", "#2d5246"),  # 3. Глубокий шалфейный
        ("#241d36", "#473a66"),  # 4. Приглушённо-лавандовый
        ("#2e201b", "#5a3e35"),  # 5. Мягкий терракотово-кофейный
        ("#15282f", "#2b505d"),  # 6. Глубокий петрольно-бирюзовый
        ("#23281a", "#454f33"),  # 7. Оливково-сланцевый
        ("#2c1c26", "#57364a"),  # 8. Дымчато-сливовый
    ),
}

# =============================================================================
# Система тем оформления (20 тем) и высокопроизводительный движок эффектов (v4.9)
# =============================================================================

FESTIVE_CARD_PASTEL_PALETTES: dict[str, tuple[tuple[str, str], ...]] = {
    "new_year_dark": (
        ("#122c4a", "#356ba3"),  # Морозный сапфир
        ("#0f2f27", "#2b6e5a"),  # Хвойный изумруд
        ("#332815", "#755c2e"),  # Золото шампанского
        ("#351925", "#783852"),  # Зимняя клюква
        ("#0f2e3b", "#2a6c87"),  # Ледяная бирюза
        ("#221e42", "#4f4691"),  # Северное сияние
        ("#332219", "#734d38"),  # Имбирный пряник
        ("#1a2b42", "#3f628f"),  # Серебристый иней
    ),
    "new_year_light": (
        ("#d8eefc", "#6db0e8"),  # Морозно-голубой
        ("#ddf4ea", "#71c4a2"),  # Хвойно-мятный
        ("#fdf2d6", "#dfb965"),  # Тёплое шампанское
        ("#fde3eb", "#e08fa6"),  # Клюквенный иней
        ("#daf4fa", "#6ec0d6"),  # Ледяная бирюза
        ("#eae7fd", "#a298e6"),  # Северное сияние
        ("#fcebe0", "#dea97e"),  # Имбирный крем
        ("#e2eefb", "#8fb3dc"),  # Серебристый снег
    ),
    "feb23_dark": (
        ("#1c2e1d", "#48704c"),  # Хвойный хаки
        ("#2e2816", "#706034"),  # Золотая латунь
        ("#17283b", "#395e8a"),  # Офицерский флотский
        ("#331b1d", "#7a3b42"),  # Гвардейский бордовый
        ("#1f2e25", "#4c6e5c"),  # Стальной оливковый
        ("#302519", "#705638"),  # Бронзовый щит
        ("#192c30", "#3c6873"),  # Морской сланец
        ("#282c1b", "#5d663c"),  # Парадный оливковый
    ),
    "feb23_light": (
        ("#e2f0df", "#86b580"),  # Светлый оливковый
        ("#f7eed6", "#d4b76e"),  # Тёплая латунь
        ("#dfecfa", "#84addb"),  # Парадный флотский
        ("#f9e3e2", "#d99490"),  # Мягкий гвардейский
        ("#e3f0eb", "#88b8a6"),  # Шалфейно-стальной
        ("#f5eade", "#cca982"),  # Песочная бронза
        ("#e0eef2", "#83b2bf"),  # Светлый морской
        ("#ebf1dc", "#a8b87f"),  # Льняной хаки
    ),
    "march8_dark": (
        ("#381b2f", "#823f6d"),  # Весенняя роза
        ("#2a2042", "#624b99"),  # Сиреневый букет
        ("#173327", "#36755b"),  # Первая зелень
        ("#38241d", "#805140"),  # Персиковый тюльпан
        ("#332816", "#785d2e"),  # Золотая мимоза
        ("#331d38", "#754482"),  # Орхидея
        ("#162f38", "#346c80"),  # Весеннее небо
        ("#361d27", "#7d415a"),  # Пионовый бархат
    ),
    "march8_light": (
        ("#fde3f0", "#e38fb9"),  # Нежная роза
        ("#efe5fd", "#ba9ce8"),  # Весенняя сирень
        ("#e1f6ea", "#82c9a3"),  # Молодая зелень
        ("#fdebe0", "#e5a885"),  # Персиковый тюльпан
        ("#fdf3d4", "#dfc166"),  # Мимоза
        ("#f8e4fc", "#d493de"),  # Светлая орхидея
        ("#e1f3fa", "#82bed9"),  # Голубой подснежник
        ("#fce2ec", "#df8eab"),  # Розовый пион
    ),
    "may9_dark": (
        ("#381a1c", "#85383f"),  # Знамя Победы
        ("#382614", "#85592b"),  # Георгиевский янтарь
        ("#302a18", "#736236"),  # Золото медали
        ("#222730", "#4f5c70"),  # Парадный графит
        ("#362019", "#7a4837"),  # Огонь салюта
        ("#1e2e24", "#466b54"),  # Лавровый венок
        ("#331f27", "#754558"),  # Гвоздика
        ("#2c251d", "#665643"),  # Тёплая бронза
    ),
    "may9_light": (
        ("#fce5df", "#df9282"),  # Красная гвоздика
        ("#fcecd6", "#e0b06e"),  # Георгиевский янтарь
        ("#faf0d4", "#d9bc6a"),  # Светлое золото
        ("#eaedf2", "#a2b0c2"),  # Парадный перламутр
        ("#fae3d8", "#dc9e7e"),  # Искра салюта
        ("#e4f2e7", "#8bbb96"),  # Лавровый лист
        ("#f9e2ea", "#d98fa7"),  # Мягкий рубин
        ("#f3ebde", "#c7b394"),  # Тёплый пергамент
    ),
    "june12_dark": (
        ("#152c4d", "#3768ad"),  # Российский сапфир
        ("#361a24", "#7d3952"),  # Рубиновый акцент
        ("#1c2e47", "#446c9e"),  # Жемчужный индиго
        ("#15303b", "#327087"),  # Небесный простор
        ("#272045", "#5c4c9e"),  # Державный аметист
        ("#183029", "#37705f"),  # Лесной изумруд
        ("#332718", "#755a34"),  # Золотой герб
        ("#1d2b42", "#476594"),  # Вечерняя лазурь
    ),
    "june12_light": (
        ("#dfecfc", "#7eabeb"),  # Небесный сапфир
        ("#fce3ea", "#e28ba1"),  # Рубиновый акцент
        ("#e6eefb", "#96b1db"),  # Жемчужный белый
        ("#ddf2f8", "#78bdd4"),  # Чистая лазурь
        ("#eae4fd", "#ab9ce8"),  # Мягкий индиго
        ("#dff4ea", "#7ec4a3"),  # Берёзовый изумруд
        ("#fbf0d6", "#dcba6c"),  # Золотой акцент
        ("#e3ecfa", "#8faad6"),  # Летнее небо
    ),
    "autumn_dark": (
        ("#382313", "#8c542b"),  # Медный клён
        ("#362a14", "#82642a"),  # Золотая берёза
        ("#381b19", "#873e38"),  # Багряная рябина
        ("#2b2615", "#695b2f"),  # Оливковый мох
        ("#33211b", "#7a4c3d"),  # Тёплая корица
        ("#2e1e26", "#6e4459"),  # Осенняя слива
        ("#242919", "#546138"),  # Хвойный янтарь
        ("#34241a", "#7d553c"),  # Жареный каштан
    ),
    "autumn_light": (
        ("#fcead8", "#e0a26c"),  # Медный клён
        ("#fcf2d4", "#dec066"),  # Золотая берёза
        ("#fbe3de", "#df8f82"),  # Багряная рябина
        ("#f2f2da", "#c2c278"),  # Осенний мох
        ("#f9e8df", "#d9a286"),  # Тёплая корица
        ("#f6e4ec", "#d494b0"),  # Осенняя слива
        ("#ecf2de", "#a8be7a"),  # Шалфейный лист
        ("#f7ebe0", "#d4ae8a"),  # Светлый каштан
    ),
    "lawyer_day_dark": (
        ("#1e2445", "#4c59a3"),  # Королевский индиго
        ("#362b15", "#80642d"),  # Золото Фемиды
        ("#331e28", "#78425b"),  # Мантийный бордо
        ("#172d38", "#376b85"),  # Классический сапфир
        ("#292242", "#615199"),  # Академический аметист
        ("#1a2e27", "#3f705e"),  # Сукно стола
        ("#33261a", "#785939"),  # Красное дерево
        ("#202940", "#4b6194"),  # Архивный сланец
    ),
    "lawyer_day_light": (
        ("#e6eafd", "#8f9ee8"),  # Королевский индиго
        ("#fbf0d4", "#dcb966"),  # Золото Фемиды
        ("#f8e4ec", "#db8fad"),  # Мантийный бордо
        ("#e0f1f8", "#7eb7d4"),  # Классический сапфир
        ("#ede6fc", "#b29ce6"),  # Академический лавандовый
        ("#e2f3ea", "#82bfa1"),  # Библиотечное сукно
        ("#f7eadc", "#d4ac80"),  # Пергамент кодекса
        ("#e7edf8", "#98acd1"),  # Архивный жемчуг
    ),
    "constitution_dark": (
        ("#162847", "#3c69b5"),  # Державный синий
        ("#362914", "#85642b"),  # Гербовое золото
        ("#361922", "#82384e"),  # Рубиновый бархат
        ("#1d2b40", "#4b6d9e"),  # Жемчужный гранит
        ("#252142", "#594f9c"),  # Царский индиго
        ("#192e29", "#3b7063"),  # Малахитовый зал
        ("#332419", "#7a5438"),  # Бронзовая печать
        ("#1b273b", "#43608f"),  # Свод законов
    ),
    "constitution_light": (
        ("#e1ecfc", "#82aee8"),  # Державный синий
        ("#fcf2d6", "#dfc068"),  # Гербовое золото
        ("#fce4ea", "#e08ea2"),  # Рубиновый шёлк
        ("#e9effa", "#9cb4db"),  # Мраморный белый
        ("#ebe6fd", "#aba0e8"),  # Мягкий индиго
        ("#e2f3ec", "#82c2a8"),  # Светлый малахит
        ("#f8ebde", "#d6ae86"),  # Тёплая бронза
        ("#e5edf8", "#95afd6"),  # Архивная синь
    ),
    "official_dark": (
        ("#132e26", "#2f7560"),  # Ведомственный изумруд
        ("#332815", "#7d612d"),  # Золотой герб
        ("#331b21", "#7a3b4b"),  # Классический бордо
        ("#18293b", "#3c628a"),  # Кабинетный сапфир
        ("#1f2e20", "#4c704f"),  # Сукно заседаний
        ("#2e241b", "#6e563f"),  # Полированный орех
        ("#24223b", "#55508c"),  # Глубокий графит-индиго
        ("#1a2b2b", "#3e6969"),  # Строгий малахит
    ),
    "official_light": (
        ("#dff2eb", "#7ec0a8"),  # Ведомственный шалфей
        ("#fbf1d6", "#dbb968"),  # Светлое золото
        ("#f8e4e9", "#d98fa2"),  # Благородный бордо
        ("#e2eef9", "#86b0d9"),  # Кабинетный сапфир
        ("#e7f2e5", "#94bf8d"),  # Суконная зелень
        ("#f5ece2", "#cca986"),  # Тёплый орех
        ("#ebeaf8", "#a2a0db"),  # Архивный индиго
        ("#e1f1f1", "#82baba"),  # Светлый малахит
    ),
}

THEME_REGISTRY: dict[str, dict[str, Any]] = {}
THEME_ALIASES: dict[str, str] = {
    "new_year": "new_year_dark",
    "feb23": "feb23_dark",
    "march8": "march8_light",
    "may9": "may9_dark",
    "june12": "june12_light",
    "autumn": "autumn_dark",
    "autumn_gold": "autumn_dark",
    "lawyer_day": "lawyer_day_dark",
    "constitution": "constitution_dark",
    "constitution_dec12": "constitution_dark",
    "official": "official_dark",
    "corporate_custom": "official_dark",
}

# Реестр праздничных движков: effect_key -> (init_fn, build_scene_fn, step_scene_fn)
# Использует пул постоянных объектов Canvas (canvas.move / itemconfigure) — ZERO delete("all") на тиках!
FESTIVE_EFFECT_RENDERERS: dict[
    str,
    tuple[
        Callable[..., dict[str, Any]],
        Callable[..., None],
        Callable[..., None],
    ],
] = {}


def clamp_festive_density(val: Any, default: int = 100) -> int:
    """Нормализует плотность частиц праздничных эффектов в диапазон 20..150%."""
    try:
        iv = int(round(float(val)))
    except (TypeError, ValueError):
        return default
    return max(20, min(150, iv))


def register_theme(key: str, spec: dict[str, Any]) -> None:
    """Регистрирует тему оформления (базовую или праздничную) в THEME_REGISTRY."""
    clean_key = (key or "").strip().lower()
    if not clean_key:
        raise ValueError("Ключ темы не может быть пустым.")
    base_mode = "Light" if str(spec.get("base_mode", "Dark")).strip().lower() == "light" else "Dark"
    entry = dict(spec)
    entry["key"] = clean_key
    entry["base_mode"] = base_mode
    entry.setdefault("category", "festive")
    entry.setdefault("name", clean_key)
    entry.setdefault("short_label", entry["name"])
    entry.setdefault("description", "")
    entry.setdefault("icon_kind", "sparkles")
    entry.setdefault("icon_tone", "teal")
    entry.setdefault("palette_overrides", {})
    entry.setdefault("festive_effect", None)
    entry.setdefault("festive_banner_height", 38)
    entry.setdefault("season_label", "")
    entry.setdefault("version_suffix", "")
    entry.setdefault("holiday_group", "")
    entry.setdefault("holiday_title", entry["name"])
    entry.setdefault("pill_colors", None)
    entry.setdefault("btn_theme_colors", None)
    entry.setdefault("header_accent", None)
    THEME_REGISTRY[clean_key] = entry


def register_festive_effect(
    effect_key: str,
    init_fn: Callable[..., dict[str, Any]],
    build_fn: Callable[..., None],
    step_fn: Callable[..., None],
) -> None:
    """Регистрирует высокопроизводительный движок праздничного оформления."""
    clean = (effect_key or "").strip().lower()
    if not clean:
        raise ValueError("Ключ праздничного эффекта не может быть пустым.")
    FESTIVE_EFFECT_RENDERERS[clean] = (init_fn, build_fn, step_fn)


def resolve_theme_key(raw_key: Optional[str]) -> str:
    """Нормализует сохранённый ключ темы (полная совместимость с 'Dark'/'Light'/'new_year')."""
    cleaned = (raw_key or "").strip().lower()
    if cleaned in THEME_ALIASES:
        cleaned = THEME_ALIASES[cleaned]
    if cleaned in THEME_REGISTRY:
        return cleaned
    if cleaned == "light":
        return "light"
    return "dark"


def get_theme_spec(theme_key: str) -> dict[str, Any]:
    """Возвращает описание темы из THEME_REGISTRY по ключу."""
    return THEME_REGISTRY[resolve_theme_key(theme_key)]


def get_effective_palette(theme_key: str) -> dict[str, str]:
    """Возвращает итоговую цветовую палитру интерфейса с учётом переопределений темы."""
    spec = get_theme_spec(theme_key)
    base_pal = dict(THEME_PALETTES[spec["base_mode"]])
    overrides = spec.get("palette_overrides") or {}
    if overrides:
        base_pal.update(overrides)
    return base_pal


def get_effective_card_pastel_palette(theme_key: str) -> tuple[tuple[str, str], ...]:
    """Возвращает 8-цветную пастельную палитру карточек задач для активной темы."""
    spec = get_theme_spec(theme_key)
    custom = spec.get("card_pastel_palette")
    if custom:
        return custom
    return TASK_CARD_PASTEL_PALETTES[spec["base_mode"]]


def list_registered_themes(category: Optional[str] = None) -> list[dict[str, Any]]:
    """Возвращает список зарегистрированных тем (всех или только 'base' / 'festive')."""
    items = list(THEME_REGISTRY.values())
    if category is not None:
        return [it for it in items if it.get("category") == category]
    return items


def list_festive_holiday_groups() -> list[dict[str, Any]]:
    """Группирует праздничные темы по праздникам с парами Тёмная / Светлая."""
    groups: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    for spec in list_registered_themes(category="festive"):
        gid = str(spec.get("holiday_group") or spec["key"])
        if gid not in by_id:
            grp: dict[str, Any] = {
                "group_id": gid,
                "title": spec.get("holiday_title") or spec["name"],
                "season_label": spec.get("season_label") or "",
                "description": spec.get("description") or "",
                "icon_kind": spec.get("icon_kind") or "sparkles",
                "icon_tone": spec.get("icon_tone") or "teal",
                "dark": None,
                "light": None,
            }
            by_id[gid] = grp
            groups.append(grp)
        if spec["base_mode"] == "Light":
            by_id[gid]["light"] = spec
        else:
            by_id[gid]["dark"] = spec
    return groups


def detect_holiday_theme_for_date(today: Optional[date] = None) -> Optional[dict[str, str]]:
    """
    Определяет подходящую праздничную/сезонную тему по календарной дате запуска.
    Возвращает словарь с group_id, dark_key, light_key, title, banner_text, icon_kind, icon_tone, dismiss_id
    или None, если текущая дата не попадает ни в одно праздничное окно.
    """
    d = today if today is not None else date.today()
    m, day, y = d.month, d.day, d.year

    # Новый год (15 декабря — 14 января): сезон относится к наступающему/текущему Новому году
    if (m == 12 and day >= 15) or (m == 1 and day <= 14):
        ny_year = (y + 1) if m == 12 else y
        greeting = (
            f"Скоро Новый {ny_year} год! Включить новогоднее оформление со снегом и гирляндами?"
            if m == 12
            else f"С Новым {ny_year} годом! Включить новогоднее оформление со снегом и гирляндами?"
        )
        return {
            "group_id": "new_year",
            "dark_key": "new_year_dark",
            "light_key": "new_year_light",
            "title": "Новый год",
            "banner_text": greeting,
            "icon_kind": "snowflake",
            "icon_tone": "teal",
            "dismiss_id": f"{ny_year}:new_year",
        }
    if m == 2 and 21 <= day <= 24:
        return {
            "group_id": "feb23",
            "dark_key": "feb23_dark",
            "light_key": "feb23_light",
            "title": "День защитника Отечества",
            "banner_text": "День защитника Отечества (23 февраля)! Включить праздничную тему?",
            "icon_kind": "star",
            "icon_tone": "olive",
            "dismiss_id": f"{y}:feb23",
        }
    if m == 3 and 6 <= day <= 9:
        return {
            "group_id": "march8",
            "dark_key": "march8_dark",
            "light_key": "march8_light",
            "title": "8 Марта",
            "banner_text": "С 8 Марта! Включить весеннее оформление с цветочными гирляндами и лепестками?",
            "icon_kind": "flower",
            "icon_tone": "red",
            "dismiss_id": f"{y}:march8",
        }
    if m == 5 and 7 <= day <= 10:
        return {
            "group_id": "may9",
            "dark_key": "may9_dark",
            "light_key": "may9_light",
            "title": "День Победы",
            "banner_text": "С Днём Победы (9 Мая)! Включить торжественное оформление с георгиевскими лентами?",
            "icon_kind": "star",
            "icon_tone": "amber",
            "dismiss_id": f"{y}:may9",
        }
    if m == 6 and 10 <= day <= 13:
        return {
            "group_id": "june12",
            "dark_key": "june12_dark",
            "light_key": "june12_light",
            "title": "День России",
            "banner_text": "С Днём России (12 июня)! Включить праздничную триколор-тему?",
            "icon_kind": "flag",
            "icon_tone": "blue",
            "dismiss_id": f"{y}:june12",
        }
    if (m == 9 and day >= 15) or m == 10 or (m == 11 and day <= 15):
        return {
            "group_id": "autumn",
            "dark_key": "autumn_dark",
            "light_key": "autumn_light",
            "title": "Золотая осень",
            "banner_text": "Золотая осень! Включить тёплую осеннюю тему с плавным листопадом?",
            "icon_kind": "leaf",
            "icon_tone": "peach",
            "dismiss_id": f"{y}:autumn",
        }
    if m == 12 and 1 <= day <= 4:
        return {
            "group_id": "lawyer_day",
            "dark_key": "lawyer_day_dark",
            "light_key": "lawyer_day_light",
            "title": "День юриста",
            "banner_text": "С профессиональным праздником — Днём юриста (3 декабря)! Включить торжественную тему?",
            "icon_kind": "scales",
            "icon_tone": "indigo",
            "dismiss_id": f"{y}:lawyer_day",
        }
    if m == 12 and 11 <= day <= 13:
        return {
            "group_id": "constitution",
            "dark_key": "constitution_dark",
            "light_key": "constitution_light",
            "title": "День Конституции РФ",
            "banner_text": "С Днём Конституции РФ (12 декабря)! Включить торжественное оформление?",
            "icon_kind": "constitution",
            "icon_tone": "blue",
            "dismiss_id": f"{y}:constitution",
        }
    return None


# -----------------------------------------------------------------------------
# Высокопроизводительный движок Canvas (Persistent Items — ZERO delete("all") на тиках)
# -----------------------------------------------------------------------------

def _star5_polygon(cx: float, cy: float, r_outer: float, r_inner: float, rot_deg: float = -90.0) -> list[float]:
    pts: list[float] = []
    for i in range(10):
        ang = math.radians(rot_deg + i * 36.0)
        rr = r_outer if (i % 2 == 0) else r_inner
        pts.extend([cx + math.cos(ang) * rr, cy + math.sin(ang) * rr])
    return pts


def _diamond4_polygon(cx: float, cy: float, r: float) -> list[float]:
    return [
        cx, cy - r,
        cx + r * 0.34, cy - r * 0.34,
        cx + r, cy,
        cx + r * 0.34, cy + r * 0.34,
        cx, cy + r,
        cx - r * 0.34, cy + r * 0.34,
        cx - r, cy,
        cx - r * 0.34, cy - r * 0.34,
    ]


def _leaf_polygon(cx: float, cy: float, r: float, rot_deg: float) -> list[float]:
    raw = (
        (0.0, -1.15), (0.42, -0.45), (0.95, -0.25), (0.55, 0.25),
        (0.62, 0.85), (0.0, 0.58), (-0.62, 0.85), (-0.55, 0.25),
        (-0.95, -0.25), (-0.42, -0.45),
    )
    rad = math.radians(rot_deg)
    cs, sn = math.cos(rad), math.sin(rad)
    pts: list[float] = []
    for px, py in raw:
        pts.extend([cx + (px * cs - py * sn) * r, cy + (px * sn + py * cs) * r])
    return pts


def _build_persistent_perimeter_garland(
    canvas: tk.Canvas,
    w: int,
    h: int,
    wire_color: str,
    sprig_color: str,
    bulb_palette: tuple[tuple[str, str, str], ...],
    include_sides: bool = True,
) -> list[dict[str, Any]]:
    """
    Создаёт статический провод гирлянды (верх + боковые края окна) и пул постоянных
    элементов-лампочек, которые в дальнейшем только мягко меняют цвет (itemconfigure) без пересоздания.
    """
    is_full = h >= 140
    top_sag_max = 15.0 if is_full else min(15.0, h * 0.40)
    span = 132.0 if is_full else 108.0
    n_spans = max(3, int(math.ceil(w / span)))
    real_span = w / n_spans

    wire_pts: list[float] = []
    bulb_coords: list[tuple[float, float, float, float]] = []
    for s_idx in range(n_spans):
        x0 = s_idx * real_span
        for sub in range(7):
            frac = sub / 6.0
            if s_idx > 0 and sub == 0:
                continue
            bx = x0 + real_span * frac
            by = 3.0 + math.sin(frac * math.pi) * top_sag_max
            wire_pts.extend([bx, by])
            if sub in (1, 3, 5):
                bulb_coords.append((bx, by, 0.0, 5.2))

    if len(wire_pts) >= 4:
        canvas.create_line(wire_pts, fill=wire_color, width=2.2, smooth=True)
        for b_idx, (bx, by, _ox, _oy) in enumerate(bulb_coords):
            dx = 4.5 if (b_idx % 2 == 0) else -4.5
            canvas.create_line(bx - dx, by - 2.0, bx + dx, by + 1.8, fill=sprig_color, width=1.4)

    if include_sides and is_full:
        side_span = 148.0
        n_v = max(2, int(math.ceil((h - 40) / side_span)))
        real_v = (h - 28.0) / n_v
        for side_sign, edge_x in ((1.0, 3.0), (-1.0, float(w - 3))):
            s_pts: list[float] = []
            for v_idx in range(n_v):
                y0 = 14.0 + v_idx * real_v
                for sub in range(5):
                    frac = sub / 4.0
                    if v_idx > 0 and sub == 0:
                        continue
                    sy = y0 + real_v * frac
                    sx = edge_x + side_sign * math.sin(frac * math.pi) * 9.0
                    s_pts.extend([sx, sy])
                    if sub == 2:
                        bulb_coords.append((sx, sy, side_sign * 4.8, 0.0))
            if len(s_pts) >= 4:
                canvas.create_line(s_pts, fill=wire_color, width=1.9, smooth=True)

    bulb_items: list[dict[str, Any]] = []
    for idx, (bx, by, ox, oy) in enumerate(bulb_coords):
        main_col, dim_col, core_col = bulb_palette[idx % len(bulb_palette)]
        cx, cy = bx + ox, by + oy
        canvas.create_rectangle(bx - 1.5, by - 1.2, bx + 1.5, by + 1.8, fill=wire_color, outline="")
        halo_id = canvas.create_oval(cx - 6.6, cy - 6.6, cx + 6.6, cy + 6.6, fill="", outline=dim_col, width=1.2)
        body_id = canvas.create_oval(cx - 3.4, cy - 3.4, cx + 3.4, cy + 3.4, fill=main_col, outline=core_col, width=0.9)
        bulb_items.append(
            {
                "idx": idx,
                "halo_id": halo_id,
                "body_id": body_id,
                "main": main_col,
                "dim": dim_col,
                "core": core_col,
                "last_state": -1,
            }
        )
    return bulb_items


def _step_persistent_bulbs(canvas: tk.Canvas, bulbs: list[dict[str, Any]], tick: int) -> None:
    """Мягкое мерцание гирлянды (обновляет только изменившиеся лампочки, без пересоздания)."""
    if tick > 0 and (tick % 3) != 0:
        return
    for b in bulbs:
        pulse = 0.5 + 0.5 * math.sin(tick * 0.24 + b["idx"] * 0.85)
        st = 2 if pulse > 0.66 else (1 if pulse > 0.30 else 0)
        if st == b["last_state"]:
            continue
        b["last_state"] = st
        if st == 2:
            canvas.itemconfigure(b["body_id"], fill=b["main"], outline=b["core"])
            canvas.itemconfigure(b["halo_id"], outline=b["main"])
        elif st == 1:
            canvas.itemconfigure(b["body_id"], fill=b["main"], outline="")
            canvas.itemconfigure(b["halo_id"], outline=b["dim"])
        else:
            canvas.itemconfigure(b["body_id"], fill=b["dim"], outline="")
            canvas.itemconfigure(b["halo_id"], outline="")


def _step_persistent_particles(
    canvas: tk.Canvas,
    w: int,
    h: int,
    particles: list[dict[str, Any]],
    tick: int,
    direction: int = 1,
) -> None:
    """Двигает постоянные Canvas-частицы через быстрый canvas.move() без аллокации и delete."""
    if tick <= 0:
        return
    wf = float(max(240, w))
    hf = float(max(28, h))
    for pt in particles:
        old_x = pt["x"]
        old_y = pt["y"]
        new_y = old_y + direction * pt["vy"]
        new_x = old_x + pt.get("vx", 0.0) + math.sin(tick * 0.08 + pt["phase"]) * pt["sway"]

        if direction > 0 and new_y > hf + 8.0:
            new_y = -6.0
            new_x = (new_x + 59.0) % max(10.0, wf)
        elif direction < 0 and new_y < -8.0:
            new_y = hf + 6.0
            new_x = (new_x + 67.0) % max(10.0, wf)

        if new_x < -8.0:
            new_x = wf + 5.0
        elif new_x > wf + 8.0:
            new_x = -5.0

        dx = new_x - old_x
        dy = new_y - old_y
        pt["x"] = new_x
        pt["y"] = new_y
        for cid in pt["ids"]:
            canvas.move(cid, dx, dy)


def _scaled_count(base_full: int, base_banner: int, w: int, h: int, density: int) -> int:
    d_scale = clamp_festive_density(density) / 100.0
    base = base_full if h >= 140 else base_banner
    return max(8, min(95, int(round(base * d_scale))))


# --- 1. Новый год (снег по всему интерфейсу + хвойные гирлянды по границам) ---

def _init_new_year_effect_state(width: int, height: int, is_light: bool = False, density: int = 100) -> dict[str, Any]:
    w, h = max(240, int(width)), max(28, int(height))
    rng = random.Random(20261231 if not is_light else 20261230)
    cnt = _scaled_count(42, 28, w, h, density)
    flakes = []
    for _ in range(cnt):
        layer = rng.choices((0, 1, 2), weights=(42, 36, 22))[0]
        flakes.append(
            {
                "x": rng.uniform(4.0, float(w - 4)),
                "y": rng.uniform(4.0, float(h - 4)),
                "r": (1.8 if layer == 0 else (2.9 if layer == 1 else 4.6)),
                "vy": (1.15 if layer == 0 else (1.85 if layer == 1 else 2.55)) * rng.uniform(0.85, 1.2),
                "phase": rng.uniform(0.0, math.tau),
                "sway": rng.uniform(0.45, 1.25),
                "layer": layer,
                "ids": (),
            }
        )
    bulbs_dark = (
        ("#fbbf24", "#78490a", "#fef3c7"), ("#fb7185", "#7a1c30", "#ffe4e6"),
        ("#34d399", "#105c43", "#d1fae5"), ("#38bdf8", "#0e4d73", "#e0f2fe"),
        ("#fef08a", "#716210", "#fefce8"), ("#c084fc", "#4d2378", "#f3e8ff"),
    )
    bulbs_light = (
        ("#d97706", "#f59e0b", "#fef3c7"), ("#e11d48", "#fb7185", "#ffe4e6"),
        ("#059669", "#34d399", "#d1fae5"), ("#0284c7", "#38bdf8", "#e0f2fe"),
        ("#7c3aed", "#a78bfa", "#ede9fe"), ("#ea580c", "#fb923c", "#ffedd5"),
    )
    return {
        "particles": flakes,
        "bulbs": [],
        "bulb_colors": bulbs_light if is_light else bulbs_dark,
        "is_light": bool(is_light),
    }


def _build_new_year_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], is_light: bool = False) -> None:
    w, h = max(240, int(width)), max(28, int(height))
    canvas.delete("all")
    lm = bool(is_light or state.get("is_light"))

    drift_pts: list[float] = [0.0, float(h)]
    steps = max(14, w // 72)
    for i in range(steps + 1):
        px = (w * i) / steps
        wave = 4.6 + 2.2 * math.sin(i * 1.15) + 1.0 * math.cos(i * 2.1)
        drift_pts.extend([px, float(h) - wave])
    drift_pts.extend([float(w), float(h)])
    canvas.create_polygon(
        drift_pts,
        fill="#c8e4fb" if lm else "#163052",
        outline="#3b82f6" if lm else "#38bdf8",
        width=1.3,
    )

    state["bulbs"] = _build_persistent_perimeter_garland(
        canvas, w, h,
        wire_color="#166534" if lm else "#1f5e45",
        sprig_color="#22c55e" if lm else "#34d399",
        bulb_palette=state["bulb_colors"],
        include_sides=True,
    )

    c0 = "#60a5fa" if lm else "#9cc3e8"
    c1 = "#2563eb" if lm else "#dbeafe"
    c2_line = "#0284c7" if lm else "#f8fafc"
    c2_core = "#ffffff"
    for fl in state["particles"]:
        fx, fy, fr, layer = fl["x"], fl["y"], fl["r"], int(fl["layer"])
        if layer == 0:
            fl["ids"] = (canvas.create_oval(fx - fr, fy - fr, fx + fr, fy + fr, fill=c0, outline=""),)
        elif layer == 1:
            fl["ids"] = (canvas.create_oval(fx - fr, fy - fr, fx + fr, fy + fr, fill=c1, outline=c2_core if lm else "", width=0.7),)
        else:
            ids = []
            for deg in (0, 60, 120):
                rad = math.radians(deg)
                dx, dy = math.cos(rad) * fr, math.sin(rad) * fr
                ids.append(canvas.create_line(fx - dx, fy - dy, fx + dx, fy + dy, fill=c2_line, width=1.4))
            ids.append(canvas.create_oval(fx - 1.3, fy - 1.3, fx + 1.3, fy + 1.3, fill=c2_core, outline=c2_line, width=0.6))
            fl["ids"] = tuple(ids)
    _step_persistent_bulbs(canvas, state["bulbs"], 0)


def _step_new_year_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], tick: int, is_light: bool = False) -> None:
    _step_persistent_bulbs(canvas, state.get("bulbs", ()), tick)
    _step_persistent_particles(canvas, width, height, state.get("particles", ()), tick, direction=1)


# --- 2. 23 Февраля — День защитника Отечества ---

def _init_feb23_effect_state(width: int, height: int, is_light: bool = False, density: int = 100) -> dict[str, Any]:
    w, h = max(240, int(width)), max(28, int(height))
    rng = random.Random(20260223)
    cnt = _scaled_count(36, 22, w, h, density)
    sparks = [
        {
            "x": rng.uniform(6.0, float(w - 6)), "y": rng.uniform(6.0, float(h - 6)),
            "r": rng.uniform(2.4, 4.8), "vy": rng.uniform(0.85, 1.85), "vx": rng.uniform(-0.35, 0.35),
            "phase": rng.uniform(0.0, math.tau), "sway": 0.45,
            "is_star": rng.random() < 0.42, "ci": rng.randint(0, 2), "ids": (),
        }
        for _ in range(cnt)
    ]
    bulbs_dark = (("#fbbf24", "#78490a", "#fef3c7"), ("#ef4444", "#7f1d1d", "#fee2e2"), ("#a3e635", "#3f6212", "#ecfccb"))
    bulbs_light = (("#b45309", "#d97706", "#fef3c7"), ("#b91c1c", "#dc2626", "#fee2e2"), ("#3f6212", "#65a30d", "#ecfccb"))
    return {"particles": sparks, "bulbs": [], "bulb_colors": bulbs_light if is_light else bulbs_dark, "is_light": bool(is_light)}


def _build_feb23_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], is_light: bool = False) -> None:
    w, h = max(240, int(width)), max(28, int(height))
    canvas.delete("all")
    lm = bool(is_light or state.get("is_light"))
    gold = "#b45309" if lm else "#fbbf24"
    crimson = "#b91c1c" if lm else "#f87171"
    olive = "#3f6212" if lm else "#a3e635"

    state["bulbs"] = _build_persistent_perimeter_garland(
        canvas, w, h, wire_color="#4d5d33", sprig_color=gold, bulb_palette=state["bulb_colors"], include_sides=True
    )
    canvas.create_rectangle(0, h - 5, w, h, fill="#3f5228" if lm else "#29381d", outline="")
    canvas.create_line(0, h - 5, w, h - 5, fill=gold, width=1.6)
    for sx, sy in ((20.0, 20.0), (float(w - 20), 20.0), (20.0, float(h - 16)), (float(w - 20), float(h - 16))):
        if h >= 140 or sy < h:
            canvas.create_polygon(_star5_polygon(sx, sy, 8.0, 3.4), fill=crimson, outline=gold, width=1.2)

    cols = (gold, crimson, olive)
    for sp in state["particles"]:
        col, fx, fy, fr = cols[sp["ci"] % 3], sp["x"], sp["y"], sp["r"]
        if sp["is_star"]:
            sp["ids"] = (canvas.create_polygon(_star5_polygon(fx, fy, fr + 1.5, (fr + 1.5) * 0.44), fill=col, outline=""),)
        else:
            sp["ids"] = (canvas.create_oval(fx - fr * 0.65, fy - fr * 0.65, fx + fr * 0.65, fy + fr * 0.65, fill=col, outline=""),)
    _step_persistent_bulbs(canvas, state["bulbs"], 0)


def _step_feb23_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], tick: int, is_light: bool = False) -> None:
    _step_persistent_bulbs(canvas, state.get("bulbs", ()), tick)
    _step_persistent_particles(canvas, width, height, state.get("particles", ()), tick, direction=-1)


# --- 3. 8 Марта — Международный женский день ---

def _init_march8_effect_state(width: int, height: int, is_light: bool = False, density: int = 100) -> dict[str, Any]:
    w, h = max(240, int(width)), max(28, int(height))
    rng = random.Random(20260308)
    cnt = _scaled_count(40, 24, w, h, density)
    petals = [
        {
            "x": rng.uniform(6.0, float(w - 6)), "y": rng.uniform(6.0, float(h - 6)),
            "rx": rng.uniform(3.4, 5.8), "ry": rng.uniform(2.0, 3.4),
            "vy": rng.uniform(0.95, 1.95), "phase": rng.uniform(0.0, math.tau),
            "sway": rng.uniform(0.75, 1.65), "ci": rng.randint(0, 4), "ids": (),
        }
        for _ in range(cnt)
    ]
    bulbs_dark = (
        ("#f472b6", "#831843", "#fce7f3"), ("#facc15", "#713f12", "#fef9c3"),
        ("#c084fc", "#581c87", "#f3e8ff"), ("#fb7185", "#881337", "#ffe4e6"), ("#4ade80", "#14532d", "#dcfce7"),
    )
    bulbs_light = (
        ("#db2777", "#f472b6", "#fce7f3"), ("#ca8a04", "#eab308", "#fef9c3"),
        ("#9333ea", "#c084fc", "#f3e8ff"), ("#e11d48", "#fb7185", "#ffe4e6"), ("#16a34a", "#4ade80", "#dcfce7"),
    )
    return {"particles": petals, "bulbs": [], "bulb_colors": bulbs_light if is_light else bulbs_dark, "is_light": bool(is_light)}


def _build_march8_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], is_light: bool = False) -> None:
    w, h = max(240, int(width)), max(28, int(height))
    canvas.delete("all")
    lm = bool(is_light or state.get("is_light"))
    state["bulbs"] = _build_persistent_perimeter_garland(
        canvas, w, h,
        wire_color="#15803d" if lm else "#226e45",
        sprig_color="#4ade80" if lm else "#34d399",
        bulb_palette=state["bulb_colors"],
        include_sides=True,
    )
    canvas.create_line(0, h - 3, w, h - 3, fill="#ec4899" if lm else "#f472b6", width=2.2)
    cols = ("#ec4899", "#f43f5e", "#a855f7", "#eab308", "#fb923c") if lm else ("#f9a8d4", "#fda4af", "#d8b4fe", "#fde047", "#fdba74")
    for pt in state["particles"]:
        col, fx, fy, rx, ry = cols[pt["ci"] % 5], pt["x"], pt["y"], pt["rx"], pt["ry"]
        pt["ids"] = (canvas.create_oval(fx - rx, fy - ry, fx + rx, fy + ry, fill=col, outline=""),)
    _step_persistent_bulbs(canvas, state["bulbs"], 0)


def _step_march8_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], tick: int, is_light: bool = False) -> None:
    _step_persistent_bulbs(canvas, state.get("bulbs", ()), tick)
    _step_persistent_particles(canvas, width, height, state.get("particles", ()), tick, direction=1)


# --- 4. 9 Мая — День Победы ---

def _init_may9_effect_state(width: int, height: int, is_light: bool = False, density: int = 100) -> dict[str, Any]:
    w, h = max(240, int(width)), max(28, int(height))
    rng = random.Random(20260509)
    cnt = _scaled_count(42, 24, w, h, density)
    sparks = [
        {
            "x": rng.uniform(6.0, float(w - 6)), "y": rng.uniform(6.0, float(h - 6)),
            "r": rng.uniform(2.2, 4.4), "vy": rng.uniform(0.95, 2.1),
            "phase": rng.uniform(0.0, math.tau), "sway": rng.uniform(0.3, 0.95),
            "is_star": rng.random() < 0.40, "ci": rng.randint(0, 2), "ids": (),
        }
        for _ in range(cnt)
    ]
    bulbs_dark = (("#f97316", "#7c2d12", "#ffedd5"), ("#fbbf24", "#78350f", "#fef3c7"), ("#ef4444", "#7f1d1d", "#fee2e2"))
    bulbs_light = (("#ea580c", "#f97316", "#ffedd5"), ("#d97706", "#f59e0b", "#fef3c7"), ("#dc2626", "#ef4444", "#fee2e2"))
    return {"particles": sparks, "bulbs": [], "bulb_colors": bulbs_light if is_light else bulbs_dark, "is_light": bool(is_light)}


def _build_may9_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], is_light: bool = False) -> None:
    w, h = max(240, int(width)), max(28, int(height))
    canvas.delete("all")
    lm = bool(is_light or state.get("is_light"))
    for idx, rcol in enumerate(("#18181b", "#f97316", "#18181b", "#f97316", "#18181b")):
        canvas.create_line(0, 1 + idx * 1.4, w, 1 + idx * 1.4, fill=rcol, width=1.5)
        canvas.create_line(0, h - 1 - idx * 1.4, w, h - 1 - idx * 1.4, fill=rcol, width=1.5)
    state["bulbs"] = _build_persistent_perimeter_garland(
        canvas, w, h, wire_color="#9a3412" if lm else "#b45309", sprig_color="#f59e0b",
        bulb_palette=state["bulb_colors"], include_sides=True,
    )
    star_fill = "#dc2626" if lm else "#ef4444"
    for sx, sy in ((22.0, 22.0), (float(w - 22), 22.0), (22.0, float(h - 18)), (float(w - 22), float(h - 18))):
        if h >= 140 or sy < h:
            canvas.create_polygon(_star5_polygon(sx, sy, 8.2, 3.5), fill=star_fill, outline="#fbbf24", width=1.2)
    cols = ("#ea580c", "#d97706", "#dc2626") if lm else ("#fbbf24", "#fb923c", "#f87171")
    for sp in state["particles"]:
        col, fx, fy, fr = cols[sp["ci"] % 3], sp["x"], sp["y"], sp["r"]
        if sp["is_star"]:
            sp["ids"] = (canvas.create_polygon(_star5_polygon(fx, fy, fr + 1.3, (fr + 1.3) * 0.45), fill=col, outline=""),)
        else:
            sp["ids"] = (
                canvas.create_line(fx - fr, fy, fx + fr, fy, fill=col, width=1.4),
                canvas.create_line(fx, fy - fr, fx, fy + fr, fill=col, width=1.4),
            )
    _step_persistent_bulbs(canvas, state["bulbs"], 0)


def _step_may9_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], tick: int, is_light: bool = False) -> None:
    _step_persistent_bulbs(canvas, state.get("bulbs", ()), tick)
    _step_persistent_particles(canvas, width, height, state.get("particles", ()), tick, direction=-1)


# --- 5. 12 Июня — День России ---

def _init_june12_effect_state(width: int, height: int, is_light: bool = False, density: int = 100) -> dict[str, Any]:
    w, h = max(240, int(width)), max(28, int(height))
    rng = random.Random(20260612)
    cnt = _scaled_count(40, 24, w, h, density)
    ribbons = [
        {
            "x": rng.uniform(6.0, float(w - 6)), "y": rng.uniform(6.0, float(h - 6)),
            "len": rng.uniform(5.5, 9.5), "ang": rng.uniform(0.0, math.pi),
            "vy": rng.uniform(0.95, 2.0), "phase": rng.uniform(0.0, math.tau),
            "sway": rng.uniform(0.6, 1.4), "ci": rng.randint(0, 2), "ids": (),
        }
        for _ in range(cnt)
    ]
    bulbs_dark = (("#f8fafc", "#64748b", "#ffffff"), ("#3b82f6", "#1e3a8a", "#dbeafe"), ("#ef4444", "#7f1d1d", "#fee2e2"))
    bulbs_light = (("#475569", "#94a3b8", "#ffffff"), ("#1d4ed8", "#3b82f6", "#dbeafe"), ("#dc2626", "#ef4444", "#fee2e2"))
    return {"particles": ribbons, "bulbs": [], "bulb_colors": bulbs_light if is_light else bulbs_dark, "is_light": bool(is_light)}


def _build_june12_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], is_light: bool = False) -> None:
    w, h = max(240, int(width)), max(28, int(height))
    canvas.delete("all")
    lm = bool(is_light or state.get("is_light"))
    for idx, tcol in enumerate(("#cbd5e1" if lm else "#f8fafc", "#2563eb", "#dc2626")):
        canvas.create_line(0, 1.5 + idx * 2.2, w, 1.5 + idx * 2.2, fill=tcol, width=2.2)
        canvas.create_line(0, h - 1.5 - idx * 2.2, w, h - 1.5 - idx * 2.2, fill=tcol, width=2.2)
    state["bulbs"] = _build_persistent_perimeter_garland(
        canvas, w, h, wire_color="#1d4ed8" if lm else "#3b82f6", sprig_color="#dc2626" if lm else "#f87171",
        bulb_palette=state["bulb_colors"], include_sides=True,
    )
    cols = ("#64748b", "#1d4ed8", "#dc2626") if lm else ("#f8fafc", "#60a5fa", "#f87171")
    for rb in state["particles"]:
        col, fx, fy, ln, ang = cols[rb["ci"] % 3], rb["x"], rb["y"], rb["len"], rb["ang"]
        dx, dy = math.cos(ang) * ln * 0.5, math.sin(ang) * ln * 0.5
        rb["ids"] = (canvas.create_line(fx - dx, fy - dy, fx + dx, fy + dy, fill=col, width=2.5),)
    _step_persistent_bulbs(canvas, state["bulbs"], 0)


def _step_june12_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], tick: int, is_light: bool = False) -> None:
    _step_persistent_bulbs(canvas, state.get("bulbs", ()), tick)
    _step_persistent_particles(canvas, width, height, state.get("particles", ()), tick, direction=1)


# --- 6. Золотая осень (плавный осенний листопад + тёплые огоньки по границам) ---

def _init_autumn_effect_state(width: int, height: int, is_light: bool = False, density: int = 100) -> dict[str, Any]:
    w, h = max(240, int(width)), max(28, int(height))
    rng = random.Random(20261015)
    cnt = _scaled_count(38, 22, w, h, density)
    leaves = [
        {
            "x": rng.uniform(8.0, float(w - 8)), "y": rng.uniform(8.0, float(h - 8)),
            "r": rng.uniform(4.2, 6.8), "rot": rng.uniform(0.0, 360.0),
            "vy": rng.uniform(0.95, 1.95), "phase": rng.uniform(0.0, math.tau),
            "sway": rng.uniform(0.85, 1.85), "ci": rng.randint(0, 4), "ids": (),
        }
        for _ in range(cnt)
    ]
    bulbs_dark = (
        ("#f59e0b", "#78350f", "#fef3c7"), ("#ea580c", "#7c2d12", "#ffedd5"),
        ("#ef4444", "#7f1d1d", "#fee2e2"), ("#facc15", "#713f12", "#fef9c3"),
    )
    bulbs_light = (
        ("#d97706", "#f59e0b", "#fef3c7"), ("#c2410c", "#ea580c", "#ffedd5"),
        ("#b91c1c", "#ef4444", "#fee2e2"), ("#a16207", "#eab308", "#fef9c3"),
    )
    return {"particles": leaves, "bulbs": [], "bulb_colors": bulbs_light if is_light else bulbs_dark, "is_light": bool(is_light)}


def _build_autumn_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], is_light: bool = False) -> None:
    w, h = max(240, int(width)), max(28, int(height))
    canvas.delete("all")
    lm = bool(is_light or state.get("is_light"))
    state["bulbs"] = _build_persistent_perimeter_garland(
        canvas, w, h,
        wire_color="#92400e" if lm else "#78350f",
        sprig_color="#ea580c" if lm else "#f59e0b",
        bulb_palette=state["bulb_colors"],
        include_sides=True,
    )
    canvas.create_rectangle(0, h - 4, w, h, fill="#d97706" if lm else "#78350f", outline="")
    cols = ("#d97706", "#ea580c", "#dc2626", "#ca8a04", "#9a3412") if lm else ("#fbbf24", "#fb923c", "#f87171", "#fde047", "#fdba74")
    edge = "#7c2d12" if lm else "#fef3c7"
    for lf in state["particles"]:
        col = cols[lf["ci"] % 5]
        lf["ids"] = (canvas.create_polygon(_leaf_polygon(lf["x"], lf["y"], lf["r"], lf["rot"]), fill=col, outline=edge, width=0.6),)
    _step_persistent_bulbs(canvas, state["bulbs"], 0)


def _step_autumn_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], tick: int, is_light: bool = False) -> None:
    _step_persistent_bulbs(canvas, state.get("bulbs", ()), tick)
    _step_persistent_particles(canvas, width, height, state.get("particles", ()), tick, direction=1)


# --- 7. 3 Декабря — День юриста ---

def _init_lawyer_day_effect_state(width: int, height: int, is_light: bool = False, density: int = 100) -> dict[str, Any]:
    w, h = max(240, int(width)), max(28, int(height))
    rng = random.Random(20261203)
    cnt = _scaled_count(36, 22, w, h, density)
    glints = [
        {
            "x": rng.uniform(6.0, float(w - 6)), "y": rng.uniform(6.0, float(h - 6)),
            "r": rng.uniform(2.6, 5.0), "vy": rng.uniform(0.75, 1.55),
            "phase": rng.uniform(0.0, math.tau), "sway": rng.uniform(0.3, 0.85),
            "ci": rng.randint(0, 2), "ids": (),
        }
        for _ in range(cnt)
    ]
    bulbs_dark = (("#fbbf24", "#78490a", "#fef3c7"), ("#818cf8", "#312e81", "#e0e7ff"), ("#fde047", "#713f12", "#fefce8"))
    bulbs_light = (("#b45309", "#d97706", "#fef3c7"), ("#4338ca", "#6366f1", "#e0e7ff"), ("#ca8a04", "#eab308", "#fefce8"))
    return {"particles": glints, "bulbs": [], "bulb_colors": bulbs_light if is_light else bulbs_dark, "is_light": bool(is_light)}


def _build_lawyer_day_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], is_light: bool = False) -> None:
    w, h = max(240, int(width)), max(28, int(height))
    canvas.delete("all")
    lm = bool(is_light or state.get("is_light"))
    gold = "#b45309" if lm else "#fbbf24"
    indigo = "#4338ca" if lm else "#818cf8"
    canvas.create_rectangle(2, 2, w - 2, h - 2, outline=gold, width=1.8)
    state["bulbs"] = _build_persistent_perimeter_garland(
        canvas, w, h, wire_color=indigo, sprig_color=gold, bulb_palette=state["bulb_colors"], include_sides=True
    )
    cols = ("#b45309", "#4338ca", "#ca8a04") if lm else ("#fbbf24", "#a5b4fc", "#fde68a")
    for gl in state["particles"]:
        gl["ids"] = (canvas.create_polygon(_diamond4_polygon(gl["x"], gl["y"], gl["r"]), fill=cols[gl["ci"] % 3], outline=""),)
    _step_persistent_bulbs(canvas, state["bulbs"], 0)


def _step_lawyer_day_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], tick: int, is_light: bool = False) -> None:
    _step_persistent_bulbs(canvas, state.get("bulbs", ()), tick)
    _step_persistent_particles(canvas, width, height, state.get("particles", ()), tick, direction=1)


# --- 8. 12 Декабря — День Конституции РФ (триколор + золотой орнамент и сияние) ---

def _init_constitution_effect_state(width: int, height: int, is_light: bool = False, density: int = 100) -> dict[str, Any]:
    w, h = max(240, int(width)), max(28, int(height))
    rng = random.Random(20261212)
    cnt = _scaled_count(38, 22, w, h, density)
    sparks = [
        {
            "x": rng.uniform(6.0, float(w - 6)), "y": rng.uniform(6.0, float(h - 6)),
            "r": rng.uniform(2.5, 4.8), "vy": rng.uniform(0.75, 1.65),
            "phase": rng.uniform(0.0, math.tau), "sway": rng.uniform(0.35, 0.9),
            "ci": rng.randint(0, 3), "ids": (),
        }
        for _ in range(cnt)
    ]
    bulbs_dark = (
        ("#fbbf24", "#78490a", "#fef3c7"), ("#f8fafc", "#64748b", "#ffffff"),
        ("#3b82f6", "#1e3a8a", "#dbeafe"), ("#ef4444", "#7f1d1d", "#fee2e2"),
    )
    bulbs_light = (
        ("#b45309", "#d97706", "#fef3c7"), ("#475569", "#94a3b8", "#ffffff"),
        ("#1d4ed8", "#3b82f6", "#dbeafe"), ("#dc2626", "#ef4444", "#fee2e2"),
    )
    return {"particles": sparks, "bulbs": [], "bulb_colors": bulbs_light if is_light else bulbs_dark, "is_light": bool(is_light)}


def _build_constitution_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], is_light: bool = False) -> None:
    w, h = max(240, int(width)), max(28, int(height))
    canvas.delete("all")
    lm = bool(is_light or state.get("is_light"))
    gold = "#b45309" if lm else "#fbbf24"
    # Золотой контур + полосы триколора по верхней и нижней границам
    for idx, tcol in enumerate(("#cbd5e1" if lm else "#f8fafc", "#2563eb", "#dc2626")):
        canvas.create_line(0, 1.5 + idx * 2.0, w, 1.5 + idx * 2.0, fill=tcol, width=2.0)
        canvas.create_line(0, h - 1.5 - idx * 2.0, w, h - 1.5 - idx * 2.0, fill=tcol, width=2.0)
    canvas.create_rectangle(3, 8, w - 3, h - 8, outline=gold, width=1.4)
    state["bulbs"] = _build_persistent_perimeter_garland(
        canvas, w, h, wire_color=gold, sprig_color="#2563eb" if lm else "#60a5fa",
        bulb_palette=state["bulb_colors"], include_sides=True,
    )
    cols = ("#b45309", "#1d4ed8", "#dc2626", "#ca8a04") if lm else ("#fbbf24", "#93c5fd", "#f87171", "#fde68a")
    for sp in state["particles"]:
        sp["ids"] = (canvas.create_polygon(_diamond4_polygon(sp["x"], sp["y"], sp["r"]), fill=cols[sp["ci"] % 4], outline=""),)
    _step_persistent_bulbs(canvas, state["bulbs"], 0)


def _step_constitution_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], tick: int, is_light: bool = False) -> None:
    _step_persistent_bulbs(canvas, state.get("bulbs", ()), tick)
    _step_persistent_particles(canvas, width, height, state.get("particles", ()), tick, direction=-1)


# --- 9. Ведомственная / Торжественная (строгая золотая окантовка и деликатное сияние) ---

def _init_official_effect_state(width: int, height: int, is_light: bool = False, density: int = 100) -> dict[str, Any]:
    w, h = max(240, int(width)), max(28, int(height))
    rng = random.Random(20260777)
    cnt = _scaled_count(28, 18, w, h, density)
    sparks = [
        {
            "x": rng.uniform(8.0, float(w - 8)), "y": rng.uniform(8.0, float(h - 8)),
            "r": rng.uniform(2.0, 4.0), "vy": rng.uniform(0.55, 1.25),
            "phase": rng.uniform(0.0, math.tau), "sway": rng.uniform(0.2, 0.6),
            "ci": rng.randint(0, 2), "ids": (),
        }
        for _ in range(cnt)
    ]
    bulbs_dark = (("#fbbf24", "#78490a", "#fef3c7"), ("#34d399", "#065f46", "#d1fae5"), ("#fde68a", "#713f12", "#fefce8"))
    bulbs_light = (("#b45309", "#d97706", "#fef3c7"), ("#047857", "#10b981", "#d1fae5"), ("#9f1239", "#e11d48", "#ffe4e6"))
    return {"particles": sparks, "bulbs": [], "bulb_colors": bulbs_light if is_light else bulbs_dark, "is_light": bool(is_light)}


def _build_official_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], is_light: bool = False) -> None:
    w, h = max(240, int(width)), max(28, int(height))
    canvas.delete("all")
    lm = bool(is_light or state.get("is_light"))
    gold = "#b45309" if lm else "#fbbf24"
    emerald = "#047857" if lm else "#10b981"
    canvas.create_rectangle(2, 2, w - 2, h - 2, outline=gold, width=2.0)
    canvas.create_rectangle(6, 6, w - 6, h - 6, outline=emerald, width=1.0)
    state["bulbs"] = _build_persistent_perimeter_garland(
        canvas, w, h, wire_color=emerald, sprig_color=gold, bulb_palette=state["bulb_colors"], include_sides=True
    )
    cols = ("#b45309", "#047857", "#9f1239") if lm else ("#fbbf24", "#34d399", "#fde68a")
    for sp in state["particles"]:
        sp["ids"] = (canvas.create_polygon(_diamond4_polygon(sp["x"], sp["y"], sp["r"]), fill=cols[sp["ci"] % 3], outline=""),)
    _step_persistent_bulbs(canvas, state["bulbs"], 0)


def _step_official_scene(canvas: tk.Canvas, width: int, height: int, state: dict[str, Any], tick: int, is_light: bool = False) -> None:
    _step_persistent_bulbs(canvas, state.get("bulbs", ()), tick)
    _step_persistent_particles(canvas, width, height, state.get("particles", ()), tick, direction=-1)


# Регистрация всех 9 высокопроизводительных праздничных движков
register_festive_effect("new_year", _init_new_year_effect_state, _build_new_year_scene, _step_new_year_scene)
register_festive_effect("feb23", _init_feb23_effect_state, _build_feb23_scene, _step_feb23_scene)
register_festive_effect("march8", _init_march8_effect_state, _build_march8_scene, _step_march8_scene)
register_festive_effect("may9", _init_may9_effect_state, _build_may9_scene, _step_may9_scene)
register_festive_effect("june12", _init_june12_effect_state, _build_june12_scene, _step_june12_scene)
register_festive_effect("autumn", _init_autumn_effect_state, _build_autumn_scene, _step_autumn_scene)
register_festive_effect("lawyer_day", _init_lawyer_day_effect_state, _build_lawyer_day_scene, _step_lawyer_day_scene)
register_festive_effect("constitution", _init_constitution_effect_state, _build_constitution_scene, _step_constitution_scene)
register_festive_effect("official", _init_official_effect_state, _build_official_scene, _step_official_scene)


def _make_dark_palette(
    app_bg: str, surf_bg: str, surf_bd: str, div_bg: str, stat_bg: str,
    inp_bg: str, inp_bd: str, tree_bg: str, head_bg: str, head_act: str,
    sel_bg: str, alt_bg: str, card_bg: str, card_hov: str, card_act: str,
    acc_bd: str, scroll_bg: str, item_bg: str, opt_btn: str, opt_hov: str,
) -> dict[str, str]:
    return {
        "app_bg": app_bg, "surface_bg": surf_bg, "surface_border": surf_bd,
        "divider_bg": div_bg, "status_bg": stat_bg, "input_bg": inp_bg,
        "input_border": inp_bd, "tree_bg": tree_bg, "tree_field_bg": tree_bg,
        "tree_head_bg": head_bg, "tree_head_active": head_act, "tree_sel_bg": sel_bg,
        "row_alt_bg": alt_bg, "card_bg": card_bg, "card_hover_bg": card_hov,
        "card_border": surf_bd, "card_hover_border": acc_bd,
        "card_active_border": acc_bd, "card_active_bg": card_act,
        "scroll_bg": scroll_bg, "log_bg": item_bg, "item_bg": item_bg,
        "item_border": surf_bd, "opt_fg": item_bg, "opt_btn": opt_btn,
        "opt_btn_hover": opt_hov, "opt_border": inp_bd,
        "opt_dropdown_fg": card_bg, "opt_dropdown_hover": sel_bg,
        "menu_bg": card_bg, "menu_active_bg": sel_bg,
    }


def _make_light_palette(
    app_bg: str, surf_bg: str, surf_bd: str, div_bg: str, stat_bg: str,
    inp_bd: str, head_bg: str, head_act: str, sel_bg: str, sel_fg: str,
    alt_bg: str, card_hov: str, card_act: str, acc_bd: str, scroll_bg: str,
    opt_btn: str, opt_hov: str,
) -> dict[str, str]:
    return {
        "app_bg": app_bg, "surface_bg": surf_bg, "surface_border": surf_bd,
        "divider_bg": div_bg, "status_bg": stat_bg, "input_bg": "#ffffff",
        "input_border": inp_bd, "tree_bg": "#ffffff", "tree_field_bg": "#ffffff",
        "tree_head_bg": head_bg, "tree_head_active": head_act,
        "tree_sel_bg": sel_bg, "tree_sel_fg": sel_fg, "row_alt_bg": alt_bg,
        "card_bg": surf_bg, "card_hover_bg": card_hov, "card_border": surf_bd,
        "card_hover_border": acc_bd, "card_active_border": acc_bd,
        "card_active_bg": card_act, "scroll_bg": scroll_bg,
        "log_bg": "#ffffff", "item_bg": "#ffffff", "item_border": surf_bd,
        "opt_fg": "#ffffff", "opt_btn": opt_btn, "opt_btn_hover": opt_hov,
        "opt_border": inp_bd, "opt_dropdown_fg": "#ffffff",
        "opt_dropdown_hover": card_hov, "menu_bg": "#ffffff",
        "menu_active_bg": sel_bg, "menu_active_fg": sel_fg,
    }


# Базовые темы (2)
register_theme(
    "dark",
    {
        "name": "Тёмная", "short_label": "Тёмная", "category": "base", "base_mode": "Dark",
        "description": "Классическая тёмная палитра Executive Legal без праздничной анимации",
        "icon_kind": "moon", "icon_tone": "amber", "swatches": ("#0b1018", "#131a26", "#2563eb", "#172438"),
    },
)
register_theme(
    "light",
    {
        "name": "Светлая", "short_label": "Светлая", "category": "base", "base_mode": "Light",
        "description": "Классическая светлая нейтрально-пастельная палитра без праздничной анимации",
        "icon_kind": "sun", "icon_tone": "amber", "swatches": ("#e6edf6", "#f8fafd", "#2563eb", "#e8f1fc"),
    },
)

# 1. Новый год (Тёмная + Светлая)
register_theme(
    "new_year_dark",
    {
        "name": "Новогодняя (тёмная)", "short_label": "Новый год",
        "holiday_group": "new_year", "holiday_title": "Новый год",
        "category": "festive", "base_mode": "Dark", "season_label": "Декабрь — Январь",
        "description": "Снегопад по всему интерфейсу, мерцающие хвойные гирлянды по границам и зимняя сапфировая палитра",
        "icon_kind": "snowflake", "icon_tone": "teal", "festive_effect": "new_year",
        "version_suffix": " ❄", "header_accent": "#38bdf8",
        "swatches": ("#061426", "#0d223d", "#38bdf8", "#fbbf24"),
        "pill_colors": ("#12345c", "#38bdf8", "#fde68a"),
        "btn_theme_colors": ("#103054", "#184678", "#38bdf8", "#e0f2fe"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["new_year_dark"],
        "palette_overrides": _make_dark_palette(
            "#061426", "#0d213b", "#2d5788", "#1f4068", "#08192e", "#0a1c33", "#38689e",
            "#0d2038", "#143054", "#1d4270", "#1c4e80", "#112845", "#122742", "#193559",
            "#163b66", "#38bdf8", "#08182d", "#132a47", "#1d3f69", "#28558c",
        ),
    },
)
register_theme(
    "new_year_light",
    {
        "name": "Новогодняя (светлая)", "short_label": "Новый год",
        "holiday_group": "new_year", "holiday_title": "Новый год",
        "category": "festive", "base_mode": "Light", "season_label": "Декабрь — Январь",
        "description": "Снегопад по всему интерфейсу, мерцающие хвойные гирлянды по границам и морозно-голубая палитра",
        "icon_kind": "snowflake", "icon_tone": "blue", "festive_effect": "new_year",
        "version_suffix": " ❄", "header_accent": "#0284c7",
        "swatches": ("#cfe8fc", "#eff8ff", "#0284c7", "#d97706"),
        "pill_colors": ("#cce8fc", "#0284c7", "#0369a1"),
        "btn_theme_colors": ("#d4ecfd", "#b8dffb", "#0284c7", "#0c4a6e"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["new_year_light"],
        "palette_overrides": _make_light_palette(
            "#cfe7fc", "#f0f8ff", "#8cc0ea", "#a6cef0", "#c2dff9", "#7ab3e3",
            "#d9ecfc", "#c2e0fa", "#bddffc", "#0c4a6e", "#e7f3fe", "#dceefc",
            "#cae5fb", "#0284c7", "#dfeffd", "#cde5fa", "#b4d8f7",
        ),
    },
)

# 2. День защитника Отечества — 23 Февраля (Тёмная + Светлая)
register_theme(
    "feb23_dark",
    {
        "name": "День защитника Отечества (тёмная)", "short_label": "23 Февраля",
        "holiday_group": "feb23", "holiday_title": "День защитника Отечества",
        "category": "festive", "base_mode": "Dark", "season_label": "23 февраля",
        "description": "Парадная оливково-золотая палитра, звёздные гирлянды по границам и восходящие искры",
        "icon_kind": "star", "icon_tone": "olive", "festive_effect": "feb23",
        "version_suffix": " ★", "header_accent": "#eab308",
        "swatches": ("#0d180e", "#162618", "#eab308", "#ef4444"),
        "pill_colors": ("#273b1d", "#eab308", "#fde68a"),
        "btn_theme_colors": ("#21331a", "#304a26", "#a3e635", "#ecfccb"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["feb23_dark"],
        "palette_overrides": _make_dark_palette(
            "#0d180e", "#162618", "#3e5e41", "#2c452f", "#101e12", "#122114", "#4b704e",
            "#152417", "#1f3422", "#2a472e", "#305232", "#1a2d1d", "#1c2f1f", "#253e29",
            "#2a4a2d", "#eab308", "#101e13", "#1d3221", "#2b4730", "#3a5e40",
        ),
    },
)
register_theme(
    "feb23_light",
    {
        "name": "День защитника Отечества (светлая)", "short_label": "23 Февраля",
        "holiday_group": "feb23", "holiday_title": "День защитника Отечества",
        "category": "festive", "base_mode": "Light", "season_label": "23 февраля",
        "description": "Светлая оливково-латунная палитра, звёздные гирлянды по границам и золотые искры",
        "icon_kind": "star", "icon_tone": "olive", "festive_effect": "feb23",
        "version_suffix": " ★", "header_accent": "#65a30d",
        "swatches": ("#dae8d5", "#f3f9f0", "#65a30d", "#b45309"),
        "pill_colors": ("#e2eed4", "#65a30d", "#365314"),
        "btn_theme_colors": ("#e3efd9", "#cfe4bf", "#65a30d", "#365314"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["feb23_light"],
        "palette_overrides": _make_light_palette(
            "#dae8d5", "#f4faf1", "#a2bf99", "#b7cfa9", "#cde0c6", "#90b086",
            "#e1ede0", "#cfe0cc", "#cde3c1", "#264210", "#ebf4e8", "#e2efe0",
            "#d2e6c9", "#4d7c0f", "#e5f0e1", "#d4e6cf", "#bfd8b8",
        ),
    },
)

# 3. 8 Марта — Международный женский день (Тёмная + Светлая)
register_theme(
    "march8_dark",
    {
        "name": "8 Марта (тёмная)", "short_label": "8 Марта",
        "holiday_group": "march8", "holiday_title": "Международный женский день",
        "category": "festive", "base_mode": "Dark", "season_label": "8 марта",
        "description": "Весенняя сливово-розовая палитра, цветочные гирлянды по границам и кружащие лепестки",
        "icon_kind": "flower", "icon_tone": "red", "festive_effect": "march8",
        "version_suffix": " ❀", "header_accent": "#f472b6",
        "swatches": ("#1e0e1c", "#2e162b", "#f472b6", "#facc15"),
        "pill_colors": ("#4a1d3f", "#f472b6", "#fbcfe8"),
        "btn_theme_colors": ("#421a38", "#5c264f", "#f472b6", "#fce7f3"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["march8_dark"],
        "palette_overrides": _make_dark_palette(
            "#1e0e1c", "#2c162a", "#63355f", "#4a2747", "#231121", "#261224", "#754070",
            "#291427", "#3a1e38", "#4d284a", "#5e2b57", "#31192f", "#331a31", "#42223f",
            "#52274e", "#f472b6", "#221120", "#361c34", "#4f2a4c", "#663762",
        ),
    },
)
register_theme(
    "march8_light",
    {
        "name": "8 Марта (светлая)", "short_label": "8 Марта",
        "holiday_group": "march8", "holiday_title": "Международный женский день",
        "category": "festive", "base_mode": "Light", "season_label": "8 марта",
        "description": "Воздушная весенне-цветочная палитра, цветочные гирлянды по границам и падающие лепестки",
        "icon_kind": "flower", "icon_tone": "red", "festive_effect": "march8",
        "version_suffix": " ❀", "header_accent": "#db2777",
        "swatches": ("#f7d9ea", "#fff5fa", "#db2777", "#ca8a04"),
        "pill_colors": ("#fbd9ec", "#db2777", "#9d174d"),
        "btn_theme_colors": ("#fce0ef", "#f8c5e2", "#db2777", "#831843"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["march8_light"],
        "palette_overrides": _make_light_palette(
            "#f7daea", "#fff5fa", "#dc9fc0", "#e6b8d1", "#f0cce0", "#cf8eb2",
            "#fae2ef", "#f4cce1", "#f8c3e0", "#831843", "#fdedf5", "#fae2ef",
            "#f6cee4", "#db2777", "#fae6f1", "#f3d1e4", "#eabbd5",
        ),
    },
)

# 4. 9 Мая — День Победы (Тёмная + Светлая)
register_theme(
    "may9_dark",
    {
        "name": "День Победы (тёмная)", "short_label": "9 Мая",
        "holiday_group": "may9", "holiday_title": "День Победы",
        "category": "festive", "base_mode": "Dark", "season_label": "9 мая",
        "description": "Торжественная палитра, георгиевские ленты и звёзды по границам, золотые искры салюта",
        "icon_kind": "star", "icon_tone": "amber", "festive_effect": "may9",
        "version_suffix": " ★", "header_accent": "#f97316",
        "swatches": ("#1c120e", "#2b1c16", "#f97316", "#ef4444"),
        "pill_colors": ("#4a2214", "#f97316", "#fed7aa"),
        "btn_theme_colors": ("#421f14", "#5c2c1d", "#f97316", "#ffedd5"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["may9_dark"],
        "palette_overrides": _make_dark_palette(
            "#1c120e", "#2a1b15", "#694530", "#4f3424", "#211510", "#241712", "#7d523a",
            "#261914", "#38251d", "#4c3227", "#63361f", "#2f1f18", "#302019", "#402b22",
            "#54301e", "#f97316", "#201410", "#33221a", "#4d3325", "#664431",
        ),
    },
)
register_theme(
    "may9_light",
    {
        "name": "День Победы (светлая)", "short_label": "9 Мая",
        "holiday_group": "may9", "holiday_title": "День Победы",
        "category": "festive", "base_mode": "Light", "season_label": "9 мая",
        "description": "Торжественная светлая палитра, георгиевские ленты и звёзды по границам, искры салюта",
        "icon_kind": "star", "icon_tone": "peach", "festive_effect": "may9",
        "version_suffix": " ★", "header_accent": "#ea580c",
        "swatches": ("#f5e0cf", "#fff8f1", "#ea580c", "#dc2626"),
        "pill_colors": ("#feddc2", "#ea580c", "#9a3412"),
        "btn_theme_colors": ("#fee4ce", "#fccca4", "#ea580c", "#7c2d12"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["may9_light"],
        "palette_overrides": _make_light_palette(
            "#f5e1d0", "#fff8f2", "#d9af8c", "#e4c2a6", "#edd4bf", "#cc9c76",
            "#f8e7d9", "#f2d6be", "#fbcfae", "#7c2d12", "#fcf1e8", "#f9e6d6",
            "#f7d7bc", "#ea580c", "#f8ebe0", "#f1dac6", "#e6c4a8",
        ),
    },
)

# 5. 12 Июня — День России (Тёмная + Светлая)
register_theme(
    "june12_dark",
    {
        "name": "День России (тёмная)", "short_label": "12 Июня",
        "holiday_group": "june12", "holiday_title": "День России",
        "category": "festive", "base_mode": "Dark", "season_label": "12 июня",
        "description": "Сапфирово-рубиновая палитра, триколор-гирлянда по границам и праздничное конфетти",
        "icon_kind": "flag", "icon_tone": "blue", "festive_effect": "june12",
        "version_suffix": " ✦", "header_accent": "#3b82f6",
        "swatches": ("#0a162b", "#132545", "#3b82f6", "#ef4444"),
        "pill_colors": ("#193669", "#60a5fa", "#fecdd3"),
        "btn_theme_colors": ("#152f5c", "#1f4280", "#60a5fa", "#e0f2fe"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["june12_dark"],
        "palette_overrides": _make_dark_palette(
            "#0a162b", "#132545", "#355894", "#26406e", "#0d1b36", "#0f203d", "#406ab0",
            "#112240", "#1b335e", "#264680", "#275394", "#162a4d", "#172d52", "#203b6b",
            "#204580", "#60a5fa", "#0e1d38", "#182f57", "#27457a", "#355ca1",
        ),
    },
)
register_theme(
    "june12_light",
    {
        "name": "День России (светлая)", "short_label": "12 Июня",
        "holiday_group": "june12", "holiday_title": "День России",
        "category": "festive", "base_mode": "Light", "season_label": "12 июня",
        "description": "Светлая небесно-жемчужная палитра, триколор-гирлянда по границам и праздничное конфетти",
        "icon_kind": "flag", "icon_tone": "blue", "festive_effect": "june12",
        "version_suffix": " ✦", "header_accent": "#1d4ed8",
        "swatches": ("#d7e5fa", "#f5f9ff", "#1d4ed8", "#dc2626"),
        "pill_colors": ("#d1e2fc", "#2563eb", "#1e3a8a"),
        "btn_theme_colors": ("#d8e7fe", "#bed6fd", "#2563eb", "#1e3a8a"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["june12_light"],
        "palette_overrides": _make_light_palette(
            "#d8e6fa", "#f5f9ff", "#98b6e6", "#afc8ee", "#cadbf6", "#84a6de",
            "#e0ecfb", "#cadcf8", "#c2d9fc", "#1e3a8a", "#ebf3fd", "#dfecfc",
            "#cee2fc", "#1d4ed8", "#e4eefb", "#d3e3f9", "#bcd4f6",
        ),
    },
)

# 6. Золотая осень (Тёмная + Светлая)
register_theme(
    "autumn_dark",
    {
        "name": "Золотая осень (тёмная)", "short_label": "Осень",
        "holiday_group": "autumn", "holiday_title": "Золотая осень",
        "category": "festive", "base_mode": "Dark", "season_label": "Сентябрь — Ноябрь",
        "description": "Янтарно-медная палитра, осенние ветви с тёплыми огоньками по границам и плавный листопад",
        "icon_kind": "leaf", "icon_tone": "peach", "festive_effect": "autumn",
        "version_suffix": " 🍂", "header_accent": "#f59e0b",
        "swatches": ("#1c130a", "#2b1d10", "#f59e0b", "#ea580c"),
        "pill_colors": ("#4a2c12", "#f59e0b", "#fef3c7"),
        "btn_theme_colors": ("#402610", "#593516", "#f59e0b", "#fef3c7"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["autumn_dark"],
        "palette_overrides": _make_dark_palette(
            "#1c130a", "#2b1d10", "#6e4b26", "#54381c", "#21160c", "#24180d", "#82592d",
            "#271a0e", "#382615", "#4c331c", "#633f1b", "#302012", "#322213", "#422d19",
            "#54381a", "#f59e0b", "#20160c", "#352414", "#4f361e", "#694828",
        ),
    },
)
register_theme(
    "autumn_light",
    {
        "name": "Золотая осень (светлая)", "short_label": "Осень",
        "holiday_group": "autumn", "holiday_title": "Золотая осень",
        "category": "festive", "base_mode": "Light", "season_label": "Сентябрь — Ноябрь",
        "description": "Тёплая медово-кленовая палитра, осенние ветви по границам и разноцветный листопад",
        "icon_kind": "leaf", "icon_tone": "peach", "festive_effect": "autumn",
        "version_suffix": " 🍂", "header_accent": "#d97706",
        "swatches": ("#f7e6cf", "#fffaf0", "#d97706", "#c2410c"),
        "pill_colors": ("#fde8c4", "#d97706", "#92400e"),
        "btn_theme_colors": ("#fdebcc", "#fad8a0", "#d97706", "#78350f"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["autumn_light"],
        "palette_overrides": _make_light_palette(
            "#f6e6cf", "#fffaf1", "#deb887", "#e8caa2", "#f0dabe", "#d1a671",
            "#faecd9", "#f4ddbe", "#fbd8a8", "#78350f", "#fcf4e6", "#f9ebd6",
            "#f7dfbc", "#d97706", "#f8efe0", "#f2e0c4", "#e8cea6",
        ),
    },
)

# 7. 3 Декабря — День юриста (Тёмная + Светлая)
register_theme(
    "lawyer_day_dark",
    {
        "name": "День юриста (тёмная)", "short_label": "День юриста",
        "holiday_group": "lawyer_day", "holiday_title": "День юриста",
        "category": "festive", "base_mode": "Dark", "season_label": "3 декабря",
        "description": "Премиальная индиго-золотая палитра, золотая филигрань по границам и бриллиантовые искры",
        "icon_kind": "scales", "icon_tone": "indigo", "festive_effect": "lawyer_day",
        "version_suffix": " ⚖", "header_accent": "#fbbf24",
        "swatches": ("#0f1229", "#1a1f40", "#fbbf24", "#818cf8"),
        "pill_colors": ("#292859", "#fbbf24", "#fde68a"),
        "btn_theme_colors": ("#232652", "#313670", "#fbbf24", "#fef3c7"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["lawyer_day_dark"],
        "palette_overrides": _make_dark_palette(
            "#0f1229", "#1a1f40", "#454f8f", "#333b6e", "#121630", "#151936", "#5460ab",
            "#171c3b", "#222954", "#2e3770", "#364187", "#1c2247", "#1e244a", "#283061",
            "#2f3975", "#fbbf24", "#131733", "#202752", "#303a73", "#404d96",
        ),
    },
)
register_theme(
    "lawyer_day_light",
    {
        "name": "День юриста (светлая)", "short_label": "День юриста",
        "holiday_group": "lawyer_day", "holiday_title": "День юриста",
        "category": "festive", "base_mode": "Light", "season_label": "3 декабря",
        "description": "Классическая пергаментно-индиговая палитра, золотая филигрань по границам и искры",
        "icon_kind": "scales", "icon_tone": "indigo", "festive_effect": "lawyer_day",
        "version_suffix": " ⚖", "header_accent": "#4338ca",
        "swatches": ("#e3e0f5", "#faf9ff", "#4338ca", "#b45309"),
        "pill_colors": ("#e2dffb", "#b45309", "#3730a3"),
        "btn_theme_colors": ("#e7e4fe", "#d3cefc", "#4f46e5", "#312e81"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["lawyer_day_light"],
        "palette_overrides": _make_light_palette(
            "#e3e0f5", "#fbfaff", "#b1abd9", "#c4bfe3", "#d8d4ef", "#9e97cc",
            "#eae7f8", "#dad5f2", "#d2cdfa", "#312e81", "#f3f1fb", "#ebe8fa",
            "#dedaf8", "#4338ca", "#edeaf9", "#dfdbf5", "#ccc6ef",
        ),
    },
)

# 8. 12 Декабря — День Конституции РФ (Тёмная + Светлая)
register_theme(
    "constitution_dark",
    {
        "name": "День Конституции РФ (тёмная)", "short_label": "12 Декабря",
        "holiday_group": "constitution", "holiday_title": "День Конституции РФ",
        "category": "festive", "base_mode": "Dark", "season_label": "12 декабря",
        "description": "Торжественная триколор-золотая палитра, золотой орнамент по границам и золотое сияние",
        "icon_kind": "constitution", "icon_tone": "amber", "festive_effect": "constitution",
        "version_suffix": " ✦", "header_accent": "#fbbf24",
        "swatches": ("#0b1529", "#152542", "#fbbf24", "#dc2626"),
        "pill_colors": ("#1e335c", "#fbbf24", "#fef3c7"),
        "btn_theme_colors": ("#192d52", "#243f70", "#fbbf24", "#fef3c7"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["constitution_dark"],
        "palette_overrides": _make_dark_palette(
            "#0b1529", "#152542", "#476094", "#324770", "#0e1a33", "#101e3b", "#5974ad",
            "#13223d", "#1d3259", "#284478", "#2d4f8c", "#17294a", "#192c4f", "#233c69",
            "#25457a", "#fbbf24", "#0f1c36", "#1b2f54", "#2a4475", "#385a99",
        ),
    },
)
register_theme(
    "constitution_light",
    {
        "name": "День Конституции РФ (светлая)", "short_label": "12 Декабря",
        "holiday_group": "constitution", "holiday_title": "День Конституции РФ",
        "category": "festive", "base_mode": "Light", "season_label": "12 декабря",
        "description": "Торжественная светлая триколор-золотая палитра, золотой орнамент по границам и сияние",
        "icon_kind": "constitution", "icon_tone": "blue", "festive_effect": "constitution",
        "version_suffix": " ✦", "header_accent": "#b45309",
        "swatches": ("#dce6f5", "#f8faff", "#b45309", "#1d4ed8"),
        "pill_colors": ("#fef0c7", "#b45309", "#1e3a8a"),
        "btn_theme_colors": ("#e1eafe", "#cbdafa", "#b45309", "#1e3a8a"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["constitution_light"],
        "palette_overrides": _make_light_palette(
            "#dce6f5", "#f8faff", "#a4b9db", "#bacbe6", "#cfdcf0", "#90a9d1",
            "#e4ecf9", "#d2dff5", "#cbddf9", "#1e3a8a", "#eff4fc", "#e4eefb",
            "#d5e4fa", "#b45309", "#e7effa", "#d8e4f6", "#c2d4f0",
        ),
    },
)

# 9. Ведомственная / Торжественная (Тёмная + Светлая)
register_theme(
    "official_dark",
    {
        "name": "Ведомственная (тёмная)", "short_label": "Ведомств.",
        "holiday_group": "official", "holiday_title": "Ведомственная / Торжественная",
        "category": "festive", "base_mode": "Dark", "season_label": "По выбору",
        "description": "Благородная изумрудно-золотая кабинетная палитра, золотая рамка и деликатное сияние",
        "icon_kind": "shield", "icon_tone": "green", "festive_effect": "official",
        "version_suffix": " ◆", "header_accent": "#10b981",
        "swatches": ("#091c17", "#122e26", "#10b981", "#fbbf24"),
        "pill_colors": ("#153d31", "#fbbf24", "#d1fae5"),
        "btn_theme_colors": ("#13382d", "#1b4f40", "#10b981", "#d1fae5"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["official_dark"],
        "palette_overrides": _make_dark_palette(
            "#091c17", "#122e26", "#2f6b59", "#224f42", "#0c241d", "#0e2921", "#3a806b",
            "#102b23", "#183d32", "#225445", "#245e4c", "#14332a", "#15362c", "#1e4a3d",
            "#1f5243", "#10b981", "#0c241d", "#173a30", "#245446", "#31705d",
        ),
    },
)
register_theme(
    "official_light",
    {
        "name": "Ведомственная (светлая)", "short_label": "Ведомств.",
        "holiday_group": "official", "holiday_title": "Ведомственная / Торжественная",
        "category": "festive", "base_mode": "Light", "season_label": "По выбору",
        "description": "Строгая светлая малахитово-золотая кабинетная палитра, золотая рамка и лёгкое сияние",
        "icon_kind": "shield", "icon_tone": "green", "festive_effect": "official",
        "version_suffix": " ◆", "header_accent": "#047857",
        "swatches": ("#d7eee6", "#f4fbf8", "#047857", "#b45309"),
        "pill_colors": ("#d1f3e5", "#047857", "#065f46"),
        "btn_theme_colors": ("#d7f2e7", "#bce8d6", "#047857", "#064e3b"),
        "card_pastel_palette": FESTIVE_CARD_PASTEL_PALETTES["official_light"],
        "palette_overrides": _make_light_palette(
            "#d7eee6", "#f4fbf8", "#93c7b4", "#acd6c7", "#c6e5da", "#7fb8a3",
            "#dff3eb", "#c9e8dc", "#c2e8d8", "#064e3b", "#ebf8f3", "#dff3eb",
            "#cdebe0", "#047857", "#e3f4ee", "#d0ebe1", "#b8dfd1",
        ),
    },
)


# 6-цветная акцентная палитра для графического выделения связанных дел в реестре
# Формат: active (яркий цвет активной связи/скобки), soft (спокойная линия), pill_bg/pill_fg (бейдж 🔗 #ID)
LINK_GROUP_PALETTES: dict[str, tuple[dict[str, str], ...]] = {
    "Light": (
        {"active": "#0e7490", "soft": "#54a8ba", "pill_bg": "#d2f1f6", "pill_fg": "#0b586e"},  # 1. Бирюзовый
        {"active": "#7c3aed", "soft": "#a383e8", "pill_bg": "#ebe3fe", "pill_fg": "#5b21b6"},  # 2. Фиолетовый
        {"active": "#e11d48", "soft": "#e87891", "pill_bg": "#ffe1e8", "pill_fg": "#9f1239"},  # 3. Малиновый
        {"active": "#4338ca", "soft": "#7f86db", "pill_bg": "#e0e5ff", "pill_fg": "#312e81"},  # 4. Индиго
        {"active": "#d97706", "soft": "#e0a552", "pill_bg": "#fef0c7", "pill_fg": "#92400e"},  # 5. Янтарный
        {"active": "#059669", "soft": "#57be9c", "pill_bg": "#d1fae5", "pill_fg": "#065f46"},  # 6. Изумрудный
    ),
    "Dark": (
        {"active": "#22d3ee", "soft": "#348496", "pill_bg": "#12343d", "pill_fg": "#67e8f9"},  # 1. Бирюзовый
        {"active": "#a78bfa", "soft": "#6c569e", "pill_bg": "#2b1e4a", "pill_fg": "#ddd6fe"},  # 2. Фиолетовый
        {"active": "#fb7185", "soft": "#994657", "pill_bg": "#451924", "pill_fg": "#fecdd3"},  # 3. Малиновый
        {"active": "#818cf8", "soft": "#545da6", "pill_bg": "#1f2554", "pill_fg": "#c7d2fe"},  # 4. Индиго
        {"active": "#fbbf24", "soft": "#9e7730", "pill_bg": "#422c0c", "pill_fg": "#fde68a"},  # 5. Янтарный
        {"active": "#34d399", "soft": "#338c6e", "pill_bg": "#10382a", "pill_fg": "#a7f3d0"},  # 6. Изумрудный
    ),
}

# Палитры цветных маркеров (фон, контрастный цвет текста) для темной и светлой тем
HIGHLIGHT_PALETTES: dict[str, dict[str, tuple[str, str]]] = {
    "Dark": {
        "yellow": ("#eab308", "#0f172a"),
        "green": ("#22c55e", "#052e16"),
        "blue": ("#38bdf8", "#082f49"),
        "pink": ("#f472b6", "#3b0724"),
        "orange": ("#f97316", "#1c0a00"),
    },
    "Light": {
        "yellow": ("#fef08a", "#111827"),
        "green": ("#bbf7d0", "#111827"),
        "blue": ("#bae6fd", "#111827"),
        "pink": ("#fbcfe8", "#111827"),
        "orange": ("#fed7aa", "#111827"),
    },
}

HIGHLIGHT_SWATCHES: tuple[tuple[str, str, str, str], ...] = (
    ("yellow", "Жёлтый маркер", "#facc15", "#eab308"),
    ("green", "Зелёный маркер", "#4ade80", "#22c55e"),
    ("blue", "Голубой маркер", "#38bdf8", "#0ea5e9"),
    ("pink", "Розовый маркер", "#f472b6", "#ec4899"),
    ("orange", "Оранжевый маркер", "#fb923c", "#f97316"),
)

_RT_HL_TAGS: tuple[str, ...] = tuple(f"rt_hl_{c}" for c in HIGHLIGHT_COLORS)
_RT_FONT_TAGS: tuple[str, ...] = ("rt_n", "rt_b", "rt_i", "rt_bi")
_RT_ALL_TAGS: tuple[str, ...] = (
    "rt_flag_b",
    "rt_flag_i",
    "rt_u",
    *_RT_FONT_TAGS,
    *_RT_HL_TAGS,
)


def _resolve_widget_font_spec(text_widget: tk.Text, fallback_px: int = 12) -> tuple[str, int]:
    """Определяет семейство и размер шрифта tk.Text с сохранением DPI-масштабирования."""
    try:
        actual = tkfont.Font(font=text_widget.cget("font")).actual()
        family = str(actual.get("family") or "Segoe UI")
        size = int(actual.get("size") or -fallback_px)
        return family, size
    except Exception:
        return "Segoe UI", -fallback_px


def configure_rich_text_tags(
    text_widget: tk.Text,
    theme_mode: str,
    fallback_px: int = 12,
    is_done: bool = False,
) -> None:
    """Настраивает теги жирности, курсива, подчеркивания и цветных маркеров на tk.Text."""
    family, size = _resolve_widget_font_spec(text_widget, fallback_px=fallback_px)
    over = 1 if is_done else 0

    text_widget.tag_configure("rt_n", font=(family, size), overstrike=over)
    text_widget.tag_configure("rt_b", font=(family, size, "bold"), overstrike=over)
    text_widget.tag_configure("rt_i", font=(family, size, "italic"), overstrike=over)
    text_widget.tag_configure("rt_bi", font=(family, size, "bold italic"), overstrike=over)
    text_widget.tag_configure("rt_u", underline=True)
    # Логические теги состояния (визуальных параметров не задают)
    text_widget.tag_configure("rt_flag_b")
    text_widget.tag_configure("rt_flag_i")

    hl_map = HIGHLIGHT_PALETTES.get(theme_mode, HIGHLIGHT_PALETTES["Dark"])
    for color_key in HIGHLIGHT_COLORS:
        bg, fg = hl_map[color_key]
        text_widget.tag_configure(f"rt_hl_{color_key}", background=bg, foreground=fg)

    # Выделение мышью всегда поверх маркера
    try:
        text_widget.tag_raise("sel")
    except tk.TclError:
        pass


def sync_rich_font_tags(text_widget: tk.Text) -> None:
    """Синхронизирует визуальные шрифтовые теги (rt_n/rt_b/rt_i/rt_bi) по логическим rt_flag_b и rt_flag_i."""
    for ftag in _RT_FONT_TAGS:
        text_widget.tag_remove(ftag, "1.0", "end")

    dump_items = text_widget.dump("1.0", "end-1c", text=True, tag=True)
    active: set[str] = set()
    for key, val, idx in dump_items:
        if key == "tagon":
            active.add(val)
        elif key == "tagoff":
            active.discard(val)
        elif key == "text" and val:
            has_b = "rt_flag_b" in active
            has_i = "rt_flag_i" in active
            if has_b and has_i:
                ftag = "rt_bi"
            elif has_b:
                ftag = "rt_b"
            elif has_i:
                ftag = "rt_i"
            else:
                ftag = "rt_n"
            text_widget.tag_add(ftag, idx, f"{idx}+{len(val)}c")

    try:
        text_widget.tag_raise("sel")
    except tk.TclError:
        pass


def load_rich_text_into_widget(
    text_widget: tk.Text,
    markup: str,
    theme_mode: str,
    fallback_px: int = 12,
    is_done: bool = False,
) -> None:
    """Загружает строку (обычную или с тегами форматирования) в tk.Text с сохранением стилей."""
    prev_state = str(text_widget.cget("state"))
    if prev_state == "disabled":
        text_widget.configure(state="normal")

    text_widget.delete("1.0", "end")
    configure_rich_text_tags(text_widget, theme_mode, fallback_px=fallback_px, is_done=is_done)

    runs = parse_rich_text(markup)
    for run in runs:
        tags: list[str] = []
        if run["bold"] and run["italic"]:
            tags.extend(["rt_flag_b", "rt_flag_i", "rt_bi"])
        elif run["bold"]:
            tags.extend(["rt_flag_b", "rt_b"])
        elif run["italic"]:
            tags.extend(["rt_flag_i", "rt_i"])
        else:
            tags.append("rt_n")

        if run["underline"]:
            tags.append("rt_u")
        if run["highlight"] in HIGHLIGHT_COLORS:
            tags.append(f"rt_hl_{run['highlight']}")

        text_widget.insert("end", run["text"], tuple(tags))

    if prev_state == "disabled":
        text_widget.configure(state="disabled")


def serialize_rich_text_from_widget(text_widget: tk.Text) -> str:
    """Извлекает содержимое tk.Text вместе со всеми стилями в строку разметки для сохранения в БД."""
    dump_items = text_widget.dump("1.0", "end-1c", text=True, tag=True)
    active: set[str] = set()
    runs: list[dict[str, Any]] = []

    for key, val, _idx in dump_items:
        if key == "tagon":
            active.add(val)
        elif key == "tagoff":
            active.discard(val)
        elif key == "text" and val:
            hl_color: Optional[str] = None
            for c in HIGHLIGHT_COLORS:
                if f"rt_hl_{c}" in active:
                    hl_color = c
                    break
            runs.append(
                {
                    "text": val,
                    "bold": "rt_flag_b" in active,
                    "italic": "rt_flag_i" in active,
                    "underline": "rt_u" in active,
                    "highlight": hl_color,
                }
            )
    return serialize_rich_runs(runs)


def _range_all_has_tag(text_widget: tk.Text, start: str, end: str, tag_name: str) -> bool:
    """Возвращает True, если каждый символ в диапазоне [start, end) имеет тег tag_name."""
    active: set[str] = set(text_widget.tag_names(start))
    dump_items = text_widget.dump(start, end, text=True, tag=True)
    saw_text = False
    for key, val, _idx in dump_items:
        if key == "tagon":
            active.add(val)
        elif key == "tagoff":
            active.discard(val)
        elif key == "text" and val:
            saw_text = True
            if tag_name not in active:
                return False
    return saw_text


def apply_rich_format_action(
    text_widget: tk.Text,
    action: str,
    color: Optional[str] = None,
    theme_mode: str = "Dark",
    on_no_selection: Optional[Callable[[], None]] = None,
) -> bool:
    """
    Применяет форматирование к выделенному фрагменту в tk.Text:
      action: 'bold' | 'italic' | 'underline' | 'highlight' | 'clear_highlight' | 'clear_all'
    Возвращает True, если форматирование применено.
    """
    if str(text_widget.cget("state")) == "disabled":
        return False

    try:
        sel_start = text_widget.index("sel.first")
        sel_end = text_widget.index("sel.last")
    except tk.TclError:
        if on_no_selection is not None:
            on_no_selection()
        return False

    if sel_start == sel_end:
        if on_no_selection is not None:
            on_no_selection()
        return False

    configure_rich_text_tags(text_widget, theme_mode)

    if action == "bold":
        if _range_all_has_tag(text_widget, sel_start, sel_end, "rt_flag_b"):
            text_widget.tag_remove("rt_flag_b", sel_start, sel_end)
        else:
            text_widget.tag_add("rt_flag_b", sel_start, sel_end)
        sync_rich_font_tags(text_widget)
    elif action == "italic":
        if _range_all_has_tag(text_widget, sel_start, sel_end, "rt_flag_i"):
            text_widget.tag_remove("rt_flag_i", sel_start, sel_end)
        else:
            text_widget.tag_add("rt_flag_i", sel_start, sel_end)
        sync_rich_font_tags(text_widget)
    elif action == "underline":
        if _range_all_has_tag(text_widget, sel_start, sel_end, "rt_u"):
            text_widget.tag_remove("rt_u", sel_start, sel_end)
        else:
            text_widget.tag_add("rt_u", sel_start, sel_end)
    elif action == "highlight" and color in HIGHLIGHT_COLORS:
        target_tag = f"rt_hl_{color}"
        already = _range_all_has_tag(text_widget, sel_start, sel_end, target_tag)
        for htag in _RT_HL_TAGS:
            text_widget.tag_remove(htag, sel_start, sel_end)
        if not already:
            text_widget.tag_add(target_tag, sel_start, sel_end)
    elif action == "clear_highlight":
        for htag in _RT_HL_TAGS:
            text_widget.tag_remove(htag, sel_start, sel_end)
    elif action == "clear_all":
        for tag in _RT_ALL_TAGS:
            text_widget.tag_remove(tag, sel_start, sel_end)
        sync_rich_font_tags(text_widget)

    # Сохраняем выделение, чтобы можно было сразу комбинировать (например, Жирный + Жёлтый маркер)
    text_widget.tag_remove("sel", "1.0", "end")
    text_widget.tag_add("sel", sel_start, sel_end)
    try:
        text_widget.tag_raise("sel")
    except tk.TclError:
        pass
    text_widget.focus_set()
    return True


def create_bordered_option_menu(
    parent: tk.Misc,
    values: list[str],
    variable: tk.StringVar,
    theme_mode: str = "Dark",
    command: Optional[Callable[[str], None]] = None,
    width: Optional[int] = None,
    height: int = 32,
    bg_color: Any = "transparent",
) -> tuple[ctk.CTkFrame, ctk.CTkOptionMenu]:
    """
    Создает выпадающий список CTkOptionMenu внутри четкой 1px рамки,
    чтобы элемент гарантированно выделялся на светлом и темном фонах.
    """
    palette = THEME_PALETTES.get(theme_mode, THEME_PALETTES["Dark"])
    wrapper_kw: dict[str, Any] = {
        "corner_radius": 8,
        "border_width": 1,
        "fg_color": palette["opt_fg"],
        "border_color": palette["opt_border"],
        "bg_color": bg_color,
        "height": height,
    }
    if width is not None:
        wrapper_kw["width"] = width

    wrapper = ctk.CTkFrame(parent, **wrapper_kw)
    wrapper.grid_columnconfigure(0, weight=1)
    wrapper.grid_rowconfigure(0, weight=1)
    if width is not None:
        wrapper.grid_propagate(False)

    opt_kw: dict[str, Any] = {
        "values": values,
        "variable": variable,
        "height": max(24, height - 2),
        "corner_radius": 7,
        "fg_color": palette["opt_fg"],
        "button_color": palette["opt_btn"],
        "button_hover_color": palette["opt_btn_hover"],
        "text_color": palette["opt_text"],
        "dropdown_fg_color": palette["opt_dropdown_fg"],
        "dropdown_hover_color": palette["opt_dropdown_hover"],
        "dropdown_text_color": palette["opt_dropdown_text"],
    }
    if command is not None:
        opt_kw["command"] = command
    if width is not None:
        opt_kw["width"] = max(60, width - 2)

    opt = ctk.CTkOptionMenu(wrapper, **opt_kw)
    opt.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
    return wrapper, opt


# Палитры для раздельных кнопок-переключателей и вкладок (Светлая и Тёмная темы)
# Каждый элемент: active/inactive -> bg, hover, border, text
DISTINCT_BUTTON_PALETTES: dict[str, dict[str, dict[str, dict[str, str]]]] = {
    "blue": {
        "Light": {
            "active":   {"bg": "#2563eb", "hover": "#1d4ed8", "border": "#1e40af", "text": "#ffffff"},
            "inactive": {"bg": "#e8f1fc", "hover": "#d3e5fa", "border": "#88acda", "text": "#1e3a63"},
        },
        "Dark": {
            "active":   {"bg": "#2563eb", "hover": "#1d4ed8", "border": "#93c5fd", "text": "#ffffff"},
            "inactive": {"bg": "#17253a", "hover": "#203350", "border": "#3c5c8a", "text": "#bfdbfe"},
        },
    },
    "green": {
        "Light": {
            "active":   {"bg": "#1e824c", "hover": "#166c3e", "border": "#145c35", "text": "#ffffff"},
            "inactive": {"bg": "#e7f5ed", "hover": "#d2edde", "border": "#86bfa2", "text": "#165c3a"},
        },
        "Dark": {
            "active":   {"bg": "#1b6b43", "hover": "#228252", "border": "#4ade80", "text": "#ffffff"},
            "inactive": {"bg": "#162a23", "hover": "#1e3a30", "border": "#366857", "text": "#a7f3d0"},
        },
    },
    "amber": {
        "Light": {
            "active":   {"bg": "#b85d0b", "hover": "#9c4e08", "border": "#854106", "text": "#ffffff"},
            "inactive": {"bg": "#f8f0e2", "hover": "#f1e1c6", "border": "#d2b07d", "text": "#6e4612"},
        },
        "Dark": {
            "active":   {"bg": "#b45309", "hover": "#c9610e", "border": "#fcd34d", "text": "#ffffff"},
            "inactive": {"bg": "#2b2318", "hover": "#3a2f20", "border": "#6b5438", "text": "#fde68a"},
        },
    },
    "violet": {
        "Light": {
            "active":   {"bg": "#6d48c7", "hover": "#5b38b0", "border": "#4c2c99", "text": "#ffffff"},
            "inactive": {"bg": "#f1ebfa", "hover": "#e3d6f6", "border": "#b196d8", "text": "#4c228a"},
        },
        "Dark": {
            "active":   {"bg": "#6d28d9", "hover": "#7c3aed", "border": "#c4b5fd", "text": "#ffffff"},
            "inactive": {"bg": "#241d36", "hover": "#31284a", "border": "#594880", "text": "#ddd6fe"},
        },
    },
    "indigo": {
        "Light": {
            "active":   {"bg": "#4348b8", "hover": "#363ba3", "border": "#2d318c", "text": "#ffffff"},
            "inactive": {"bg": "#eceffd", "hover": "#dce1fb", "border": "#96a6de", "text": "#2f3287"},
        },
        "Dark": {
            "active":   {"bg": "#3b429f", "hover": "#4952bd", "border": "#a5b4fc", "text": "#ffffff"},
            "inactive": {"bg": "#1d2238", "hover": "#272e4c", "border": "#48568a", "text": "#c7d2fe"},
        },
    },
    "teal": {
        "Light": {
            "active":   {"bg": "#0e7490", "hover": "#0b5e75", "border": "#094e61", "text": "#ffffff"},
            "inactive": {"bg": "#e5f4f6", "hover": "#cee9ed", "border": "#88c1ca", "text": "#0e5c70"},
        },
        "Dark": {
            "active":   {"bg": "#0e7490", "hover": "#118aab", "border": "#67e8f9", "text": "#ffffff"},
            "inactive": {"bg": "#15282f", "hover": "#1d3740", "border": "#305c6b", "text": "#a5f3fc"},
        },
    },
}


class DistinctButtonGroup(ctk.CTkFrame):
    """
    Группа визуально раздельных тактильных кнопок-переключателей (вместо слитного CTkSegmentedButton).
    Каждая кнопка имеет собственную чёткую рамку, индивидуальный пастельный тон и реальный промежуток.
    """

    def __init__(
        self,
        parent: tk.Misc,
        values: list[str],
        variable: Optional[tk.StringVar] = None,
        command: Optional[Callable[[str], None]] = None,
        height: int = 32,
        corner_radius: int = 9,
        font: Optional[ctk.CTkFont] = None,
        gap: int = 6,
        button_widths: Optional[dict[str, int]] = None,
        style_keys: Optional[dict[str, str]] = None,
        theme_mode: str = "Dark",
        surface_bg: Optional[str] = None,
    ) -> None:
        bg_init = surface_bg or THEME_PALETTES[theme_mode]["surface_bg"]
        super().__init__(parent, fg_color=bg_init, bg_color=bg_init, corner_radius=0)
        self._values = list(values)
        self._variable = variable
        self._command = command
        self._theme_mode = theme_mode
        self._surface_bg = bg_init
        self._style_keys = dict(style_keys or {})
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._button_icons: dict[str, tuple[Any, Any]] = {}
        self._current = (
            variable.get()
            if (variable is not None and variable.get() in self._values)
            else (self._values[0] if self._values else "")
        )

        btn_font = font if font is not None else ctk.CTkFont(size=12, weight="bold")
        widths_map = button_widths or {}

        for idx, val in enumerate(self._values):
            btn_kw: dict[str, Any] = {
                "text": val,
                "height": height,
                "corner_radius": corner_radius,
                "font": btn_font,
                "bg_color": bg_init,
                "command": lambda v=val: self._on_click(v),
            }
            if val in widths_map:
                btn_kw["width"] = widths_map[val]
            else:
                btn_kw["width"] = max(72, len(val) * 9 + 18)
            btn = ctk.CTkButton(self, **btn_kw)
            btn.pack(side="left", padx=(0, 0 if idx == len(self._values) - 1 else gap))
            self._buttons[val] = btn

        self._refresh_visuals()

    def get(self) -> str:
        return self._current

    def set(self, value: str) -> None:
        if value not in self._buttons:
            return
        self._current = value
        if self._variable is not None and self._variable.get() != value:
            self._variable.set(value)
        self._refresh_visuals()

    def _on_click(self, value: str) -> None:
        if value == self._current:
            return
        self.set(value)
        if self._command is not None:
            self._command(value)

    def apply_theme(self, theme_mode: str, surface_bg: Optional[str] = None) -> None:
        self._theme_mode = theme_mode
        self._surface_bg = surface_bg or THEME_PALETTES[theme_mode]["surface_bg"]
        self.configure(fg_color=self._surface_bg, bg_color=self._surface_bg)
        self._refresh_visuals()

    def set_button_icons(self, value: str, active_icon: Any, inactive_icon: Any) -> None:
        if value not in self._buttons:
            return
        self._button_icons[value] = (active_icon, inactive_icon)
        self._refresh_visuals()

    def set_button_tooltip(self, value: str, tip: Any) -> None:
        btn = self._buttons.get(value)
        if btn is not None:
            attach_tooltip(btn, tip)

    def _refresh_visuals(self) -> None:
        mode_key = "Dark" if self._theme_mode == "Dark" else "Light"
        for val, btn in self._buttons.items():
            if not btn.winfo_exists():
                continue
            skey = self._style_keys.get(val, "blue")
            pal = DISTINCT_BUTTON_PALETTES.get(skey, DISTINCT_BUTTON_PALETTES["blue"])[mode_key]
            is_active = val == self._current
            st = pal["active"] if is_active else pal["inactive"]
            cfg_kw: dict[str, Any] = {
                "fg_color": st["bg"],
                "hover_color": st["hover"],
                "border_color": st["border"],
                "border_width": 2 if is_active else 1,
                "text_color": st["text"],
                "bg_color": self._surface_bg,
            }
            if val in self._button_icons:
                act_ic, inact_ic = self._button_icons[val]
                cfg_kw["image"] = act_ic if is_active else inact_ic
                cfg_kw["compound"] = "left"
            btn.configure(**cfg_kw)


class DistinctTabView(ctk.CTkFrame):
    """
    Контейнер вкладок с раздельными чёткими кнопками над рабочей областью (вместо слитного CTkTabview).
    Каждая вкладка оформлена как самостоятельная кнопка с рамкой, интервалом, пастельным акцентом и
    контрастным переключением активной/неактивной HiDPI-иконки.
    """

    def __init__(
        self,
        parent: tk.Misc,
        corner_radius: int = 11,
        border_width: int = 1,
        border_color: Any = SURFACE_BORDER,
        fg_color: Any = SCROLL_BG,
        command: Optional[Callable[[], None]] = None,
        theme_mode: str = "Dark",
        surface_bg: Optional[str] = None,
        tab_height: int = 36,
        tab_font: Optional[ctk.CTkFont] = None,
        gap: int = 6,
    ) -> None:
        bg_init = surface_bg or THEME_PALETTES[theme_mode]["surface_bg"]
        super().__init__(parent, fg_color=bg_init, bg_color=bg_init, corner_radius=0)
        self._command = command
        self._theme_mode = theme_mode
        self._surface_bg = bg_init
        self._content_bg = fg_color
        self._content_border = border_color
        self._tab_height = tab_height
        self._tab_font = tab_font if tab_font is not None else ctk.CTkFont(size=12, weight="bold")
        self._gap = gap

        self._tab_order: list[str] = []
        self._tab_buttons: dict[str, ctk.CTkButton] = {}
        self._tab_frames: dict[str, ctk.CTkFrame] = {}
        self._tab_styles: dict[str, str] = {}
        self._tab_icons: dict[str, tuple[Any, Any]] = {}
        self._current: str = ""

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)

        self._tab_bar = ctk.CTkFrame(self, fg_color=bg_init, bg_color=bg_init, corner_radius=0)
        self._tab_bar.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        self._content_frame = ctk.CTkFrame(
            self,
            corner_radius=corner_radius,
            border_width=border_width,
            fg_color=fg_color,
            bg_color=bg_init,
            border_color=border_color,
        )
        self._content_frame.grid(row=1, column=0, sticky="nsew")
        self._content_frame.grid_columnconfigure(0, weight=1)
        self._content_frame.grid_rowconfigure(0, weight=1)

    def add(self, name: str, style_key: str = "blue") -> ctk.CTkFrame:
        idx = len(self._tab_order)
        self._tab_order.append(name)
        self._tab_styles[name] = style_key

        btn = ctk.CTkButton(
            self._tab_bar,
            text=name,
            width=20,
            height=self._tab_height,
            corner_radius=10,
            font=self._tab_font,
            bg_color=self._surface_bg,
            command=lambda n=name: self._on_tab_click(n),
        )
        self._tab_buttons[name] = btn
        self._relayout_tab_bar()

        frame = ctk.CTkFrame(
            self._content_frame,
            corner_radius=0,
            fg_color=self._content_bg,
            bg_color=self._content_bg,
        )
        self._tab_frames[name] = frame

        if not self._current:
            self._current = name
            frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        else:
            frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
            frame.grid_remove()

        self._refresh_tab_buttons()
        return frame

    def _relayout_tab_bar(self) -> None:
        total = len(self._tab_order)
        for idx, name in enumerate(self._tab_order):
            self._tab_bar.grid_columnconfigure(idx, weight=1)
            pad_r = 0 if idx == total - 1 else self._gap
            self._tab_buttons[name].grid(row=0, column=idx, sticky="ew", padx=(0, pad_r))

    def get(self) -> str:
        return self._current

    def set(self, name: str) -> None:
        if name not in self._tab_frames:
            return
        if name != self._current:
            prev = self._tab_frames.get(self._current)
            if prev is not None and prev.winfo_exists():
                prev.grid_remove()
            self._current = name
            cur = self._tab_frames[name]
            if cur.winfo_exists():
                cur.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
                cur.tkraise()
        self._refresh_tab_buttons()

    def _on_tab_click(self, name: str) -> None:
        if name == self._current:
            return
        self.set(name)
        if self._command is not None:
            self._command()

    def set_tab_icons(self, name: str, active_icon: Any, inactive_icon: Any) -> None:
        if name not in self._tab_buttons:
            return
        self._tab_icons[name] = (active_icon, inactive_icon)
        self._refresh_tab_buttons()

    def set_tab_tooltip(self, name: str, tip: Any) -> None:
        btn = self._tab_buttons.get(name)
        if btn is not None:
            attach_tooltip(btn, tip)

    def set_tab_label(self, name: str, display_text: str) -> None:
        btn = self._tab_buttons.get(name)
        if btn is not None and btn.winfo_exists():
            btn.configure(text=display_text)

    def set_tabs_state(self, state: str) -> None:
        for btn in self._tab_buttons.values():
            if btn.winfo_exists():
                btn.configure(state=state)

    def configure(self, require_redraw: bool = False, **kwargs: Any) -> None:  # type: ignore[override]
        if "state" in kwargs:
            self.set_tabs_state(str(kwargs.pop("state")))
        content_bg = kwargs.pop("fg_color", None)
        border_col = kwargs.pop("border_color", None)
        if content_bg is not None:
            self._content_bg = content_bg
            if hasattr(self, "_content_frame") and self._content_frame.winfo_exists():
                self._content_frame.configure(fg_color=content_bg)
            for frm in getattr(self, "_tab_frames", {}).values():
                if frm.winfo_exists():
                    frm.configure(fg_color=content_bg, bg_color=content_bg)
        if border_col is not None:
            self._content_border = border_col
            if hasattr(self, "_content_frame") and self._content_frame.winfo_exists():
                self._content_frame.configure(border_color=border_col)
        if kwargs:
            super().configure(require_redraw=require_redraw, **kwargs)

    def apply_theme(
        self,
        theme_mode: str,
        content_bg: str,
        border_color: str,
        surface_bg: Optional[str] = None,
    ) -> None:
        self._theme_mode = theme_mode
        self._surface_bg = surface_bg or THEME_PALETTES[theme_mode]["surface_bg"]
        self._content_bg = content_bg
        self._content_border = border_color

        super().configure(fg_color=self._surface_bg, bg_color=self._surface_bg)
        if self._tab_bar.winfo_exists():
            self._tab_bar.configure(fg_color=self._surface_bg, bg_color=self._surface_bg)
        if self._content_frame.winfo_exists():
            self._content_frame.configure(
                fg_color=content_bg,
                bg_color=self._surface_bg,
                border_color=border_color,
            )
        for frm in self._tab_frames.values():
            if frm.winfo_exists():
                frm.configure(fg_color=content_bg, bg_color=content_bg)
        self._refresh_tab_buttons()

    def _refresh_tab_buttons(self) -> None:
        mode_key = "Dark" if self._theme_mode == "Dark" else "Light"
        for name, btn in self._tab_buttons.items():
            if not btn.winfo_exists():
                continue
            skey = self._tab_styles.get(name, "blue")
            pal = DISTINCT_BUTTON_PALETTES.get(skey, DISTINCT_BUTTON_PALETTES["blue"])[mode_key]
            is_active = name == self._current
            st = pal["active"] if is_active else pal["inactive"]
            cfg_kw: dict[str, Any] = {
                "fg_color": st["bg"],
                "hover_color": st["hover"],
                "border_color": st["border"],
                "border_width": 2 if is_active else 1,
                "text_color": st["text"],
                "bg_color": self._surface_bg,
            }
            if name in self._tab_icons:
                act_ic, inact_ic = self._tab_icons[name]
                cfg_kw["image"] = act_ic if is_active else inact_ic
                cfg_kw["compound"] = "left"
            btn.configure(**cfg_kw)


class RichTextToolbar(ctk.CTkFrame):
    """Панель инструментов форматирования текста (Ж, К, Ч, цветные маркеры, сброс)."""

    def __init__(
        self,
        parent: tk.Misc,
        target_textbox: ctk.CTkTextbox,
        get_theme: Callable[[], str],
        on_hint: Optional[Callable[[str], None]] = None,
        compact: bool = False,
        bg_color: Any = "transparent",
    ) -> None:
        super().__init__(parent, fg_color="transparent", bg_color=bg_color)
        self.target_textbox = target_textbox
        self.get_theme = get_theme
        self.on_hint = on_hint
        self.compact = compact
        self._controls: list[ctk.CTkButton] = []

        btn_h = 24 if compact else 28
        btn_w = 28 if compact else 32
        swatch_w = 20 if compact else 24
        font_sz = 11 if compact else 12

        btn_b = ctk.CTkButton(
            self,
            text="Ж",
            width=btn_w,
            height=btn_h,
            border_width=1,
            border_color=("#94a3b8", "#475569"),
            font=ctk.CTkFont(size=font_sz, weight="bold"),
            fg_color=("#ffffff", "#263247"),
            hover_color=("#dbeafe", "#334155"),
            text_color=("#0f172a", "#f8fafc"),
            command=lambda: self._apply("bold"),
        )
        btn_b.pack(side="left", padx=(0, 3))
        attach_tooltip(btn_b, "Полужирный шрифт (Ctrl+B)\nВыделить выбранный фрагмент жирным начертанием")
        self._controls.append(btn_b)

        btn_i = ctk.CTkButton(
            self,
            text="К",
            width=btn_w,
            height=btn_h,
            border_width=1,
            border_color=("#94a3b8", "#475569"),
            font=ctk.CTkFont(size=font_sz, slant="italic"),
            fg_color=("#ffffff", "#263247"),
            hover_color=("#dbeafe", "#334155"),
            text_color=("#0f172a", "#f8fafc"),
            command=lambda: self._apply("italic"),
        )
        btn_i.pack(side="left", padx=(0, 3))
        attach_tooltip(btn_i, "Курсив (Ctrl+I)\nВыделить выбранный фрагмент курсивным начертанием")
        self._controls.append(btn_i)

        btn_u = ctk.CTkButton(
            self,
            text="Ч",
            width=btn_w,
            height=btn_h,
            border_width=1,
            border_color=("#94a3b8", "#475569"),
            font=ctk.CTkFont(size=font_sz, underline=True),
            fg_color=("#ffffff", "#263247"),
            hover_color=("#dbeafe", "#334155"),
            text_color=("#0f172a", "#f8fafc"),
            command=lambda: self._apply("underline"),
        )
        btn_u.pack(side="left", padx=(0, 7))
        attach_tooltip(btn_u, "Подчёркивание (Ctrl+U)\nПодчеркнуть выделенный фрагмент текста")
        self._controls.append(btn_u)

        self._labels: list[ctk.CTkLabel] = []
        lbl_mk = ctk.CTkLabel(
            self,
            text="Маркер:",
            font=ctk.CTkFont(size=11),
            text_color=("#475569", "#94a3b8"),
        )
        lbl_mk.pack(side="left", padx=(0, 4))
        self._labels.append(lbl_mk)

        for color_key, _label, fg_hex, hover_hex in HIGHLIGHT_SWATCHES:
            sw = ctk.CTkButton(
                self,
                text="",
                width=swatch_w,
                height=btn_h - 4,
                corner_radius=5,
                fg_color=fg_hex,
                hover_color=hover_hex,
                border_width=1,
                border_color=("#64748b", "#1e293b"),
                command=lambda ck=color_key: self._apply("highlight", ck),
            )
            sw.pack(side="left", padx=(0, 3))
            attach_tooltip(sw, f"{_label}\nПодсветить выделенный фрагмент цветом")
            self._controls.append(sw)

        btn_no_hl = ctk.CTkButton(
            self,
            text="⊘",
            width=btn_w - 2,
            height=btn_h,
            border_width=1,
            border_color=("#94a3b8", "#475569"),
            font=ctk.CTkFont(size=font_sz),
            fg_color=("#ffffff", "#263247"),
            hover_color=("#dbeafe", "#334155"),
            text_color=("#334155", "#cbd5e1"),
            command=lambda: self._apply("clear_highlight"),
        )
        btn_no_hl.pack(side="left", padx=(2, 4))
        attach_tooltip(btn_no_hl, "Снять цветной маркер\nУбрать цветовую заливку с выделенного фрагмента")
        self._controls.append(btn_no_hl)

        btn_clear = ctk.CTkButton(
            self,
            text="Сброс",
            width=52 if compact else 60,
            height=btn_h,
            font=ctk.CTkFont(size=11),
            fg_color=("#ffffff", "#1c2432"),
            border_width=1,
            border_color=("#94a3b8", "#475569"),
            hover_color=("#dbeafe", "#334155"),
            text_color=("#1e293b", "#cbd5e1"),
            command=lambda: self._apply("clear_all"),
        )
        btn_clear.pack(side="left")
        attach_tooltip(btn_clear, "Сбросить всё форматирование\nОчистить жирность, курсив, подчёркивание и маркеры у выделения")
        self._controls.append(btn_clear)

        if not compact:
            lbl_h = ctk.CTkLabel(
                self,
                text="Выделите текст (Ctrl+B / I / U)",
                font=ctk.CTkFont(size=11),
                text_color=("#64748b", "#94a3b8"),
            )
            lbl_h.pack(side="right", padx=(6, 0))
            self._labels.append(lbl_h)

    def set_surface_bg(self, bg_hex: str) -> None:
        """Синхронизирует фон панели форматирования и её кнопок с пастельным фоном родительской карточки."""
        self.configure(fg_color=bg_hex, bg_color=bg_hex)
        for lbl in self._labels:
            if lbl.winfo_exists():
                lbl.configure(fg_color=bg_hex, bg_color=bg_hex)
        for btn in self._controls:
            if btn.winfo_exists():
                btn.configure(bg_color=bg_hex)

    def set_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for btn in self._controls:
            btn.configure(state=state)

    def _notify_no_selection(self) -> None:
        if self.on_hint is not None:
            self.on_hint("Сначала выделите фрагмент текста мышью, затем нажмите кнопку форматирования.")

    def _apply(self, action: str, color: Optional[str] = None) -> None:
        inner = self.target_textbox._textbox
        apply_rich_format_action(
            inner,
            action=action,
            color=color,
            theme_mode=self.get_theme(),
            on_no_selection=self._notify_no_selection,
        )


# =============================================================================
# Быстрая пиксельная прокрутка колесом мыши и автопрокрутка (v2.7)
# =============================================================================
# Причина прежней «очень медленной» прокрутки: на Windows CustomTkinter задаёт
# canvas.yscrollincrement = 1, поэтому yview_scroll(±1, "units") сдвигал список
# всего на 1 пиксель за щелчок колеса, а при наведении на текст этапа колесо
# обрабатывалось именно так. Теперь вся прокрутка идёт в пикселях и склеивается
# в один сдвиг за кадр, независимо от yscrollincrement.

SUBTASK_INPUT_MIN_HEIGHT: int = 56   # комфортная стартовая высота поля нового этапа (~2 строки)
SUBTASK_INPUT_MAX_HEIGHT: int = 210  # максимальная высота авторасширения (~8 строк)
WHEEL_STEP_PX: int = 96       # пикселей на один щелчок колеса (delta = 120)
WHEEL_COALESCE_MS: int = 8    # окно склейки быстрых событий колеса в один сдвиг
DRAG_AUTOSCROLL_MS: int = 20  # период автопрокрутки при перетаскивании этапа


def _wheel_steps(event: tk.Event) -> float:
    """Возвращает число «щелчков» колеса в событии (вверх > 0, вниз < 0)."""
    delta = getattr(event, "delta", 0) or 0
    if delta:
        if sys.platform == "darwin":
            return float(delta) / 4.0
        return float(delta) / 120.0
    num = getattr(event, "num", 0)
    if num == 4:
        return 1.0
    if num == 5:
        return -1.0
    return 0.0


def canvas_scroll_offset(canvas: Any) -> float:
    """Текущее вертикальное смещение tk.Canvas в пикселях (0, если содержимое помещается)."""
    try:
        first, last = canvas.yview()
        span = float(last) - float(first)
        if span <= 0.0 or span >= 1.0:
            return 0.0
        return float(first) * (float(canvas.winfo_height()) / span)
    except (tk.TclError, ValueError, ZeroDivisionError):
        return 0.0


def canvas_scroll_to_offset(canvas: Any, offset: float) -> bool:
    """Прокручивает tk.Canvas к смещению offset (пикселей) с ограничением по границам."""
    try:
        first, last = canvas.yview()
        span = float(last) - float(first)
        if span <= 0.0 or span >= 1.0:
            return False
        view_h = float(canvas.winfo_height())
        total = view_h / span
        current = float(first) * total
        target = min(max(float(offset), 0.0), total - view_h)
        if abs(target - current) < 0.5:
            return False
        canvas.yview_moveto(target / total)
        return True
    except (tk.TclError, ValueError, ZeroDivisionError):
        return False


def canvas_scroll_pixels(canvas: Any, dy: float) -> bool:
    """Сдвигает tk.Canvas по вертикали на dy пикселей (dy > 0 — вниз). True, если позиция изменилась."""
    return canvas_scroll_to_offset(canvas, canvas_scroll_offset(canvas) + float(dy))


def _flush_wheel_scroll(canvas: Any) -> None:
    setattr(canvas, "_lp_wheel_after", None)
    dy = float(getattr(canvas, "_lp_wheel_pending", 0.0))
    setattr(canvas, "_lp_wheel_pending", 0.0)
    if not dy:
        return
    try:
        if not canvas.winfo_exists():
            return
    except tk.TclError:
        return
    canvas_scroll_pixels(canvas, dy)


def smooth_wheel_scroll(canvas: Any, event: tk.Event) -> None:
    """
    Быстрая прокрутка списка колесом мыши: события колеса накапливаются на несколько
    миллисекунд и применяются одним сдвигом, поэтому перерисовка тяжёлого списка
    с длинными текстами выполняется один раз за кадр, а не на каждый щелчок.
    """
    if canvas is None:
        return
    steps = _wheel_steps(event)
    if not steps:
        return
    pending = float(getattr(canvas, "_lp_wheel_pending", 0.0)) - steps * WHEEL_STEP_PX
    setattr(canvas, "_lp_wheel_pending", pending)
    if getattr(canvas, "_lp_wheel_after", None) is None:
        try:
            after_id = canvas.after(WHEEL_COALESCE_MS, lambda c=canvas: _flush_wheel_scroll(c))
        except tk.TclError:
            return
        setattr(canvas, "_lp_wheel_after", after_id)


class SmoothScrollableFrame(ctk.CTkScrollableFrame):
    """
    CTkScrollableFrame с быстрой и одинаковой пиксельной прокруткой колесом мыши
    над любым дочерним элементом (карточки, кнопки, подписи и текст этапов).
    """

    def _is_event_inside(self, widget: Any) -> bool:
        checker = getattr(self, "check_if_master_is_canvas", None)
        if callable(checker):
            try:
                return bool(checker(widget))
            except Exception:
                pass
        own = str(self)
        path = str(widget)
        return path == own or path.startswith(own + ".")

    def _mouse_wheel_all(self, event: tk.Event) -> None:  # type: ignore[override]
        canvas = getattr(self, "_parent_canvas", None)
        if canvas is None:
            return
        if not self._is_event_inside(event.widget):
            return
        if getattr(self, "_shift_pressed", False):
            base_handler = getattr(super(), "_mouse_wheel_all", None)
            if callable(base_handler):
                base_handler(event)
            return
        smooth_wheel_scroll(canvas, event)

    def sync_layout(self, reset_scroll: bool = False) -> None:
        """
        Принудительно синхронизирует ширину внутреннего фрейма и scrollregion канваса.
        Устраняет баг Tkinter/CustomTkinter с пустой или обрезанной областью после переключения вкладок.
        """
        try:
            if not self.winfo_exists():
                return
            canvas = getattr(self, "_parent_canvas", None)
            if canvas is None or not canvas.winfo_exists():
                return
            self.update_idletasks()
            cw = int(canvas.winfo_width())
            if cw > 24:
                own_path = str(self)
                for item_id in canvas.find_all():
                    if canvas.type(item_id) == "window":
                        try:
                            if canvas.itemcget(item_id, "window") == own_path:
                                canvas.itemconfigure(item_id, width=cw)
                                break
                        except tk.TclError:
                            continue
            self.update_idletasks()
            bbox = canvas.bbox("all")
            if bbox is not None:
                sr_w = max(1, cw, int(bbox[2]))
                sr_h = max(1, int(bbox[3]))
                canvas.configure(scrollregion=(0, 0, sr_w, sr_h))
            else:
                canvas.configure(scrollregion=(0, 0, max(1, cw), 1))
            if reset_scroll:
                canvas.yview_moveto(0.0)
        except tk.TclError:
            pass


class RichTextDisplay(tk.Text):
    """
    Виджет отображения форматированного текста (жирный, курсив, подчеркивание, маркеры)
    непосредственно в списках планера с автоподбором высоты и прокруткой родителя.
    """

    def __init__(
        self,
        parent: tk.Misc,
        markup: str,
        theme_mode: str,
        bg_color: str,
        fg_color: str,
        is_done: bool = False,
        on_click: Optional[Callable[[], None]] = None,
        scroll_canvas: Optional[tk.Canvas] = None,
        font_px: int = 12,
    ) -> None:
        super().__init__(
            parent,
            wrap="word",
            bd=0,
            highlightthickness=0,
            relief="flat",
            bg=bg_color,
            fg=fg_color,
            font=("Segoe UI", -font_px),
            padx=0,
            pady=1,
            spacing1=1,
            spacing3=1,
            height=1,
            width=10,
            cursor="hand2" if on_click else "arrow",
            takefocus=0,
            exportselection=False,
        )
        self._scroll_canvas = scroll_canvas
        self._on_click = on_click
        self._current_lines = 1
        self._resize_after_id: Optional[str] = None
        self._last_layout_width: int = -1

        load_rich_text_into_widget(
            self,
            markup=markup,
            theme_mode=theme_mode,
            fallback_px=font_px,
            is_done=is_done,
        )
        self.configure(state="disabled")

        self.bind("<Configure>", self._schedule_height_update, add="+")
        self.bind("<MouseWheel>", self._on_mousewheel, add="+")
        if on_click is not None:
            self.bind("<Button-1>", self._handle_click, add="+")

        self.after(30, self.update_height)
        self.after(120, self.update_height)

    def _handle_click(self, _event: tk.Event) -> str:
        if self._on_click is not None:
            self._on_click()
        return "break"

    def _on_mousewheel(self, event: tk.Event) -> str:
        # Колесо над текстом этапа/записи листает родительский список быстро (в пикселях)
        if self._scroll_canvas is not None:
            try:
                if self._scroll_canvas.winfo_exists():
                    smooth_wheel_scroll(self._scroll_canvas, event)
            except tk.TclError:
                pass
        return "break"

    def _schedule_height_update(self, event: Optional[tk.Event] = None) -> None:
        # <Configure> приходит и при смене высоты; пересчёт нужен только при смене ширины
        if event is not None and getattr(event, "width", None) == self._last_layout_width:
            return
        if self._resize_after_id is not None:
            try:
                self.after_cancel(self._resize_after_id)
            except tk.TclError:
                pass
        self._resize_after_id = self.after(25, self.update_height)

    def update_height(self, force: bool = False) -> None:
        self._resize_after_id = None
        if not self.winfo_exists():
            return
        try:
            width = int(self.winfo_width())
        except tk.TclError:
            return
        # Виджет ещё не показан (например, скрытая вкладка): при ширине в пару пикселей
        # число строк огромно, поэтому расчёт откладывается до реального <Configure>.
        if width < 30 or (not force and width == self._last_layout_width):
            return
        self._last_layout_width = width
        try:
            cnt = self.count("1.0", "end", "displaylines")
            if isinstance(cnt, tuple) and cnt and cnt[0]:
                lines = int(cnt[0])
            elif isinstance(cnt, int) and cnt > 0:
                lines = cnt
            else:
                lines = 1
        except tk.TclError:
            lines = max(1, int(self.index("end-1c").split(".")[0]))
        lines = max(1, lines)
        if lines != self._current_lines:
            self._current_lines = lines
            self.configure(height=lines)


# =============================================================================
# Встроенная HD-эмблема приложения (Весы правосудия, PNG со сглаживанием)
# =============================================================================

_BRAND_EMBLEM_PNG_128_B64: str = (
    "iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAYAAADDPmHLAAA23klEQVR42u2dd5xlVZXvv2vvc26u1IncZJCMIEkEJUlGDKA4"
    "ZtTnwzzqzJtxxoZ56ijGMaOi6DDiI0kQEAW6RQRBpUkNSOwGGuhUXXXzCXuv98e5t7qqY1V3ddMIm8+Gouqec3dYe8XfWhte"
    "bi+3l9tLt8kL9cUKgr68Ad1dEP6OV0MVUcXobAK9FKuzMC/v+tg2axZGL8WOrJFumsMpG3PTuSzbaDkTt5q/G+ZQWri8J+9L"
    "or0vsQ2vAqapUijUkqkn0hBZzRpdigXgDLxsJH4pG2XjwYyekD5JIXmsuE8b/yrvZf84ZtcwYJr3OiV1lAX8CyeMXjgZCIgI"
    "UWBlmVNdlgvkcVW5r1jSP4e50v1y6GB11Lrac89FzzsPv1kSQPfEd0+7Xk++kc8dk6bmzd5xlAg7lgsZGTunpA6cF7x/ITWR"
    "F54IRCCwirUQGEEE2rHivC60ht9bY65sJa3fTTuJapcQYPI4wqQs/aWXYs/sbHztpvIW3rt3qOfsXCB7WAOtWGlH4BGHomIQ"
    "IyoGFSP6ktUFBfAqeERVRb3PlkIEW8ipFPPZ9rRjnZ+3+jON5KelU9oLuuJhdaJ1kxNAdyB6PfmqLZ6jqv9UKsiWrUhptfFe"
    "xRuDyQfO5IMUa5TEWdqJpZUERKlVySb9kqIDVUSBnPVSzKUUgpTQOhQhSi2tOFCveGuUQogtFYRmW4fzgX6zXS98c+CNw0N6"
    "KXZD9QPZkAl0qFWbNxeOTB3/VczJ/rWmEiekHjH5wJtyLiHxhqcGe5m3cKrev3C6Pr60XxdVS1Jr500zziEC+hKTAwKoKoUw"
    "obcQ+WmVlu40bUj23map7L31Utlx2jCFMKURh7QT6w3qg4Cgryy0Yn0clc/0Ht/6FYDOwsh66gaynptvRLIvrP+2NMujnxPU"
    "NNukqRdbDJ2U8wnPDle46aHtufmhmf6ep7fQpY2iTX0OY4TAOEITaS7wtSAwy61oWxF5aWy+qkfzaSIDcSrlWPNB6i3eKVYS"
    "Bkptt/fWS+ToVzxlXr/nfHaYVqUVB7Riq0bUFfIEuRCShO8NPtf+1I7vpb2+ImHCC96V90/+iv6ppcLFpYKcvKyq6r2oEUxf"
    "MWLhcIVL7nwFl9+9m39qsBcx1hRCpWBb6bQ+d8/2WyZ377V9+uiW0/3gjCLJUGJsPVEJjKj3+ndNBMaIOqCAZ2rBuaEktM8u"
    "kYEHF9id5j8bvnLxsH1lKy2U2rHBe6db9jb0tP0eN+889EF2nrGcaiuP8+KtUR3oEduK9c60zZlTTms/tT5EIOuz+U9dW9ym"
    "L6fXFXLsN1QldYgthU6M8fzizj343pz99ZnlFS3kxeQDT18pfuiAXZNrjz+4fX+taXN/mpfb9bFn7V6DNbNzK2KGc1LxKiEv"
    "GTVAENE0sL6Rz5klAxX35I5bunkH7R49stVUX79lbn73ux7OnTxYCw6M0oBWpH5apS3ve80D8oEj7iO0jnqUw4hP+8oSpJ6n"
    "NHEn9p4UP6iKXZ1PYYMJoCtnll5b3CbM6Y25QPYarmuqmKCv2Gb+sj4+d/Xh3PLwdr6UdyYMDH3l+L43Hh799LB9ooUXXV8+"
    "/IEng+OHm+YVnhBByaSI7/iEX2q2gHT0HkGxKIKQUim4J3bfzt38zhMasxcsCnovuan4riVD4atTp9Rb1h+04yLzf99wG/tt"
    "u5TlzTxGNC0XCBQWqvGv7z02fnAinGBcBNBV+JbdMKXHSPOPxRx7D9dJFRMMlNrc/PBM/unyI1lULbnekrcivnbsge1vnnV0"
    "/Z6vXjpw6oPzgzMSH5aFFINDwGXbrcIKuf/SdAWh2uEJqqhRAvEEWImTXbbxV3/iLcOX3fFAfublt5b+MUntVo02rpRL7H+8"
    "4XbecuAjDLfygLpyAavoM85xxMCJ0fzxKoZmXETScelaaV5SKUhn8yWYUmnxq7m7cPZFxzHcCn2lqLa/kt514WeWvsd77PvO"
    "n/bTex8vvMc7X7badkYTjyqqalG1KAZV6XReYr0zbwyKydYEEU3Vatvhffi3p/Nv+cg3B/77kWeCHX/x2cUf2mpa/JtiHus9"
    "/uOXvE4vuHVfBsptULGNNmlgZFtBfqV/oTT64G4QB5g9i+Co80gHry/M6i3LuYNVTZyXcKAUceXcXfjk/3st+dB5kdDsvUP0"
    "3184e+llH/j6jM88O1g4whJh8E4R8xL2922IqegUrKPAQLk9778+MjTrRzeUD//j/cVPGlKttkI+d+qd8qEj72N5M4+g6dQ+"
    "CaoN/cnUk9tnj0cfkPE4eao3Fg4Xw63tCE2cmP5SJLMfnsn7LjpW84H3mMAesU/zaycf0rpn1kUDX20ldouA2GnGYV7e+A0U"
    "FYI6Ry6wxjXPObX6T0O1sHLxLeUvGUl1uJnja2feKm8/5G8MNgoE4tO+HgnqDX3r1FPal65LHzBrlfvz0CdnU0gdP0Axzgul"
    "0Mn8ZX185rLXEBj1mMC+Zu/m1w/ft/Xgv/x44MIoYYuAyCnYlzd/chiBIoEl9t5T+vbVA9/JBT79h2Ma/+wJpKcY66xrDuMv"
    "82fQU4hxKqbZVhXDt6rXM5156Ky1hN/XrANclikRPfXch3pKsnezRSqoNUb53FWHsqhadEFo7F47tC4+5dDW3C//T//3VH1O"
    "SHy2+V3NfvPrgmKNEtisW6OjLJHNsysYwakh0Qt/2/PV3lLaOmKf5tdEAhOnxn32V4fTjEIC600U43pKskWi+X+V8/Dn7rXm"
    "g2jWePrPxFevqUwTI/9aa6p6xPQVY/7nzt25+aFtfW/J26mV+C9f+2Dt/826qO/rquQF58nk/WbbrFG8KsN1WDqc9eE6eM0I"
    "YfNXC7waUr3g1z3nv/u46M6Z06Pri3nsvc9M8d+dvS89hQSvYofq6q2RDw3fnNudM/Cqq9/r1f5yzhysgLrAvbO3bKZHCT4f"
    "OLNwqMz3Zu+jpbxDxFe//uHh/3zX+X3/2k7sdEPqsvdtvqfIGmW4oRg8Jx7c5rNva/DZtzU48eA2Bs9wo0sEm3PPOIFTCp/8"
    "XuWLF3y6+v1Czj3dU3Tyszt29w8snEo5n4pz4stFKfjInCOCctnquYCsxjjNuOEc8ksbhfvyIbvU26JTy5H5yo0H8NUb9/f9"
    "ZczrD6p/wTtjb/hLz/8Jpd2V+ZutxW2NMtRQjt434T/e22KP7d0K8vfw0ALL535a5Jb7QvrLgvOyWWswgrpUi3afHev//Zp9"
    "kj//6NeVb1Wbxp91yKPmq2f8geWNvOZzCsryXGD36Dm+sXjWLMzKgJJVOcClGBF0OMq/rlyQXZttNB948+xwicv/srMv5jC9"
    "pejBtx/Tvvvmu8MPW9peVc3mbHNb8QzVPcfsF/HLf6uzx7aOuCHE1U5vCHts6/jlv9U5Zr+IobrHit+s/QiqGEvLz3sy9/Zd"
    "tnTLt5oSzy7lMdffN9M//NwUyvlU4gTfU5IpjvR0gHNft+p+r1Fee5UzrEVVxZfzCb+bN5P5yyrkQs/pR7R//OVLyqfHPteT"
    "BTWz2PZmyTBR4tTTW0z58nvbWIGoKVijWNvpRrPfCXz5vW16iylx6rvK1+baRUE91n7jyuJ7PnBa62eBTfxgMy/X3LsjhTDD"
    "FqRO1aVyRibbV/UMmpWVPzkTt/AaSs7psa1IBcGkznDzQ9t4Mcb0FqNHDt4jWfjQguDNlkhBzebrx1dElFrT89p9YnacqSRt"
    "QxhaRMb2MLQkbcOOM5XX7hNTa3pENvcYhVpDpAuXBkeLN7LlQPLHMDAy+29b+Wo7hzVqmhGCcmjjpuI2ch5+ZUT2mP+5rOPy"
    "LeeKe4dWtmtHooXQmQWDPcx9aroWQuXA3d3VP/tN8TWJC0qi6hmxoDZPVinqSVPHnts51ArOJaRxlTSuk8a1Tq+TxlWcS1Ar"
    "7LmdI00don4zdycDivdq5eKbwpOPPsBdWwhTHnm+n4eeHaCUSyVOxZeKUokTDgGY87q1EMAZ0ztqj/evKhVEvOIKoeOBZ6aw"
    "tF6wxSCKjz8wvv/BJ8zxQgbv29zDLYqi3uGcAxMQNxcz9PStDC+8fUwfevpW4uZiMAHOOdS7TABs/kFKY0iY/5w5+lW7p8+U"
    "w2hpI8qbu5+apjnrQfHWgHp/KMDr1qoDLOlOV/bvztuIcv8zU3ziA6b2Jvcvb2i+2rK7GlLd3M0+8Kj3BNYz9zGPuK5ir6sX"
    "F4A4mPtY9oz6LFy9ec9RRXA+SsMpcx8xW20z3f1JxfDAwineqSCCpE7xyL6r0wPGEsC8bGVSxy4uC+FI7AyPLelTY4QdtvR/"
    "veuh3K6eQDors9k376GnCLPneu57yNPTm7mrVm7OQ0+vcN9DntlzPT3F7NkXi7dYEf76WLDvHjv4uaH1PLGkh0YUYoxK4sAI"
    "M/UvhHIeXkcZuGa0/S/n4fVSrA2YljowohIllkXDBQnFs+dM9+gTC+1ebO6+khWHAxCMCHEifOI7Ec8tbhPasTxAgdDCc4vb"
    "fOI7EXGSPZNl7MmLYJ4qop5nF5u995jpns5JwrJa0dajACsqzgnO6bTlywdKKzNAszI8YWmOkvc6xTnBoNJKAmrtvAkldltv"
    "weBgVXYyuO7qviiCql4N/T2WOfcoP7yqSV9lLBdwHvoqwg+vajLnHqW/x+L1xRTIFBE8tSbbTyv7KB+mw404R6MdqjVZEo4Y"
    "qYhvTgHg3BUTC1Z+Va7ck2u343JgMqxOOzHaiAIJA9eYUU6TVsx0zbj/5p/Q2k06MYJ6Qz5vUMyaVACUUZ8x0mEg+uKgchyJ"
    "o284NVLI6ZJa2/a1kkCNqGiWgZQL8OV1OoLUicoo+W4MKiKEAUPL2tYmjkonD0FeDOuS/WMQMUCAjEGey5hpZH8LEDHZMyv9"
    "fTOHDahXE9SqWsrndLgDPB1N4KpWVtFqgvG9GoyhVU9V1GvuxQXg7Bo2wgpgkmTuVJ92PhKs+L2YUTBFfRFNVVFEXEwuZ317"
    "xE+wjhZMgMDEdvnqBq5KJxVs0y2NEQwGa7IDoD5BbIGw0J9ZCu0G6tudcLFgTEYom3SMk0Rrxoii4x95MKFTNPLz+g/VGkgd"
    "xPGmOlzaKUagNFoeY4Rw+p5MkV0Jw2z6SZIS6qMY42i0PJWS4NFNxv0FyIUQWFZroo5/j3Qlv8VkcoBJ2AdjlGoDekvKDtuN"
    "LgmgG/V7M3+pZ8ctEk46akeolIgXPUmztThbhOIMwi1ewUlHNbl+XoINBGNSurVbNu7WZ0N8ZrGh2hB6SuA3YSg6GNep7/qe"
    "uz+vx4YZUWoN5fUHOv7j7ITtpmbpsSKbIN6SiXwCa7E2x/CCv9CuPYVICEBUX4hrL+PAVxzAbf/lSJ1DxG2ycanA08uEz10Y"
    "8tu/WnpKwsQz5EbtSzeGMY4JbBIOIKK0ImXXbRw/+UxMsQiutYlTQkSBkObyZ4jqz2CC0ghRi4RE9WdoLt+CQu+2hJJsgtM/"
    "lgh23Ub5yWdijvpUjieftxTyWerAxm5m3QxqrERZHzijiFJvOU45JKXYA61a9vKup32T9I7lmrYHV6x6d5SqY/7mddOODcnW"
    "pNgDpxySUm85RDQLZE1wrRmlBUyeDjCanUxYBHQQLN5lrEnAyKoEtskMwrUpyJu4SoWM0d47v1CHelkPmMXoPWKFyN4QDjBZ"
    "q+6cp5TzXH1bSnMYcvkV2q4IWMkGslG7gEEJi9PHbPhoggiL07M8rU00nu5Xew9hCI0huOaPjlLO45zfsJOhTCYBbKAQUKWQ"
    "Vx6cn/L+LzVJPOTCzM6OU4i8ksJG7YkKqSYUe7ei0LcT6iLUxZ0eUejbiWLvVqSaZJ/d2OPxEHX8UGEgEAgf/UaT+59IKeYz"
    "6Pr6guA2SzNQOgwvDAVbEp54MmXr6ZYlQ44z/20piZOV3LSTz4qSxPOTfy5wwCv3IyjOIG0t6piBW1CathV3z13E+77cJgw3"
    "biBIREkjz4WfncIr98jz2IKEXXYP2Wa6WcGYNtG+BOM7/Bn8MAsCrocOAHivFHLCZ87MYfPCB788xIffVOKNb6yw4zZ5Lrm+"
    "RW9/0BENkzx91cwMbQpPPTGPfbd7FhvuSqEyI3MERS3SpXN56onl3PvYLvSUNDPDNgJBGqPUap4jDwjZ95UF7p4bcc7XhvjD"
    "j6bz0Tfl+fnvYqIkEwnjleNjTr1zZIlZmxEHsAYGq/CGwwP23t/y1ztjbr4robfU5o2nlvnUWyv85k4lnwtQ6fIKmaRz300H"
    "81n2vTXEQ49TbS8kzBUzAohb9BbaBHYalUqecinL2u4GkybTW2+NkvqUT721jK0IF/2mxZ1/Trn+DzFvOL3A244O+M5VMH1g"
    "Q7yCk8kBxsiUTvLPRBZFM2MmCJT/dbIBC1+/PCJfCPj9vY677og5+LAcJxxW5Ko/KlN6g071iMlZeOlyLE1BfHaqTQ4QXNLo"
    "kmj2OxGQAIxBpBMgmkQuYEWpNRyH7B1w8tF5FtyfcNUfUooDId+6IuK0Y/N84ETDxTcpSaoYsx4cYIJa4Ea3AoxRqnXPEfvA"
    "aw4VHprr+N2fPQN9IfV2wHeuisHCB0/JkQsDMAHG5iavBznEhhgbIiboOFe6DqAMEj5yPlUQE2SftSEmmMRx2BBrQ5wGvO+k"
    "HHZAuOCamGeXGaYMhNz5oHLLH1N22cdw6mEwXPebJFfRjIuyVnYFj7t7UI+q5+wTQErC969NGK4L1gT09wTceJfnwbkprz3c"
    "cuR+hlpTsCaL36+M3V/fbsQClsAK+dCjOtoLr52afZAPPYEVIHtmcr4/m4sVQ6MN++xoOONYy+JHHZfPcfRVApQAr4bvX5OA"
    "g/efCKW865iCE4Smj3EFv8AcoOv/P2BXzymvExbM81x9m6evx+KwhGHAUN3wg2tTpARnn2hQ1Y4WnFkFG9w7bFwR8qEyUEk7"
    "eX86xk3svDBQScmHmpFE59kNH0MGLDEG2hG88/VQ2EL4+W9S5i8SioUAp5a+imX2XM+f73S86iDDMQd0uMBGTk7ZiASQZYwk"
    "qed9Jwh2QPjJ9SnPLYN8zoIEeA3o67FcfZtjwbyMSA5+BdQaE5V/43O3rctBtkpMfpLEvwg0I2XXbZV3nWCoPq1c/DtHT8mg"
    "WMQEBEFAsy18/9cpBPDBkyCwPvMH6AspAlRR9RO20QVotJRXzFTOOFZY8qjnl7c4+ioGrxZjLIgln7M8vxR++OsUOyC853iI"
    "k06oWHUy6XGcJ2myFzwzQRtNz1uPgp7thEtuTHlogVIqWJRsLZxa+iuWG+5wPDTXc9ThwmF7QbXhx38YtMt5M06q41g/M57T"
    "064vJ2o1AIuojEsWGTzNtufdHZZ38W8d859TirkVDlERwXuht2y4fHbK4kc9bzlG2HsHT73ZqR842elU44l7THKPYs820zzv"
    "P0loLVJ+dmNKKS+omjH4wyAwDNbgR9clUBI+eCKo81kkaxy6gAAGS9xq0KoPourWGW8flwhQ9cStOi5pkyStDluTtdCN0o49"
    "28/wvP04obFQ+dmNCZViBtGWrF58B6hpKOYNTz6v/Pw3KYUthHceB63IYSZT/o3TuyaT6odSrCjVhuNNR8L0XYRrZjvmPuKp"
    "lExWHFKy6JiIwavQXxGu+L1j4UOek14r7LOzUm/5sQDPVURMhmdM4jZR2iSKGnjvxjURM345ZnDO0W5WadaXk8StTM6LrBIj"
    "MMZTa3jecRxM2UG4/JaUvy1QSkUzomCN2NgmAz/0lAwX/zal+rTyrhMNu27jaUZ+1M1Sk5EoPhEdYMO/r5uaPr3Pc86pQjqk"
    "/Oi6hFzYcTSNAFBlBLSaCy2Llik//U1KOEX44MkQxQ6zmvd31z5J2rQby2k1h/AuRYyZXD/Aish0ptF4l9DqEEIctToVAjpD"
    "VE8Ue2ZM8bz7eCEZVH5wbUIul51+FVkppUTwGIoFw4MLlEtuTOjZTnjrUVBvOsQomiH0NmgrnFeKeUdfyeH9WP+ekMGw+kqO"
    "Yt7hvE4CCXiMKMMNz8mHwcw9DTfe6rj9AUelbEa5mkfFxiU7DJWS4ec3JgzOV958lGHX7ZRGO0MPZD4yg6IkcZtmfTmt+jBp"
    "mnTeZ8CP2q9J4QC6MjYgM5F8mtJuDtOsDRK366h3BIEw3FDedARs8wrDdXNS7nt0NMszK9hsFx5sMnlYKggX3ZjQWqS8/2TL"
    "NtOVKPKTIgZUITSeXOBXywVUIRd4QuMnR/dUSJ2np+j5yGkGbcEPr0swHb/ASC2tMakHGWcoFAwLFikX35hQ3lp49+uFestj"
    "TVZoPo4aNGvLaTWGcGkyIgKyZfIbMxy8UqasZGxINSVq1WjVB6lXh+krRrz/RANNuODXaQeOLyvCXDJWX5AOo6+UDHMf8Vwz"
    "O2X6LsKbj4Rqs2sLr2eWro7Fy3Tod7XCf4UIWPXZiWYlG+OpNjzHvQr22M9wx50ps+9O6a1kpzzzEazEhrpXp6hQygsX/Sah"
    "vRj+4Thh5vSE4eEq7dogUbOKumTUO9Y/HGwmS8MSMRjxLFtW59j92+xxQMDNt0bcdm9MXyVgRcbNaozkjvxThFxo+NF1MemQ"
    "cs6phul9vlOuZRKswI3w2TU175Vc6PnY6Rmy53vXJKSuk3PQlf0rUYAAYgTEUi4FPPhkyi9/02L6rgFvOTxmaFkNI67DQSZH"
    "UzXj5p/rdAV7XKqUCsJH3lQGB9++vEp9eJi4VSeJ26j3K7xzo7Qu0Wz66jNl8Pb7HTf+IWXmnoZTDoXqJBRtkgmYgbJBZp/H"
    "4Kk1HEfuAwe9ynDvXx3X35HSVzYj+seKoko6SgUQ1CtpHBE167h2le9fMUQ66PnAG0psMc0QxX7tlUs8E0IFT5on0BqoNRxH"
    "HZDjkMPy/OWOFr/9U4veiiGOE6JWnVZ9iFZ9mDhq4V06osmKWcEFRAQjhh9eG6Mt+MgbLD1FT5puuEmom+j0d51nH36DgRx8"
    "/9cxrQis7aaedc3gjpvaOZKoRbtRpVVfTrtVI45jekqGvzwY8+ubGuywb543HJGnVvcZfnDTuoKVsfUgVpV5Xj1GPJ84owSh"
    "8L1f1Wi1PYHtbmrmkEiTiKhZpVUbpFVfTtSqkSZRdvJM5hrt6zHMvttxx50pe+xnOO5VUG04jKx/xQ5FCYzHCGtUAo1AYPwG"
    "1QYz4qk2HYfsAUcdZnjiAcdVf0jpq9iO2zerrZEmMXG7Tqs2SLO2jHazShK3Ry5kGs3mf3BVHW14Pn5Gib6Kkrq1rcMLEA42"
    "AvWG59B9Qo45ssgjc9tccUuDnorNAi+j4urdIAmASxPidoNWfTij/EaVKGriXUqSKt+7JgbgY6dbcqF2oN3r15wT+kop5aLD"
    "+bEKmEh2iWW56OgrpTgnG8RjnFPOOc1ge4ULrk1YPuwxkhJHLaJGjVZtiFZ9iKhVx6XJKuvSVZa9Cj0Vy81/bvP7W5vseWCB"
    "Ew7LU605rNmEHCDzK4/+eWwHJU0dH3tLGekxfP9XNarV7PTrGDVi5edWuN2896RJRNxu0qjXyFHjypuWcc9dMQcdHPCavVOG"
    "h6MM2bOaI6xrGJt22LGOkrXrihuNfma1fZWnOu4q9dTqMXttn3LSkQHPPpxy0TXLCLVKo1YjajVJkgg/UntG1rCmZEXiNeOc"
    "LlW+e2UNHHzyjDL5nCd1frVjHHmfH19Mw2z46VfqTcf+u4ecekyJZx+K+J/fNCiVLU4FJpBjn1kSWQzdGqHVTPn2FcOQE845"
    "RWjVB2lWB2nVhzJu0WqQRG3SNMa7FFU/5livHJodry941edkzGHwLsWlMUncJm43aDerWbyksZyhpct4/wmO/AzLD6+qsXhJ"
    "RC7MZL8x3ToF4/RJCzgVKhXLr29rcs9dLQ45rMhRB+apNyaHCwSTwf7jtud/ndaTTfqHy1myzDEwkMPpqgs4romrdCYecMUt"
    "Tf7l3ohjX1visH1q/OmBhJ6SJ0llDAuHFd8lHWWyu9hGlLituKi9blERZZsaSKaxd2MhIydshJvoGF3CiNKMPLvtYDnz+ApD"
    "Tyb89Lo6hVIwqtzMRESLdPwjQmANtZrj21fUuPDVJT765jI3/inqfL9uUPBig/ICjHgaLcfuO1rOOqFE9cmEn99QJ180K8nr"
    "iTluu7IwDIThque7V1SxfYZPnFHJUDIjZrSMiUWoetQ7fBqTJhFJ3CKJm8RRg6hdx8WtdRNA3CJqN4jbDZK4SRK3SJMIl8ao"
    "73IZHSO3RcBaaLccH3pDmd6ZAT+9psZTCxOK+VH1VGSCa9EhbKdQrhiunNPgyfvbHPfaIq/eN6TeSEcFzDaZI6g7eSXoTPo9"
    "J5Xo3THkomtrzF+YUCnZTPM3grFZ2tPEe0b9lR7LJb+t8/zDEaccU2T/3UJaLUdgdc0TXR0yp/M+XSeZy4iJtoooWMMT1mQh"
    "35lbW955Uono+ZQfXl2jULLQsYCywhMTXwNjwYhQyBmGqp7vXlEjmGL536eXSVKP3UCf0HpJERFIEmXJcsdWMwzvO61M7emU"
    "b106jHqh3lSa7U5vrUdvK802NNuKc7DomZRvXlIlPz3gnDeVaVcdrfb4qVwA74Tesicf6BrNwHyg9JY93k0MDB7FSn1pyrtP"
    "KjJttxwXXlnl4YciQGi0MjTQeq1Dy9NqZWtRaypihAuvqbLw/og3HV9in10Cli5LSVM/km+5cXSAUV4lAaLIsd0MQyiGt76+"
    "yIwdQ669ukbOwKv2ynciXWYDLw/J6lALnngbw18ealN7KuGtx5a49KYmzy1TFizyHXm/bvHlvVLKewKjtFeD9lcgMNln/IgG"
    "reNwkHp23tpS3DHH2aeUSZc65tzdYq/dcxRKQSf8vYGZRpqthTWWajXluj82+eD7B/j4GWW+8Ys6iQpPL84CcXTvh9oYiSFB"
    "oNJqOV61Z8jVX5tKT0EIBdwSx7EHF7nnku3YWM37TnJnTrj+G9PxOeHrF9X4tx/U6OsxHX/D2glhXZaR0k0jX7diZQ0M11I+"
    "/6Fe/vG9PdBWcgbSlvLzc7fAbowa6p2CGolT3PMpZ59a4Z0nV6i1lTd8ahl3znMEZmNwgO6HRSWKPAfsHjJ1uiUedDibLVV+"
    "wqlMExdW2nGyeA9hAY7aP5fhBV6ASl7ZLUrZGEJREqekGSyC3Mb6UukexCzYlKbZgZ863XLg7gF/vDvBdB3FshEIwDk1xijP"
    "L03ACibMjZU9GzmjUTpmp0tBysLioRYu6WYr6bpVGtV1e4LGRU2+48l0LB5ySDmHNhVrN02tAwWkc/AwQKgsGkzBKIlzohOo"
    "LzOh1LC47aSnDNf+ocFnPr+Qz72zBU47eLVNk8/qPZQKnmuvLvGP3/JZKrXvXlamazFhddyY0NX71lceR/bd//jNZeCXc+Ir"
    "m9TaZlIDNevWkQS18MXvl7nutjblUki77SZUwXUiHEC6108GFr56UZUT93iKg3aPqLVk0nzT4yEAzSuzvrsNj83vY2BKlku4"
    "RkWwS5sKYaDrZABhoGPNaVkzoeRD4bH5CbO+O8yRX15IK5JNRgDOQ6Xo+fPfCnzpwu2o9OfHDlUnkwA6B0hEVBUCAyYMuXjO"
    "FI7cdyn1tsHYtaBtJmvSDvp7lN/NLTDv6Qp9/XQKIa97wuqFLftcVilcZZUawKpCaGHLvk6JlnEsZOqgrx/mPV3h1nm9HPfK"
    "NkMNwdqNe/Clc6lwMe+5eM4UTJgjtBC7UVVuJhMS1g2oGrGqCKkKxZLyy9+XuW1ejv6yJ0lHwag2xi1ZPkuwSJzylcv6SFeK"
    "Mq4I+q7+n/F7x9b1plHBoA4WL/XCVy7rI3HZGLNAzEbqZJnD/WXPbfNy/PL3ZYpFJfWCimDFdsJJkwoI6bzIqpcO8tQaIXaW"
    "T1wwlWpTKOR0o+azpw6m9Xq++Ms+/nB/kUpZ8GrXbWNPONdLxslGM/veq6VSFv5wf5Ev/rKPab0+u0JzI7L+Qk6pNoVPXDCV"
    "2Fms7YBMECQQnQADmJgnsJNj2alOb6mUDfc+XuCD35yKNVAIddIn73026S2neH50Q4XzL+un0tvdfBlnIoeuH69d1/53FsWr"
    "pdIrnH9ZPz+6ocKWUzzOT/6NI6nL1tga+OA3p3Lv44UOxLyLNM4A1hvNFexX8rU7b+jtg2vuLHP6edNYXjdM7c0mv6HcQBUS"
    "B4W8MlDxfP4XPZzz3SkUSzKScj22mM66kbrjFwHjQR0xguLtjqdYEs757hQ+/4seBiqeQl5J3Ia7R7rrObXXs7xuOP28aVxz"
    "Z5nePnDedFBGo3d0XVGPDYkFjJjS2aS9D+jtFWbfW+aYf57B1bcX6S97ekuZJEodjBObgOqKyeZCZUa/5+nFlrO+OJVZP5tC"
    "sZjl3Cud068TC7GO50RO7NR2xiCSwb3EUixaZv1sCmd9cSpPL7bM6PfkQh2Z17hM0Y5HMu0QT28pk/lX317kmH+ewex7y/T2"
    "Ct4HI+l10mVJEzx4E7ECVpS17FpWHT+889Dbk/L0YI4zvzCN0w9r8OHTGhy0e0ypoLRjIUpkZAFWXgSRzLWaD5VCLvvCx58L"
    "+MUtJX5wXYVl1ZCe3myRV8DLZcS8WyfBdsY+pdetq04kU3od+FGo3XGoDNKJfagGiEBPr/Kr2yvc+kCeD51c5+1HN9l5q6z4"
    "dDuGOJXVEkMXOmEN5HNKIac028Lt83J895oyV91RJsgZensMzgedDGuzIrLRtV4mgJ+dYI0g26ECGZl4txa/85ZiHjQHV91e"
    "4dq7ihz2iojTDmvx6j0Tdtwypa+smS0uo+FXkHqhGQlPLbHc81jIDX8u8Lu7CyxdHpAvG3p7DU4tYuwaWP94xg6Vgl9RJXZ1"
    "DiDpfGaiq9gFpBiDqsV76O111OOQL1zcxwXXlTnugDYnHtRm/10Stp7qqRSVwOgIQXYR4kkqDDeEvz0dcvuDIdfcUeSOh/O4"
    "1FLpEUSyVHJjsmttugdBxwppNk2dwBEiMJkzVjMtsafP4R3c9lCR2+4rUCh6Zk5P2X6LlG2meqb3Ozql+hmsGhYtN8xfFLBg"
    "ccDgsAWEfEno7c+UzZEJdzZfZH2uchkfqNSvF8omA4VkTxnEZCDTMHTk+6EWh1xyS8Alt5SZ0ufYfkbKDlukbDHgmdKbbVqS"
    "wpIhy8JlhgWLAp5aEtBuGQiFclEw1nQUX4uRDDAgK6c8r4cPZgMhYR0IlipqMnkomuX5YTw9ZY/gSZ3h8cWWRxbmO9FKHfsO"
    "kxXnyoVCTy+IyTRb14FRZzV+VpRtWa+ZbvTUIBkRi5BtmKrgvO0QQnYRZSMx3DM/YO5j3QO70lpYsGHmZeztz3IFfVbAdtQh"
    "MCOlbza0BRNTANzqV6frWBODdmWimhEsnbGeolWk0IkbrI4FdxIju//N2JtZgfMbM+H1KJ8mOv7EENH1owRZURE14wYWTPaT"
    "VwXxhGGWMiZrWMcuF+1mTY/GOGbrMCqpdLXjW/nGEJlEJXCtayKdbTSjNK+MMlRNlwmvGcg4Kk9eRtUQkNGGvq5ZeVvbYTDd"
    "CuVrRSmvuCiy+/m1GRnryjRbwZ5lZG1UzEjdxFWh7Z2bI2SFcSYrrwmjLljQdXAu3SQiYA1etBHNmJUox67lHr4VSREyOmd+"
    "HRRsRu4gWtNlgBlmzzcVIQV1nV+v9HkVUIeQ4ptKMw/O+7E5/KNaLhTCYE3+DhmlG4ze2NE+hHWsw8rEPx6Pl24UETAxwdll"
    "X6NDxDKiectqWZ+OkiMy+sSMvtNvDNfI/mZMVkRioMew2/ZBJqFWDokpGXq5oey9cx61PQT5VaOX4kFt9pk9XhFSLmcFLVZZ"
    "+A4dL3w+ZelwVvdgxWW8Y8c3hghGdISRf7F6mGnnb2OuU1nxPhkna580AhgdGulObXyEsBJJjgRtZFXFZ6VtXp28Wfl9xijN"
    "puPwfQv88HPT2H6Gzex3WcOpEDBsiwBTpqx59G85Fd506ppFaPeOn+eWOz5+/jJu+GOLctl2HEir58G68kBkdXMde/p1lffo"
    "at+68lRdV9RuDFfw5IqK9b+VMyvpooQBfOtTU9htlxDjIJSMosd06fQJhIJWfm50DwUCDztuG/KDf5rKQK8hTfwGKOQbthab"
    "wAp4YZo1ukZgrogSJ8r0AWG76RZfzVx367Lzx7tJ63qPGkhrjukDlh22NNz7WEIuBL+6Tewc+HWDVtmMCUBHaU2b4CorERiq"
    "G4x0KobqWHYpQJoo1UBJnMEEAZropBX2lnHoWiaAyMFwXYlbOgpRvMIngCjeZyVhekt+44NXu+UCV81g3TACyBIryIcGRCRV"
    "3XjAV1CiSHj3UYOcflh1DQkPOpLP74aWMNw2eL/pmKh2TMvEKd88u02UdC59Ws0IvMJVd/Tyy1v7yeU2LmRKQG2gqXPj359V"
    "CECsCumKUXqfuVCS1A9ML+GCQOpxzBSRyQeAWeMZrhs+/aalnP++52m2141wbrTrRPUX5oZnEXjt3maNkLTur04/rMqM/pSv"
    "XjmNvorH+Y2ieokxPu3py9WbUaNvFRCsICKrcu9VCKA3CZNlGkddf3YugGLOM1g3peVtMfkcS6NYp8gkIwCzwtIw0JPwnmOW"
    "M1SzNGPTSX5cG9HIhiUgbWCrtdbObb0KcSK855jlXPi7PqLEYo1HJ/fsqKpIPie1gaL3UdtPy4dKPlDxK25nTVxiojVbAd3x"
    "nDjYsFaW2QzkqeWCl/5y6qPEhAsXxQNT+8x8r4JsBAi880op58gFiidL1bKGtfYNr+i5Yd2sY3yByeaSC7K5Ob9RuJV6hHLJ"
    "PLW8rrlmzECl6OgpOXE+G4fz2iAtLAPg3BV7Z0bLj1mzsoIUTnVZYLOCk4XQM70vVXXCvEejnXbeNjdvoykzmmH8VV8oo2jj"
    "Gb2qWS7BxtAEJUtUYuvp5sGHH4u2jlMjUyup7yl4vBcNLASBLOvbYbixskwdwzzP3avjiRZ5IrCC92g+VHbbKhKc8uj89IDD"
    "9sv/zYpHVc2kon7VI6q4NNPmvZeNBqzd1N13ahK5NCtBp+on+0sElAP3KNx7zyPJvprALlvGWil5nEfDALzjGdmbWGdlYY7V"
    "O4KmZwTgvdwno7TY/Xdqi1hl0WC6/3YzbL23xAKvsh4ApLWr1mGoLF5uufmeAlOnOAILYfDi7oGFqVMcN99TYPFySxhO+gUQ"
    "6sHkQ629Zv/C0wuei18NsO+ObRNkeZMaWEEM9wPwurF7PkYJvGxJNjRj9S+tOItOt2PD/ju1ZaAn9Y22Ld1we3O3V+yUu+mO"
    "+5KzrdVJZGjZic/nlc9e1I9zyusPbP9diID/9/sKn/vvfvJ5HYmJTCL796kzdqdtzR/ufzyeVm3I1rm88wft1jJJmsWnfRac"
    "vQtgztqsgDPOyE601/a9Ls4/X8jLlq1YdJetItl/pxaz76tw+9zWaf/x0Wlf+fO8Re/ykxxMUs0yX+uR4cPfHmDaQJLV7dMX"
    "qewXSL1h6fKQfNEQhhlHFZnUCRkR5ayTK1f/8rr6G1uxsOd2bd1vxzaNyGhosY2Wtq3qnwBeN2cs1w5WGrDqpVg5ieryG5hT"
    "zMtbW5G6Qk6DEw6om1vuKeuSId1//qKkd9cdctc99Hh6ehh4pxlac8M1JTI0URAoYY9SbYZ49WsMfmz+ql92fUulpwt2MZN6"
    "L6yAT72YrabLndvPzNUWPJsc7VOrR+9bt1N7UpbWrO8rYVqR/rX/lOgJ1U5Kx1o9gWeMuBUuB95mDNJoG049pMbXrpqqyxuB"
    "/PTy4fd+5TNbfO1d/+e5E1UJ2dBSVaPcp5l9bPEIYegBM7Fkt82IALoBXI/pAGU2ANK2lnbOWX0/Pv+Cwbe1U5MrF5074/Ca"
    "jZLMVM+FInHKlQBz5mDJ7q5evRUwMl6Q/krrt7Wmf6YQYlqx8TtvGfPW11RN3MYvWuoPnnNHbYfD9s39NE6MEdRPilndXbYu"
    "9Ek6MPAXaYcAxHbmMrpI9oZ3QV2cGrP79sE1IeofX5Cc2m7jTzigbg/cpUW9nbH/WlPrmnD56tj/aglAQGfPxsprqFkjPy4X"
    "RUTUNyPDB05YzrT+FOdV/+f6+ie/9Ilp10/v14dTJ1ayEtWTQQFj7txbUTLLvsh6B7k7UrNwIllMa++CeufFlgt+0YWfn/Hj"
    "83869GmnSCH0fPiUQTq5qb6nLKKqV0w5rf2UXoqV88ZBAF1KUUXyyIW1ptZyIaYRGd1tm4gPnzxoWk2jUaJbvuNfFn30oi9s"
    "+W+BoelVzOR4B7s4OLP6cm8vst6tgj6JMX/t5hD8x4cG/vVjX1hyxlBd92g2xf3DUcPm1Xu0qLUsgUXasbp83n5LQThj9Xuz"
    "WgKQ8/Bchimf1HpGVb/RWxJjRV21YfnYaYMcvEfTtNq4p55Lj/vGxcuP+PR7+z4zKv1LJ1eR+nvok2cqCfjEGXPm60vnPfhU"
    "MmPuw/E701TdzlvH9t/ftpRGWwB1/RUxSaq/qBzbvJtLMSsrf2slgI4y6GfNwkgu+nq95RcU8tjE43OB8l8fXESl4C14P+eu"
    "1seXDLrec95a+XSaOfNEZDLEwct9ZbYPSuzEnnRE/vzddg4X/uzq2v+1xnvnMF97/yK26E9pJ6K5EGm0tWYNn1NFmLfmQ2nW"
    "YsPqXnshU45j2Bj9aD4UCQ2+1rIcuEubr71/EY2mkcCo/8mvav+ZJGI/896Bjwq0nRMjXW3zRWrDbxZthVrknBfjvMhZJ5TP"
    "fdU+pcf+84KhbweiQW3YyufOWionHdRgecMSGFxfSUzs5V8GTozmcxlmdbJ/JJq6tu+/7LLML1B4g3v4k28NtuivcEg7Jm1G"
    "Yg7dvU2lqHLdXRUKeeWvD8bHlYry4Bc+Nu27v72juW+jKTOsUWQkmfDltj52voDGzthSXp77/MenfKLW8Plv//fQ163RsFo1"
    "+ok3D8q/v31ZhqCCtL9XgmpDfz3jlPYn9VKsnMlaKzas04Fz7qWw117YV/WnNw23ghPKBbaNU9J2LOaY/RuUi16uv7NMLvQ8"
    "+Ux6+NyHo8KV39zqS/c92m4/u9jt77wYkyVBOl5I9OOL6Nx3r1ZMvRivInvunLvyF1/e8ovfuHj4+BtubXzaGjW1qtVPvHlQ"
    "vvTeJVSbBgRXKhA4z5NWg1O/eHHc4jI47/frrHMyjhHNytjIst8UtgtF/mhEt6u3cSh2oOL56e/6+NSF04kS8YU8ppiXpz50"
    "xsBXdt7eDH35wqF3LHg2Pd57wWZXtmR5Udq5K2oC4/h7ZfLSzYxTxCvGeYOIsvV0+8f/fdbARaFRf/5Fg58cqureSareO5HP"
    "vX2ZfPrNg9SaBq/4Qg5jDXWHOWLg+OY9l16KPXMdp39CC99lJ8tuCPfKWXsjsE2zTepVgqk9KXc8XOTjP9iCex7Pu2JJrTUw"
    "cwt700ffMfA/RkR/fGX1xMefio5uRkzPbsLICiqNAmC+lERF13MqqhlqqIu1zed0eObW4W1vP6X3mh23C6rn/3DwLY8uSN7s"
    "PDSb4nbeOrFfe/9iTjq4wWDNALh8iLWWRpToadNPjm4ZD+tnfU6eKlYEV70ptyfe3BgYtq02Sb2XoLfkaLQNX71iCt+/oU/r"
    "TUMuj+RDzzYzgtknHF65/tX7F5+58/72Vnfe39rvmefSvasNNzNOtc95yelLTFkUwBpNw4BqpWSf3nbLcN6BexTvPeKg/NP3"
    "PRJNu/aW+gnzn01eHyUmiGI0H6q+46iq+fezBpnRnzJUtxjRtFQgEKHWTvT06SdHt8yeTXDUUWPdvZNGAKM5wfIb8jtYI1cU"
    "83LAYE2d80hoMX0lzz1P5Pner/u56o6yH6pZgxUKOU9PicXbbRX+ad9dcvfsuVv+mRl9JqomlnotLSXNNGdE1G8C2PkL2bpz"
    "tKFNS71BY2pZ/VBNw3mPRVvf+0h7v/kLk0OrDbZtxQZSpVTy/oQDm+Yjpwzx6j1bNCOhHYtag+uvSBDF+qRT85aBE5t3dw/o"
    "xENWE2xd+fLcjZRLWvivfI6zWxFEMalXsZWil1ygPDA/x+W39fDbuSX/0FN5Wi2T5Y8HShh6CjmGiwWzpJiT4TDQFi8ovHPT"
    "ioDUa67Z1v4o8lNbkUyJUwNplkSZK3jddZtYj9mvKWccUZcDd23jvVBtCQbSMCDoLQvNyF/dTuyHtjil+fxE2P4GE0BHHIx4"
    "l2q/LZwFnF/IybZDNSX1pKrYckGlmPMMNy0PzM/z50cKes/jOf/IszkWD1tbbwntuJs6Pp6CP39/YiAXKpWiZ3qP8zttlej+"
    "O0Xm4N3asu9OEVN7HVFsqLczVcEKdqBHaMc65FX/vf+E6DujufL6jmFDnNLCZRg5E/fcjeUZZdy/eM+HSgUp1JpKnOJUwRpM"
    "qaCSDxSn0GgZqi1DrSnaigzGvDTdRVm9YZWekpeeoqdS9AQmK/nabBtNfeYHCC1BT0loRqq5gJ8lTr/Qf0L0mOpIqULdECLc"
    "8ImMosD2Tbk9vZoPxI5/KOVleuqyK08Sh9Msy1msQawg1ipWXtrOwm6RLO9R17mcDEFCgy0WIBcIzUir1nKF8XJB+fjWnRt6"
    "6iedAFbmBgA6u7RlLXWnqZM3O89hxTw91gjOKbHLCj93awi+lJ0ApnPjWGC6INKsnEyjSRSEeldgzK9M6n9VPDGa39145qFr"
    "c+++IAQw2mnEXsho6hz8XWFm4OSg1PlDPbJPYNguTnWGEamIIURfokxAEPWkXrUeBLJMlWeM4f7AclcQ6F3Fo6LHRnNZzkDX"
    "FNXbbAhgNEeYMwf7ujn4lalVZxPMH+qrbDmlPWBSX4pUXpIEkBeVVmIi0sKyvh2GG7I38XjX8EXVZs3C6KVYnU2giuHltkbu"
    "OTtbI6uzNs06vSDiV7s1UM5FOBc49yW64+eOdN1Qbf7l9nJ7ub3cJt7+P2zPn1kVcA0/AAAAAElFTkSuQmCC"
)

_BRAND_EMBLEM_PNG_42_B64: str = (
    "iVBORw0KGgoAAAANSUhEUgAAACoAAAAqCAYAAADFw8lbAAAMmElEQVR42r2ZeZBcxX3HP9395p7d2dWutDoQkgDJgCA2V2RF"
    "EpaBIAxG5iiEwYn9D9gxDrGTciVViQmQpFxxlZNKfCRgUolTgaS8CEwEGAECBJJAkRZkcDijC4GulXZnZ+bN9d7r/uWPN7Oa"
    "1a4EsYnfq66Zen19+9e/49u/hhM8MogRQfNrekTQMog5Ub03qQMoBKUUFhR7HuufOb+7+DFcNGAFg/uIkGkwHhbM8L6RnneU"
    "Gj0AQks4ohTS2VwdtyrVbnDosdxlA4Xq7Y2Guaxu89l6lGRi14/gUZDxAjKmWk9nomdH/ewP+q6orT8eywSgIiitkL+7/YzU"
    "rde8+/dpj6888/ZpPDQ0t75npG9PNUyXHMp+dBiVKJyX9RrdC/qK8685f19u1dm7aUTuxxte+PjXVt/9cq0TrGqD5EH09w6e"
    "4d1y9u7/DFXXqtt+vKy59d0F25MJaYiLZtlI+p2T1AcCUNJauPrg3deqaTw1orQ5GEQmceEpey/6hy9tyeS90sandp531dVf"
    "frnRVgPVNhy1Blt6wvsRidytV/3tqrEj9b6tKV1fWKmb051oEHfSLURAa3CuDaL1v1V34r4arRz5tN0TSvrtnuTYRY/90ZN9"
    "aancn7/C/u7goJg1a7CqDfLgo7mVMwvBc79z36X1be/Pf95ztSV+M9mrCaVDQ9SJJQm1piKTiJHWQ002JcjJ9VraP46EyifD"
    "kpj0S4sH9q9Ye9tTuSMV78oZV9WekEGMbs8/M1/95oa35rNl9yk70so/y28kerUEDkEh0i5MVbQSag1hyaIG679dYf23KyxZ"
    "1KDWiOtO1O/YuCgtgfObXsET/9yh92a/8uhrpzEtU/tjUHADotUa7Gv/Pn2gFniXPrxtTi3hSbNSM/MUTSeIFhwfWMRhbcQd"
    "N/qcOfcoZ849yh03+lgbIfIh+uMQRCuartLw5qS8yD28fU6lHiaW7xrsOVUpnAZYOGPk7KZk07uOFN4lCuc44WRSmFQUgrOO"
    "nft8/D3b8PdsY+c+H2cdCvk/jBWbgtjwlL0jhb1Nl/NO7Suf03K7kE7YGfUwSSVIlyLrenFu3OVKa2uNPklRQsLT3Pd4RDOM"
    "y32PRyQ8jfmAvloJ0gKJoEUcUSi91TBVrgZJPG0HxiOTdWgQBImsc4nYtRzzLyVfEVlATW0ZWkG1oSnmEnjpfgCKfoLRiqIZ"
    "OtyJDEoUnoF8RpBx16BwIgnEiYiAjoXpTbA/x/gWgKAUBJFw86cjzltkCRqxdU/lO8NIMbs3hUnkALjjSykOFKskPJnSp4pA"
    "Mg073jE8tNkj6aljHmIcwxSxPsZmYyNHoRCsg7QX8ec3NZlxmgKjYmWRKbyM8aAScviV3QBcd8UC6EqDtZO9mmoJxQnDu0Ie"
    "35oidB5a0ZpfJvltb8qlSqwInlYcHYvY8ErEcqu59+EaxqgpfWgQwOmzLTcvXwTAP/1HwK4DYySTTPSlEgONQuGWa7O88pYw"
    "MhYxrcfDtnVEZIKXnQKoA9EtRiBU63D+QsWhEct9jwTs2OXxxGbIdClsx4KNFuo1w2+deZjPXzgMwL88luHFtwbIZC3WqY62"
    "UPeFSy6C5OMN8lnNkrNT7NhpyaXBiWoBdS2kGnBtoB372ZKo0UKtLly7zPL8DsWb72r+6pYMQ7s9urJmPFTG4VIo1wyzppdw"
    "QRmAWdPT9BcLdGctrgOo1lDKOW5dHfKdB+oMTFNct9zy4uuaroyKxxU5pi6648cAIo6wUUMBWinqTVg0xzJQiHjpDY/3jqQ4"
    "PBKyYrFltORwzhFFcbGRI4oEcRalNUprxFmiSFp1cXHOUSw7lnzMUvZDdh5MMfROgu5MxLnzLNVGPLcCwkYN1yEN3ambzUaV"
    "WmUEG1Yp+RHXr3Bs/LnDbxqyGY+1Lzg++0mLdZaWOzv2iuCZ2FMoBZ6Jv3W+SglB5PjcsoifbnIkk4bAGp4acly3wuJXI2xY"
    "o1YZpdnwJyj3pKOGswGlsRLTs6OcMavJui0hhbwml9Nsf9tgrWXpWY5yzaGUa5svgsPTxyTg6fhbu17hqNQcFyy0pIxlyxua"
    "rpyhO2/42daIuX0Bs7uLFItj2Cic6kAw0Zg8Db7vuP5izYuvVTl0oEJUL9LwyyARj2wKuXa5IwwdRiviN94R0wHUaNcKr6BQ"
    "eEbRaArXr3Cs2xISRZZmrUJYHeXocJnnhnxu+JSmVnUkTCukciKJihBaYVqPsHSxx0PPNeguGMIwoNmoktY+T784Rtars3iO"
    "z+hombBZJQwahEGAUdH41hsVEQZBXNesUiyWWThQpi/X4InNY2R0hUbdJwwDCgWPR15oct4iw0A/NMP2TrQt6DigCQ+KwyGf"
    "Xerx4ms1Duy1BJGjUnVU6w6/bgl8x789UeHqT1oqh0qEjTJ1v0S9MooLqrRl7IIq9coodT9uUzpYYvVSy0+erlAfc9QaQrUe"
    "q0MzsBzZb3l2qMrqZR5jRyOS5gSRySg4UozU79+c40+/0sue3QFXXwxaq0lMV5zjNxanEOXxF/9cobc7Xm8yIeMhNpmIt80z"
    "UCw77r69wFdvKvCLN5p84yY9KRQ7J6QScMbCJKlEUa3dWBtny8eFUEEp1PCIzzR3mP65QsKbmkuEkcJTjiNHcjinx4lC5wlX"
    "HSMPOCccHRmjX+1nxemahDc1SwltHHGHj+bQykygQN6xFUFfFzL4ZMDy+fu5fXWZ9/abCeePNk2d3WdZtzHD99eeRqEni7UC"
    "DtIJN944nXDgBGuFrpzi+w82uXThPq5aUmffiIl1eeJ5hLn9lnvWdTP49HzOPdOI7aBdXqfCRg7p7k3yrQdOIZU8xBcurZH0"
    "ZDwEGi04B4/+V56v3TOTbC7NxDzB8f/jooBsLs1X7zmVH3KIK3+zgdZMGDeIFD9aX+BbD8yk0JuQyJ0kUyIiGA2BSvF7Pxzg"
    "/mcrXHFhjQUzI4yGfcMez/w8zYZXu/FSadKplnPXccmmpO2syKZk/HsokExAsZ5hzV/P4rKPl7n0Ew1OnRFhHew55LF+KMvm"
    "N7vI5lIkdYxFnZg9CeLAM5pCIcWWdxJs+u8C6FbewWlUwqOQ12itCSLB9y3KgIwpavUQXBOAWj0kGo044gSxkM9rsimNS6R5"
    "8tUk64ciaPtdZ9BJQ6FbxzTPySQuOYGPOhfHGBFBiaI7b1DKtDqC0jFpaISayAk9OcU3bumhO6eo1WHFYg9TmAHANb+doW92"
    "nmwGKjXh3p/6jJYdnjF05xVaTxxXJJ5fELSKjUE4Kc2LMwYinZy3RaRDSHqO02cGjPnCyvOT/OUfpqEpsZo3+wmDeMMuWSpc"
    "stKBBTKKA4dKrH+pQU+35sCIRxBqjG5psO1g9KrztHE8UI1TgBbxjCIMHag215LxHB9RJNxz235WnVfBr2s8A++//M74gFoJ"
    "Wh/zIq59BFFw5/XCn10Tn4+e3JHnlu/NwSRhUoZCFFoTCaKUirGNA43QRzIpSz4ddWuTGCNi+kRSGM+mleWcuQ2m9zt6GvEW"
    "uQ+Z4Wu3TaSFc+Y20MqCmOOBiqAwRhVzqbArn7YQqeFxoP+zz7w5b2bYPH2gOm/34f7tWjUXxhRNdSAVrIWv39vL0jOrNAOF"
    "0ifJ8UyRuxEHqaTw0ls5rGWC429tnyic1ib5/vwZpU9kk6HdO6peB/BE0ErVDsomb+ONK/xVjw71eV0Z937R16d42jkRpdvE"
    "P5WETW908cKO7IdHOFWmOGXIZ+Ow2XGSdZHTuicvB/0m3LDM786lo035y+1euRPt8WA85eFR8zerl5RXLVtUPG9ob8+mrnSj"
    "q1LXBU87147gIqiunELnvV8pN+qknfWTVu5TxFqtc2lbdaRfvWDB2LLPryhztGS+C5aNK2NHEOe5FK7yZPJfGzb5xeXfnDNS"
    "rOe3J3TzrLIv85z88gL8MCqhFeSz6j2nUq9nvdoFm7/7/vRCurE2f3l4w+AgcdpxXINBPXrXrPTlnxp5vFRPrvzCd2bUtu0s"
    "bE8lsWLtnMjaPudIfZQgtabpGTOijDnQDFDnzy9deP+fDOendwVbn/lFftVn/mDUn5DI7cyZr7tzVvbylSP/mPT0Fx/anGfw"
    "hVx51+HM3nLdK+tY29WvfOEQG6E4h+pKR10LBurzb1heK9x4cYXIup9seC3/5Su/PlqelBqf6rJh9GeZq3unRbdXy/rTtcDz"
    "/Lr+/7hrIJ92ZFKRy3e558fGvB/0fqb+8EkvGyY4srtQ6u5YbgceS8+bNU3OQrmZCAY7TrZ++ac9RnxFdPjQsHpr1ueaewDk"
    "TjR3Tb6+4aQXYnf+Wi/E1MkuxP4X/B4wHPySj0QAAAAASUVORK5CYII="
)

def create_brand_emblem_image(display_size: int = 42) -> tuple[Any, bool]:
    """
    Возвращает четкую сглаженную эмблему для шапки приложения.
    При наличии Pillow возвращает HiDPI CTkImage (идеально четкий при любом масштабе Windows),
    при отсутствии Pillow — стандартный tk.PhotoImage из PNG 42x42.
    """
    if _PILImage is not None:
        try:
            raw = base64.b64decode(_BRAND_EMBLEM_PNG_128_B64)
            pil_img = _PILImage.open(io.BytesIO(raw)).convert("RGBA")
            return ctk.CTkImage(
                light_image=pil_img,
                dark_image=pil_img,
                size=(display_size, display_size),
            ), True
        except Exception:
            pass
    try:
        return tk.PhotoImage(data=_BRAND_EMBLEM_PNG_42_B64), False
    except Exception:
        return None, False

# =============================================================================
# Единая система векторных HiDPI-иконок «Пастельный Duotone» (Вариант 1, v4.2)
# =============================================================================

UI_ICON_TONES: dict[str, tuple[tuple[str, str, int], tuple[str, str, int]]] = {
    "white":  (("#ffffff", "#ffffff", 75),  ("#ffffff", "#ffffff", 75)),
    "green":  (("#166534", "#9be0b8", 175), ("#86efac", "#236b4a", 165)),
    "olive":  (("#3f6212", "#c8de94", 175), ("#bef264", "#455c1d", 165)),
    "teal":   (("#0e7490", "#95dbe6", 175), ("#67e8f9", "#1d5d6e", 165)),
    "amber":  (("#9a4a0c", "#f3cd8d", 175), ("#fbbf24", "#734f1a", 165)),
    "blue":   (("#1e40af", "#a8c7f7", 175), ("#93c5fd", "#2b4f82", 165)),
    "violet": (("#5b21b6", "#c9b3f2", 175), ("#d8b4fe", "#4e337a", 165)),
    "peach":  (("#9a3412", "#f2bc9b", 175), ("#fdba74", "#733e24", 165)),
    "indigo": (("#3730a3", "#b2bbf5", 175), ("#a5b4fc", "#353e7a", 165)),
    "red":    (("#b91c1c", "#f5b0bc", 175), ("#fda4af", "#752536", 165)),
    "slate":  (("#334155", "#cbd5e1", 170), ("#cbd5e1", "#3b4c66", 165)),
    "muted":  (("#64748b", "#dbe3ee", 150), ("#94a3b8", "#2d3b52", 150)),
}

_UI_ICON_CACHE: dict[tuple[str, str, int], Any] = {}


def _hex_to_rgba(hex_str: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(alpha))


def _render_duotone_icon_pil(
    kind: str,
    stroke_rgba: tuple[int, int, int, int],
    tint_rgba: tuple[int, int, int, int],
    size: int = 16,
) -> Any:
    """
    Генерирует чёткую сглаженную векторную Duotone-иконку (4x supersampling -> 2x HiDPI):
    тонкий контур + мягкая полупрозрачная заливка в пастельном дизайн-коде LegalPlanner.
    """
    if _PILImage is None or _PILImageDraw is None:
        return None

    sc = 4
    S = max(12, int(size)) * sc
    img = _PILImage.new("RGBA", (S, S), (0, 0, 0, 0))
    d = _PILImageDraw.Draw(img)
    fg = stroke_rgba
    tn = tint_rgba
    sw = max(4, round(S * 0.088))
    lo = round(S * 0.11)
    hi = S - lo
    u = (hi - lo) / 100.0

    def p(x: float, y: float) -> tuple[float, float]:
        return (lo + x * u, lo + y * u)

    def box(x1: float, y1: float, x2: float, y2: float) -> tuple[float, float, float, float]:
        return (lo + x1 * u, lo + y1 * u, lo + x2 * u, lo + y2 * u)

    def rrect(coords: tuple[float, float, float, float], rad: int, **kw: Any) -> None:
        x0, y0, x1, y1 = coords
        max_r = max(0, int(min(x1 - x0, y1 - y0) // 2) - 1)
        rr = max(0, min(int(rad), max_r))
        if rr >= 2:
            d.rounded_rectangle(coords, radius=rr, **kw)
        else:
            d.rectangle(coords, **kw)

    r_sm = max(2, round(8 * u))
    r_md = max(3, round(13 * u))

    if kind == "plus":
        d.ellipse(box(4, 4, 96, 96), fill=tn, outline=fg, width=sw)
        d.line([p(50, 26), p(50, 74)], fill=fg, width=sw + 1)
        d.line([p(26, 50), p(74, 50)], fill=fg, width=sw + 1)
    elif kind == "templates":
        rrect(box(24, 4, 94, 78), r_md, fill=tn, outline=fg, width=sw)
        rrect(box(6, 22, 76, 96), r_md, fill=tn, outline=fg, width=sw)
        d.line([p(20, 44), p(62, 44)], fill=fg, width=sw)
        d.line([p(20, 62), p(54, 62)], fill=fg, width=sw)
        d.line([p(20, 78), p(44, 78)], fill=fg, width=sw)
    elif kind == "calendar":
        rrect(box(6, 16, 94, 94), r_md, fill=tn, outline=fg, width=sw)
        d.line([p(8, 38), p(92, 38)], fill=fg, width=sw)
        d.line([p(30, 5), p(30, 24)], fill=fg, width=sw)
        d.line([p(70, 5), p(70, 24)], fill=fg, width=sw)
        for cx in (26, 50, 74):
            for cy in (55, 76):
                rrect(box(cx - 5, cy - 5, cx + 5, cy + 5), 2, fill=fg)
    elif kind == "bell":
        d.chord(box(18, 12, 82, 76), 180, 360, fill=tn)
        d.rectangle(box(18, 44, 82, 76), fill=tn)
        d.arc(box(18, 12, 82, 76), 180, 360, fill=fg, width=sw)
        d.line([p(18, 44), p(12, 76), p(88, 76), p(82, 44)], fill=fg, width=sw, joint="curve")
        d.line([p(50, 4), p(50, 14)], fill=fg, width=sw)
        d.arc(box(37, 72, 63, 94), 0, 180, fill=fg, width=sw)
    elif kind == "excel":
        rrect(box(6, 8, 94, 92), r_md, fill=tn, outline=fg, width=sw)
        d.line([p(8, 36), p(92, 36)], fill=fg, width=sw)
        d.line([p(8, 64), p(92, 64)], fill=fg, width=sw)
        d.line([p(42, 10), p(42, 90)], fill=fg, width=sw)
        d.line([p(68, 36), p(68, 90)], fill=fg, width=max(3, sw - 1))
    elif kind == "print":
        rrect(box(22, 6, 78, 34), r_sm, fill=tn, outline=fg, width=sw)
        rrect(box(6, 30, 94, 72), r_md, fill=tn, outline=fg, width=sw)
        rrect(box(24, 56, 76, 94), r_sm, fill=tn, outline=fg, width=sw)
        d.ellipse(box(74, 41, 84, 51), fill=fg)
    elif kind == "backup":
        rrect(box(6, 12, 94, 34), r_sm, fill=tn, outline=fg, width=sw)
        rrect(box(12, 32, 88, 92), r_md, fill=tn, outline=fg, width=sw)
        d.line([p(50, 46), p(50, 76)], fill=fg, width=sw)
        d.line([p(35, 62), p(50, 78), p(65, 62)], fill=fg, width=sw, joint="curve")
    elif kind == "sync":
        rrect(box(6, 14, 94, 86), r_md, fill=tn)
        d.line([p(14, 34), p(82, 34)], fill=fg, width=sw)
        d.line([p(64, 18), p(84, 34), p(64, 50)], fill=fg, width=sw, joint="curve")
        d.line([p(86, 66), p(18, 66)], fill=fg, width=sw)
        d.line([p(36, 50), p(16, 66), p(36, 82)], fill=fg, width=sw, joint="curve")
    elif kind == "database":
        d.rectangle(box(14, 22, 86, 78), fill=tn)
        d.ellipse(box(14, 8, 86, 36), fill=tn, outline=fg, width=sw)
        d.line([p(14, 22), p(14, 78)], fill=fg, width=sw)
        d.line([p(86, 22), p(86, 78)], fill=fg, width=sw)
        d.arc(box(14, 36, 86, 64), 0, 180, fill=fg, width=sw)
        d.arc(box(14, 64, 86, 92), 0, 180, fill=fg, width=sw)
    elif kind == "moon":
        m = _PILImage.new("L", (S, S), 0)
        dm = _PILImageDraw.Draw(m)
        dm.ellipse(box(12, 10, 88, 86), fill=255)
        dm.ellipse(box(38, 2, 102, 66), fill=0)
        d.bitmap((0, 0), m, fill=tn)
        d.arc(box(12, 10, 88, 86), 25, 250, fill=fg, width=sw)
        d.arc(box(38, 2, 102, 66), 110, 245, fill=fg, width=sw)
    elif kind == "sun":
        d.ellipse(box(28, 28, 72, 72), fill=tn, outline=fg, width=sw)
        for dx, dy in (
            (0, -1), (0, 1), (-1, 0), (1, 0),
            (-0.72, -0.72), (0.72, -0.72), (-0.72, 0.72), (0.72, 0.72),
        ):
            d.line([p(50 + dx * 32, 50 + dy * 32), p(50 + dx * 45, 50 + dy * 45)], fill=fg, width=sw)
    elif kind == "focus":
        d.ellipse(box(14, 14, 86, 86), fill=tn, outline=fg, width=sw)
        d.ellipse(box(38, 38, 62, 62), fill=fg)
        d.line([p(50, 2), p(50, 19)], fill=fg, width=sw)
        d.line([p(50, 81), p(50, 98)], fill=fg, width=sw)
        d.line([p(2, 50), p(19, 50)], fill=fg, width=sw)
        d.line([p(81, 50), p(98, 50)], fill=fg, width=sw)
    elif kind == "reset":
        d.ellipse(box(12, 12, 88, 88), fill=tn)
        d.arc(box(12, 12, 88, 88), 40, 325, fill=fg, width=sw)
        d.line([p(24, 14), p(14, 34), p(36, 36)], fill=fg, width=sw, joint="curve")
    elif kind == "search":
        d.ellipse(box(10, 10, 70, 70), fill=tn, outline=fg, width=sw)
        d.line([p(62, 62), p(92, 92)], fill=fg, width=sw + 2)
    elif kind == "trash":
        rrect(box(20, 26, 80, 94), r_sm, fill=tn, outline=fg, width=sw)
        d.line([p(10, 26), p(90, 26)], fill=fg, width=sw)
        rrect(box(36, 8, 64, 26), max(2, r_sm // 2), outline=fg, width=sw)
        d.line([p(39, 44), p(39, 78)], fill=fg, width=max(3, sw - 1))
        d.line([p(61, 44), p(61, 78)], fill=fg, width=max(3, sw - 1))
    elif kind == "cards":
        rrect(box(6, 10, 94, 44), r_sm, fill=tn, outline=fg, width=sw)
        rrect(box(6, 56, 94, 90), r_sm, fill=tn, outline=fg, width=sw)
        d.line([p(20, 27), p(64, 27)], fill=fg, width=max(3, sw - 1))
        d.line([p(20, 73), p(74, 73)], fill=fg, width=max(3, sw - 1))
    elif kind == "table":
        rrect(box(6, 12, 94, 88), r_sm, fill=tn, outline=fg, width=sw)
        d.line([p(8, 38), p(92, 38)], fill=fg, width=sw)
        d.line([p(8, 63), p(92, 63)], fill=fg, width=sw)
        d.line([p(36, 14), p(36, 86)], fill=fg, width=sw)
    elif kind == "number":
        rrect(box(8, 8, 92, 92), r_md, fill=tn)
        d.line([p(34, 14), p(26, 86)], fill=fg, width=sw)
        d.line([p(74, 14), p(66, 86)], fill=fg, width=sw)
        d.line([p(14, 36), p(86, 36)], fill=fg, width=sw)
        d.line([p(12, 64), p(84, 64)], fill=fg, width=sw)
    elif kind == "active":
        d.ellipse(box(8, 8, 92, 92), fill=tn, outline=fg, width=sw)
        d.polygon([p(42, 30), p(74, 50), p(42, 70)], fill=fg)
    elif kind == "check_circle":
        d.ellipse(box(8, 8, 92, 92), fill=tn, outline=fg, width=sw)
        d.line([p(28, 52), p(44, 68), p(74, 34)], fill=fg, width=sw + 1, joint="curve")
    elif kind == "card":
        rrect(box(8, 10, 92, 90), r_md, fill=tn, outline=fg, width=sw)
        d.line([p(10, 34), p(90, 34)], fill=fg, width=sw)
        d.line([p(22, 54), p(78, 54)], fill=fg, width=sw)
        d.line([p(22, 72), p(62, 72)], fill=fg, width=sw)
    elif kind == "subtasks":
        rrect(box(8, 12, 36, 40), max(2, r_sm // 2), fill=tn)
        d.line([p(10, 26), p(21, 37), p(38, 15)], fill=fg, width=sw, joint="curve")
        d.line([p(48, 26), p(92, 26)], fill=fg, width=sw)
        rrect(box(10, 58, 36, 84), max(2, r_sm // 2), fill=tn, outline=fg, width=sw)
        d.line([p(48, 71), p(92, 71)], fill=fg, width=sw)
    elif kind in ("docs", "folder"):
        rrect(box(8, 14, 46, 38), r_sm, fill=tn)
        rrect(box(8, 26, 92, 86), r_md, fill=tn, outline=fg, width=sw)
        d.line([p(10, 28), p(10, 18), p(42, 18), p(52, 28)], fill=fg, width=sw, joint="curve")
    elif kind == "logs":
        d.ellipse(box(8, 8, 92, 92), fill=tn, outline=fg, width=sw)
        d.line([p(50, 24), p(50, 52), p(72, 62)], fill=fg, width=sw, joint="curve")
        d.ellipse(box(44, 46, 56, 58), fill=fg)
    elif kind in ("pin", "pin_off"):
        if kind == "pin":
            d.polygon([p(56, 12), p(88, 44), p(68, 54), p(46, 32)], fill=tn)
            d.polygon([p(42, 30), p(70, 58), p(52, 66), p(34, 48)], fill=tn)
        d.line([p(56, 12), p(88, 44)], fill=fg, width=sw + 1)
        d.line([p(64, 20), p(44, 40)], fill=fg, width=sw)
        d.line([p(80, 36), p(60, 56)], fill=fg, width=sw)
        d.line([p(34, 36), p(64, 66)], fill=fg, width=sw + 1)
        d.line([p(48, 52), p(14, 86)], fill=fg, width=sw + 1)
    elif kind == "link":
        rrect(box(6, 30, 56, 70), r_md, fill=tn, outline=fg, width=sw)
        rrect(box(44, 30, 94, 70), r_md, fill=tn, outline=fg, width=sw)
        d.line([p(34, 50), p(66, 50)], fill=fg, width=sw)
    elif kind == "edit":
        d.polygon([p(14, 86), p(24, 56), p(72, 8), p(92, 28), p(44, 76)], fill=tn)
        d.line([p(14, 86), p(24, 56), p(72, 8), p(92, 28), p(44, 76), p(14, 86)], fill=fg, width=sw, joint="curve")
        d.line([p(60, 20), p(80, 40)], fill=fg, width=sw)
    elif kind == "expand":
        rrect(box(14, 14, 86, 86), r_sm, fill=tn)
        d.line([p(58, 12), p(88, 12), p(88, 42)], fill=fg, width=sw, joint="curve")
        d.line([p(86, 14), p(56, 44)], fill=fg, width=sw)
        d.line([p(42, 88), p(12, 88), p(12, 58)], fill=fg, width=sw, joint="curve")
        d.line([p(14, 86), p(44, 56)], fill=fg, width=sw)
    elif kind == "save":
        rrect(box(10, 10, 90, 90), r_md, fill=tn, outline=fg, width=sw)
        rrect(box(26, 10, 70, 38), max(2, r_sm // 2), outline=fg, width=sw)
        rrect(box(24, 54, 76, 90), max(2, r_sm // 2), outline=fg, width=sw)
    elif kind == "copy":
        rrect(box(30, 8, 90, 74), r_sm, fill=tn, outline=fg, width=sw)
        rrect(box(10, 26, 70, 92), r_sm, fill=tn, outline=fg, width=sw)
    elif kind == "attach":
        rrect(box(24, 12, 76, 88), round(24 * u), fill=tn)
        d.arc(box(28, 10, 76, 56), 180, 360, fill=fg, width=sw)
        d.line([p(76, 32), p(76, 68)], fill=fg, width=sw)
        d.arc(box(20, 46, 76, 92), 0, 180, fill=fg, width=sw)
        d.line([p(20, 68), p(20, 36)], fill=fg, width=sw)
        d.arc(box(20, 22, 58, 58), 180, 360, fill=fg, width=sw)
        d.line([p(58, 40), p(58, 66)], fill=fg, width=sw)
    elif kind == "clipboard":
        rrect(box(14, 18, 86, 94), r_md, fill=tn, outline=fg, width=sw)
        rrect(box(32, 6, 68, 26), max(2, r_sm // 2), fill=tn, outline=fg, width=sw)
        d.line([p(30, 48), p(70, 48)], fill=fg, width=sw)
        d.line([p(30, 68), p(62, 68)], fill=fg, width=sw)
    elif kind == "comment":
        rrect(box(8, 12, 92, 72), r_md, fill=tn, outline=fg, width=sw)
        d.polygon([p(24, 70), p(24, 92), p(46, 70)], fill=tn)
        d.line([p(24, 72), p(24, 90), p(44, 72)], fill=fg, width=sw, joint="curve")
        d.line([p(26, 36), p(74, 36)], fill=fg, width=sw)
        d.line([p(26, 52), p(60, 52)], fill=fg, width=sw)
    elif kind == "lock":
        d.arc(box(28, 8, 72, 54), 180, 360, fill=fg, width=sw)
        d.line([p(28, 30), p(28, 44)], fill=fg, width=sw)
        d.line([p(72, 30), p(72, 44)], fill=fg, width=sw)
        rrect(box(14, 42, 86, 92), r_md, fill=tn, outline=fg, width=sw)
        d.ellipse(box(43, 58, 57, 72), fill=fg)
    elif kind == "unlock":
        d.arc(box(28, 8, 72, 54), 180, 330, fill=fg, width=sw)
        d.line([p(28, 30), p(28, 44)], fill=fg, width=sw)
        rrect(box(14, 42, 86, 92), r_md, fill=tn, outline=fg, width=sw)
        d.ellipse(box(43, 58, 57, 72), fill=fg)
    elif kind == "export":
        rrect(box(10, 56, 90, 92), r_sm, fill=tn)
        d.line([p(12, 60), p(12, 90), p(88, 90), p(88, 60)], fill=fg, width=sw, joint="curve")
        d.line([p(50, 68), p(50, 14)], fill=fg, width=sw)
        d.line([p(30, 34), p(50, 12), p(70, 34)], fill=fg, width=sw, joint="curve")
    elif kind == "import":
        rrect(box(10, 56, 90, 92), r_sm, fill=tn)
        d.line([p(12, 60), p(12, 90), p(88, 90), p(88, 60)], fill=fg, width=sw, joint="curve")
        d.line([p(50, 12), p(50, 66)], fill=fg, width=sw)
        d.line([p(30, 46), p(50, 68), p(70, 46)], fill=fg, width=sw, joint="curve")
    elif kind == "restore":
        d.ellipse(box(14, 14, 86, 86), fill=tn)
        d.arc(box(16, 20, 88, 88), -60, 200, fill=fg, width=sw)
        d.line([p(16, 20), p(16, 48), p(44, 48)], fill=fg, width=sw, joint="curve")
    elif kind == "cloud":
        d.ellipse(box(24, 18, 68, 62), fill=tn)
        d.ellipse(box(10, 36, 46, 76), fill=tn)
        d.ellipse(box(52, 32, 92, 76), fill=tn)
        d.rectangle(box(24, 52, 76, 76), fill=tn)
        d.arc(box(24, 18, 68, 62), 190, 355, fill=fg, width=sw)
        d.arc(box(10, 38, 46, 76), 90, 260, fill=fg, width=sw)
        d.arc(box(54, 34, 92, 76), 275, 90, fill=fg, width=sw)
        d.line([p(26, 76), p(74, 76)], fill=fg, width=sw)
    elif kind == "drive":
        rrect(box(8, 26, 92, 78), r_md, fill=tn, outline=fg, width=sw)
        d.line([p(10, 56), p(90, 56)], fill=fg, width=sw)
        d.ellipse(box(68, 63, 79, 73), fill=fg)
        d.line([p(22, 68), p(46, 68)], fill=fg, width=sw)
    elif kind == "refresh":
        d.ellipse(box(14, 14, 86, 86), fill=tn)
        d.arc(box(12, 12, 88, 88), 25, 165, fill=fg, width=sw)
        d.arc(box(12, 12, 88, 88), 205, 345, fill=fg, width=sw)
        d.line([p(74, 18), p(86, 34), p(68, 38)], fill=fg, width=sw, joint="curve")
        d.line([p(26, 82), p(14, 66), p(32, 62)], fill=fg, width=sw, joint="curve")
    elif kind == "eye":
        d.arc(box(6, 16, 94, 84), 190, 350, fill=fg, width=sw)
        d.arc(box(6, 16, 94, 84), 10, 170, fill=fg, width=sw)
        d.ellipse(box(33, 33, 67, 67), fill=tn, outline=fg, width=sw)
        d.ellipse(box(44, 44, 56, 56), fill=fg)
    elif kind == "help":
        d.ellipse(box(8, 8, 92, 92), fill=tn, outline=fg, width=sw)
        d.arc(box(34, 24, 66, 54), 190, 40, fill=fg, width=sw)
        d.line([p(50, 52), p(50, 62)], fill=fg, width=sw)
        d.ellipse(box(45, 72, 55, 82), fill=fg)
    elif kind == "broom":
        d.polygon([p(50, 8), p(60, 40), p(92, 50), p(60, 60), p(50, 92), p(40, 60), p(8, 50), p(40, 40)], fill=tn)
        d.line([p(50, 8), p(60, 40), p(92, 50), p(60, 60), p(50, 92), p(40, 60), p(8, 50), p(40, 40), p(50, 8)], fill=fg, width=max(3, sw - 1), joint="curve")
    elif kind == "send":
        d.polygon([p(10, 48), p(90, 14), p(66, 88), p(48, 56)], fill=tn)
        d.line([p(10, 48), p(90, 14), p(66, 88), p(48, 56), p(10, 48)], fill=fg, width=sw, joint="curve")
        d.line([p(48, 56), p(88, 16)], fill=fg, width=max(3, sw - 1))
    elif kind == "close":
        d.ellipse(box(10, 10, 90, 90), fill=tn)
        d.line([p(28, 28), p(72, 72)], fill=fg, width=sw + 1)
        d.line([p(72, 28), p(28, 72)], fill=fg, width=sw + 1)
    elif kind == "chev_up":
        d.line([p(20, 64), p(50, 34), p(80, 64)], fill=fg, width=sw + 1, joint="curve")
    elif kind == "chev_down":
        d.line([p(20, 36), p(50, 66), p(80, 36)], fill=fg, width=sw + 1, joint="curve")
    elif kind == "book":
        # Справочники: раскрытая книга с двумя страницами и закладкой
        rrect(box(8, 16, 50, 86), r_sm, fill=tn, outline=fg, width=sw)
        rrect(box(50, 16, 92, 86), r_sm, fill=tn, outline=fg, width=sw)
        d.line([p(20, 36), p(40, 36)], fill=fg, width=max(3, sw - 1))
        d.line([p(20, 52), p(40, 52)], fill=fg, width=max(3, sw - 1))
        d.line([p(20, 68), p(36, 68)], fill=fg, width=max(3, sw - 1))
        d.line([p(60, 36), p(80, 36)], fill=fg, width=max(3, sw - 1))
        d.line([p(60, 52), p(80, 52)], fill=fg, width=max(3, sw - 1))
        d.line([p(60, 68), p(76, 68)], fill=fg, width=max(3, sw - 1))
    elif kind == "snowflake":
        # Снежинка: 6 лучей, диагональные веточки и центральный кристалл
        d.ellipse(box(32, 32, 68, 68), fill=tn)
        cx, cy = 50.0, 50.0
        for deg in (0, 60, 120):
            rad = math.radians(deg)
            dx, dy = math.cos(rad) * 40.0, math.sin(rad) * 40.0
            d.line([p(cx - dx, cy - dy), p(cx + dx, cy + dy)], fill=fg, width=sw)
            for sign in (-1.0, 1.0):
                bx, by = cx + sign * math.cos(rad) * 26.0, cy + sign * math.sin(rad) * 26.0
                for b_off in (-42, 42):
                    brad = math.radians(deg + b_off)
                    d.line(
                        [p(bx, by), p(bx + sign * math.cos(brad) * 13.0, by + sign * math.sin(brad) * 13.0)],
                        fill=fg,
                        width=max(3, sw - 1),
                    )
        d.ellipse(box(41, 41, 59, 59), fill=tn, outline=fg, width=max(3, sw - 1))
    elif kind == "sparkles":
        # Праздничные звёзды-искры
        d.polygon([p(44, 8), p(53, 36), p(82, 45), p(53, 54), p(44, 84), p(35, 54), p(6, 45), p(35, 36)], fill=tn)
        d.line([p(44, 8), p(53, 36), p(82, 45), p(53, 54), p(44, 84), p(35, 54), p(6, 45), p(35, 36), p(44, 8)], fill=fg, width=max(3, sw - 1), joint="curve")
        d.line([p(82, 12), p(82, 30)], fill=fg, width=max(3, sw - 1))
        d.line([p(73, 21), p(91, 21)], fill=fg, width=max(3, sw - 1))
        d.line([p(80, 68), p(80, 86)], fill=fg, width=max(3, sw - 1))
        d.line([p(71, 77), p(89, 77)], fill=fg, width=max(3, sw - 1))
    elif kind == "palette":
        # Палитра тем оформления
        d.ellipse(box(8, 12, 92, 88), fill=tn, outline=fg, width=sw)
        for cx, cy in ((32, 36), (52, 28), (70, 40), (34, 58)):
            d.ellipse(box(cx - 6, cy - 6, cx + 6, cy + 6), fill=fg)
        d.ellipse(box(56, 56, 76, 74), fill=fg)
    elif kind == "star":
        # 5-конечная парадная звезда (23 Февраля / 9 Мая)
        pts = []
        for idx in range(10):
            ang = math.radians(-90 + idx * 36)
            rr = 44.0 if idx % 2 == 0 else 19.0
            pts.append(p(50.0 + math.cos(ang) * rr, 50.0 + math.sin(ang) * rr))
        d.polygon(pts, fill=tn)
        d.line(pts + [pts[0]], fill=fg, width=max(3, sw - 1), joint="curve")
    elif kind == "flower":
        # Весенний цветок (8 Марта)
        for deg in range(0, 360, 72):
            rad = math.radians(deg - 90)
            px, py = 50.0 + math.cos(rad) * 24.0, 50.0 + math.sin(rad) * 24.0
            d.ellipse(box(px - 17, py - 17, px + 17, py + 17), fill=tn, outline=fg, width=max(3, sw - 1))
        d.ellipse(box(37, 37, 63, 63), fill=fg)
    elif kind == "flag":
        # Праздничный флаг (12 Июня — День России)
        d.line([p(18, 10), p(18, 92)], fill=fg, width=sw)
        rrect(box(20, 14, 88, 62), r_sm, fill=tn, outline=fg, width=sw)
        d.line([p(22, 30), p(86, 30)], fill=fg, width=max(3, sw - 1))
        d.line([p(22, 46), p(86, 46)], fill=fg, width=max(3, sw - 1))
    elif kind == "scales":
        # Весы правосудия (3 Декабря — День юриста)
        d.line([p(50, 12), p(50, 86)], fill=fg, width=sw)
        d.line([p(26, 86), p(74, 86)], fill=fg, width=sw)
        d.line([p(16, 28), p(84, 28)], fill=fg, width=sw)
        d.line([p(22, 28), p(12, 54)], fill=fg, width=max(3, sw - 1))
        d.line([p(22, 28), p(32, 54)], fill=fg, width=max(3, sw - 1))
        d.chord(box(8, 46, 36, 66), 0, 180, fill=tn, outline=fg, width=max(3, sw - 1))
        d.line([p(78, 28), p(68, 54)], fill=fg, width=max(3, sw - 1))
        d.line([p(78, 28), p(88, 54)], fill=fg, width=max(3, sw - 1))
        d.chord(box(64, 46, 92, 66), 0, 180, fill=tn, outline=fg, width=max(3, sw - 1))
    elif kind == "leaf":
        # Осенний кленовый лист (Золотая осень)
        pts = [
            p(50, 8), p(61, 32), p(86, 28), p(72, 48), p(90, 62),
            p(64, 66), p(56, 80), p(50, 74), p(44, 80), p(36, 66),
            p(10, 62), p(28, 48), p(14, 28), p(39, 32),
        ]
        d.polygon(pts, fill=tn)
        d.line(pts + [pts[0]], fill=fg, width=max(3, sw - 1), joint="curve")
        d.line([p(50, 74), p(50, 94)], fill=fg, width=sw)
    elif kind == "constitution":
        # Конституция РФ: книга Основного закона с гербовым знаком
        rrect(box(14, 10, 86, 92), r_md, fill=tn, outline=fg, width=sw)
        d.line([p(28, 12), p(28, 90)], fill=fg, width=sw)
        d.ellipse(box(44, 28, 72, 56), fill=tn, outline=fg, width=max(3, sw - 1))
        d.line([p(42, 68), p(74, 68)], fill=fg, width=max(3, sw - 1))
        d.line([p(46, 78), p(70, 78)], fill=fg, width=max(3, sw - 1))
    elif kind == "shield":
        # Ведомственный геральдический щит
        pts = [p(50, 8), p(86, 22), p(82, 58), p(50, 92), p(18, 58), p(14, 22)]
        d.polygon(pts, fill=tn)
        d.line(pts + [pts[0]], fill=fg, width=sw, joint="curve")
        d.line([p(50, 26), p(50, 72)], fill=fg, width=max(3, sw - 1))
        d.line([p(32, 46), p(68, 46)], fill=fg, width=max(3, sw - 1))

    resample = getattr(getattr(_PILImage, "Resampling", _PILImage), "LANCZOS")
    return img.resize((size * 2, size * 2), resample)


def get_ui_icon(kind: str, tone: str = "blue", size: int = 16) -> Any:
    """
    Возвращает кешированную HiDPI CTkImage-иконку в едином стиле «Пастельный Duotone»
    с автоматической адаптацией под Светлую и Тёмную темы.
    """
    if _PILImage is None or _PILImageDraw is None:
        return None
    cache_key = (kind, tone, int(size))
    if cache_key in _UI_ICON_CACHE:
        return _UI_ICON_CACHE[cache_key]
    spec = UI_ICON_TONES.get(tone, UI_ICON_TONES["blue"])
    (l_fg, l_tn, l_a), (d_fg, d_tn, d_a) = spec
    try:
        l_img = _render_duotone_icon_pil(kind, _hex_to_rgba(l_fg, 255), _hex_to_rgba(l_tn, l_a), size=int(size))
        d_img = _render_duotone_icon_pil(kind, _hex_to_rgba(d_fg, 255), _hex_to_rgba(d_tn, d_a), size=int(size))
        if l_img is not None and d_img is not None:
            icon = ctk.CTkImage(light_image=l_img, dark_image=d_img, size=(int(size), int(size)))
            _UI_ICON_CACHE[cache_key] = icon
            return icon
    except Exception:
        return None
    return None


def get_ui_icon_pair(kind: str, inactive_tone: str = "blue", size: int = 16) -> tuple[Any, Any]:
    """Возвращает пару (активная белая Duotone-иконка, неактивная тонированная Duotone-иконка)."""
    return (
        get_ui_icon(kind, "white", size=size),
        get_ui_icon(kind, inactive_tone, size=size),
    )


def create_tab_icons() -> dict[str, dict[str, Any]]:
    """Создаёт парные «Пастельный Duotone» HiDPI-иконки для 4 вкладок карточки задачи."""
    icons: dict[str, dict[str, Any]] = {}
    for kind, tone in (
        ("card", "blue"),
        ("subtasks", "green"),
        ("docs", "amber"),
        ("logs", "violet"),
    ):
        act, inact = get_ui_icon_pair(kind, tone, size=17)
        if act is not None and inact is not None:
            icons[kind] = {"active": act, "inactive": inact}
    return icons


def create_focus_icons() -> dict[str, Any]:
    """Создаёт парные «Пастельный Duotone» HiDPI-иконки для кнопки режима концентрации."""
    act, inact = get_ui_icon_pair("focus", "amber", size=16)
    res: dict[str, Any] = {}
    if inact is not None:
        res["inactive"] = inact
    if act is not None:
        res["active"] = act
    return res


def _subtract_months(ref_date: date, months: int) -> date:
    """Корректно вычитает заданное количество календарных месяцев из даты."""
    total_months = (ref_date.year * 12 + (ref_date.month - 1)) - int(months)
    year = total_months // 12
    month = (total_months % 12) + 1
    max_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(ref_date.day, max_day))


# =============================================================================
# Вспомогательные функции ОС (открытие файлов и папок в Windows)
# =============================================================================

def configure_windows_app_id() -> None:
    """Назначает уникальный AppUserModelID в Windows, чтобы панель задач отображала иконку программы."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "FallenNoise.LegalPlanner.Desktop.1"
        )
    except Exception:
        pass


def apply_window_icon(window: tk.Misc, is_root: bool = False) -> None:
    """
    Применяет единую иконку приложения (.ico) к окну и панели задач.
    Повторно применяет иконку после 250 мс, чтобы перекрыть отложенную подмену иконки CustomTkinter.
    """
    icon_path = get_resource_path(APP_ICON_FILENAME)
    if not os.path.isfile(icon_path):
        return

    def _set_icon() -> None:
        if not window.winfo_exists():
            return
        try:
            if is_root:
                window.wm_iconbitmap(default=icon_path)  # type: ignore[attr-defined]
            window.iconbitmap(icon_path)  # type: ignore[attr-defined]
        except tk.TclError:
            pass

    _set_icon()
    window.after(250, _set_icon)
    window.after(550, _set_icon)


def open_path_in_os(path: str) -> None:
    """Открывает файл или папку средствами ОС с перехватом системных ошибок."""
    if not os.path.exists(path):
        messagebox.showerror(
            "Объект не найден",
            f"Не удалось найти файл или папку по пути:\n{path}",
        )
        return
    try:
        if hasattr(os, "startfile"):
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except OSError as exc:
        messagebox.showerror(
            "Ошибка открытия",
            f"Не удалось открыть объект:\n{path}\n\nСистемная ошибка: {exc}",
        )


# =============================================================================
# Единая система всплывающих подсказок для всех кнопок планера (v4.4)
# =============================================================================

def _safe_focus_dialog(dialog: tk.Misc, focus_widget: Optional[tk.Misc] = None) -> None:
    """Безопасно переводит фокус на диалог и (опционально) его виджет, если окно не было закрыто."""
    try:
        if not dialog.winfo_exists():
            return
        dialog.focus_force()
        if focus_widget is not None and focus_widget.winfo_exists():
            focus_widget.focus_set()
    except tk.TclError:
        pass


def _bind_dialog_ru_hotkeys(dialog: tk.Misc) -> None:
    """Включает Ctrl+C/V/X/A в русской и английской раскладках для полей ввода модального окна."""
    def _on_ctrl(event: tk.Event) -> Optional[str]:
        if event.state & 0x20000:
            return None
        widget = dialog.focus_get()
        if not isinstance(widget, (tk.Entry, tk.Text)):
            return None
        keycode = event.keycode
        keysym_lower = (event.keysym or "").lower()
        if keycode == 65:
            if isinstance(widget, tk.Entry):
                widget.selection_range(0, "end")
                widget.icursor("end")
            elif isinstance(widget, tk.Text):
                widget.tag_add("sel", "1.0", "end-1c")
                widget.mark_set("insert", "end-1c")
            return "break"
        if keysym_lower in ("c", "v", "x"):
            return None
        if keycode == 67:
            widget.event_generate("<<Copy>>")
            return "break"
        if keycode == 86:
            widget.event_generate("<<Paste>>")
            return "break"
        if keycode == 88:
            widget.event_generate("<<Cut>>")
            return "break"
        return None

    dialog.bind("<Control-KeyPress>", _on_ctrl, add="+")


def _format_tooltip_geometry(
    win: tk.Toplevel,
    pointer_x: int,
    pointer_y: int,
    tip_w: int,
    tip_h: int,
    dx: int = 14,
    dy: int = 20,
) -> str:
    """
    Вычисляет корректную строку геометрии (+X+Y / -X+Y) для всплывающей подсказки
    с поддержкой мультимониторных конфигураций Windows (в том числе мониторов слева/справа).
    """
    try:
        vx = int(win.winfo_vrootx())
        vy = int(win.winfo_vrooty())
        vw = max(int(win.winfo_vrootwidth()), int(win.winfo_screenwidth()))
        vh = max(int(win.winfo_vrootheight()), int(win.winfo_screenheight()))
    except Exception:
        vx, vy, vw, vh = 0, 0, 1920, 1080

    x = int(pointer_x) + dx
    y = int(pointer_y) + dy

    if vx <= pointer_x <= vx + vw:
        if x + tip_w > vx + vw - 12:
            x = int(pointer_x) - tip_w - 10
        if x < vx + 6:
            x = vx + 6
    if vy <= pointer_y <= vy + vh:
        if y + tip_h > vy + vh - 16:
            y = int(pointer_y) - tip_h - 10
        if y < vy + 6:
            y = vy + 6

    return f"{int(x):+d}{int(y):+d}"


class ButtonTooltipManager:
    """
    Управляет всплывающими подсказками при наведении курсора на любые кнопки
    и интерактивные элементы планера:
      - защита от мерцания на дочерних Canvas/Label CustomTkinter;
      - скрытие при нажатии клавиш (Esc/Alt+Tab), кликах, прокрутке, сворачивании и закрытии окон;
      - проверка реального положения курсора перед показом (исключает «зависшие» подсказки);
      - поддержка динамических подсказок, мультимониторных систем и содержательных fallback-описаний.
    """

    _TEXT_FALLBACK_TIPS: dict[str, str] = {
        "▲": "Переместить позицию выше",
        "▼": "Переместить позицию ниже",
        "✎": "Редактировать запись",
        "✕": "Очистить поле / удалить",
        "●": "Выбрать цвет бейджа",
        "«": "Предыдущий год",
        "»": "Следующий год",
        "‹": "Предыдущий месяц",
        "›": "Следующий месяц",
        "Сегодня": "Выбрать сегодняшнюю дату",
        "Закрыть": "Закрыть окно (Esc)",
        "Закрыть (Esc)": "Закрыть окно (Esc)",
        "Отмена": "Отменить действие и закрыть окно",
        "Рассчитать": "Рассчитать дату от сегодняшнего дня по указанному количеству дней",
        "Очистить срок": "Удалить установленный срок",
        "Копировать текст": "Скопировать текст в буфер обмена Windows",
        "Очистить": "Очистить текстовое поле",
        "Удалить комм.": "Удалить комментарий к выполнению этапа",
        "Создать бэкап (.zip)": "Создать полный архив базы данных и всех вложений в папку backups/",
        "Открыть папку": "Открыть папку в Проводнике Windows",
        "Выделить старые (оставить 5)": "Отметить все старые архивы, кроме 5 самых свежих",
        "Страховочные": "Отметить только автоматические страховочные архивы",
        "Все": "Выделить все элементы в списке",
        "Снять": "Снять выделение со всех элементов",
        "Сохранить настройки автоочистки": "Сохранить правило автоматического удаления старых бэкапов",
        "Очистить старые по правилу сейчас": "Немедленно удалить устаревшие архивы согласно выбранному правилу",
        "Подключить существующую БД...": "Открыть существующий файл базы данных SQLite (.db)",
        "Перенести текущую базу в...": "Сохранить копию текущей БД (и вложений) в новое место и подключить её",
        "Создать новую пустую БД...": "Создать новый пустой файл базы данных и переключиться на него",
        "Сбросить на путь по умолчанию": "Вернуться к портативной базе legal_planner.db рядом с программой",
        "Восстановить базу и вложения из бэкапа (.zip)...": "Заменить текущую базу и вложения данными из ранее сохранённого .zip архива",
        "Обновить список": "Пересканировать подключённые съёмные диски и облачные папки",
        "Выбрать папку...": "Выбрать целевую папку на диске, флешке или в облаке вручную",
        "Сверить": "Сравнить дату обновления и число задач в текущей и целевой базах",
        "Отправить программу и данные": "Перенести актуальную базу, вложения и программу в выбранную папку",
        "Забрать данные ОТТУДА сюда": "Загрузить свежую базу и вложения из выбранной папки на этот ПК",
        "Как получить токен?": "Показать инструкцию по получению OAuth-токена на Полигоне Яндекс.Диска",
        "Показать": "Показать скрытые символы в поле ввода",
        "Скрыть": "Скрыть символы точками",
        "Проверить / Сверить": "Проверить подключение к Яндекс.Диску и сравнить актуальность копий",
        "Отправить в Яндекс.Диск": "Инкрементально отправить базу и изменённые вложения на Яндекс.Диск",
        "Забрать из Яндекс.Диска": "Скачать актуальную базу и вложения с Яндекс.Диска на этот ПК",
        "Очистить корзину": "Безвозвратно удалить все задачи и файлы из корзины",
        "Восстановить": "Восстановить задачу из корзины со всеми этапами и документами",
        "Навсегда": "Безвозвратно удалить задачу и её файлы с диска",
        "Войти": "Проверить PIN-код / пароль и открыть Юридический планер",
        "Выход": "Закрыть приложение без входа",
        "Новый шаблон": "Создать новый шаблон юридического дела с нуля",
        "Экспорт .json": "Сохранить список в переносной файл .json для обмена или резервной копии",
        "Импорт .json": "Загрузить записи из ранее сохранённого файла .json",
        "Базовые": "Восстановить недостающие встроенные шаблоны без удаления ваших",
        "Базовые значения": "Восстановить недостающие стандартные элементы без удаления ваших",
        "Копировать": "Создать копию выбранного шаблона для быстрого редактирования",
        "Удалить": "Удалить выбранный элемент",
        "Создать новую задачу по шаблону": "Создать новую задачу с этапами и авторасчётом сроков по шаблону",
        "Добавить этап": "Добавить введённый этап в чек-лист шаблона",
        "Сохранить шаблон": "Сохранить изменения в библиотеке шаблонов",
        "Создать шаблон": "Сохранить новый шаблон в библиотеке",
        "Сохранить изменения шаблона": "Записать изменения выбранного шаблона в базу данных",
        "Добавить и выбрать": "Сохранить новую запись в справочнике и сразу выбрать её в задаче",
        "Справочник": "Открыть полный редактор справочников планера",
        "Добавить в справочник": "Сохранить новую запись в активный справочник",
        "Сохранить изменения": "Обновить выбранную запись справочника во всех задачах и шаблонах",
        "Закрыть окно справочников": "Закрыть редактор справочников (Esc)",
        "Перенести и удалить": "Перенести привязанные задачи на выбранное значение и удалить запись",
        "Создать копию": "Создать дубликат текущей задачи с выбранными параметрами",
    }

    def __init__(self) -> None:
        self._registry: dict[str, Any] = {}
        self._after_id: Optional[str] = None
        self._tip_win: Optional[tk.Toplevel] = None
        self._active_owner_path: Optional[str] = None
        self._last_xy: tuple[int, int] = (0, 0)
        self._get_theme: Callable[[], str] = lambda: "Dark"
        self._root: Optional[tk.Misc] = None

    def bind_app(self, root_app: tk.Misc, get_theme: Callable[[], str]) -> None:
        self._root = root_app
        self._get_theme = get_theme
        root_app.bind_all("<Enter>", self._on_global_enter, add="+")
        root_app.bind_all("<Motion>", self._on_global_motion, add="+")
        root_app.bind_all("<Leave>", self._on_global_leave, add="+")
        root_app.bind_all("<ButtonPress>", lambda _e: self.hide(), add="+")
        root_app.bind_all("<KeyPress>", lambda _e: self.hide(), add="+")
        root_app.bind_all("<MouseWheel>", lambda _e: self.hide(), add="+")
        root_app.bind_all("<Destroy>", self._on_global_destroy, add="+")
        root_app.bind_all("<Unmap>", self._on_global_unmap, add="+")
        root_app.bind_all("<FocusOut>", self._on_global_focus_out, add="+")

    def register(self, widget: tk.Misc, tip: Any) -> None:
        if widget is None:
            return
        try:
            w_path = str(widget)
        except Exception:
            return
        self._registry[w_path] = tip
        self._bind_subtree(widget, w_path)
        try:
            widget.after_idle(lambda w=widget, p=w_path: self._bind_subtree(w, p))
        except Exception:
            pass

    def _bind_subtree(self, widget: tk.Misc, owner_path: str) -> None:
        try:
            if not widget.winfo_exists():
                return
        except Exception:
            return
        if not getattr(widget, "_lp_tip_bound", False):
            setattr(widget, "_lp_tip_bound", True)
            setattr(widget, "_lp_tip_owner", owner_path)
            widget.bind("<Enter>", lambda e, p=owner_path: self._on_owner_enter(e, p), add="+")
            widget.bind("<Motion>", lambda e: self._on_owner_motion(e), add="+")
            widget.bind("<Leave>", lambda e, p=owner_path: self._on_owner_leave(e, p), add="+")
            widget.bind("<ButtonPress>", lambda _e: self.hide(), add="+")
        try:
            for child in widget.winfo_children():
                self._bind_subtree(child, owner_path)
        except Exception:
            pass

    def _on_global_destroy(self, event: tk.Event) -> None:
        try:
            w_path = str(event.widget)
        except Exception:
            return
        if w_path in self._registry:
            self._registry.pop(w_path, None)
        if self._active_owner_path is not None and (
            self._active_owner_path == w_path
            or self._active_owner_path.startswith(w_path + ".")
        ):
            self.hide()

    def _on_global_unmap(self, event: tk.Event) -> None:
        if self._active_owner_path is None:
            return
        try:
            w_path = str(event.widget)
        except Exception:
            return
        if self._active_owner_path == w_path or self._active_owner_path.startswith(w_path + "."):
            self.hide()

    def _on_global_focus_out(self, event: tk.Event) -> None:
        if self._tip_win is None and self._after_id is None:
            return
        try:
            if event.widget is event.widget.winfo_toplevel():
                self.hide()
        except Exception:
            self.hide()

    def _resolve_owner_from_widget(self, w: Any) -> Optional[str]:
        cur = w
        while cur is not None:
            try:
                p = str(cur)
            except Exception:
                break
            if p in self._registry:
                return p
            owner = getattr(cur, "_lp_tip_owner", None)
            if owner and owner in self._registry:
                return owner
            if isinstance(cur, ctk.CTkButton):
                return p
            try:
                parent_name = cur.winfo_parent()
                cur = cur.nametowidget(parent_name) if parent_name else None
            except Exception:
                break
        return None

    def _get_fallback_tip_for_button(self, btn_path: str) -> Optional[str]:
        if self._root is None:
            return None
        try:
            btn = self._root.nametowidget(btn_path)
        except Exception:
            return None
        if not isinstance(btn, ctk.CTkButton):
            return None
        try:
            txt = " ".join(str(btn.cget("text") or "").split()).strip()
        except Exception:
            txt = ""
        if not txt:
            return None
        if txt in self._TEXT_FALLBACK_TIPS:
            return self._TEXT_FALLBACK_TIPS[txt]
        if txt.isdigit():
            return f"Выбрать дату: {txt}-е число месяца"
        if txt.startswith("+") and ("дн." in txt or "р.д." in txt):
            return f"Быстрый выбор срока: {txt} от сегодняшнего дня"
        return f"Действие: {txt}"

    def _on_global_enter(self, event: tk.Event) -> None:
        if self._tip_win is not None:
            try:
                tip_path = str(self._tip_win)
                ev_path = str(event.widget)
                if ev_path == tip_path or ev_path.startswith(tip_path + "."):
                    return
            except Exception:
                pass
        owner_path = self._resolve_owner_from_widget(event.widget)
        if owner_path is not None:
            self._on_owner_enter(event, owner_path)

    def _on_global_motion(self, event: tk.Event) -> None:
        if self._active_owner_path is not None:
            self._last_xy = (getattr(event, "x_root", self._last_xy[0]), getattr(event, "y_root", self._last_xy[1]))

    def _on_global_leave(self, event: tk.Event) -> None:
        if self._active_owner_path is not None:
            self._on_owner_leave(event, self._active_owner_path)

    def _on_owner_enter(self, event: tk.Event, owner_path: str) -> None:
        self._last_xy = (getattr(event, "x_root", 0), getattr(event, "y_root", 0))
        if owner_path == self._active_owner_path and (self._tip_win is not None or self._after_id is not None):
            return
        self.hide()
        self._active_owner_path = owner_path
        root_w = self._root or event.widget
        try:
            self._after_id = root_w.after(400, lambda p=owner_path: self._show(p))
        except Exception:
            self._after_id = None

    def _on_owner_motion(self, event: tk.Event) -> None:
        self._last_xy = (getattr(event, "x_root", 0), getattr(event, "y_root", 0))

    def _on_owner_leave(self, event: tk.Event, owner_path: str) -> None:
        if self._active_owner_path != owner_path:
            return
        try:
            xr = getattr(event, "x_root", -1)
            yr = getattr(event, "y_root", -1)
            under = event.widget.winfo_containing(xr, yr)
            if under is not None:
                under_path = str(under)
                if under_path == owner_path or under_path.startswith(owner_path + "."):
                    return
        except Exception:
            pass
        self.hide()

    def hide(self) -> None:
        if self._after_id is not None and self._root is not None:
            try:
                self._root.after_cancel(self._after_id)
            except Exception:
                pass
        self._after_id = None
        self._active_owner_path = None
        if self._tip_win is not None:
            try:
                if self._tip_win.winfo_exists():
                    self._tip_win.destroy()
            except Exception:
                pass
            self._tip_win = None

    def _show(self, owner_path: str) -> None:
        self._after_id = None
        if self._active_owner_path != owner_path or self._root is None:
            return
        try:
            target_w = self._root.nametowidget(owner_path)
            if not target_w.winfo_exists() or not target_w.winfo_ismapped():
                return
            px, py = self._root.winfo_pointerxy()
            self._last_xy = (px, py)
            under = self._root.winfo_containing(px, py)
            if under is None:
                return
            under_path = str(under)
            if under_path != owner_path and not under_path.startswith(owner_path + "."):
                return
        except Exception:
            return

        tip_entry = self._registry.get(owner_path)
        if callable(tip_entry):
            try:
                tip_text = str(tip_entry() or "").strip()
            except Exception:
                tip_text = ""
        elif isinstance(tip_entry, str):
            tip_text = tip_entry.strip()
        else:
            tip_text = self._get_fallback_tip_for_button(owner_path) or ""

        if not tip_text:
            return

        theme = self._get_theme()
        if theme == "Light":
            bg, fg, muted, border = "#ffffff", "#0f172a", "#475569", "#94a3b8"
        else:
            bg, fg, muted, border = "#1b2230", "#f8fafc", "#cbd5e1", "#3b4c68"

        try:
            parent_win = target_w.winfo_toplevel()
        except Exception:
            parent_win = self._root

        win = tk.Toplevel(parent_win)
        win.wm_overrideredirect(True)
        try:
            win.wm_attributes("-topmost", True)
        except tk.TclError:
            pass

        frame = tk.Frame(win, bg=bg, highlightbackground=border, highlightthickness=1, padx=9, pady=6)
        frame.pack(fill="both", expand=True)

        lines = [ln.strip() for ln in tip_text.splitlines() if ln.strip()]
        tk.Label(
            frame,
            text=lines[0],
            bg=bg,
            fg=fg,
            font=("Segoe UI", 9, "bold"),
            justify="left",
            anchor="w",
            wraplength=340,
        ).pack(anchor="w")

        if len(lines) > 1:
            tk.Label(
                frame,
                text="\n".join(lines[1:]),
                bg=bg,
                fg=muted,
                font=("Segoe UI", 8),
                justify="left",
                anchor="w",
                wraplength=340,
            ).pack(anchor="w", pady=(2, 0))

        win.update_idletasks()
        tw = win.winfo_reqwidth()
        th = win.winfo_reqheight()
        geom = _format_tooltip_geometry(win, self._last_xy[0], self._last_xy[1], tw, th, dx=14, dy=20)
        win.wm_geometry(geom)
        self._tip_win = win


_GLOBAL_TOOLTIP_MANAGER = ButtonTooltipManager()


def attach_tooltip(widget: tk.Misc, text_or_fn: Any) -> None:
    """Назначает всплывающую подсказку при наведении курсора на кнопку или элемент управления."""
    _GLOBAL_TOOLTIP_MANAGER.register(widget, text_or_fn)


# =============================================================================
# Компактный календарь выбора даты (CTkToplevel на базе stdlib calendar)
# =============================================================================

class DatePickerDialog(ctk.CTkToplevel):
    """Всплывающее окно выбора даты на базе стандартного модуля calendar."""

    def __init__(
        self,
        parent: tk.Misc,
        initial_date_str: str,
        on_select: Callable[[str], None],
    ) -> None:
        super().__init__(parent)
        self._owner_parent = parent
        self.on_select = on_select
        self.title("Выбор срока")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)

        self.selected_date = self._parse_initial_date(initial_date_str)
        self.view_year = self.selected_date.year
        self.view_month = self.selected_date.month

        self._build_ui()
        self._render_calendar()
        self._center_near_parent(parent)

        self.protocol("WM_DELETE_WINDOW", self._close)
        self.bind("<Escape>", lambda _e: self._close())
        _bind_dialog_ru_hotkeys(self)
        self.after(20, lambda: _safe_focus_dialog(self))

    @staticmethod
    def _parse_initial_date(date_str: str) -> date:
        cleaned = (date_str or "").strip()
        if cleaned:
            try:
                return datetime.strptime(cleaned, DATE_FORMAT_RU).date()
            except ValueError:
                pass
        return date.today()

    def _center_near_parent(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        width = self.winfo_reqwidth()
        height = self.winfo_reqheight()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        x = max(20, px + (pw - width) // 2)
        y = max(20, py + (ph - height) // 2)
        self.geometry(f"+{x}+{y}")

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, corner_radius=10)
        container.pack(fill="both", expand=True, padx=12, pady=12)

        nav_frame = ctk.CTkFrame(container, fg_color="transparent")
        nav_frame.pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            nav_frame, text="«", width=30, height=28, command=lambda: self._shift_year(-1)
        ).pack(side="left", padx=2)
        ctk.CTkButton(
            nav_frame, text="‹", width=30, height=28, command=lambda: self._shift_month(-1)
        ).pack(side="left", padx=2)

        self.lbl_month_year = ctk.CTkLabel(
            nav_frame,
            text="",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=160,
        )
        self.lbl_month_year.pack(side="left", expand=True, padx=4)

        ctk.CTkButton(
            nav_frame, text="›", width=30, height=28, command=lambda: self._shift_month(1)
        ).pack(side="left", padx=2)
        ctk.CTkButton(
            nav_frame, text="»", width=30, height=28, command=lambda: self._shift_year(1)
        ).pack(side="left", padx=2)

        weekdays_frame = ctk.CTkFrame(container, fg_color="transparent")
        weekdays_frame.pack(fill="x", pady=(0, 4))
        for idx, day_name in enumerate(RUSSIAN_WEEKDAYS):
            text_color = ("#dc2626", "#f87171") if idx >= 5 else ("#475569", "#94a3b8")
            lbl = ctk.CTkLabel(
                weekdays_frame,
                text=day_name,
                width=38,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=text_color,
            )
            lbl.grid(row=0, column=idx, padx=2)

        self.days_frame = ctk.CTkFrame(container, fg_color="transparent")
        self.days_frame.pack(fill="both", expand=True, pady=(0, 8))

        quick_frame = ctk.CTkFrame(container, fg_color="transparent")
        quick_frame.pack(fill="x", pady=(2, 4))

        for label, delta in (("Сегодня", 0), ("+3 дн.", 3), ("+7 дн.", 7), ("+10 дн.", 10), ("+30 дн.", 30)):
            ctk.CTkButton(
                quick_frame,
                text=label,
                width=52,
                height=25,
                font=ctk.CTkFont(size=11),
                fg_color=("#e2e8f0", "#334155"),
                hover_color=("#cbd5e1", "#475569"),
                text_color=("#0f172a", "#f8fafc"),
                command=lambda d=delta: self._pick_date(date.today() + timedelta(days=d)),
            ).pack(side="left", padx=2, expand=True, fill="x")

        biz_frame = ctk.CTkFrame(container, fg_color="transparent")
        biz_frame.pack(fill="x", pady=(2, 4))
        for label, delta in (("+3 р.д.", 3), ("+5 р.д.", 5), ("+10 р.д.", 10), ("+15 р.д.", 15)):
            ctk.CTkButton(
                biz_frame,
                text=label,
                width=58,
                height=25,
                font=ctk.CTkFont(size=11, weight="bold"),
                fg_color=("#f1ebfa", "#241d36"),
                hover_color=("#e3d6f6", "#31274a"),
                border_width=1,
                border_color=("#c3afe2", "#473a66"),
                text_color=("#5b21b6", "#d8b4fe"),
                command=lambda d=delta: self._pick_date(add_business_days_ru(date.today(), d)),
            ).pack(side="left", padx=2, expand=True, fill="x")

        calc_frame = ctk.CTkFrame(container, fg_color="transparent")
        calc_frame.pack(fill="x", pady=(2, 4))
        ctk.CTkLabel(
            calc_frame, text="От сегодня +", font=ctk.CTkFont(size=11), text_color=("#475569", "#94a3b8")
        ).pack(side="left", padx=(2, 4))
        self._entry_calc_days = ctk.CTkEntry(calc_frame, width=48, height=25, justify="center")
        self._entry_calc_days.insert(0, "5")
        self._entry_calc_days.pack(side="left", padx=(0, 4))
        self._var_calc_mode = tk.StringVar(value="раб. дн. РФ")
        ctk.CTkOptionMenu(
            calc_frame,
            values=["раб. дн. РФ", "календ. дн."],
            variable=self._var_calc_mode,
            width=102,
            height=25,
            font=ctk.CTkFont(size=11),
        ).pack(side="left", padx=(0, 4))
        ctk.CTkButton(
            calc_frame,
            text="Рассчитать",
            width=78,
            height=25,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#1e40af"),
            command=self._apply_custom_days_calc,
        ).pack(side="left", expand=True, fill="x")

        bottom_frame = ctk.CTkFrame(container, fg_color="transparent")
        bottom_frame.pack(fill="x", pady=(4, 0))

        ctk.CTkButton(
            bottom_frame,
            text="Очистить срок",
            height=28,
            fg_color="transparent",
            border_width=1,
            text_color=("#475569", "#cbd5e1"),
            command=self._clear_date,
        ).pack(side="left", expand=True, fill="x", padx=(0, 4))

        ctk.CTkButton(
            bottom_frame,
            text="Закрыть",
            height=28,
            fg_color=("#94a3b8", "#475569"),
            hover_color=("#64748b", "#64748b"),
            command=self._close,
        ).pack(side="left", expand=True, fill="x", padx=(4, 0))

    def _shift_month(self, delta: int) -> None:
        month = self.view_month + delta
        year = self.view_year
        if month < 1:
            month = 12
            year -= 1
        elif month > 12:
            month = 1
            year += 1
        self.view_year = year
        self.view_month = month
        self._render_calendar()

    def _shift_year(self, delta: int) -> None:
        self.view_year = max(1970, min(2100, self.view_year + delta))
        self._render_calendar()

    def _render_calendar(self) -> None:
        for child in self.days_frame.winfo_children():
            child.destroy()

        self.lbl_month_year.configure(
            text=f"{RUSSIAN_MONTHS[self.view_month]} {self.view_year}"
        )

        cal = calendar.Calendar(firstweekday=0)
        month_weeks = cal.monthdayscalendar(self.view_year, self.view_month)
        today = date.today()

        for row_idx, week in enumerate(month_weeks):
            for col_idx, day_num in enumerate(week):
                if day_num == 0:
                    spacer = ctk.CTkLabel(self.days_frame, text="", width=38, height=30)
                    spacer.grid(row=row_idx, column=col_idx, padx=2, pady=2)
                    continue

                current_day = date(self.view_year, self.view_month, day_num)
                is_selected = current_day == self.selected_date
                is_today = current_day == today
                is_weekend = is_ru_non_working_day(current_day)

                if is_selected:
                    fg_color = ("#2563eb", "#1f6aa5")
                    hover_color = ("#1d4ed8", "#144870")
                    text_color = ("#ffffff", "#ffffff")
                    border_width = 0
                elif is_today:
                    fg_color = ("#dbeafe", "#1e3a5f")
                    hover_color = ("#bfdbfe", "#254b7c")
                    text_color = ("#1d4ed8", "#93c5fd")
                    border_width = 1
                else:
                    fg_color = ("#f1f5f9", "#2b303b")
                    hover_color = ("#cbd5e1", "#3b4252")
                    text_color = (
                        ("#dc2626", "#fca5a5")
                        if is_weekend
                        else ("#111827", "#e5e7eb")
                    )
                    border_width = 0

                btn = ctk.CTkButton(
                    self.days_frame,
                    text=str(day_num),
                    width=38,
                    height=30,
                    corner_radius=6,
                    fg_color=fg_color,
                    hover_color=hover_color,
                    text_color=text_color,
                    border_width=border_width,
                    border_color=("#2563eb", "#60a5fa"),
                    command=lambda d=current_day: self._pick_date(d),
                )
                btn.grid(row=row_idx, column=col_idx, padx=2, pady=2)

    def _close(self) -> None:
        owner = self._owner_parent
        self.destroy()
        if isinstance(owner, tk.Toplevel) and owner.winfo_exists():
            try:
                owner.grab_set()
                owner.focus_force()
            except tk.TclError:
                pass

    def _pick_date(self, chosen: date) -> None:
        self.on_select(chosen.strftime(DATE_FORMAT_RU))
        self._close()

    def _apply_custom_days_calc(self) -> None:
        raw = self._entry_calc_days.get().strip()
        try:
            n_days = int(raw)
        except ValueError:
            return
        if self._var_calc_mode.get().startswith("раб"):
            target = add_business_days_ru(date.today(), n_days)
        else:
            target = date.today() + timedelta(days=n_days)
        self._pick_date(target)

    def _clear_date(self) -> None:
        self.on_select("")
        self._close()


# =============================================================================
# Универсальное модальное окно форматированного редактирования текста (CTkToplevel)
# =============================================================================

class RichTextModalDialog(ctk.CTkToplevel):
    """
    Модальное окно просмотра, форматирования (жирный, курсив, подчеркивание,
    цветной маркер), копирования и редактирования текста.
    """

    def __init__(
        self,
        parent: "LegalPlannerApp",
        window_title: str,
        heading: str,
        initial_markup: str,
        on_save: Callable[[str], Any],
        badge_text: str = "",
        badge_color: tuple[str, str] = ("#2563eb", "#60a5fa"),
        save_btn_text: str = "Сохранить (Ctrl+Enter)",
        allow_empty: bool = False,
        empty_warning: str = "Текст не может быть пустым.",
    ) -> None:
        super().__init__(parent)
        self.parent_app = parent
        self.on_save = on_save
        self.allow_empty = allow_empty
        self.empty_warning = empty_warning

        self.title(window_title)
        self.geometry("690x450")
        self.minsize(530, 330)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)

        # Поддержка Ctrl+C/V/X/A и Ctrl+B/I/U на русской и английской раскладках
        self.bind("<Control-KeyPress>", self._on_ctrl_keypress)
        self.bind("<Escape>", lambda _e: self.destroy())

        self._build_ui(
            heading=heading,
            initial_markup=initial_markup,
            badge_text=badge_text,
            badge_color=badge_color,
            save_btn_text=save_btn_text,
        )
        self._center_near_parent(parent)
        self.after(25, self._focus_textbox)

    def _on_ctrl_keypress(self, event: tk.Event) -> Optional[str]:
        if event.state & 0x20000:
            return None
        widget = self.focus_get()
        if not isinstance(widget, (tk.Entry, tk.Text)):
            return None
        keycode = event.keycode
        keysym_lower = (event.keysym or "").lower()
        if keycode == 65:
            self.parent_app._select_all_in_widget(widget)
            return "break"
        # Форматирование текста: Ctrl+B (66), Ctrl+I (73), Ctrl+U (85) на RU/EN
        if isinstance(widget, tk.Text) and widget is self.txt_body._textbox:
            if keycode == 66:
                self.toolbar._apply("bold")
                return "break"
            if keycode == 73:
                self.toolbar._apply("italic")
                return "break"
            if keycode == 85:
                self.toolbar._apply("underline")
                return "break"
        if keysym_lower in ("c", "v", "x"):
            return None
        if keycode == 67:
            widget.event_generate("<<Copy>>")
            return "break"
        if keycode == 86:
            widget.event_generate("<<Paste>>")
            return "break"
        if keycode == 88:
            widget.event_generate("<<Cut>>")
            return "break"
        return None

    def _get_modal_size(self) -> tuple[int, int]:
        return (690, 450)

    def _center_near_parent(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        width, height = self._get_modal_size()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        x = max(20, px + (pw - width) // 2)
        y = max(20, py + (ph - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(
        self,
        heading: str,
        initial_markup: str,
        badge_text: str,
        badge_color: tuple[str, str],
        save_btn_text: str,
    ) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        container = ctk.CTkFrame(self, corner_radius=10)
        container.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(3, weight=1)

        header = ctk.CTkFrame(container, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text=heading,
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        extra_col = self._build_extra_header(header)
        if badge_text:
            ctk.CTkLabel(
                header,
                text=badge_text,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=badge_color,
                anchor="e",
            ).grid(row=0, column=extra_col, sticky="e")

        self._build_extra_subheader(container)

        self.txt_body = ctk.CTkTextbox(
            container,
            wrap="word",
            corner_radius=8,
            border_width=1,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            font=ctk.CTkFont(size=13),
        )
        self.toolbar = RichTextToolbar(
            container,
            target_textbox=self.txt_body,
            get_theme=lambda: self.parent_app.appearance_mode,
            on_hint=self._show_hint,
            compact=False,
        )
        self.toolbar.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 6))

        self.txt_body.grid(row=3, column=0, sticky="nsew", padx=10, pady=(0, 6))
        load_rich_text_into_widget(
            self.txt_body._textbox,
            markup=initial_markup,
            theme_mode=self.parent_app.appearance_mode,
            fallback_px=13,
        )
        self.parent_app._bind_context_menu(self.txt_body)
        self.txt_body._textbox.bind("<Control-Return>", lambda _e: self._save_and_close())

        self._build_extra_body(container)

        self.lbl_hint = ctk.CTkLabel(
            container,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=("#d97706", "#fbbf24"),
            anchor="w",
        )
        self.lbl_hint.grid(row=5, column=0, sticky="ew", padx=10, pady=(0, 4))

        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.grid(row=6, column=0, sticky="ew", padx=10, pady=(0, 10))
        btn_row.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            btn_row,
            text=save_btn_text,
            image=get_ui_icon("save", "white", 15),
            compound="left",
            height=34,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#1e40af"),
            command=self._save_and_close,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        next_btn_col = self._build_extra_buttons(btn_row, start_col=1)

        ctk.CTkButton(
            btn_row,
            text="Копировать текст",
            image=get_ui_icon("copy", "white", 14),
            compound="left",
            width=150,
            height=34,
            fg_color=("#475569", "#334155"),
            hover_color=("#334155", "#475569"),
            command=self._copy_text,
        ).grid(row=0, column=next_btn_col, padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="Закрыть",
            image=get_ui_icon("close", "slate", 14),
            compound="left",
            width=102,
            height=34,
            fg_color=("#cbd5e1", "#3b4252"),
            hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=self.destroy,
        ).grid(row=0, column=next_btn_col + 1)

    def _build_extra_header(self, _header: ctk.CTkFrame) -> int:
        """Переопределяется в наследниках для добавления контролов в шапку модального окна."""
        return 1

    def _build_extra_subheader(self, _container: ctk.CTkFrame) -> None:
        """Опциональный блок сразу под шапкой модального окна (row=1)."""
        return None

    def _build_extra_body(self, _container: ctk.CTkFrame) -> None:
        """Опциональный блок под основным редактором текста (row=4)."""
        return None

    def _build_extra_buttons(self, _btn_row: ctk.CTkFrame, start_col: int) -> int:
        """Опциональные дополнительные кнопки в нижней панели модального окна."""
        return start_col

    def _show_hint(self, text: str) -> None:
        if not self.winfo_exists():
            return
        self.lbl_hint.configure(text=text)
        self.after(3000, lambda: self.lbl_hint.configure(text="") if self.winfo_exists() else None)

    def _focus_textbox(self) -> None:
        _safe_focus_dialog(self, self.txt_body)

    def _copy_text(self) -> None:
        text = self.txt_body.get("1.0", "end-1c").strip()
        if not text:
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.parent_app._set_status("Текст скопирован в буфер обмена.")

    def _save_and_close(self) -> str:
        markup = serialize_rich_text_from_widget(self.txt_body._textbox)
        if not self.allow_empty and not strip_rich_markup(markup).strip():
            messagebox.showwarning(
                "Проверка данных",
                self.empty_warning,
                parent=self,
            )
            return "break"
        if self.on_save(markup) is False:
            return "break"
        self.destroy()
        return "break"


class SubtaskDetailDialog(RichTextModalDialog):
    """Модальное окно для просмотра, форматирования, редактирования текста, комментария и позиции этапа."""

    def __init__(
        self,
        parent: "LegalPlannerApp",
        subtask: dict[str, Any],
        on_save: Callable[[int, str, str, Optional[int], str], None],
        current_index: int = 0,
        total_count: int = 1,
    ) -> None:
        self._subtask_id = int(subtask["id"])
        self._current_index = max(0, int(current_index))
        self._total_count = max(1, int(total_count))
        self._initial_comment = str(subtask.get("comment", "") or "")
        self._initial_deadline_ru = str(subtask.get("deadline_ru", "") or "")
        self._var_pos: Optional[tk.StringVar] = None
        self.entry_sub_deadline: Optional[ctk.CTkEntry] = None
        self.txt_comment: Optional[ctk.CTkTextbox] = None
        is_done = bool(subtask.get("is_done"))

        def _handle_save(markup: str) -> bool:
            target_idx: Optional[int] = None
            if self._var_pos is not None:
                raw_val = self._var_pos.get().strip()
                if raw_val.isdigit():
                    chosen_idx = int(raw_val) - 1
                    if 0 <= chosen_idx < self._total_count and chosen_idx != self._current_index:
                        target_idx = chosen_idx
            comment_markup = (
                serialize_rich_text_from_widget(self.txt_comment._textbox)
                if self.txt_comment is not None
                else self._initial_comment
            )
            dl_text = (
                self.entry_sub_deadline.get().strip()
                if self.entry_sub_deadline is not None
                else self._initial_deadline_ru
            )
            if dl_text:
                try:
                    parse_date_to_iso(dl_text)
                except ValueError as exc:
                    messagebox.showwarning("Некорректная дата", str(exc), parent=self)
                    if self.entry_sub_deadline is not None and self.entry_sub_deadline.winfo_exists():
                        self.entry_sub_deadline.focus_set()
                    return False
            on_save(self._subtask_id, markup, comment_markup, target_idx, dl_text)
            return True

        super().__init__(
            parent=parent,
            window_title=f"Этап №{self._current_index + 1} — Просмотр и редактирование",
            heading="Этап выполнения задачи",
            initial_markup=subtask.get("title", ""),
            on_save=_handle_save,
            badge_text="Статус: Выполнен" if is_done else "Статус: В работе",
            badge_color=("#15803d", "#4ade80") if is_done else ("#2563eb", "#60a5fa"),
            save_btn_text="Сохранить (Ctrl+Enter)",
            allow_empty=False,
            empty_warning="Текст этапа не может быть пустым.",
        )

    def _get_modal_size(self) -> tuple[int, int]:
        return (720, 600)

    def _build_extra_subheader(self, container: ctk.CTkFrame) -> None:
        dl_bar = ctk.CTkFrame(container, fg_color="transparent")
        dl_bar.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))

        ctk.CTkLabel(
            dl_bar,
            text="Промежуточный срок этапа (ДД.ММ.ГГГГ):",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#1e3a5f", "#93c5fd"),
        ).pack(side="left", padx=(0, 8))

        self.entry_sub_deadline = ctk.CTkEntry(
            dl_bar,
            width=120,
            height=28,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            placeholder_text="Не задан",
        )
        if self._initial_deadline_ru:
            self.entry_sub_deadline.insert(0, self._initial_deadline_ru)
        self.entry_sub_deadline.pack(side="left", padx=(0, 4))
        self.parent_app._bind_context_menu(self.entry_sub_deadline)

        btn_sub_cal = ctk.CTkButton(
            dl_bar,
            text="",
            image=get_ui_icon("calendar", "blue", 15),
            width=30,
            height=28,
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            border_width=1,
            border_color=("#9ebce4", "#304a6e"),
            command=self._pick_sub_deadline,
        )
        btn_sub_cal.pack(side="left", padx=(0, 4))
        attach_tooltip(btn_sub_cal, "Выбрать промежуточный срок этапа в календаре")

        for lbl, n_biz in (("+3 р.д.", 3), ("+5 р.д.", 5), ("+10 р.д.", 10)):
            ctk.CTkButton(
                dl_bar,
                text=lbl,
                width=54,
                height=26,
                font=ctk.CTkFont(size=11),
                fg_color=("#f1ebfa", "#241d36"),
                hover_color=("#e3d6f6", "#31274a"),
                border_width=1,
                border_color=("#c3afe2", "#473a66"),
                text_color=("#5b21b6", "#d8b4fe"),
                command=lambda n=n_biz: self._set_sub_dl(add_business_days_ru(date.today(), n).strftime(DATE_FORMAT_RU)),
            ).pack(side="left", padx=(2, 0))

        ctk.CTkButton(
            dl_bar,
            text="✕",
            width=26,
            height=28,
            fg_color="transparent",
            hover_color=("#fee2e2", "#334155"),
            text_color=("#64748b", "#94a3b8"),
            command=lambda: self._set_sub_dl(""),
        ).pack(side="left", padx=(4, 0))

    def _set_sub_dl(self, val: str) -> None:
        if self.entry_sub_deadline is not None and self.entry_sub_deadline.winfo_exists():
            self.entry_sub_deadline.delete(0, "end")
            if val:
                self.entry_sub_deadline.insert(0, val)

    def _pick_sub_deadline(self) -> None:
        cur = self.entry_sub_deadline.get().strip() if self.entry_sub_deadline is not None else ""
        DatePickerDialog(parent=self, initial_date_str=cur, on_select=self._set_sub_dl)

    def _build_extra_header(self, header: ctk.CTkFrame) -> int:
        if self._total_count <= 1:
            return 1

        pos_box = ctk.CTkFrame(header, fg_color="transparent")
        pos_box.grid(row=0, column=1, sticky="e", padx=(8, 12))

        ctk.CTkLabel(
            pos_box,
            text="Позиция:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#475569", "#94a3b8"),
        ).pack(side="left", padx=(0, 5))

        pos_values = [str(i) for i in range(1, self._total_count + 1)]
        self._var_pos = tk.StringVar(value=str(self._current_index + 1))
        pos_wrap, _opt = create_bordered_option_menu(
            pos_box,
            values=pos_values,
            variable=self._var_pos,
            theme_mode=self.parent_app.appearance_mode,
            width=66,
            height=28,
        )
        pos_wrap.pack(side="left")

        ctk.CTkLabel(
            pos_box,
            text=f"из {self._total_count}",
            font=ctk.CTkFont(size=11),
            text_color=("#64748b", "#94a3b8"),
        ).pack(side="left", padx=(5, 0))
        return 2

    def _build_extra_body(self, container: ctk.CTkFrame) -> None:
        comm_box = ctk.CTkFrame(container, fg_color="transparent")
        comm_box.grid(row=4, column=0, sticky="ew", padx=10, pady=(2, 4))
        comm_box.grid_columnconfigure(0, weight=1)

        comm_head = ctk.CTkFrame(comm_box, fg_color="transparent")
        comm_head.grid(row=0, column=0, sticky="ew", pady=(0, 3))
        comm_head.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            comm_head,
            text="Комментарий к выполнению этапа (например: выполнено наполовину, не отправлено письмо):",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#b45309", "#fbbf24"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            comm_head,
            text="Очистить",
            width=74,
            height=22,
            border_width=1,
            border_color=("#94a3b8", "#475569"),
            font=ctk.CTkFont(size=11),
            fg_color=("#ffffff", "#1c2432"),
            hover_color=("#fee2e2", "#334155"),
            text_color=("#334155", "#cbd5e1"),
            command=self._clear_comment_field,
        ).grid(row=0, column=1, sticky="e")

        self.txt_comment = ctk.CTkTextbox(
            comm_box,
            height=78,
            wrap="word",
            corner_radius=8,
            border_width=1,
            fg_color=INPUT_BG,
            border_color=("#d97706", "#b45309"),
            font=ctk.CTkFont(size=12),
        )
        self.txt_comment.grid(row=1, column=0, sticky="ew")
        load_rich_text_into_widget(
            self.txt_comment._textbox,
            markup=self._initial_comment,
            theme_mode=self.parent_app.appearance_mode,
            fallback_px=12,
        )
        self.parent_app._bind_context_menu(self.txt_comment)
        self.txt_comment._textbox.bind("<Control-Return>", lambda _e: self._save_and_close())

    def _clear_comment_field(self) -> None:
        if self.txt_comment is not None and self.txt_comment.winfo_exists():
            self.txt_comment.delete("1.0", "end")


class SubtaskCommentDialog(RichTextModalDialog):
    """Модальное окно быстрого ввода и редактирования комментария к выполнению этапа."""

    def __init__(
        self,
        parent: "LegalPlannerApp",
        subtask: dict[str, Any],
        on_save: Callable[[int, str], None],
        current_index: int = 0,
    ) -> None:
        self._subtask_id = int(subtask["id"])
        self._current_index = max(0, int(current_index))
        raw_title = strip_rich_markup(subtask.get("title", "")).replace("\n", " ").strip()
        self._stage_preview = (
            raw_title if len(raw_title) <= 135 else (raw_title[:132].rstrip() + "...")
        )
        is_done = bool(subtask.get("is_done"))

        super().__init__(
            parent=parent,
            window_title=f"Этап №{self._current_index + 1} — Комментарий к выполнению",
            heading=f"Комментарий к выполнению этапа №{self._current_index + 1}",
            initial_markup=subtask.get("comment", "") or "",
            on_save=lambda markup: on_save(self._subtask_id, markup),
            badge_text="Статус: Выполнен" if is_done else "Статус: В работе",
            badge_color=("#15803d", "#4ade80") if is_done else ("#2563eb", "#60a5fa"),
            save_btn_text="Сохранить комментарий (Ctrl+Enter)",
            allow_empty=True,
        )

    def _get_modal_size(self) -> tuple[int, int]:
        return (680, 420)

    def _build_extra_subheader(self, container: ctk.CTkFrame) -> None:
        preview_box = ctk.CTkFrame(
            container,
            corner_radius=7,
            border_width=1,
            fg_color=("#f1f5f9", "#1c2432"),
            border_color=("#cbd5e1", "#2f3b52"),
        )
        preview_box.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 8))
        preview_box.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            preview_box,
            text=f"Этап: {self._stage_preview}",
            font=ctk.CTkFont(size=12),
            text_color=("#334155", "#cbd5e1"),
            anchor="w",
            justify="left",
            wraplength=620,
        ).grid(row=0, column=0, sticky="ew", padx=10, pady=(6, 2))

        ctk.CTkLabel(
            preview_box,
            text="Подсказка: опишите текущий прогресс или что осталось сделать (например: «выполнено наполовину, не отправлено письмо по почте»).",
            font=ctk.CTkFont(size=11),
            text_color=("#64748b", "#8b98ae"),
            anchor="w",
            justify="left",
            wraplength=620,
        ).grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))

    def _build_extra_buttons(self, btn_row: ctk.CTkFrame, start_col: int) -> int:
        ctk.CTkButton(
            btn_row,
            text="Удалить комм.",
            image=get_ui_icon("trash", "red", 14),
            compound="left",
            width=136,
            height=34,
            border_width=1,
            border_color=("#dc2626", "#991b1b"),
            fg_color=("#fef2f2", "#3b1720"),
            hover_color=("#fee2e2", "#7f1d1d"),
            text_color=("#b91c1c", "#fecdd3"),
            command=self._clear_and_save,
        ).grid(row=0, column=start_col, padx=(0, 6))
        return start_col + 1

    def _clear_and_save(self) -> None:
        self.txt_body.delete("1.0", "end")
        self._save_and_close()


# =============================================================================
# Окно управления архивами резервных копий и очистки папки backups/ (CTkToplevel)
# =============================================================================

class BackupManagerDialog(ctk.CTkToplevel):
    """
    Окно управления резервными копиями:
      - Создание нового .zip бэкапа;
      - Ручной просмотр, выборочная и пакетная очистка старых архивов в папке backups/;
      - Настройка автоматической очистки старых архивов по количеству и сроку хранения.
    """

    KEEP_OPTIONS: tuple[tuple[str, int], ...] = (
        ("3 архива", 3),
        ("5 архивов", 5),
        ("10 архивов", 10),
        ("15 архивов", 15),
        ("20 архивов", 20),
        ("30 архивов", 30),
        ("50 архивов", 50),
        ("Без лимита", 0),
    )

    AGE_OPTIONS: tuple[tuple[str, int], ...] = (
        ("7 дней", 7),
        ("14 дней", 14),
        ("30 дней", 30),
        ("60 дней", 60),
        ("90 дней", 90),
        ("180 дней", 180),
        ("Не учитывать", 0),
    )

    def __init__(
        self,
        parent: "LegalPlannerApp",
        on_changed: Optional[Callable[[], None]] = None,
        owner: Optional[tk.Misc] = None,
    ) -> None:
        self._owner_window = owner if owner is not None else parent
        super().__init__(self._owner_window)
        self.parent_app = parent
        self.on_changed = on_changed
        self._backup_items: list[dict[str, Any]] = []
        self._check_vars: dict[str, tk.BooleanVar] = {}

        self.title("Резервные копии и очистка папки backups/")
        self.geometry("760x665")
        self.minsize(700, 620)
        self.resizable(False, False)
        self.transient(self._owner_window)
        self.grab_set()
        apply_window_icon(self)

        self.protocol("WM_DELETE_WINDOW", self._close_dialog)
        self.bind("<Escape>", lambda _e: self._close_dialog())

        self._build_ui()
        self._load_auto_settings()
        self._refresh_backups_list()
        self._center_near_parent(self._owner_window)
        self.after(25, lambda: _safe_focus_dialog(self))

    def _close_dialog(self) -> None:
        owner = self._owner_window
        self.destroy()
        if owner is not None and owner is not self.parent_app and owner.winfo_exists():
            try:
                owner.grab_set()
                owner.focus_force()
            except tk.TclError:
                pass

    def _center_near_parent(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        width = 760
        height = 665
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        x = max(20, px + (pw - width) // 2)
        y = max(20, py + (ph - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _notify_changed(self) -> None:
        if self.on_changed is not None:
            try:
                self.on_changed()
            except Exception:
                pass

    def _build_ui(self) -> None:
        palette = self.parent_app._get_palette()
        scroll_bg = palette["scroll_bg"]

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        container = ctk.CTkFrame(self, corner_radius=10)
        container.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(3, weight=1)

        # 1. Заголовок и главные кнопки создания/открытия
        head_row = ctk.CTkFrame(container, fg_color="transparent")
        head_row.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))
        head_row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            head_row,
            text="Резервные копии и очистка архивов (backups/)",
            font=ctk.CTkFont(size=15, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        head_btns = ctk.CTkFrame(head_row, fg_color="transparent")
        head_btns.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            head_btns,
            text="Создать бэкап (.zip)",
            image=get_ui_icon("backup", "white", 15),
            compound="left",
            width=174,
            height=34,
            corner_radius=8,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#0891b2", "#0e7490"),
            hover_color=("#0e7490", "#0891b2"),
            text_color="#ffffff",
            command=self._create_new_backup,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            head_btns,
            text="Открыть папку",
            image=get_ui_icon("folder", "white", 15),
            compound="left",
            width=134,
            height=34,
            corner_radius=8,
            fg_color=("#475569", "#334155"),
            hover_color=("#334155", "#475569"),
            text_color="#ffffff",
            command=lambda: open_path_in_os(self.parent_app.db.backups_dir),
        ).pack(side="left")

        self.lbl_summary = ctk.CTkLabel(
            container,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=("#475569", "#94a3b8"),
            anchor="w",
            justify="left",
            wraplength=700,
        )
        self.lbl_summary.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))

        # 2. Панель ручного выделения и удаления
        manual_bar = ctk.CTkFrame(container, fg_color="transparent")
        manual_bar.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 6))
        manual_bar.grid_columnconfigure(4, weight=1)

        btn_sel_kw: dict[str, Any] = {
            "height": 28,
            "corner_radius": 7,
            "border_width": 1,
            "border_color": ("#94a3b8", "#475569"),
            "font": ctk.CTkFont(size=11),
            "fg_color": ("#ffffff", "#1c2432"),
            "hover_color": ("#dbeafe", "#263247"),
            "text_color": ("#0f172a", "#e6edf3"),
        }

        ctk.CTkButton(
            manual_bar,
            text="Выделить старые (оставить 5)",
            width=176,
            command=lambda: self._select_keep_newest(5),
            **btn_sel_kw,
        ).grid(row=0, column=0, padx=(0, 5))

        ctk.CTkButton(
            manual_bar,
            text="Страховочные",
            width=102,
            command=self._select_safety_only,
            **btn_sel_kw,
        ).grid(row=0, column=1, padx=(0, 5))

        ctk.CTkButton(
            manual_bar,
            text="Все",
            width=46,
            command=lambda: self._select_all(True),
            **btn_sel_kw,
        ).grid(row=0, column=2, padx=(0, 5))

        ctk.CTkButton(
            manual_bar,
            text="Снять",
            width=58,
            command=lambda: self._select_all(False),
            **btn_sel_kw,
        ).grid(row=0, column=3, padx=(0, 5))

        self.btn_delete_selected = ctk.CTkButton(
            manual_bar,
            text="Удалить отмеченные (0)",
            image=get_ui_icon("trash", "white", 14),
            compound="left",
            width=196,
            height=28,
            corner_radius=7,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#dc2626", "#b91c1c"),
            hover_color=("#b91c1c", "#991b1b"),
            text_color="#ffffff",
            state="disabled",
            command=self._delete_selected_backups,
        )
        self.btn_delete_selected.grid(row=0, column=5, sticky="e")

        # 3. Прокручиваемый список архивов в папке backups/
        self.scroll_backups = ctk.CTkScrollableFrame(
            container,
            corner_radius=8,
            border_width=1,
            fg_color=scroll_bg,
            border_color=SURFACE_BORDER,
        )
        self.scroll_backups.grid(row=3, column=0, sticky="nsew", padx=14, pady=(0, 10))
        self.scroll_backups.grid_columnconfigure(0, weight=1)
        if hasattr(self.scroll_backups, "_parent_canvas"):
            self.scroll_backups._parent_canvas.configure(bg=scroll_bg)

        # 4. Карточка настройки автоматической очистки
        auto_card = ctk.CTkFrame(
            container,
            corner_radius=9,
            border_width=1,
            fg_color=SURFACE_BG,
            border_color=SURFACE_BORDER,
        )
        auto_card.grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 10))
        auto_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            auto_card,
            text="Автоматическая очистка старых архивов",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=(9, 4))

        self.var_auto_enabled = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            auto_card,
            text="Включить автоочистку папки backups/ (при создании бэкапов, переносе на носитель и запуске)",
            variable=self.var_auto_enabled,
            font=ctk.CTkFont(size=12),
            border_width=2,
            border_color=("#64748b", "#64748b"),
            fg_color=("#2563eb", "#2563eb"),
            hover_color=("#1d4ed8", "#3b82f6"),
            checkmark_color="#ffffff",
            command=self._update_rule_preview,
        ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 8))

        rules_row = ctk.CTkFrame(auto_card, fg_color="transparent")
        rules_row.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 6))

        ctk.CTkLabel(
            rules_row,
            text="Оставлять не более:",
            font=ctk.CTkFont(size=12),
            text_color=("#334155", "#cbd5e1"),
        ).pack(side="left", padx=(0, 6))

        self.var_keep_label = tk.StringVar(value="10 архивов")
        wrap_keep, self.opt_keep = create_bordered_option_menu(
            rules_row,
            values=[lbl for lbl, _val in self.KEEP_OPTIONS],
            variable=self.var_keep_label,
            theme_mode=self.parent_app.appearance_mode,
            width=128,
            height=30,
            command=lambda _v: self._update_rule_preview(),
        )
        wrap_keep.pack(side="left", padx=(0, 16))

        ctk.CTkLabel(
            rules_row,
            text="Удалять старше:",
            font=ctk.CTkFont(size=12),
            text_color=("#334155", "#cbd5e1"),
        ).pack(side="left", padx=(0, 6))

        self.var_age_label = tk.StringVar(value="30 дней")
        wrap_age, self.opt_age = create_bordered_option_menu(
            rules_row,
            values=[lbl for lbl, _val in self.AGE_OPTIONS],
            variable=self.var_age_label,
            theme_mode=self.parent_app.appearance_mode,
            width=128,
            height=30,
            command=lambda _v: self._update_rule_preview(),
        )
        wrap_age.pack(side="left")

        self.lbl_rule_preview = ctk.CTkLabel(
            auto_card,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=("#475569", "#94a3b8"),
            anchor="w",
            justify="left",
            wraplength=680,
        )
        self.lbl_rule_preview.grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 8))

        auto_btns = ctk.CTkFrame(auto_card, fg_color="transparent")
        auto_btns.grid(row=4, column=0, sticky="ew", padx=12, pady=(0, 10))
        auto_btns.grid_columnconfigure(0, weight=1, uniform="auto_b")
        auto_btns.grid_columnconfigure(1, weight=1, uniform="auto_b")

        ctk.CTkButton(
            auto_btns,
            text="Сохранить настройки автоочистки",
            image=get_ui_icon("save", "white", 15),
            compound="left",
            height=34,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#1e40af"),
            text_color="#ffffff",
            command=self._save_auto_settings,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            auto_btns,
            text="Очистить старые по правилу сейчас",
            image=get_ui_icon("broom", "white", 15),
            compound="left",
            height=34,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#d97706", "#b45309"),
            hover_color=("#b45309", "#92400e"),
            text_color="#ffffff",
            command=self._run_rule_cleanup_now,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        # 5. Нижняя строка
        footer = ctk.CTkFrame(container, fg_color="transparent")
        footer.grid(row=5, column=0, sticky="ew", padx=14, pady=(0, 12))
        footer.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            footer,
            text="Самый свежий архив всегда защищён при очистке по правилу. Для восстановления используйте окно «База данных».",
            font=ctk.CTkFont(size=11),
            text_color=("#64748b", "#94a3b8"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            footer,
            text="Закрыть",
            width=106,
            height=30,
            fg_color="transparent",
            border_width=1,
            border_color=("#94a3b8", "#475569"),
            hover_color=("#e2e8f0", "#334155"),
            text_color=("#334155", "#cbd5e1"),
            command=self._close_dialog,
        ).grid(row=0, column=1, sticky="e")

    def _get_selected_rule_values(self) -> tuple[int, int]:
        keep_map = dict(self.KEEP_OPTIONS)
        age_map = dict(self.AGE_OPTIONS)
        keep_val = keep_map.get(self.var_keep_label.get(), 10)
        age_val = age_map.get(self.var_age_label.get(), 30)
        return keep_val, age_val

    def _load_auto_settings(self) -> None:
        cfg = self.parent_app.db.get_backup_cleanup_settings()
        self.var_auto_enabled.set(bool(cfg["enabled"]))

        keep_lbl = next(
            (lbl for lbl, val in self.KEEP_OPTIONS if val == cfg["keep_count"]),
            "10 архивов",
        )
        age_lbl = next(
            (lbl for lbl, val in self.AGE_OPTIONS if val == cfg["max_age_days"]),
            "30 дней",
        )
        self.var_keep_label.set(keep_lbl)
        self.var_age_label.set(age_lbl)

    def _update_rule_preview(self) -> None:
        keep_val, age_val = self._get_selected_rule_values()
        if keep_val == 0 and age_val == 0:
            self.lbl_rule_preview.configure(
                text="Ограничения не заданы — старые архивы не будут удаляться по правилу.",
                text_color=("#64748b", "#94a3b8"),
            )
            return

        dry = self.parent_app.db.cleanup_old_backups(
            keep_count=keep_val,
            max_age_days=age_val,
            dry_run=True,
        )
        if dry["deleted_count"] > 0:
            self.lbl_rule_preview.configure(
                text=(
                    f"По выбранному правилу сейчас подлежит удалению: {dry['deleted_count']} архив(ов) "
                    f"(освободится {dry['freed_label']}), останется: {dry['remaining_count']}."
                ),
                text_color=("#b45309", "#fbbf24"),
            )
        else:
            self.lbl_rule_preview.configure(
                text="По выбранному правилу лишних старых архивов сейчас нет.",
                text_color=("#15803d", "#4ade80"),
            )

    def _update_delete_button_state(self) -> None:
        selected_paths = [p for p, var in self._check_vars.items() if var.get()]
        cnt = len(selected_paths)
        if cnt == 0:
            self.btn_delete_selected.configure(
                text="Удалить отмеченные (0)",
                state="disabled",
            )
        else:
            sz = sum(
                item["size_bytes"]
                for item in self._backup_items
                if item["abs_path"] in selected_paths
            )
            self.btn_delete_selected.configure(
                text=f"Удалить ({cnt} • {format_file_size(sz)})",
                state="normal",
            )

    def _refresh_backups_list(self) -> None:
        for child in self.scroll_backups.winfo_children():
            child.destroy()
        self._check_vars.clear()

        palette = self.parent_app._get_palette()
        scroll_bg = palette["scroll_bg"]
        db = self.parent_app.db

        self._backup_items = db.list_backups()
        total_bytes = sum(x["size_bytes"] for x in self._backup_items)
        self.lbl_summary.configure(
            text=(
                f"Папка: {db.backups_dir}   •   "
                f"Архивов: {len(self._backup_items)}   •   "
                f"Занято места: {format_file_size(total_bytes)}"
            )
        )

        if not self._backup_items:
            ctk.CTkLabel(
                self.scroll_backups,
                text="В папке backups/ пока нет ни одного архива (.zip).\nНажмите «+ Создать бэкап (.zip)», чтобы сохранить полную резервную копию базы и вложений.",
                fg_color=scroll_bg,
                bg_color=scroll_bg,
                text_color=palette["muted_text"],
                justify="center",
            ).grid(row=0, column=0, pady=36, padx=16)
            self._update_delete_button_state()
            self._update_rule_preview()
            return

        kind_styles = {
            "manual": (("#dbeafe", "#1e3a5f"), ("#1d4ed8", "#93c5fd")),
            "safety_sync": (("#fef3c7", "#3b2c12"), ("#92400e", "#fbbf24")),
            "safety_restore": (("#ede9fe", "#2e1f4d"), ("#6d28d9", "#c4b5fd")),
            "other": (("#e2e8f0", "#263247"), ("#334155", "#cbd5e1")),
        }

        for idx, item in enumerate(self._backup_items):
            row_frame = ctk.CTkFrame(
                self.scroll_backups,
                fg_color=palette["item_bg"],
                bg_color=scroll_bg,
                border_width=1,
                border_color=palette["item_border"],
                corner_radius=7,
            )
            row_frame.grid(row=idx, column=0, sticky="ew", pady=(0, 5), padx=2)
            row_frame.grid_columnconfigure(1, weight=1)

            var = tk.BooleanVar(value=False)
            self._check_vars[item["abs_path"]] = var

            ctk.CTkCheckBox(
                row_frame,
                text="",
                width=24,
                checkbox_width=19,
                checkbox_height=19,
                border_width=2,
                border_color=("#64748b", "#64748b"),
                fg_color=("#2563eb", "#2563eb"),
                hover_color=("#1d4ed8", "#3b82f6"),
                checkmark_color="#ffffff",
                variable=var,
                bg_color=palette["item_bg"],
                command=self._update_delete_button_state,
            ).grid(row=0, column=0, padx=(8, 4), pady=7)

            info_col = ctk.CTkFrame(
                row_frame, fg_color=palette["item_bg"], bg_color=palette["item_bg"]
            )
            info_col.grid(row=0, column=1, sticky="ew", padx=(2, 8), pady=5)
            info_col.grid_columnconfigure(0, weight=1)

            top_line = ctk.CTkFrame(
                info_col, fg_color=palette["item_bg"], bg_color=palette["item_bg"]
            )
            top_line.grid(row=0, column=0, sticky="ew")

            ctk.CTkLabel(
                top_line,
                text=item["filename"],
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=palette["item_bg"],
                bg_color=palette["item_bg"],
                text_color=palette["label_fg"],
                anchor="w",
            ).pack(side="left", padx=(0, 8))

            pill_bg, pill_fg = kind_styles.get(item["kind"], kind_styles["other"])
            ctk.CTkLabel(
                top_line,
                text=f" {item['kind_label']} ",
                font=ctk.CTkFont(size=10, weight="bold"),
                fg_color=pill_bg,
                bg_color=palette["item_bg"],
                text_color=pill_fg,
                corner_radius=5,
                height=19,
            ).pack(side="left")

            if idx == 0:
                ctk.CTkLabel(
                    top_line,
                    text=" Свежий ",
                    font=ctk.CTkFont(size=10, weight="bold"),
                    fg_color=("#dcfce7", "#14532d"),
                    bg_color=palette["item_bg"],
                    text_color=("#15803d", "#86efac"),
                    corner_radius=5,
                    height=19,
                ).pack(side="left", padx=(5, 0))

            age_str = "сегодня" if item["age_days"] == 0 else f"{item['age_days']} дн. назад"
            ctk.CTkLabel(
                info_col,
                text=f"Создан: {item['created_str']} ({age_str})   •   Размер: {item['size_label']}",
                font=ctk.CTkFont(size=11),
                fg_color=palette["item_bg"],
                bg_color=palette["item_bg"],
                text_color=palette["muted_text"],
                anchor="w",
            ).grid(row=1, column=0, sticky="w")

            btn_del_one = ctk.CTkButton(
                row_frame,
                text="",
                image=get_ui_icon("trash", "red", 14),
                width=28,
                height=26,
                fg_color="transparent",
                bg_color=palette["item_bg"],
                hover_color=("#fee2e2", "#7f1d1d"),
                command=lambda it=dict(item): self._delete_single_backup(it),
            )
            btn_del_one.grid(row=0, column=2, padx=(0, 8), pady=7)
            attach_tooltip(btn_del_one, f"Удалить архив «{item['filename']}»")

        self._update_delete_button_state()
        self._update_rule_preview()

    def _select_all(self, flag: bool) -> None:
        for var in self._check_vars.values():
            var.set(flag)
        self._update_delete_button_state()

    def _select_keep_newest(self, keep_n: int) -> None:
        for idx, item in enumerate(self._backup_items):
            var = self._check_vars.get(item["abs_path"])
            if var is not None:
                var.set(idx >= keep_n)
        self._update_delete_button_state()

    def _select_safety_only(self) -> None:
        for item in self._backup_items:
            var = self._check_vars.get(item["abs_path"])
            if var is not None:
                var.set(item["kind"] in ("safety_sync", "safety_restore"))
        self._update_delete_button_state()

    def _create_new_backup(self) -> None:
        try:
            zip_path = self.parent_app.db.create_backup()
            self._refresh_backups_list()
            self._notify_changed()
            self.parent_app._set_status(f"Создана резервная копия: {os.path.basename(zip_path)}")
            messagebox.showinfo(
                "Резервная копия создана",
                f"Полный архив (база данных + все вложения) сохранён:\n{zip_path}",
                parent=self,
            )
        except Exception as exc:
            messagebox.showerror("Ошибка резервного копирования", str(exc), parent=self)

    def _delete_single_backup(self, item: dict[str, Any]) -> None:
        confirmed = messagebox.askyesno(
            "Удаление архива",
            f"Удалить архив резервной копии навсегда?\n\n"
            f"Файл: {item['filename']}\n"
            f"Создан: {item['created_str']}  |  Размер: {item['size_label']}",
            icon="warning",
            parent=self,
        )
        if not confirmed:
            return
        res = self.parent_app.db.delete_backup_files([item["abs_path"]])
        self._refresh_backups_list()
        self._notify_changed()
        if res["errors"]:
            messagebox.showerror("Ошибка удаления", "\n".join(res["errors"]), parent=self)
        else:
            self.parent_app._set_status(
                f"Удалён архив {item['filename']} (освобождено {res['freed_label']})."
            )

    def _delete_selected_backups(self) -> None:
        selected_paths = [p for p, var in self._check_vars.items() if var.get()]
        if not selected_paths:
            return
        total_sz = sum(
            item["size_bytes"]
            for item in self._backup_items
            if item["abs_path"] in selected_paths
        )
        confirmed = messagebox.askyesno(
            "Подтверждение очистки архивов",
            f"Удалить отмеченные архивы из папки backups/ навсегда?\n\n"
            f"Файлов к удалению: {len(selected_paths)}\n"
            f"Будет освобождено: {format_file_size(total_sz)}",
            icon="warning",
            parent=self,
        )
        if not confirmed:
            return

        res = self.parent_app.db.delete_backup_files(selected_paths)
        self._refresh_backups_list()
        self._notify_changed()

        msg = (
            f"Удалено архивов: {res['deleted_count']}.\n"
            f"Освобождено места: {res['freed_label']}."
        )
        if res["errors"]:
            msg += "\n\nНе удалось удалить:\n" + "\n".join(res["errors"])
            messagebox.showwarning("Частичная очистка", msg, parent=self)
        else:
            self.parent_app._set_status(
                f"Очистка backups/: удалено {res['deleted_count']} архив(ов), освобождено {res['freed_label']}."
            )
            messagebox.showinfo("Очистка завершена", msg, parent=self)

    def _save_auto_settings(self) -> None:
        enabled = bool(self.var_auto_enabled.get())
        keep_val, age_val = self._get_selected_rule_values()
        if enabled and keep_val == 0 and age_val == 0:
            messagebox.showwarning(
                "Укажите условие автоочистки",
                "Чтобы включить автоматическую очистку, задайте ограничение по количеству архивов или сроку хранения в днях.",
                parent=self,
            )
            return

        self.parent_app.db.save_backup_cleanup_settings(
            enabled=enabled,
            keep_count=keep_val,
            max_age_days=age_val,
        )
        self._update_rule_preview()

        if enabled:
            dry = self.parent_app.db.cleanup_old_backups(
                keep_count=keep_val,
                max_age_days=age_val,
                dry_run=True,
            )
            if dry["deleted_count"] > 0:
                run_now = messagebox.askyesno(
                    "Настройки сохранены",
                    f"Автоматическая очистка папки backups/ включена и сохранена.\n\n"
                    f"Уже сейчас под правило попадают {dry['deleted_count']} старых архив(ов) ({dry['freed_label']}).\n"
                    "Очистить их прямо сейчас?",
                    parent=self,
                )
                if run_now:
                    res = self.parent_app.db.cleanup_old_backups(
                        keep_count=keep_val,
                        max_age_days=age_val,
                        dry_run=False,
                    )
                    self._refresh_backups_list()
                    self._notify_changed()
                    self.parent_app._set_status(
                        f"Автоочистка backups/: удалено {res['deleted_count']} архив(ов), освобождено {res['freed_label']}."
                    )
                    return
            else:
                messagebox.showinfo(
                    "Настройки сохранены",
                    "Автоматическая очистка папки backups/ включена и сохранена.",
                    parent=self,
                )
        else:
            messagebox.showinfo(
                "Настройки сохранены",
                "Автоматическая очистка папки backups/ отключена.",
                parent=self,
            )
        self.parent_app._set_status("Настройки автоочистки backups/ сохранены.")

    def _run_rule_cleanup_now(self) -> None:
        keep_val, age_val = self._get_selected_rule_values()
        if keep_val == 0 and age_val == 0:
            messagebox.showinfo(
                "Правило не задано",
                "Выберите ограничение по количеству архивов или сроку хранения в днях.",
                parent=self,
            )
            return

        dry = self.parent_app.db.cleanup_old_backups(
            keep_count=keep_val,
            max_age_days=age_val,
            dry_run=True,
        )
        if dry["deleted_count"] == 0:
            messagebox.showinfo(
                "Очистка не требуется",
                "По выбранному правилу старых архивов для удаления нет.",
                parent=self,
            )
            return

        confirmed = messagebox.askyesno(
            "Подтверждение очистки по правилу",
            f"Удалить {dry['deleted_count']} старых архив(ов) из папки backups/?\n"
            f"Освободится места: {dry['freed_label']}.\n"
            f"Останется самых свежих архивов: {dry['remaining_count']}.",
            icon="warning",
            parent=self,
        )
        if not confirmed:
            return

        res = self.parent_app.db.cleanup_old_backups(
            keep_count=keep_val,
            max_age_days=age_val,
            dry_run=False,
        )
        self._refresh_backups_list()
        self._notify_changed()
        self.parent_app._set_status(
            f"Очистка backups/ по правилу: удалено {res['deleted_count']} архив(ов), освобождено {res['freed_label']}."
        )
        messagebox.showinfo(
            "Очистка завершена",
            f"Удалено старых архивов: {res['deleted_count']}.\n"
            f"Освобождено места: {res['freed_label']}.\n"
            f"Осталось архивов: {res['remaining_count']}.",
            parent=self,
        )


# =============================================================================
# Окно управления путем к рабочей базе данных (CTkToplevel)
# =============================================================================

class DatabaseSettingsDialog(ctk.CTkToplevel):
    """Модальное окно выбора, переноса, создания и сброса пути к рабочей базе данных."""

    def __init__(self, parent: "LegalPlannerApp") -> None:
        super().__init__(parent)
        self.parent_app = parent

        self.title("Управление базой данных")
        self.geometry("640x660")
        self.minsize(560, 640)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)

        self.bind("<Control-KeyPress>", self._on_ctrl_keypress)
        self.bind("<Escape>", lambda _e: self.destroy())

        self._build_ui()
        self._refresh_path_display()
        self._center_near_parent(parent)
        self.after(25, lambda: _safe_focus_dialog(self))

    def _on_ctrl_keypress(self, event: tk.Event) -> Optional[str]:
        if event.state & 0x20000:
            return None
        widget = self.focus_get()
        if not isinstance(widget, (tk.Entry, tk.Text)):
            return None
        keycode = event.keycode
        keysym_lower = (event.keysym or "").lower()
        if keycode == 65:
            self.parent_app._select_all_in_widget(widget)
            return "break"
        if keysym_lower in ("c", "v", "x"):
            return None
        if keycode == 67:
            widget.event_generate("<<Copy>>")
            return "break"
        return None

    def _center_near_parent(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        width = 640
        height = 660
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        x = max(20, px + (pw - width) // 2)
        y = max(20, py + (ph - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        container = ctk.CTkFrame(self, corner_radius=10)
        container.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        container.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            container,
            text="Расположение рабочей базы данных",
            font=ctk.CTkFont(size=15, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))

        ctk.CTkLabel(
            container,
            text="Вы можете подключить существующий файл .db, перенести текущую базу вместе со вложениями, создать новую или восстановить данные и документы из ранее созданного .zip бэкапа.",
            font=ctk.CTkFont(size=12),
            text_color=("#475569", "#94a3b8"),
            anchor="w",
            justify="left",
            wraplength=585,
        ).grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 10))

        ctk.CTkLabel(
            container,
            text="Текущий файл базы данных:",
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
        ).grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 3))

        path_row = ctk.CTkFrame(container, fg_color="transparent")
        path_row.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 6))
        path_row.grid_columnconfigure(0, weight=1)

        self.entry_db_path = ctk.CTkEntry(path_row, height=32)
        self.entry_db_path.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.parent_app._bind_context_menu(self.entry_db_path)

        ctk.CTkButton(
            path_row,
            text="Открыть папку",
            image=get_ui_icon("folder", "white", 15),
            compound="left",
            width=136,
            height=32,
            fg_color=("#475569", "#334155"),
            hover_color=("#334155", "#475569"),
            command=lambda: open_path_in_os(self.parent_app.db.base_dir),
        ).grid(row=0, column=1)

        self.lbl_dirs_info = ctk.CTkLabel(
            container,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=("#64748b", "#94a3b8"),
            anchor="w",
            justify="left",
            wraplength=585,
        )
        self.lbl_dirs_info.grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 10))

        self.var_copy_attachments = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            container,
            text="Копировать папку вложений (attachments) при переносе текущей базы",
            variable=self.var_copy_attachments,
            font=ctk.CTkFont(size=12),
            border_width=2,
            border_color=("#64748b", "#64748b"),
            fg_color=("#2563eb", "#2563eb"),
            hover_color=("#1d4ed8", "#3b82f6"),
            checkmark_color="#ffffff",
        ).grid(row=5, column=0, sticky="w", padx=14, pady=(0, 12))

        actions_grid = ctk.CTkFrame(container, fg_color="transparent")
        actions_grid.grid(row=6, column=0, sticky="ew", padx=14, pady=(0, 10))
        actions_grid.grid_columnconfigure(0, weight=1, uniform="db_acts")
        actions_grid.grid_columnconfigure(1, weight=1, uniform="db_acts")

        ctk.CTkButton(
            actions_grid,
            text="Подключить существующую БД...",
            image=get_ui_icon("drive", "white", 16),
            compound="left",
            height=38,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#1e40af"),
            command=self._choose_existing_db,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 5), pady=(0, 8))

        ctk.CTkButton(
            actions_grid,
            text="Перенести текущую базу в...",
            image=get_ui_icon("sync", "white", 16),
            compound="left",
            height=38,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#0f766e", "#0f766e"),
            hover_color=("#115e59", "#115e59"),
            command=self._migrate_current_db,
        ).grid(row=0, column=1, sticky="ew", padx=(5, 0), pady=(0, 8))

        ctk.CTkButton(
            actions_grid,
            text="Создать новую пустую БД...",
            image=get_ui_icon("plus", "white", 15),
            compound="left",
            height=36,
            fg_color=("#475569", "#334155"),
            hover_color=("#334155", "#475569"),
            command=self._create_new_db,
        ).grid(row=1, column=0, sticky="ew", padx=(0, 5))

        ctk.CTkButton(
            actions_grid,
            text="Сбросить на путь по умолчанию",
            image=get_ui_icon("reset", "slate", 15),
            compound="left",
            height=36,
            fg_color=("#cbd5e1", "#3b4252"),
            hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=self._reset_to_default,
        ).grid(row=1, column=1, sticky="ew", padx=(5, 0))

        ctk.CTkButton(
            actions_grid,
            text="Восстановить базу и вложения из бэкапа (.zip)...",
            image=get_ui_icon("import", "white", 16),
            compound="left",
            height=38,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#d97706", "#b45309"),
            hover_color=("#b45309", "#92400e"),
            text_color=("#ffffff", "#ffffff"),
            command=self._restore_from_backup,
        ).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))

        self.btn_manage_backups = ctk.CTkButton(
            actions_grid,
            text="Управление и очистка архивов backups/...",
            image=get_ui_icon("backup", "white", 16),
            compound="left",
            height=36,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#0891b2", "#0e7490"),
            hover_color=("#0e7490", "#0891b2"),
            text_color="#ffffff",
            command=self._open_backup_manager,
        )
        self.btn_manage_backups.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        self.btn_app_lock = ctk.CTkButton(
            actions_grid,
            text="Защита входа PIN / паролем (для USB-флешки)...",
            image=get_ui_icon("lock", "white", 16),
            compound="left",
            height=36,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#6d48c7", "#5b21b6"),
            hover_color=("#5b38b0", "#6d28d9"),
            text_color="#ffffff",
            command=self._open_app_lock_settings,
        )
        self.btn_app_lock.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        ctk.CTkButton(
            actions_grid,
            text="Справочники планера (Категории, Статусы, Приоритеты, Контрагенты)...",
            image=get_ui_icon("book", "white", 16),
            compound="left",
            height=36,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#4348b8", "#3b429f"),
            hover_color=("#363ba3", "#4952bd"),
            text_color="#ffffff",
            command=lambda: DirectoriesDialog(self.parent_app, owner=self),
        ).grid(row=5, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        ctk.CTkButton(
            container,
            text="Закрыть",
            width=120,
            height=32,
            fg_color="transparent",
            border_width=1,
            text_color=("#334155", "#cbd5e1"),
            border_color=("#94a3b8", "#475569"),
            hover_color=("#e2e8f0", "#334155"),
            command=self.destroy,
        ).grid(row=7, column=0, sticky="e", padx=14, pady=(6, 12))

    def _refresh_path_display(self) -> None:
        db = self.parent_app.db
        self.entry_db_path.configure(state="normal")
        self.entry_db_path.delete(0, "end")
        self.entry_db_path.insert(0, db.db_path)
        self.entry_db_path.configure(state="readonly")

        default_path = get_default_db_path()
        is_default = (
            os.path.normcase(os.path.abspath(db.db_path))
            == os.path.normcase(os.path.abspath(default_path))
        )
        mode_note = (
            "Путь по умолчанию (портативно рядом с программой)"
            if is_default
            else "Пользовательский путь (сохранен в planner_config.json)"
        )
        b_sum = db.get_backups_summary()
        self.lbl_dirs_info.configure(
            text=(
                f"Режим: {mode_note}\n"
                f"Папка вложений и бэкапов: {db.base_dir}"
            )
        )
        if hasattr(self, "btn_manage_backups"):
            self.btn_manage_backups.configure(
                text=f"Управление и очистка архивов backups/ ({b_sum['count']} • {b_sum['total_label']})..."
            )
        if hasattr(self, "btn_app_lock"):
            if db.is_app_lock_enabled():
                self.btn_app_lock.configure(
                    text="Защита входа: ВКЛ (вход по PIN / паролю)...",
                    image=get_ui_icon("lock", "white", 16),
                    fg_color=("#6d48c7", "#5b21b6"),
                    hover_color=("#5b38b0", "#6d28d9"),
                )
            elif db.has_app_lock_secret():
                self.btn_app_lock.configure(
                    text="Защита входа: ВЫКЛ (свободный вход, PIN сохранён)...",
                    image=get_ui_icon("unlock", "white", 16),
                    fg_color=("#0f766e", "#0f766e"),
                    hover_color=("#115e59", "#115e59"),
                )
            else:
                self.btn_app_lock.configure(
                    text="Защита входа: ВЫКЛ (свободный вход без PIN)...",
                    image=get_ui_icon("unlock", "white", 16),
                    fg_color=("#475569", "#334155"),
                    hover_color=("#334155", "#475569"),
                )

    def _open_backup_manager(self) -> None:
        BackupManagerDialog(self.parent_app, on_changed=self._refresh_path_display, owner=self)

    def _open_app_lock_settings(self) -> None:
        AppLockSettingsDialog(self.parent_app, owner=self, on_changed=self._refresh_path_display)

    def _choose_existing_db(self) -> None:
        selected = filedialog.askopenfilename(
            parent=self,
            title="Выберите существующий файл базы данных",
            initialdir=self.parent_app.db.base_dir,
            filetypes=[
                ("База данных SQLite (*.db;*.sqlite;*.sqlite3)", "*.db *.sqlite *.sqlite3"),
                ("Все файлы (*.*)", "*.*"),
            ],
        )
        if not selected:
            return
        try:
            validate_sqlite_file(selected)
            self.parent_app._switch_database(selected, persist=True)
            self._refresh_path_display()
            messagebox.showinfo(
                "База данных подключена",
                f"Активная рабочая база данных изменена:\n{self.parent_app.db.db_path}",
                parent=self,
            )
            self.destroy()
        except Exception as exc:
            messagebox.showerror(
                "Ошибка подключения базы",
                f"Не удалось подключить выбранный файл:\n{exc}",
                parent=self,
            )

    def _migrate_current_db(self) -> None:
        target = filedialog.asksaveasfilename(
            parent=self,
            title="Выберите новое место и имя файла для переноса текущей базы",
            initialdir=self.parent_app.db.base_dir,
            initialfile=self.parent_app.db.db_filename,
            defaultextension=".db",
            filetypes=[("База данных SQLite (*.db)", "*.db")],
        )
        if not target:
            return

        if os.path.exists(target):
            overwrite = messagebox.askyesno(
                "Перезапись файла",
                f"Файл уже существует:\n{target}\n\nПерезаписать его копией текущей базы данных?",
                icon="warning",
                parent=self,
            )
            if not overwrite:
                return

        try:
            copy_att = bool(self.var_copy_attachments.get())
            new_path = self.parent_app.db.migrate_database_to(
                target, copy_attachments=copy_att
            )
            self.parent_app._switch_database(new_path, persist=True)
            self._refresh_path_display()
            att_note = " и папка attachments" if copy_att else ""
            messagebox.showinfo(
                "База данных перенесена",
                f"Копия текущей базы{att_note} сохранена и подключена:\n{new_path}\n\n"
                "Исходные файлы по старому пути не удалялись (остались как резервная копия).",
                parent=self,
            )
            self.destroy()
        except Exception as exc:
            messagebox.showerror(
                "Ошибка переноса базы",
                f"Не удалось перенести базу данных:\n{exc}",
                parent=self,
            )

    def _create_new_db(self) -> None:
        target = filedialog.asksaveasfilename(
            parent=self,
            title="Создать новую пустую базу данных",
            initialdir=self.parent_app.db.base_dir,
            initialfile="legal_planner_new.db",
            defaultextension=".db",
            filetypes=[("База данных SQLite (*.db)", "*.db")],
        )
        if not target:
            return

        if os.path.exists(target):
            confirmed = messagebox.askyesno(
                "Файл уже существует",
                f"Файл уже существует:\n{target}\n\n"
                "Подключить существующий файл? (Нажмите «Нет», чтобы выбрать другое имя.)",
                parent=self,
            )
            if not confirmed:
                return

        try:
            self.parent_app._switch_database(target, persist=True)
            self._refresh_path_display()
            messagebox.showinfo(
                "Новая база готова",
                f"Создана и подключена база данных:\n{self.parent_app.db.db_path}",
                parent=self,
            )
            self.destroy()
        except Exception as exc:
            messagebox.showerror(
                "Ошибка создания базы",
                f"Не удалось создать новую базу данных:\n{exc}",
                parent=self,
            )

    def _reset_to_default(self) -> None:
        default_path = get_default_db_path()
        if (
            os.path.normcase(os.path.abspath(self.parent_app.db.db_path))
            == os.path.normcase(os.path.abspath(default_path))
        ):
            save_configured_db_path("")
            messagebox.showinfo(
                "Путь по умолчанию",
                f"Уже используется путь по умолчанию:\n{default_path}",
                parent=self,
            )
            return

        confirmed = messagebox.askyesno(
            "Сброс пути к БД",
            f"Переключиться на базу данных по умолчанию рядом с программой?\n\n{default_path}",
            parent=self,
        )
        if not confirmed:
            return

        try:
            self.parent_app._switch_database(default_path, persist=True)
            self._refresh_path_display()
            messagebox.showinfo(
                "Путь сброшен",
                f"Подключена база данных по умолчанию:\n{default_path}",
                parent=self,
            )
            self.destroy()
        except Exception as exc:
            messagebox.showerror(
                "Ошибка переключения",
                f"Не удалось открыть базу данных по умолчанию:\n{exc}",
                parent=self,
            )

    def _restore_from_backup(self) -> None:
        db = self.parent_app.db
        start_dir = db.backups_dir if os.path.isdir(db.backups_dir) else db.base_dir
        selected_zip = filedialog.askopenfilename(
            parent=self,
            title="Выберите файл резервной копии (.zip) для восстановления",
            initialdir=start_dir,
            filetypes=[("Архив бэкапа (*.zip)", "*.zip")],
        )
        if not selected_zip:
            return

        try:
            info = db.inspect_backup(selected_zip)
        except Exception as exc:
            messagebox.showerror(
                "Некорректный файл бэкапа",
                f"Не удалось прочитать выбранный архив:\n{exc}",
                parent=self,
            )
            return

        confirmed = messagebox.askyesno(
            "Подтверждение восстановления из бэкапа",
            f"Восстановить рабочую базу данных и папку вложений (attachments) из архива?\n\n"
            f"Архив: {os.path.basename(selected_zip)}\n"
            f"Содержимое архива: задач — {info['tasks_count']}, этапов — {info['subtasks_count']}, файлов вложений — {info['attachments_files_count']}.\n\n"
            f"Целевая база: {db.db_path}\n\n"
            "ВНИМАНИЕ: текущие задачи и файлы вложений в рабочей папке будут заменены данными из архива.\n"
            "Перед заменой программа автоматически сохранит страховочный бэкап текущего состояния в папку backups/.",
            icon="warning",
            parent=self,
        )
        if not confirmed:
            return

        try:
            result = self.parent_app._restore_database_from_backup(selected_zip)
            self._refresh_path_display()
            safety_note = (
                f"\n\nСтраховочная копия прежнего состояния сохранена:\n{result['safety_backup_path']}"
                if result.get("safety_backup_path")
                else ""
            )
            messagebox.showinfo(
                "Восстановление завершено",
                f"База данных и вложения успешно восстановлены из бэкапа.\n"
                f"Загружено задач: {result['restored_tasks']}, файлов вложений: {result['restored_files']}."
                f"{safety_note}",
                parent=self,
            )
            self.destroy()
        except Exception as exc:
            messagebox.showerror(
                "Ошибка восстановления",
                f"Не удалось восстановить данные из архива:\n{exc}",
                parent=self,
            )


# =============================================================================
# Окно быстрого двустороннего переноса данных (Носитель / ПК / Облако и Яндекс.Диск)
# =============================================================================

class PortableSyncDialog(ctk.CTkToplevel):
    """
    Окно переноса программы и актуальных данных в 1 клик с прогресс-баром,
    кнопкой отмены и безопасным фоновым выполнением (без вызовов Tk из рабочих потоков):
      - Вкладка 1: Флешка / внешний диск / другой ПК / локальная папка облака
        (автопоиск Яндекс.Диска, Облака Mail.ru, OneDrive, Google Диска, Dropbox);
      - Вкладка 2: Быстрый инкрементальный перенос на Яндекс.Диск по сети (HTTPS REST API)
        в 3 параллельных потока с докачкой и передачей только изменённых файлов.
    """

    TAB_LOCAL: str = "Диск / Папка / Облако (ПК)"
    TAB_YANDEX: str = "Яндекс.Диск (по сети)"

    def __init__(self, parent: "LegalPlannerApp") -> None:
        super().__init__(parent)
        self.parent_app = parent
        self.parent_app._active_sync_dialog = self

        self._drives_map: dict[str, str] = {}
        self._sync_in_progress: bool = False
        self._sync_controls: list[Any] = []
        self._ya_token_visible: bool = False
        self._ya_last_remote_info: Optional[dict[str, Any]] = None
        self._child_dialog_open: bool = False

        # Потокобезопасный обмен с фоновым потоком (никаких self.after() из воркера!)
        self._progress_lock = threading.Lock()
        self._pending_progress: Optional[tuple[float, str]] = None
        self._result_queue: queue.Queue[tuple[str, Any, Optional[Exception]]] = queue.Queue()
        self._cancel_event: threading.Event = threading.Event()
        self._poll_after_id: Optional[str] = None
        self._parent_unmap_bind: Optional[str] = None
        self._parent_map_bind: Optional[str] = None

        self.title("Перенос данных: Носитель / ПК / Облако")
        self.geometry("740x715")
        self.minsize(680, 665)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)

        self.protocol("WM_DELETE_WINDOW", self._on_close_request)
        self.bind("<Control-KeyPress>", self._on_ctrl_keypress)
        self.bind("<Escape>", lambda _e: self._on_close_request())

        # Корректная синхронизация сворачивания/разворачивания главного окна в Windows
        self._parent_unmap_bind = parent.bind("<Unmap>", self._on_parent_unmap, add="+")
        self._parent_map_bind = parent.bind("<Map>", self._on_parent_map, add="+")

        self._build_ui()
        self._load_drives_and_initial_target()
        self._refresh_comparison()
        self._load_yandex_initial_config()
        self._center_near_parent(parent)
        self.after(25, lambda: _safe_focus_dialog(self))

    def _cleanup_and_destroy(self) -> None:
        if self._poll_after_id is not None:
            try:
                self.after_cancel(self._poll_after_id)
            except Exception:
                pass
            self._poll_after_id = None
        try:
            self.grab_release()
        except Exception:
            pass
        if self.parent_app.winfo_exists():
            if self._parent_unmap_bind:
                try:
                    self.parent_app.unbind("<Unmap>", self._parent_unmap_bind)
                except Exception:
                    pass
                self._parent_unmap_bind = None
            if self._parent_map_bind:
                try:
                    self.parent_app.unbind("<Map>", self._parent_map_bind)
                except Exception:
                    pass
                self._parent_map_bind = None
        if getattr(self.parent_app, "_active_sync_dialog", None) is self:
            self.parent_app._active_sync_dialog = None
        if self.winfo_exists():
            self.destroy()

    def _on_parent_unmap(self, event: tk.Event) -> None:
        """При сворачивании главного окна снимаем grab и скрываем диалог, чтобы Windows не блокировала разворачивание."""
        if event.widget is not self.parent_app or not self.winfo_exists():
            return
        try:
            if self.parent_app.wm_state() == "iconic":
                self.grab_release()
                self.withdraw()
        except tk.TclError:
            pass

    def _on_parent_map(self, event: tk.Event) -> None:
        """При разворачивании главного окна с панели задач возвращаем окно переноса наверх."""
        if event.widget is not self.parent_app or not self.winfo_exists():
            return
        try:
            if self.parent_app.wm_state() != "iconic":
                self.deiconify()
                self.lift()
                if not self._sync_in_progress and not self._child_dialog_open:
                    self.after(40, self._safe_regrab)
        except tk.TclError:
            pass

    def _safe_regrab(self) -> None:
        if (
            not self.winfo_exists()
            or self._sync_in_progress
            or self._child_dialog_open
        ):
            return
        try:
            if self.parent_app.wm_state() != "iconic" and self.wm_state() == "normal":
                self.lift()
                self.grab_set()
        except tk.TclError:
            pass

    def _ensure_visible_for_messagebox(self) -> None:
        """Разворачивает приложение перед показом системного messagebox, чтобы он не завис за свёрнутым окном."""
        try:
            if self.parent_app.winfo_exists() and self.parent_app.wm_state() == "iconic":
                self.parent_app.deiconify()
                self.parent_app.update_idletasks()
            if self.winfo_exists():
                self.deiconify()
                self.lift()
                self.focus_force()
        except tk.TclError:
            pass

    def _on_close_request(self) -> None:
        if self._sync_in_progress:
            want_cancel = messagebox.askyesno(
                "Идет перенос данных",
                "Сейчас выполняется перенос данных.\n\n"
                "Вы можете свернуть главное окно планера (прогресс продолжится в фоне) "
                "или безопасно остановить перенос.\n\n"
                "Остановить текущий перенос?",
                parent=self,
            )
            if want_cancel:
                self._request_cancel_sync()
            return
        self._cleanup_and_destroy()

    def _request_cancel_sync(self) -> None:
        if not self._sync_in_progress:
            return
        abort_sync_cancel(self._cancel_event)
        self.btn_cancel_sync.configure(state="disabled", text="Отмена...")
        self._update_progress_ui(
            self.progress_sync.get(),
            "Остановка переноса и разрыв активных соединений...",
        )

    def _on_ctrl_keypress(self, event: tk.Event) -> Optional[str]:
        if event.state & 0x20000:
            return None
        widget = self.focus_get()
        if not isinstance(widget, (tk.Entry, tk.Text)):
            return None
        keycode = event.keycode
        keysym_lower = (event.keysym or "").lower()
        if keycode == 65:
            self.parent_app._select_all_in_widget(widget)
            return "break"
        if keysym_lower in ("c", "v", "x"):
            return None
        if keycode == 67:
            widget.event_generate("<<Copy>>")
            return "break"
        if keycode == 86:
            widget.event_generate("<<Paste>>")
            return "break"
        if keycode == 88:
            widget.event_generate("<<Cut>>")
            return "break"
        return None

    def _center_near_parent(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        width = 740
        height = 715
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        x = max(20, px + (pw - width) // 2)
        y = max(12, py + (ph - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(self) -> None:
        palette = self.parent_app._get_palette()
        scroll_bg = palette["scroll_bg"]

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        container = ctk.CTkFrame(
            self,
            corner_radius=10,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        container.grid(row=0, column=0, sticky="nsew", padx=12, pady=10)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(1, weight=1)

        # Заголовок
        ctk.CTkLabel(
            container,
            text="Перенос программы и актуальных данных (Носитель / ПК / Облако)",
            font=ctk.CTkFont(size=15, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 4))

        # Вкладки режимов переноса — раздельные чёткие кнопки с рамками и интервалом
        self.sync_tabs = DistinctTabView(
            container,
            corner_radius=10,
            border_width=1,
            border_color=palette["surface_border"],
            fg_color=scroll_bg,
            theme_mode=self.parent_app.appearance_mode,
            surface_bg=palette["surface_bg"],
            tab_height=36,
            tab_font=ctk.CTkFont(size=12, weight="bold"),
            gap=8,
        )
        self.sync_tabs.grid(row=1, column=0, sticky="nsew", padx=12, pady=(4, 8))
        tab_local = self.sync_tabs.add(self.TAB_LOCAL, style_key="blue")
        tab_yandex = self.sync_tabs.add(self.TAB_YANDEX, style_key="amber")
        self.sync_tabs.set_tab_icons(self.TAB_LOCAL, *get_ui_icon_pair("drive", "blue", 16))
        self.sync_tabs.set_tab_icons(self.TAB_YANDEX, *get_ui_icon_pair("cloud", "amber", 16))
        self._sync_controls.append(self.sync_tabs)

        self._build_local_tab(tab_local, palette)
        self._build_yandex_tab(tab_yandex, palette)

        # Общий прогресс-бар выполнения переноса
        progress_frame = ctk.CTkFrame(
            container,
            corner_radius=8,
            border_width=1,
            fg_color=palette["scroll_bg"],
            border_color=palette["surface_border"],
        )
        progress_frame.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 6))
        progress_frame.grid_columnconfigure(0, weight=1)

        prog_top = ctk.CTkFrame(progress_frame, fg_color="transparent")
        prog_top.grid(row=0, column=0, sticky="ew", padx=10, pady=(6, 3))
        prog_top.grid_columnconfigure(0, weight=1)

        self.lbl_sync_progress = ctk.CTkLabel(
            prog_top,
            text="Готово к переносу",
            font=ctk.CTkFont(size=12),
            text_color=("#475569", "#cbd5e1"),
            anchor="w",
        )
        self.lbl_sync_progress.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.lbl_sync_percent = ctk.CTkLabel(
            prog_top,
            text="0%",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#2563eb", "#60a5fa"),
            anchor="e",
            width=44,
        )
        self.lbl_sync_percent.grid(row=0, column=1, sticky="e")

        self.progress_sync = ctk.CTkProgressBar(progress_frame, height=13)
        self.progress_sync.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 8))
        self.progress_sync.set(0.0)

        # Нижняя строка: гарантия безопасности + Отмена + Закрыть
        footer_row = ctk.CTkFrame(container, fg_color="transparent")
        footer_row.grid(row=3, column=0, sticky="ew", padx=12, pady=(2, 10))
        footer_row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            footer_row,
            text="Перед любой перезаписью автоматически создается страховочный бэкап в папке backups/.",
            font=ctk.CTkFont(size=11),
            text_color=("#64748b", "#94a3b8"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self.btn_cancel_sync = ctk.CTkButton(
            footer_row,
            text="Отмена",
            image=get_ui_icon("close", "red", 14),
            compound="left",
            width=102,
            height=30,
            fg_color=("#fef2f2", "#3b1720"),
            border_width=1,
            border_color=("#dc2626", "#991b1b"),
            text_color=("#b91c1c", "#fecdd3"),
            hover_color=("#fee2e2", "#7f1d1d"),
            state="disabled",
            command=self._request_cancel_sync,
        )
        self.btn_cancel_sync.grid(row=0, column=1, sticky="e", padx=(0, 6))

        self.btn_close_sync = ctk.CTkButton(
            footer_row,
            text="Закрыть",
            width=100,
            height=30,
            fg_color="transparent",
            border_width=1,
            text_color=("#334155", "#cbd5e1"),
            border_color=("#94a3b8", "#475569"),
            hover_color=("#e2e8f0", "#334155"),
            command=self._on_close_request,
        )
        self.btn_close_sync.grid(row=0, column=2, sticky="e")
        self._sync_controls.append(self.btn_close_sync)

    # -------------------------------------------------------------------------
    # Вкладка 1: Диск / Папка / Локальная облачная папка (Яндекс.Диск, OneDrive, Mail.ru и др.)
    # -------------------------------------------------------------------------

    def _build_local_tab(self, tab: ctk.CTkFrame, palette: dict[str, str]) -> None:
        tab.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            tab,
            text=(
                "Перенесите программу и свежую базу на флешку, внешний диск, другой ПК или в папку облачного клиента "
                "(Яндекс.Диск, Облако Mail.ru, OneDrive, Google Диск, Dropbox) — программа определит их автоматически."
            ),
            font=ctk.CTkFont(size=12),
            text_color=palette["muted_text"],
            anchor="w",
            justify="left",
            wraplength=670,
        ).grid(row=0, column=0, sticky="ew", padx=8, pady=(4, 8))

        ctk.CTkLabel(
            tab,
            text="Быстрый выбор носителя или облачной папки:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 3))

        drive_row = ctk.CTkFrame(tab, fg_color="transparent")
        drive_row.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 7))
        drive_row.grid_columnconfigure(0, weight=1)

        self.var_drive = tk.StringVar(value="— Выберите диск / облако или укажите папку ниже —")
        drive_opt_wrap, self.opt_drive = create_bordered_option_menu(
            drive_row,
            values=["— Выберите диск / облако или укажите папку ниже —"],
            variable=self.var_drive,
            theme_mode=self.parent_app.appearance_mode,
            height=34,
            command=self._on_drive_selected,
        )
        drive_opt_wrap.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self._sync_controls.append(self.opt_drive)

        self.btn_refresh_drives = ctk.CTkButton(
            drive_row,
            text="Обновить список",
            image=get_ui_icon("refresh", "white", 14),
            compound="left",
            width=146,
            height=32,
            fg_color=("#475569", "#334155"),
            hover_color=("#334155", "#475569"),
            command=self._refresh_drives_only,
        )
        self.btn_refresh_drives.grid(row=0, column=1)
        self._sync_controls.append(self.btn_refresh_drives)

        ctk.CTkLabel(
            tab,
            text="Папка назначения (флешка, внешний диск, облачная папка — запоминается автоматически):",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        ).grid(row=3, column=0, sticky="ew", padx=8, pady=(0, 3))

        target_row = ctk.CTkFrame(tab, fg_color="transparent")
        target_row.grid(row=4, column=0, sticky="ew", padx=8, pady=(0, 8))
        target_row.grid_columnconfigure(0, weight=1)

        self.entry_target = ctk.CTkEntry(
            target_row,
            height=32,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            placeholder_text="Например: E:\\Юридический планер  или  C:\\Users\\...\\YandexDisk\\Юридический планер",
        )
        self.entry_target.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.parent_app._bind_context_menu(self.entry_target)
        self.entry_target.bind("<FocusOut>", lambda _e: self._refresh_comparison())
        self.entry_target.bind("<Return>", lambda _e: self._refresh_comparison())
        self._sync_controls.append(self.entry_target)

        self.btn_browse_target = ctk.CTkButton(
            target_row,
            text="Выбрать папку...",
            image=get_ui_icon("folder", "white", 15),
            compound="left",
            width=142,
            height=32,
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#1e40af"),
            command=self._browse_target_dir,
        )
        self.btn_browse_target.grid(row=0, column=1, padx=(0, 5))
        self._sync_controls.append(self.btn_browse_target)

        self.btn_compare_target = ctk.CTkButton(
            target_row,
            text="Сверить",
            image=get_ui_icon("search", "slate", 14),
            compound="left",
            width=96,
            height=32,
            fg_color=("#cbd5e1", "#3b4252"),
            hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=self._refresh_comparison,
        )
        self.btn_compare_target.grid(row=0, column=2)
        self._sync_controls.append(self.btn_compare_target)

        # Панель сравнения двух сторон
        compare_frame = ctk.CTkFrame(
            tab,
            corner_radius=8,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        compare_frame.grid(row=5, column=0, sticky="ew", padx=8, pady=(0, 8))
        compare_frame.grid_columnconfigure(0, weight=1, uniform="cmp_cols")
        compare_frame.grid_columnconfigure(1, weight=1, uniform="cmp_cols")

        left_box = ctk.CTkFrame(compare_frame, fg_color="transparent")
        left_box.grid(row=0, column=0, sticky="nsew", padx=(10, 6), pady=8)
        ctk.CTkLabel(
            left_box,
            text="ЗДЕСЬ (текущая запущенная программа)",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=("#2563eb", "#60a5fa"),
            anchor="w",
        ).pack(fill="x")
        self.lbl_local_info = ctk.CTkLabel(
            left_box,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=palette["label_fg"],
            anchor="w",
            justify="left",
            wraplength=310,
        )
        self.lbl_local_info.pack(fill="x", pady=(3, 0))

        right_box = ctk.CTkFrame(compare_frame, fg_color="transparent")
        right_box.grid(row=0, column=1, sticky="nsew", padx=(6, 10), pady=8)
        ctk.CTkLabel(
            right_box,
            text="В ВЫБРАННОЙ ПАПКЕ (носитель / облако / ПК)",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=("#0f766e", "#2dd4bf"),
            anchor="w",
        ).pack(fill="x")
        self.lbl_remote_info = ctk.CTkLabel(
            right_box,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=palette["label_fg"],
            anchor="w",
            justify="left",
            wraplength=310,
        )
        self.lbl_remote_info.pack(fill="x", pady=(3, 0))

        self.lbl_verdict = ctk.CTkLabel(
            compare_frame,
            text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
            justify="left",
            wraplength=650,
        )
        self.lbl_verdict.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 8))

        # Параметры переноса
        opts_frame = ctk.CTkFrame(tab, fg_color="transparent")
        opts_frame.grid(row=6, column=0, sticky="ew", padx=8, pady=(0, 8))

        self.var_include_program = tk.BooleanVar(value=True)
        self.chk_include_program = ctk.CTkCheckBox(
            opts_frame,
            text="Переносить всю программу (LegalPlanner.exe и руководство) вместе с данными",
            variable=self.var_include_program,
            font=ctk.CTkFont(size=12),
            text_color=palette["label_fg"],
            border_width=2,
            border_color=("#64748b", "#64748b"),
            fg_color=("#2563eb", "#2563eb"),
            hover_color=("#1d4ed8", "#3b82f6"),
            checkmark_color="#ffffff",
        )
        self.chk_include_program.pack(anchor="w", pady=(0, 5))
        self._sync_controls.append(self.chk_include_program)

        backups_opt_row = ctk.CTkFrame(opts_frame, fg_color="transparent")
        backups_opt_row.pack(fill="x")
        backups_opt_row.grid_columnconfigure(0, weight=1)

        self.var_include_backups = tk.BooleanVar(value=False)
        self.chk_include_backups = ctk.CTkCheckBox(
            backups_opt_row,
            text="Также скопировать старые архивы из папки backups/ (занимает больше времени)",
            variable=self.var_include_backups,
            font=ctk.CTkFont(size=12),
            text_color=palette["label_fg"],
            border_width=2,
            border_color=("#64748b", "#64748b"),
            fg_color=("#2563eb", "#2563eb"),
            hover_color=("#1d4ed8", "#3b82f6"),
            checkmark_color="#ffffff",
        )
        self.chk_include_backups.grid(row=0, column=0, sticky="w")
        self._sync_controls.append(self.chk_include_backups)

        self.btn_sync_clean_backups = ctk.CTkButton(
            backups_opt_row,
            text="Очистка backups...",
            image=get_ui_icon("broom", "teal", 13),
            compound="left",
            width=166,
            height=26,
            corner_radius=7,
            border_width=1,
            border_color=("#0891b2", "#22d3ee"),
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#e0f2fe", "#16303d"),
            hover_color=("#bae6fd", "#1e4456"),
            text_color=("#0e7490", "#67e8f9"),
            command=self._open_backups_cleanup,
        )
        self.btn_sync_clean_backups.grid(row=0, column=1, sticky="e", padx=(8, 0))
        self._sync_controls.append(self.btn_sync_clean_backups)

        # Главные кнопки действий (ТУДА и ОТТУДА)
        actions_frame = ctk.CTkFrame(tab, fg_color="transparent")
        actions_frame.grid(row=7, column=0, sticky="ew", padx=8, pady=(2, 4))
        actions_frame.grid_columnconfigure(0, weight=1, uniform="sync_btns")
        actions_frame.grid_columnconfigure(1, weight=1, uniform="sync_btns")

        self.btn_push = ctk.CTkButton(
            actions_frame,
            text="Отправить программу и данные",
            image=get_ui_icon("export", "white", 16),
            compound="left",
            height=40,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#16a34a", "#15803d"),
            hover_color=("#15803d", "#166534"),
            command=self._push_to_target,
        )
        self.btn_push.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self._sync_controls.append(self.btn_push)

        self.btn_pull = ctk.CTkButton(
            actions_frame,
            text="Забрать данные ОТТУДА сюда",
            image=get_ui_icon("import", "white", 16),
            compound="left",
            height=40,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#1e40af"),
            command=self._pull_from_target,
        )
        self.btn_pull.grid(row=0, column=1, sticky="ew", padx=(6, 0))

    # -------------------------------------------------------------------------
    # Вкладка 2: Прямой перенос на Яндекс.Диск по сети (инкрементальный REST API)
    # -------------------------------------------------------------------------

    def _build_yandex_tab(self, tab: ctk.CTkFrame, palette: dict[str, str]) -> None:
        tab.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            tab,
            text=(
                "Умный перенос базы данных и вложений напрямую на ваш Яндекс.Диск по HTTPS (частями по 2 МБ, с докачкой). "
                "Повторные отправки передают только базу и новые/изменённые файлы за несколько секунд — без установки клиента Яндекс.Диска."
            ),
            font=ctk.CTkFont(size=12),
            text_color=palette["muted_text"],
            anchor="w",
            justify="left",
            wraplength=670,
        ).grid(row=0, column=0, sticky="ew", padx=8, pady=(4, 8))

        tok_head = ctk.CTkFrame(tab, fg_color="transparent")
        tok_head.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 3))
        tok_head.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            tok_head,
            text="OAuth-токен Яндекс.Диска (например: y0_AgAAAA...):",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self.btn_ya_help = ctk.CTkButton(
            tok_head,
            text="Как получить токен?",
            image=get_ui_icon("help", "blue", 13),
            compound="left",
            width=158,
            height=24,
            corner_radius=7,
            border_width=1,
            border_color=("#2563eb", "#60a5fa"),
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#eff6ff", "#17253b"),
            hover_color=("#dbeafe", "#1e3a5f"),
            text_color=("#1d4ed8", "#93c5fd"),
            command=self._show_yandex_token_help,
        )
        self.btn_ya_help.grid(row=0, column=1, sticky="e")
        self._sync_controls.append(self.btn_ya_help)

        tok_row = ctk.CTkFrame(tab, fg_color="transparent")
        tok_row.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 5))
        tok_row.grid_columnconfigure(0, weight=1)

        self.entry_ya_token = ctk.CTkEntry(
            tok_row,
            height=32,
            show="•",
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
        )
        self.entry_ya_token.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.parent_app._bind_context_menu(self.entry_ya_token)
        self._sync_controls.append(self.entry_ya_token)

        self.btn_ya_toggle_token = ctk.CTkButton(
            tok_row,
            text="Показать",
            image=get_ui_icon("eye", "slate", 14),
            compound="left",
            width=102,
            height=32,
            fg_color=("#cbd5e1", "#3b4252"),
            hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=self._toggle_yandex_token_visibility,
        )
        self.btn_ya_toggle_token.grid(row=0, column=1)
        self._sync_controls.append(self.btn_ya_toggle_token)

        self.var_ya_remember = tk.BooleanVar(value=True)
        self.chk_ya_remember = ctk.CTkCheckBox(
            tab,
            text="Запомнить OAuth-токен в локальном planner_config.json на этом ПК",
            variable=self.var_ya_remember,
            font=ctk.CTkFont(size=12),
            text_color=palette["label_fg"],
            border_width=2,
            border_color=("#64748b", "#64748b"),
            fg_color=("#2563eb", "#2563eb"),
            hover_color=("#1d4ed8", "#3b82f6"),
            checkmark_color="#ffffff",
        )
        self.chk_ya_remember.grid(row=3, column=0, sticky="w", padx=8, pady=(0, 7))
        self._sync_controls.append(self.chk_ya_remember)

        ctk.CTkLabel(
            tab,
            text="Папка в облаке Яндекс.Диска:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        ).grid(row=4, column=0, sticky="ew", padx=8, pady=(0, 3))

        ya_folder_row = ctk.CTkFrame(tab, fg_color="transparent")
        ya_folder_row.grid(row=5, column=0, sticky="ew", padx=8, pady=(0, 8))
        ya_folder_row.grid_columnconfigure(0, weight=1)

        self.entry_ya_folder = ctk.CTkEntry(
            ya_folder_row,
            height=32,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            placeholder_text="disk:/LegalPlanner",
        )
        self.entry_ya_folder.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.parent_app._bind_context_menu(self.entry_ya_folder)
        self._sync_controls.append(self.entry_ya_folder)

        self.btn_ya_check = ctk.CTkButton(
            ya_folder_row,
            text="Проверить / Сверить",
            image=get_ui_icon("refresh", "white", 15),
            compound="left",
            width=174,
            height=32,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#1e40af"),
            command=self._check_yandex_cloud,
        )
        self.btn_ya_check.grid(row=0, column=1)
        self._sync_controls.append(self.btn_ya_check)

        ya_cmp_frame = ctk.CTkFrame(
            tab,
            corner_radius=8,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        ya_cmp_frame.grid(row=6, column=0, sticky="ew", padx=8, pady=(0, 10))
        ya_cmp_frame.grid_columnconfigure(0, weight=1, uniform="ya_cmp")
        ya_cmp_frame.grid_columnconfigure(1, weight=1, uniform="ya_cmp")

        ya_left = ctk.CTkFrame(ya_cmp_frame, fg_color="transparent")
        ya_left.grid(row=0, column=0, sticky="nsew", padx=(10, 6), pady=8)
        ctk.CTkLabel(
            ya_left,
            text="ЗДЕСЬ (текущий ПК)",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=("#2563eb", "#60a5fa"),
            anchor="w",
        ).pack(fill="x")
        self.lbl_ya_local_info = ctk.CTkLabel(
            ya_left,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=palette["label_fg"],
            anchor="w",
            justify="left",
            wraplength=310,
        )
        self.lbl_ya_local_info.pack(fill="x", pady=(3, 0))

        ya_right = ctk.CTkFrame(ya_cmp_frame, fg_color="transparent")
        ya_right.grid(row=0, column=1, sticky="nsew", padx=(6, 10), pady=8)
        ctk.CTkLabel(
            ya_right,
            text="В ЯНДЕКС.ДИСКЕ (облако)",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=("#ea580c", "#fbbf24"),
            anchor="w",
        ).pack(fill="x")
        self.lbl_ya_remote_info = ctk.CTkLabel(
            ya_right,
            text="Введите OAuth-токен и нажмите «Проверить / Сверить».",
            font=ctk.CTkFont(size=12),
            text_color=palette["label_fg"],
            anchor="w",
            justify="left",
            wraplength=310,
        )
        self.lbl_ya_remote_info.pack(fill="x", pady=(3, 0))

        self.lbl_ya_verdict = ctk.CTkLabel(
            ya_cmp_frame,
            text="Повторные переносы отправляют только изменённые файлы и БД.",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=palette["muted_text"],
            anchor="w",
            justify="left",
            wraplength=650,
        )
        self.lbl_ya_verdict.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 8))

        ya_actions = ctk.CTkFrame(tab, fg_color="transparent")
        ya_actions.grid(row=7, column=0, sticky="ew", padx=8, pady=(2, 4))
        ya_actions.grid_columnconfigure(0, weight=1, uniform="ya_btns")
        ya_actions.grid_columnconfigure(1, weight=1, uniform="ya_btns")

        self.btn_ya_push = ctk.CTkButton(
            ya_actions,
            text="Отправить в Яндекс.Диск",
            image=get_ui_icon("export", "white", 16),
            compound="left",
            height=42,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#16a34a", "#15803d"),
            hover_color=("#15803d", "#166534"),
            command=self._push_to_yandex,
        )
        self.btn_ya_push.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self._sync_controls.append(self.btn_ya_push)

        self.btn_ya_pull = ctk.CTkButton(
            ya_actions,
            text="Забрать из Яндекс.Диска",
            image=get_ui_icon("import", "white", 16),
            compound="left",
            height=42,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#ea580c", "#d97706"),
            hover_color=("#c2410c", "#f59e0b"),
            command=self._pull_from_yandex,
        )
        self.btn_ya_pull.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self._sync_controls.append(self.btn_ya_pull)

    # -------------------------------------------------------------------------
    # Потокобезопасный polling прогресса и управление состоянием busy
    # -------------------------------------------------------------------------

    def _set_sync_busy(self, busy: bool, cancellable: bool = True) -> None:
        self._sync_in_progress = busy
        state = "disabled" if busy else "normal"
        for ctrl in self._sync_controls:
            try:
                ctrl.configure(state=state)
            except Exception:
                pass
        if busy:
            self.btn_pull.configure(state="disabled")
            self.btn_cancel_sync.configure(
                text="Отмена",
                state="normal" if cancellable else "disabled",
            )
            # Снимаем modal grab на время фонового переноса, чтобы главное окно
            # свободно сворачивалось и разворачивалось с панели задач Windows
            try:
                self.grab_release()
            except tk.TclError:
                pass
        else:
            self.btn_cancel_sync.configure(text="Отмена", state="disabled")
            self._safe_regrab()

    def _update_progress_ui(self, ratio: float, message: str) -> None:
        if not self.winfo_exists():
            return
        clamped = max(0.0, min(1.0, float(ratio)))
        pct = int(round(clamped * 100))
        short_msg = message if len(message) <= 84 else (message[:81] + "...")
        self.progress_sync.set(clamped)
        self.lbl_sync_progress.configure(text=short_msg)
        self.lbl_sync_percent.configure(text=f"{pct}%")

    def _threadsafe_progress(self, ratio: float, message: str) -> None:
        """Вызывается из фонового потока: пишет только в память под Lock (0 вызовов Tk!)."""
        with self._progress_lock:
            self._pending_progress = (float(ratio), str(message))

    def _start_worker(
        self,
        kind: str,
        fn: Callable[[], Any],
        cancellable: bool = True,
    ) -> None:
        self._cancel_event.clear()
        with self._progress_lock:
            self._pending_progress = None
        while not self._result_queue.empty():
            try:
                self._result_queue.get_nowait()
            except queue.Empty:
                break

        self._set_sync_busy(True, cancellable=cancellable)

        def _runner() -> None:
            try:
                res = fn()
                self._result_queue.put((kind, res, None))
            except Exception as exc:
                self._result_queue.put((kind, None, exc))

        threading.Thread(target=_runner, daemon=True).start()
        self._schedule_worker_poll()

    def _schedule_worker_poll(self) -> None:
        if self._poll_after_id is not None:
            try:
                self.after_cancel(self._poll_after_id)
            except Exception:
                pass
        if self.winfo_exists():
            self._poll_after_id = self.after(70, self._poll_worker)

    def _poll_worker(self) -> None:
        self._poll_after_id = None
        if not self.winfo_exists():
            return

        # 1. Применяем последнее обновление прогресса (не чаще 14 раз/сек, в главном потоке)
        prog: Optional[tuple[float, str]] = None
        with self._progress_lock:
            if self._pending_progress is not None:
                prog = self._pending_progress
                self._pending_progress = None
        if prog is not None:
            self._update_progress_ui(prog[0], prog[1])

        # 2. Проверяем завершение фоновой задачи
        try:
            kind, res, err = self._result_queue.get_nowait()
        except queue.Empty:
            if self._sync_in_progress:
                self._schedule_worker_poll()
            return

        if kind == "local_push":
            self._on_push_finished(res, err)
        elif kind == "local_pull":
            source_folder, payload = res if isinstance(res, tuple) else ("", res)
            self._on_pull_finished(source_folder, payload, err)
        elif kind == "ya_check":
            self._on_yandex_check_finished(res if isinstance(res, dict) else {"error": str(err)})
        elif kind == "ya_push":
            self._on_yandex_push_finished(res, err)
        elif kind == "ya_pull":
            self._on_yandex_pull_finished(res, err)

    # -------------------------------------------------------------------------
    # Логика Вкладки 1 (Локальные диски + автопоиск облачных папок)
    # -------------------------------------------------------------------------

    def _refresh_drives_only(self) -> None:
        if self._sync_in_progress:
            return
        cloud_folders = list_cloud_folders()
        drives = list_available_drives()
        self._drives_map.clear()
        values = ["— Выберите диск / облако или укажите папку ниже —"]
        for cld in cloud_folders:
            self._drives_map[cld["display"]] = cld["suggested_folder"]
            values.append(cld["display"])
        for drv in drives:
            self._drives_map[drv["display"]] = drv["suggested_folder"]
            values.append(drv["display"])
        self.opt_drive.configure(values=values)
        if self.var_drive.get() not in values:
            self.var_drive.set(values[0])
        self._refresh_comparison()

    def _load_drives_and_initial_target(self) -> None:
        self._refresh_drives_only()
        saved_target = load_sync_target_dir()
        if saved_target:
            self.entry_target.delete(0, "end")
            self.entry_target.insert(0, saved_target)
            return

        for drv in list_available_drives():
            if drv["is_removable"] and not drv["is_current"]:
                self.var_drive.set(drv["display"])
                self.entry_target.delete(0, "end")
                self.entry_target.insert(0, drv["suggested_folder"])
                return
        for cld in list_cloud_folders():
            if not cld["is_current"]:
                self.var_drive.set(cld["display"])
                self.entry_target.delete(0, "end")
                self.entry_target.insert(0, cld["suggested_folder"])
                return

    def _on_drive_selected(self, choice: str) -> None:
        if self._sync_in_progress:
            return
        suggested = self._drives_map.get(choice)
        if not suggested:
            return
        self.entry_target.delete(0, "end")
        self.entry_target.insert(0, suggested)
        self._refresh_comparison()

    def _open_backups_cleanup(self) -> None:
        if self._sync_in_progress:
            return
        self._child_dialog_open = True
        dlg = BackupManagerDialog(self.parent_app, on_changed=self._refresh_comparison, owner=self)
        dlg.bind("<Destroy>", lambda _e: self._on_child_dialog_closed(), add="+")

    def _on_child_dialog_closed(self) -> None:
        self._child_dialog_open = False
        self.after(30, self._safe_regrab)

    def _browse_target_dir(self) -> None:
        if self._sync_in_progress:
            return
        current = self.entry_target.get().strip()
        initial = current if (current and os.path.isdir(current)) else os.path.dirname(self.parent_app.db.base_dir)
        selected = filedialog.askdirectory(
            parent=self,
            title="Выберите папку на внешнем носителе, в облаке или на компьютере",
            initialdir=initial if os.path.isdir(initial) else get_base_dir(),
        )
        if not selected:
            return
        self.entry_target.delete(0, "end")
        self.entry_target.insert(0, os.path.normpath(selected))
        self._refresh_comparison()

    def _refresh_comparison(self) -> tuple[dict[str, Any], dict[str, Any]]:
        try:
            self.parent_app.db.checkpoint()
        except Exception:
            pass

        if hasattr(self, "btn_sync_clean_backups"):
            b_sum = self.parent_app.db.get_backups_summary()
            self.btn_sync_clean_backups.configure(
                text=f"Очистка backups ({b_sum['count']} • {b_sum['total_label']})"
            )

        local_info = inspect_planner_folder(self.parent_app.db.base_dir)
        local_summary_text = (
            f"Папка: {local_info['folder']}\n"
            f"Задач: {local_info['tasks_count']}  |  Этапов: {local_info['subtasks_count']}  |  Файлов: {local_info['attachments_count']}\n"
            f"Обновлено: {local_info['last_updated_str']}"
        )
        self.lbl_local_info.configure(text=local_summary_text)
        if hasattr(self, "lbl_ya_local_info"):
            self.lbl_ya_local_info.configure(text=local_summary_text)

        target_raw = self.entry_target.get().strip()
        remote_info = inspect_planner_folder(target_raw)

        if not target_raw:
            self.lbl_remote_info.configure(
                text="Укажите папку на флешке, внешнем диске, в облачной папке (Яндекс.Диск и др.) или на ПК."
            )
            self.lbl_verdict.configure(
                text="Выберите папку назначения, чтобы сравнить актуальность данных.",
                text_color=("#64748b", "#94a3b8"),
            )
            self.btn_pull.configure(state="disabled")
            return local_info, remote_info

        if remote_info["error"]:
            self.lbl_remote_info.configure(
                text=f"Папка: {remote_info['folder']}\nОшибка чтения БД: {remote_info['error']}"
            )
            self.lbl_verdict.configure(
                text="Не удалось прочитать базу в выбранной папке.",
                text_color=("#dc2626", "#f87171"),
            )
            self.btn_pull.configure(state="disabled")
            return local_info, remote_info

        if not remote_info["has_db"]:
            state_note = (
                "Папка существует, но база данных в ней еще не создана."
                if remote_info["exists"]
                else "Папка еще не создана — будет создана автоматически при переносе."
            )
            self.lbl_remote_info.configure(
                text=f"Папка: {remote_info['folder']}\n{state_note}"
            )
            self.lbl_verdict.configure(
                text="Рекомендация: нажмите «Отправить программу и данные →», чтобы развернуть рабочую копию.",
                text_color=("#15803d", "#4ade80"),
            )
            self.btn_pull.configure(state="disabled")
            return local_info, remote_info

        exe_note = "Да" if remote_info["has_exe"] else "Нет"
        self.lbl_remote_info.configure(
            text=(
                f"Папка: {remote_info['folder']}\n"
                f"Задач: {remote_info['tasks_count']}  |  Этапов: {remote_info['subtasks_count']}  |  Файлов: {remote_info['attachments_count']}  |  EXE: {exe_note}\n"
                f"Обновлено: {remote_info['last_updated_str']}"
            )
        )
        if not self._sync_in_progress:
            self.btn_pull.configure(state="normal")

        diff_sec = local_info["last_updated_ts"] - remote_info["last_updated_ts"]
        if diff_sec > 2.0:
            self.lbl_verdict.configure(
                text="Актуальнее: ЗДЕСЬ (текущая программа) — рекомендуется отправить программу и данные →",
                text_color=("#15803d", "#4ade80"),
            )
        elif diff_sec < -2.0:
            self.lbl_verdict.configure(
                text="Актуальнее: В ВЫБРАННОЙ ПАПКЕ (носитель/облако) — рекомендуется ← забрать данные ОТТУДА сюда",
                text_color=("#2563eb", "#60a5fa"),
            )
        else:
            self.lbl_verdict.configure(
                text="Время последнего обновления совпадает (данные синхронизированы).",
                text_color=("#64748b", "#94a3b8"),
            )

        return local_info, remote_info

    def _push_to_target(self) -> None:
        if self._sync_in_progress:
            return
        target_dir = self.entry_target.get().strip()
        if not target_dir:
            messagebox.showwarning(
                "Не указана папка",
                "Выберите диск, облачную папку или укажите папку назначения для переноса.",
                parent=self,
            )
            return

        local_info, remote_info = self._refresh_comparison()

        if remote_info["has_db"] and remote_info["last_updated_ts"] > local_info["last_updated_ts"] + 2.0:
            proceed_newer = messagebox.askyesno(
                "Внимание: в папке назначения более новые данные!",
                f"База данных в папке назначения выглядит БОЛЕЕ СВЕЖЕЙ, чем текущая!\n\n"
                f"Здесь (откуда отправляете): задач — {local_info['tasks_count']}, обновлено {local_info['last_updated_str']}\n"
                f"Там (куда отправляете): задач — {remote_info['tasks_count']}, обновлено {remote_info['last_updated_str']}\n\n"
                "Возможно, вы хотели нажать «← Забрать данные ОТТУДА сюда»?\n"
                "Всё равно перезаписать данные в папке назначения текущими?",
                icon="warning",
                parent=self,
            )
            if not proceed_newer:
                return
        elif remote_info["has_db"]:
            confirmed = messagebox.askyesno(
                "Подтверждение переноса",
                f"Перенести программу и актуальные данные в папку:\n{remote_info['folder']}\n\n"
                f"Будет перенесено задач: {local_info['tasks_count']}, файлов вложений: {local_info['attachments_count']}.\n"
                "Существующая база в папке назначения будет предварительно сохранена в её backups/.",
                parent=self,
            )
            if not confirmed:
                return

        include_program = bool(self.var_include_program.get())
        include_backups = bool(self.var_include_backups.get())
        self._update_progress_ui(0.01, "Запуск переноса данных...")
        self._start_worker(
            "local_push",
            lambda: self.parent_app.db.export_portable_to_folder(
                target_dir=target_dir,
                include_program=include_program,
                include_backups=include_backups,
                create_safety_backup=True,
                progress_callback=self._threadsafe_progress,
                cancel_event=self._cancel_event,
            ),
            cancellable=True,
        )

    def _on_push_finished(
        self,
        res: Optional[dict[str, Any]],
        error: Optional[Exception],
    ) -> None:
        if not self.winfo_exists():
            return
        self._set_sync_busy(False)
        self._ensure_visible_for_messagebox()

        if isinstance(error, SyncCancelledError):
            self._update_progress_ui(0.0, "Перенос отменён пользователем.")
            self._refresh_comparison()
            messagebox.showinfo(
                "Перенос отменён",
                "Перенос остановлен по вашему запросу. Прежние файлы не повреждены.",
                parent=self,
            )
            return

        if error is not None or res is None:
            self._update_progress_ui(0.0, "Перенос прерван из-за ошибки.")
            self._refresh_comparison()
            messagebox.showerror(
                "Ошибка переноса",
                f"Не удалось выполнить перенос:\n{error}",
                parent=self,
            )
            return

        self._update_progress_ui(1.0, "Перенос успешно завершен.")
        save_sync_target_dir(res["target_dir"])
        self._refresh_comparison()
        self.parent_app._set_status(
            f"Программа и данные перенесены в: {res['target_dir']}"
        )

        prog_note = (
            ", ".join(res["copied_program_files"])
            if res["copied_program_files"]
            else "только данные"
        )
        safety_note = (
            f"\nСтраховочный бэкап прежней версии создан в:\n{res['safety_backup_path']}"
            if res.get("safety_backup_path")
            else ""
        )
        open_now = messagebox.askyesno(
            "Перенос завершен",
            f"Перенос успешно выполнен!\n\n"
            f"Папка: {res['target_dir']}\n"
            f"Перенесено: задач — {res['tasks_count']}, файлов вложений — {res['attachments_count']}\n"
            f"Файлы программы: {prog_note}"
            f"{safety_note}\n\n"
            "Если переносили на USB-флешку — воспользуйтесь безопасным извлечением.\n"
            "Если в папку облака (Яндекс.Диск / OneDrive и др.) — дождитесь завершения фоновой синхронизации облачного клиента.\n\n"
            "Открыть папку назначения в Проводнике?",
            parent=self,
        )
        if open_now:
            open_path_in_os(res["target_dir"])

    def _pull_from_target(self) -> None:
        if self._sync_in_progress:
            return
        source_dir = self.entry_target.get().strip()
        if not source_dir or not os.path.isdir(source_dir):
            messagebox.showwarning(
                "Папка не найдена",
                "Укажите существующую папку на внешнем носителе, в облаке или на другом диске.",
                parent=self,
            )
            return

        local_info, remote_info = self._refresh_comparison()
        if not remote_info["has_db"]:
            messagebox.showerror(
                "База не найдена",
                f"В выбранной папке нет рабочей базы данных:\n{source_dir}",
                parent=self,
            )
            return

        warn_older = ""
        icon_name = "question"
        if local_info["has_db"] and local_info["last_updated_ts"] > remote_info["last_updated_ts"] + 2.0:
            warn_older = (
                "ВНИМАНИЕ: текущие данные НА ЭТОМ ПК выглядят БОЛЕЕ СВЕЖИМИ, чем данные в выбранной папке!\n\n"
            )
            icon_name = "warning"

        confirmed = messagebox.askyesno(
            "Подтверждение загрузки данных",
            f"{warn_older}"
            f"Заменить текущую рабочую базу данных и вложения на этом компьютере данными из папки:\n"
            f"{remote_info['folder']}\n\n"
            f"Будет загружено: задач — {remote_info['tasks_count']}, этапов — {remote_info['subtasks_count']}, файлов вложений — {remote_info['attachments_count']}\n"
            f"(обновлено: {remote_info['last_updated_str']}).\n\n"
            "Перед заменой программа автоматически сохранит страховочный бэкап текущего состояния этого ПК в папку backups/.",
            icon=icon_name,
            parent=self,
        )
        if not confirmed:
            return

        source_folder = remote_info["folder"]
        self._update_progress_ui(0.01, "Запуск загрузки данных...")
        self._start_worker(
            "local_pull",
            lambda: (
                source_folder,
                self.parent_app.db.import_data_from_folder(
                    source_folder,
                    create_safety_backup=True,
                    progress_callback=self._threadsafe_progress,
                    cancel_event=self._cancel_event,
                ),
            ),
            cancellable=True,
        )

    def _on_pull_finished(
        self,
        source_folder: str,
        res: Optional[dict[str, Any]],
        error: Optional[Exception],
    ) -> None:
        if not self.winfo_exists():
            return
        self._set_sync_busy(False)
        self._ensure_visible_for_messagebox()

        if isinstance(error, SyncCancelledError):
            self._update_progress_ui(0.0, "Загрузка отменена пользователем.")
            self._refresh_comparison()
            messagebox.showinfo(
                "Загрузка отменена",
                "Загрузка остановлена по вашему запросу. Текущая база на этом ПК не изменена.",
                parent=self,
            )
            return

        if error is not None or res is None:
            self._update_progress_ui(0.0, "Загрузка прервана из-за ошибки.")
            self._refresh_comparison()
            messagebox.showerror(
                "Ошибка загрузки данных",
                f"Не удалось перенести данные из выбранной папки:\n{error}",
                parent=self,
            )
            return

        self._update_progress_ui(1.0, "Данные успешно перенесены на компьютер.")
        self.parent_app._reload_ui_after_db_change(
            f"Актуальные данные перенесены из: {source_folder}"
        )
        save_sync_target_dir(source_folder)
        self._refresh_comparison()

        safety_note = (
            f"\n\nСтраховочный бэкап прежнего состояния сохранен:\n{res['safety_backup_path']}"
            if res.get("safety_backup_path")
            else ""
        )
        messagebox.showinfo(
            "Данные обновлены",
            f"Актуальные данные успешно перенесены на этот компьютер!\n\n"
            f"Загружено: задач — {res['restored_tasks']}, файлов вложений — {res['restored_files']}."
            f"{safety_note}",
            parent=self,
        )
        self._cleanup_and_destroy()

    # -------------------------------------------------------------------------
    # Логика Вкладки 2 (Прямой инкрементальный перенос на Яндекс.Диск)
    # -------------------------------------------------------------------------

    def _load_yandex_initial_config(self) -> None:
        cfg = load_yandex_disk_config()
        self.entry_ya_folder.delete(0, "end")
        self.entry_ya_folder.insert(0, cfg["remote_folder"] or YANDEX_DISK_DEFAULT_FOLDER)
        self.var_ya_remember.set(bool(cfg["remember_token"]))
        if cfg["token"]:
            self.entry_ya_token.delete(0, "end")
            self.entry_ya_token.insert(0, cfg["token"])

    def _toggle_yandex_token_visibility(self) -> None:
        self._ya_token_visible = not self._ya_token_visible
        self.entry_ya_token.configure(show="" if self._ya_token_visible else "•")
        self.btn_ya_toggle_token.configure(
            text="Скрыть" if self._ya_token_visible else "Показать"
        )

    def _show_yandex_token_help(self) -> None:
        open_site = messagebox.askyesno(
            "Как получить OAuth-токен Яндекс.Диска",
            "Чтобы переносить данные напрямую в Яндекс.Диск без установки программы Яндекс.Диска:\n\n"
            "1. Перейдите на официальный «Полигон Яндекс.Диска»:\n"
            "   https://yandex.ru/dev/disk/poligon/\n"
            "2. Войдите в свой аккаунт Яндекса и нажмите кнопку «Получить OAuth-токен».\n"
            "3. Скопируйте полученный токен, вставьте его в поле «OAuth-токен Яндекс.Диска» "
            "и нажмите «Проверить / Сверить».\n\n"
            "Совет: если на этом ПК уже установлена программа Яндекс.Диск, OneDrive или Облако Mail.ru, "
            "можно обойтись вообще без токена — выберите облачную папку на первой вкладке.\n\n"
            "Открыть страницу Полигона Яндекс.Диска в браузере?",
            parent=self,
        )
        if open_site:
            try:
                webbrowser.open("https://yandex.ru/dev/disk/poligon/", new=2)
            except Exception:
                pass

    def _get_yandex_inputs(self) -> tuple[str, str]:
        token = self.entry_ya_token.get().strip()
        folder = normalize_yandex_disk_folder(self.entry_ya_folder.get().strip())
        self.entry_ya_folder.delete(0, "end")
        self.entry_ya_folder.insert(0, folder)
        return token, folder

    def _check_yandex_cloud(self) -> None:
        if self._sync_in_progress:
            return
        token, folder = self._get_yandex_inputs()
        if not token:
            messagebox.showwarning(
                "Не указан OAuth-токен",
                "Вставьте OAuth-токен Яндекс.Диска (нажмите «Как получить токен?», если нужна подсказка).",
                parent=self,
            )
            self.entry_ya_token.focus_set()
            return

        save_yandex_disk_config(token, folder, remember_token=bool(self.var_ya_remember.get()))
        self._update_progress_ui(0.15, "Проверка подключения к Яндекс.Диску...")
        self._start_worker(
            "ya_check",
            lambda: yandex_disk_inspect_folder(token, folder),
            cancellable=False,
        )

    def _on_yandex_check_finished(self, info: dict[str, Any]) -> None:
        if not self.winfo_exists():
            return
        self._set_sync_busy(False)
        self._ya_last_remote_info = info
        local_info, _ = self._refresh_comparison()

        if info.get("error"):
            self._update_progress_ui(0.0, "Не удалось подключиться к Яндекс.Диску.")
            self.lbl_ya_remote_info.configure(text=f"Ошибка:\n{info['error']}")
            self.lbl_ya_verdict.configure(
                text="Проверьте OAuth-токен и подключение к интернету.",
                text_color=("#dc2626", "#f87171"),
            )
            return

        self._update_progress_ui(1.0, "Подключение к Яндекс.Диску успешно проверено.")
        if not info.get("has_backup"):
            self.lbl_ya_remote_info.configure(
                text=(
                    f"Аккаунт: {info['user_name']}  (свободно: {info['free_space_label']})\n"
                    f"Папка: {info['remote_folder']}\n"
                    "Облачная копия ещё не загружалась."
                )
            )
            self.lbl_ya_verdict.configure(
                text="Рекомендация: нажмите «Отправить данные в Яндекс.Диск →», чтобы создать облачную копию.",
                text_color=("#15803d", "#4ade80"),
            )
            return

        tasks_str = str(info["tasks_count"]) if info["tasks_count"] is not None else "—"
        subs_str = str(info["subtasks_count"]) if info["subtasks_count"] is not None else "—"
        att_str = str(info["attachments_count"]) if info["attachments_count"] is not None else "—"
        self.lbl_ya_remote_info.configure(
            text=(
                f"Аккаунт: {info['user_name']}  (свободно: {info['free_space_label']})\n"
                f"Задач: {tasks_str}  |  Этапов: {subs_str}  |  Файлов: {att_str}  ({info['zip_size_label']})\n"
                f"Обновлено: {info['last_updated_str']}"
            )
        )

        diff_sec = local_info["last_updated_ts"] - float(info.get("last_updated_ts") or 0.0)
        if diff_sec > 5.0:
            self.lbl_ya_verdict.configure(
                text="Актуальнее: ЗДЕСЬ (на этом ПК) — рекомендуется отправить данные в Яндекс.Диск →",
                text_color=("#15803d", "#4ade80"),
            )
        elif diff_sec < -5.0:
            self.lbl_ya_verdict.configure(
                text="Актуальнее: В ЯНДЕКС.ДИСКЕ (в облаке) — рекомендуется ← забрать данные из Яндекс.Диска",
                text_color=("#2563eb", "#60a5fa"),
            )
        else:
            self.lbl_ya_verdict.configure(
                text="Время последнего обновления совпадает (данные синхронизированы с облаком).",
                text_color=("#64748b", "#94a3b8"),
            )

    def _push_to_yandex(self) -> None:
        if self._sync_in_progress:
            return
        token, folder = self._get_yandex_inputs()
        if not token:
            messagebox.showwarning(
                "Не указан OAuth-токен",
                "Введите OAuth-токен Яндекс.Диска перед отправкой данных.",
                parent=self,
            )
            self.entry_ya_token.focus_set()
            return

        save_yandex_disk_config(token, folder, remember_token=bool(self.var_ya_remember.get()))
        local_info = inspect_planner_folder(self.parent_app.db.base_dir)
        remote = self._ya_last_remote_info

        warn_newer = ""
        icon_name = "question"
        if (
            remote
            and remote.get("has_backup")
            and remote.get("remote_folder") == folder
            and float(remote.get("last_updated_ts") or 0.0) > local_info["last_updated_ts"] + 5.0
        ):
            warn_newer = (
                "ВНИМАНИЕ: копия В ЯНДЕКС.ДИСКЕ выглядит БОЛЕЕ СВЕЖЕЙ, чем база на этом ПК!\n"
                f"Здесь: {local_info['last_updated_str']}  |  В облаке: {remote['last_updated_str']}\n\n"
            )
            icon_name = "warning"

        confirmed = messagebox.askyesno(
            "Отправка данных на Яндекс.Диск",
            f"{warn_newer}"
            f"Синхронизировать актуальную базу данных и вложения с Яндекс.Диском?\n\n"
            f"Папка в облаке: {folder}\n"
            f"Всего в базе: задач — {local_info['tasks_count']}, этапов — {local_info['subtasks_count']}, вложений — {local_info['attachments_count']}.\n"
            "Уже загруженные неизменившиеся файлы будут пропущены автоматически.",
            icon=icon_name,
            parent=self,
        )
        if not confirmed:
            return

        self._update_progress_ui(0.01, "Подготовка к отправке на Яндекс.Диск...")
        self._start_worker(
            "ya_push",
            lambda: self.parent_app.db.export_to_yandex_disk(
                token=token,
                remote_folder=folder,
                progress_callback=self._threadsafe_progress,
                cancel_event=self._cancel_event,
            ),
            cancellable=True,
        )

    def _on_yandex_push_finished(
        self,
        res: Optional[dict[str, Any]],
        error: Optional[Exception],
    ) -> None:
        if not self.winfo_exists():
            return
        self._set_sync_busy(False)
        self._ensure_visible_for_messagebox()

        if isinstance(error, SyncCancelledError):
            self._update_progress_ui(0.0, "Отправка на Яндекс.Диск отменена (прогресс сохранён для докачки).")
            messagebox.showinfo(
                "Отправка отменена",
                "Отправка на Яндекс.Диск остановлена по вашему запросу.\n\n"
                "Уже загруженные файлы сохранены в облаке — при повторном запуске они будут пропущены автоматически.",
                parent=self,
            )
            return

        if error is not None or res is None:
            self._update_progress_ui(0.0, "Отправка на Яндекс.Диск прервана из-за ошибки.")
            messagebox.showerror(
                "Ошибка отправки на Яндекс.Диск",
                f"Не удалось отправить данные в облако:\n{error}",
                parent=self,
            )
            return

        self._update_progress_ui(1.0, f"Данные отправлены на Яндекс.Диск за {res.get('elapsed_sec', 0)} сек.")
        self.parent_app._set_status(
            f"Яндекс.Диск обновлён: передано {res.get('uploaded_bytes_label', res['zip_size_label'])} "
            f"(новых файлов: {res.get('uploaded_files', 0)}, пропущено без изменений: {res.get('skipped_files', 0)})."
        )
        messagebox.showinfo(
            "Отправка в облако завершена",
            f"Актуальная копия успешно синхронизирована с Яндекс.Диском!\n\n"
            f"Папка в облаке: {res['remote_folder']}\n"
            f"Передано по сети: {res.get('uploaded_bytes_label', res['zip_size_label'])} за {res.get('elapsed_sec', 0)} сек.\n"
            f"Загружено новых/изменённых файлов: {res.get('uploaded_files', 0)}  |  Пропущено без изменений: {res.get('skipped_files', 0)}\n"
            f"Всего в облаке: задач — {res['tasks_count']}, этапов — {res['subtasks_count']}, вложений — {res['attachments_count']}.\n\n"
            "На другом компьютере откройте «Перенос / Облако → Яндекс.Диск (по сети)» и нажмите «← Забрать данные из Яндекс.Диска».",
            parent=self,
        )
        self._check_yandex_cloud()

    def _pull_from_yandex(self) -> None:
        if self._sync_in_progress:
            return
        token, folder = self._get_yandex_inputs()
        if not token:
            messagebox.showwarning(
                "Не указан OAuth-токен",
                "Введите OAuth-токен Яндекс.Диска перед загрузкой данных.",
                parent=self,
            )
            self.entry_ya_token.focus_set()
            return

        save_yandex_disk_config(token, folder, remember_token=bool(self.var_ya_remember.get()))
        local_info = inspect_planner_folder(self.parent_app.db.base_dir)
        remote = self._ya_last_remote_info

        warn_older = ""
        icon_name = "warning"
        if (
            remote
            and remote.get("has_backup")
            and remote.get("remote_folder") == folder
            and local_info["has_db"]
            and local_info["last_updated_ts"] > float(remote.get("last_updated_ts") or 0.0) + 5.0
        ):
            warn_older = (
                "ВНИМАНИЕ: текущая база НА ЭТОМ ПК выглядит БОЛЕЕ СВЕЖЕЙ, чем копия в Яндекс.Диске!\n"
                f"Здесь: {local_info['last_updated_str']}  |  В облаке: {remote['last_updated_str']}\n\n"
            )

        confirmed = messagebox.askyesno(
            "Загрузка данных с Яндекс.Диска",
            f"{warn_older}"
            f"Скачать облачную копию из «{folder}» и обновить базу данных и вложения на этом компьютере?\n\n"
            "Уже совпадающие локальные вложения будут использованы повторно без лишнего скачивания.\n"
            "Перед заменой программа автоматически сохранит страховочный .zip бэкап текущего состояния в папку backups/.",
            icon=icon_name,
            parent=self,
        )
        if not confirmed:
            return

        self._update_progress_ui(0.01, "Подключение к Яндекс.Диску для скачивания...")
        self._start_worker(
            "ya_pull",
            lambda: self.parent_app.db.import_from_yandex_disk(
                token=token,
                remote_folder=folder,
                create_safety_backup=True,
                progress_callback=self._threadsafe_progress,
                cancel_event=self._cancel_event,
            ),
            cancellable=True,
        )

    def _on_yandex_pull_finished(
        self,
        res: Optional[dict[str, Any]],
        error: Optional[Exception],
    ) -> None:
        if not self.winfo_exists():
            return
        self._set_sync_busy(False)
        self._ensure_visible_for_messagebox()

        if isinstance(error, SyncCancelledError):
            self._update_progress_ui(0.0, "Загрузка с Яндекс.Диска отменена пользователем.")
            messagebox.showinfo(
                "Загрузка отменена",
                "Загрузка с Яндекс.Диска остановлена. Текущая база на этом ПК не изменена.",
                parent=self,
            )
            return

        if error is not None or res is None:
            self._update_progress_ui(0.0, "Загрузка с Яндекс.Диска прервана из-за ошибки.")
            messagebox.showerror(
                "Ошибка загрузки с Яндекс.Диска",
                f"Не удалось загрузить данные из облака:\n{error}",
                parent=self,
            )
            return

        self._update_progress_ui(1.0, "Данные успешно загружены с Яндекс.Диска.")
        self.parent_app._reload_ui_after_db_change(
            f"Данные загружены с Яндекс.Диска ({res['remote_folder']})"
        )
        reused_note = (
            f"\nСкачано с Яндекс.Диска файлов: {res['downloaded_files']}  |  Уже актуальны на ПК: {res['reused_files']}"
            if "downloaded_files" in res
            else ""
        )
        safety_note = (
            f"\n\nСтраховочный бэкап прежнего состояния сохранен:\n{res['safety_backup_path']}"
            if res.get("safety_backup_path")
            else ""
        )
        messagebox.showinfo(
            "Данные обновлены из облака",
            f"Актуальные данные успешно загружены с Яндекс.Диска!\n\n"
            f"Загружено: задач — {res['restored_tasks']}, этапов — {res['restored_subtasks']}, файлов вложений — {res['restored_files']}."
            f"{reused_note}"
            f"{safety_note}",
            parent=self,
        )
        self._cleanup_and_destroy()



def wrap_tree_cell_text(text: str, width_px: int, max_lines: int = 3) -> str:
    """Переносит текст ячейки ttk.Treeview по словам под фактическую ширину колонки."""
    raw = " ".join(str(text or "").split())
    if not raw:
        return "—"
    chars_per_line = max(8, int((max(48, int(width_px)) - 14) / 7.2))
    if len(raw) <= chars_per_line:
        return raw
    wrapped = textwrap.wrap(
        raw,
        width=chars_per_line,
        break_long_words=True,
        break_on_hyphens=True,
    )
    if not wrapped:
        return raw
    if len(wrapped) > max_lines:
        kept = wrapped[:max_lines]
        last = kept[-1].rstrip(" .,;:-")
        if len(last) >= chars_per_line:
            last = last[: max(1, chars_per_line - 1)].rstrip(" .,;:-")
        kept[-1] = last + "…"
        return "\n".join(kept)
    return "\n".join(wrapped)


class TreeviewRowTooltip:
    """Аккуратная всплывающая подсказка с полными реквизитами задачи при наведении на строку таблицы."""

    def __init__(
        self,
        tree: ttk.Treeview,
        get_task_by_iid: Callable[[str], Optional[dict[str, Any]]],
        get_theme: Callable[[], str],
    ) -> None:
        self.tree = tree
        self.get_task_by_iid = get_task_by_iid
        self.get_theme = get_theme
        self._after_id: Optional[str] = None
        self._tip_win: Optional[tk.Toplevel] = None
        self._current_iid: Optional[str] = None
        self._last_xy: tuple[int, int] = (0, 0)

        self.tree.bind("<Motion>", self._on_motion, add="+")
        self.tree.bind("<Leave>", self._on_leave, add="+")
        self.tree.bind("<ButtonPress>", self._on_leave, add="+")
        self.tree.bind("<MouseWheel>", self._on_leave, add="+")
        self.tree.bind("<FocusOut>", self._on_leave, add="+")

    def _on_motion(self, event: tk.Event) -> None:
        iid = self.tree.identify_row(event.y)
        self._last_xy = (event.x_root, event.y_root)
        if not iid:
            self.hide()
            return
        if iid == self._current_iid and self._tip_win is not None:
            return
        self.hide()
        self._current_iid = iid
        self._after_id = self.tree.after(420, lambda r=iid: self._show_for_iid(r))

    def _on_leave(self, _event: Optional[tk.Event] = None) -> None:
        self.hide()

    def hide(self) -> None:
        if self._after_id is not None:
            try:
                self.tree.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None
        self._current_iid = None
        if self._tip_win is not None:
            try:
                if self._tip_win.winfo_exists():
                    self._tip_win.destroy()
            except tk.TclError:
                pass
            self._tip_win = None

    def _show_for_iid(self, iid: str) -> None:
        self._after_id = None
        if not self.tree.winfo_exists() or iid != self._current_iid:
            return
        task = self.get_task_by_iid(iid)
        if not task:
            return

        theme = self.get_theme()
        if theme == "Light":
            bg, fg, muted, border = "#ffffff", "#0f172a", "#475569", "#94a3b8"
        else:
            bg, fg, muted, border = "#1b2230", "#f1f5f9", "#94a3b8", "#3b4c68"

        dl = task.get("deadline_ru") or "не задан"
        if task.get("is_overdue") and task.get("days_left") is not None:
            dl += f" (просрочено {abs(task['days_left'])} дн.)"
        elif task.get("is_burning") and task.get("days_left") is not None:
            dl += " (сегодня)" if task["days_left"] == 0 else f" (осталось {task['days_left']} дн.)"

        lines = [
            f"Задача #{task['id']}: {task['title']}",
            f"Категория: {task['category']}   •   Приоритет: {task['priority']}",
            f"Статус: {task['status']}   •   Дедлайн: {dl}",
        ]
        if task.get("entity_ref"):
            lines.append(f"Контрагент / Дело / Объект: {task['entity_ref']}")
        upd_tip = task.get("updated_at_display") or task.get("updated_at") or "—"
        lines.append(
            f"Изменена: {upd_tip}   •   Создана: {task.get('created_at') or '—'}"
        )
        lines.append(
            f"Этапы: {task.get('subtasks_label', '—')}   •   Файлов: {int(task.get('attachments_count', 0))}"
        )
        linked_ids = task.get("linked_ids") or []
        if linked_ids:
            lines.append("🔗 Связанные дела: " + ", ".join(f"#{lid}" for lid in linked_ids))

        win = tk.Toplevel(self.tree)
        win.wm_overrideredirect(True)
        try:
            win.wm_attributes("-topmost", True)
        except tk.TclError:
            pass

        frame = tk.Frame(win, bg=bg, highlightbackground=border, highlightthickness=1, padx=10, pady=8)
        frame.pack(fill="both", expand=True)

        tk.Label(
            frame,
            text=lines[0],
            bg=bg,
            fg=fg,
            font=("Segoe UI", 10, "bold"),
            justify="left",
            anchor="w",
            wraplength=460,
        ).pack(anchor="w", pady=(0, 4))

        tk.Label(
            frame,
            text="\n".join(lines[1:]),
            bg=bg,
            fg=muted,
            font=("Segoe UI", 9),
            justify="left",
            anchor="w",
            wraplength=460,
        ).pack(anchor="w")

        win.update_idletasks()
        tw = win.winfo_reqwidth()
        th = win.winfo_reqheight()
        geom = _format_tooltip_geometry(win, self._last_xy[0], self._last_xy[1], tw, th, dx=16, dy=20)
        win.wm_geometry(geom)
        self._tip_win = win


# =============================================================================
# Глобальный поиск по всему содержимому (Ctrl+K) — v3.9
# =============================================================================

class GlobalSearchDialog(ctk.CTkToplevel):
    """Быстрый глобальный поиск по карточкам, этапам, комментариям, журналу и именам файлов."""

    def __init__(self, parent: "LegalPlannerApp") -> None:
        super().__init__(parent)
        self.parent_app = parent
        self._after_id: Optional[str] = None

        self.title("Глобальный поиск по всему планеру (Ctrl+K)")
        self.geometry("760x560")
        self.minsize(640, 440)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)
        self.bind("<Control-KeyPress>", self._on_ctrl_keypress)
        self.bind("<Escape>", self._on_escape)

        self._build_ui()
        self.update_idletasks()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        self.geometry(f"760x560+{max(20, px + (pw - 760) // 2)}+{max(20, py + (ph - 560) // 2)}")
        self.after(25, lambda: _safe_focus_dialog(self, self.entry_q))

    def _build_ui(self) -> None:
        palette = self.parent_app._get_palette()
        self.configure(fg_color=palette["app_bg"])
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(
            self, corner_radius=10, border_width=1,
            fg_color=palette["surface_bg"], border_color=palette["surface_border"]
        )
        top.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 8))
        top.grid_columnconfigure(0, weight=1)

        q_row = ctk.CTkFrame(top, fg_color="transparent")
        q_row.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 4))
        q_row.grid_columnconfigure(0, weight=1)

        self.var_q = tk.StringVar()
        self.entry_q = ctk.CTkEntry(
            q_row,
            textvariable=self.var_q,
            height=36,
            font=ctk.CTkFont(size=13),
            fg_color=INPUT_BG,
            border_color=("#2563eb", "#60a5fa"),
            placeholder_text="🔎 Введите слово, номер дела, текст из журнала хода работы или имя файла...",
        )
        self.entry_q.grid(row=0, column=0, sticky="ew")
        self.parent_app._bind_context_menu(self.entry_q)

        self.btn_clear_q = ctk.CTkButton(
            q_row,
            text="✕",
            width=34,
            height=36,
            corner_radius=8,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#ffffff", "#172132"),
            border_color=("#b2c3d9", "#2f3f59"),
            hover_color=("#fee2e2", "#3b1720"),
            text_color=("#64748b", "#94a3b8"),
            text_color_disabled=("#cbd5e1", "#334155"),
            state="disabled",
            command=self._clear_query,
        )
        self.btn_clear_q.grid(row=0, column=1, padx=(5, 0))
        attach_tooltip(self.btn_clear_q, "Очистить строку глобального поиска (Esc)")
        self.var_q.trace_add("write", self._schedule_search)

        self.lbl_count = ctk.CTkLabel(
            top,
            text="Поиск охватывает: Карточки • Этапы и комментарии • Весь журнал хода работы • Имена вложений",
            font=ctk.CTkFont(size=11),
            text_color=palette["muted_text"],
            anchor="w",
        )
        self.lbl_count.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))

        self.scroll_res = SmoothScrollableFrame(
            self, corner_radius=10, border_width=1,
            fg_color=palette["scroll_bg"], border_color=palette["surface_border"]
        )
        self.scroll_res.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
        self.scroll_res.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            self, text="Закрыть (Esc)", width=116, height=30,
            fg_color=("#cbd5e1", "#3b4252"), hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"), command=self.destroy
        ).grid(row=2, column=0, sticky="e", padx=12, pady=(0, 10))

    def _on_ctrl_keypress(self, event: tk.Event) -> Optional[str]:
        if event.state & 0x20000:
            return None
        widget = self.focus_get()
        if not isinstance(widget, (tk.Entry, tk.Text)):
            return None
        keycode = event.keycode
        keysym_lower = (event.keysym or "").lower()
        if keycode == 65:
            self.parent_app._select_all_in_widget(widget)
            return "break"
        if keysym_lower in ("c", "v", "x"):
            return None
        if keycode == 67:
            widget.event_generate("<<Copy>>")
            return "break"
        if keycode == 86:
            widget.event_generate("<<Paste>>")
            return "break"
        if keycode == 88:
            widget.event_generate("<<Cut>>")
            return "break"
        return None

    def _on_escape(self, _event: Optional[tk.Event] = None) -> None:
        if self.var_q.get():
            self._clear_query()
        else:
            self.destroy()

    def _clear_query(self) -> None:
        if self.var_q.get():
            self.var_q.set("")
        if hasattr(self, "entry_q") and self.entry_q.winfo_exists():
            self.entry_q.focus_set()

    def _schedule_search(self, *_args: Any) -> None:
        has_q = bool(self.var_q.get())
        if hasattr(self, "btn_clear_q") and self.btn_clear_q.winfo_exists():
            if has_q:
                self.btn_clear_q.configure(
                    state="normal",
                    text_color=("#b91c1c", "#fda4af"),
                    border_color=("#e6a8b5", "#7f293b"),
                )
            else:
                self.btn_clear_q.configure(
                    state="disabled",
                    text_color=("#64748b", "#94a3b8"),
                    border_color=("#b2c3d9", "#2f3f59"),
                )
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except tk.TclError:
                pass
        self._after_id = self.after(140, self._run_search)

    def _run_search(self) -> None:
        self._after_id = None
        if not self.winfo_exists():
            return
        for ch in self.scroll_res.winfo_children():
            ch.destroy()

        palette = self.parent_app._get_palette()
        is_dark = self.parent_app.appearance_mode == "Dark"
        q = self.var_q.get().strip()
        if not q:
            self.lbl_count.configure(
                text="Поиск охватывает: Карточки • Этапы и комментарии • Весь журнал хода работы • Имена вложений"
            )
            return

        hits = self.parent_app.db.global_search(q, limit=80)
        self.lbl_count.configure(text=f"Найдено совпадений: {len(hits)}")
        if not hits:
            ctk.CTkLabel(
                self.scroll_res, text=f"По запросу «{q}» ничего не найдено.",
                text_color=palette["muted_text"]
            ).grid(row=0, column=0, pady=36)
            return

        kind_colors = {
            "card":    (("#e8f1fc", "#1e40af"), ("#172438", "#93c5fd")),
            "subtask": (("#e7f5ed", "#15803d"), ("#162923", "#86efac")),
            "log":     (("#f1ebfa", "#5b21b6"), ("#241d36", "#d8b4fe")),
            "doc":     (("#fbf3e4", "#b45309"), ("#2a2216", "#fbbf24")),
        }

        for idx, hit in enumerate(hits):
            pair = kind_colors.get(hit["kind"], kind_colors["card"])
            k_bg, k_fg = pair[1] if is_dark else pair[0]
            box = ctk.CTkFrame(
                self.scroll_res, corner_radius=8, border_width=1,
                fg_color=palette["item_bg"], border_color=palette["item_border"], cursor="hand2"
            )
            box.grid(row=idx, column=0, sticky="ew", padx=2, pady=(0, 5))
            box.grid_columnconfigure(1, weight=1)

            badge = ctk.CTkLabel(
                box, text=f" {hit['kind_label']} ", font=ctk.CTkFont(size=10, weight="bold"),
                fg_color=k_bg, text_color=k_fg, corner_radius=5, height=20
            )
            badge.grid(row=0, column=0, sticky="w", padx=(8, 6), pady=(7, 1))

            l1 = ctk.CTkLabel(
                box, text=f"#{hit['task_id']}  •  {hit['task_title']}  ({hit['status']})",
                font=ctk.CTkFont(size=12, weight="bold"), fg_color=palette["item_bg"],
                text_color=palette["label_fg"], anchor="w", justify="left", wraplength=570
            )
            l1.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=(7, 1))

            l2 = ctk.CTkLabel(
                box, text=hit["snippet"], font=ctk.CTkFont(size=11),
                fg_color=palette["item_bg"], text_color=palette["muted_text"],
                anchor="w", justify="left", wraplength=670
            )
            l2.grid(row=1, column=0, columnspan=2, sticky="ew", padx=8, pady=(0, 7))

            for w in (box, badge, l1, l2):
                w.bind("<Button-1>", lambda _e, tid=hit["task_id"], tab=hit["target_tab"]: self._jump(tid, tab))

        self.scroll_res.sync_layout(reset_scroll=True)

    def _jump(self, task_id: int, target_tab: str) -> None:
        self.destroy()
        self.parent_app._navigate_to_task(task_id, target_tab=target_tab)


# =============================================================================
# «Корзина» — мягкое удаление задач на 30 дней с восстановлением в 1 клик (v3.9)
# =============================================================================

class TrashDialog(ctk.CTkToplevel):
    """Окно просмотра, восстановления и окончательного удаления задач из корзины."""

    def __init__(self, parent: "LegalPlannerApp") -> None:
        super().__init__(parent)
        self.parent_app = parent

        self.title("Корзина — Удалённые задачи (хранение 30 дней)")
        self.geometry("760x540")
        self.minsize(640, 440)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)
        self.bind("<Escape>", lambda _e: self.destroy())

        self._build_ui()
        self._render_trash()
        self.update_idletasks()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        self.geometry(f"760x540+{max(20, px + (pw - 760) // 2)}+{max(20, py + (ph - 540) // 2)}")
        self.after(25, lambda: _safe_focus_dialog(self))

    def _build_ui(self) -> None:
        palette = self.parent_app._get_palette()
        self.configure(fg_color=palette["app_bg"])
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(
            self, corner_radius=10, border_width=1,
            fg_color=palette["surface_bg"], border_color=palette["surface_border"]
        )
        head.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 8))
        head.grid_columnconfigure(0, weight=1)

        self.lbl_title = ctk.CTkLabel(
            head, text="  Корзина удалённых задач", image=get_ui_icon("trash", "red", 18), compound="left",
            font=ctk.CTkFont(size=15, weight="bold"), anchor="w"
        )
        self.lbl_title.grid(row=0, column=0, sticky="w", padx=12, pady=(8, 2))

        ctk.CTkLabel(
            head,
            text="Удалённые задачи хранятся 30 дней вместе со всеми этапами, журналом и файлами вложений.",
            font=ctk.CTkFont(size=11), text_color=palette["muted_text"], anchor="w"
        ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 8))

        self.btn_empty = ctk.CTkButton(
            head, text="Очистить корзину", image=get_ui_icon("broom", "white", 14), compound="left", width=156, height=30,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#dc2626", "#b91c1c"), hover_color=("#b91c1c", "#991b1b"),
            text_color="#ffffff", command=self._empty_all
        )
        self.btn_empty.grid(row=0, column=1, rowspan=2, sticky="e", padx=12)

        self.scroll_trash = SmoothScrollableFrame(
            self, corner_radius=10, border_width=1,
            fg_color=palette["scroll_bg"], border_color=palette["surface_border"]
        )
        self.scroll_trash.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
        self.scroll_trash.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            self, text="Закрыть", width=104, height=30,
            fg_color=("#cbd5e1", "#3b4252"), hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"), command=self.destroy
        ).grid(row=2, column=0, sticky="e", padx=12, pady=(0, 10))

    def _render_trash(self) -> None:
        for ch in self.scroll_trash.winfo_children():
            ch.destroy()
        items = self.parent_app.db.get_trash_tasks()
        palette = self.parent_app._get_palette()
        self.lbl_title.configure(text=f"  Корзина удалённых задач ({len(items)})")
        self.btn_empty.configure(state="normal" if items else "disabled")

        if not items:
            ctk.CTkLabel(
                self.scroll_trash, text="Корзина пуста.",
                font=ctk.CTkFont(size=13), text_color=palette["muted_text"]
            ).grid(row=0, column=0, pady=42)
            return

        for idx, it in enumerate(items):
            tid = int(it["id"])
            box = ctk.CTkFrame(
                self.scroll_trash, corner_radius=8, border_width=1,
                fg_color=palette["item_bg"], border_color=palette["item_border"]
            )
            box.grid(row=idx, column=0, sticky="ew", padx=2, pady=(0, 6))
            box.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                box, text=f"#{tid}  •  {it['title']}", font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=palette["item_bg"], text_color=palette["label_fg"], anchor="w", justify="left", wraplength=460
            ).grid(row=0, column=0, sticky="ew", padx=10, pady=(7, 1))

            meta_line = (
                f"Удалена: {it['deleted_at_ru']}  •  Автоочистка через: {it['days_until_purge']} дн.  •  "
                f"Этапов: {it['subtasks_total']}, файлов: {it['attachments_count']}"
            )
            ctk.CTkLabel(
                box, text=meta_line, font=ctk.CTkFont(size=10),
                fg_color=palette["item_bg"], text_color=palette["muted_text"], anchor="w"
            ).grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 7))

            act = ctk.CTkFrame(box, fg_color=palette["item_bg"])
            act.grid(row=0, column=1, rowspan=2, sticky="e", padx=8)

            ctk.CTkButton(
                act, text="Восстановить", image=get_ui_icon("restore", "white", 13), compound="left", width=124, height=28,
                font=ctk.CTkFont(size=11, weight="bold"),
                fg_color=("#1e824c", "#1b5e3c"), hover_color=("#166c3e", "#22744a"),
                command=lambda i=tid: self._restore(i)
            ).pack(side="left", padx=(0, 5))

            ctk.CTkButton(
                act, text="Навсегда", image=get_ui_icon("trash", "red", 13), compound="left", width=96, height=28,
                font=ctk.CTkFont(size=11, weight="bold"),
                fg_color=("#fcecef", "#361720"), hover_color=("#f9d4dc", "#4a1e2b"),
                border_width=1, border_color=("#e6a8b5", "#7f293b"),
                text_color=("#b91c1c", "#fda4af"), command=lambda i=tid, t=it["title"]: self._purge_one(i, t)
            ).pack(side="left")

        self.scroll_trash.sync_layout(reset_scroll=True)

    def _restore(self, task_id: int) -> None:
        if self.parent_app.db.restore_task_from_trash(task_id):
            self._render_trash()
            self.parent_app._refresh_all(keep_selection_id=task_id, keep_scroll=False)
            self.parent_app._navigate_to_task(task_id, target_tab=self.parent_app.TAB_CARD)
            self.parent_app._set_status(f"Задача #{task_id} восстановлена из корзины.")

    def _purge_one(self, task_id: int, title: str) -> None:
        if not messagebox.askyesno(
            "Безвозвратное удаление",
            f"Удалить задачу #{task_id} «{title}» и все её вложения навсегда?",
            icon="warning", parent=self,
        ):
            return
        self.parent_app.db.delete_task(task_id, permanent=True)
        self._render_trash()
        self.parent_app._refresh_trash_badge()
        self.parent_app._set_status(f"Задача #{task_id} удалена безвозвратно.")

    def _empty_all(self) -> None:
        if not messagebox.askyesno(
            "Очистить корзину",
            "Безвозвратно удалить ВСЕ задачи и файлы вложений, находящиеся в корзине?",
            icon="warning", parent=self,
        ):
            return
        cnt = self.parent_app.db.empty_trash()
        self._render_trash()
        self.parent_app._refresh_trash_badge()
        self.parent_app._set_status(f"Корзина очищена (удалено задач: {cnt}).")


# =============================================================================
# Защита входа PIN / паролем (для переноса на USB-флешке) — v3.9
# =============================================================================

class PinUnlockDialog(ctk.CTkToplevel):
    """Модальное окно разблокировки программы по PIN-коду или паролю."""

    def __init__(self, parent: "LegalPlannerApp") -> None:
        super().__init__(parent)
        self.parent_app = parent
        self.unlocked: bool = False

        self.title(f"Юридический планер v{APP_VERSION} — Вход защищён")
        self.geometry("420x255")
        self.resizable(False, False)
        apply_window_icon(self)
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.bind("<Escape>", lambda _e: self._cancel())
        _bind_dialog_ru_hotkeys(self)

        box = ctk.CTkFrame(self, corner_radius=12)
        box.pack(fill="both", expand=True, padx=14, pady=14)
        box.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            box, text="  Вход в Юридический планер", image=get_ui_icon("lock", "violet", 20), compound="left",
            font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=0, column=0, pady=(14, 4), padx=14)

        hint = parent.db.get_app_lock_hint()
        sub_txt = f"Подсказка: {hint}" if hint else "Введите установленный PIN-код или пароль:"
        ctk.CTkLabel(
            box, text=sub_txt, font=ctk.CTkFont(size=12), text_color=("#475569", "#94a3b8")
        ).grid(row=1, column=0, pady=(0, 10), padx=14)

        self.entry_pin = ctk.CTkEntry(
            box, height=36, show="•", justify="center", font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=INPUT_BG, border_color=INPUT_BORDER
        )
        self.entry_pin.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 6))
        self.entry_pin.bind("<Return>", lambda _e: self._try_unlock())

        self.lbl_err = ctk.CTkLabel(
            box, text="", font=ctk.CTkFont(size=11, weight="bold"), text_color=("#dc2626", "#f87171")
        )
        self.lbl_err.grid(row=3, column=0, pady=(0, 6))

        btns = ctk.CTkFrame(box, fg_color="transparent")
        btns.grid(row=4, column=0, sticky="ew", padx=24, pady=(0, 12))
        btns.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            btns, text="Войти", image=get_ui_icon("unlock", "white", 15), compound="left",
            height=34, font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#2563eb", "#1d4ed8"), hover_color=("#1d4ed8", "#1e40af"),
            command=self._try_unlock
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            btns, text="Выход", image=get_ui_icon("close", "slate", 14), compound="left", width=98, height=34,
            fg_color=("#cbd5e1", "#3b4252"), hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"), command=self._cancel
        ).grid(row=0, column=1)

        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"420x255+{(sw - 420) // 2}+{(sh - 255) // 2}")
        self.grab_set()
        self.after(30, lambda: _safe_focus_dialog(self, self.entry_pin))

    def _try_unlock(self) -> None:
        val = self.entry_pin.get().strip()
        if self.parent_app.db.verify_app_lock(val):
            self.unlocked = True
            self.destroy()
        else:
            self.lbl_err.configure(text="Неверный PIN-код или пароль. Попробуйте снова.")
            self.entry_pin.delete(0, "end")
            self.entry_pin.focus_set()

    def _cancel(self) -> None:
        self.unlocked = False
        self.destroy()


class AppLockSettingsDialog(ctk.CTkToplevel):
    """
    Настройка защиты входа PIN-кодом / паролем (для USB-флешки и ПК):
      - Переключатель 1-клик «Запрашивать PIN / пароль при входе в программу» (вкл/выкл свободного входа);
      - Полное удаление сохранённого PIN-кода (свободный вход без установленного PIN);
      - Установка нового или смена действующего PIN-кода / пароля и подсказки.
    """

    def __init__(
        self,
        parent: "LegalPlannerApp",
        owner: Optional[tk.Misc] = None,
        on_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        self._owner = owner if owner is not None else parent
        super().__init__(self._owner)
        self.parent_app = parent
        self.on_changed = on_changed
        self._show_secret: bool = False
        self._syncing_switch: bool = False

        self.title("Защита входа PIN-кодом / паролем")
        self.minsize(500, 440)
        self.resizable(False, False)
        self.transient(self._owner)
        self.grab_set()
        apply_window_icon(self)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.bind("<Escape>", lambda _e: self._close())
        self.bind("<Control-KeyPress>", self._on_ctrl_keypress)

        self._build_ui()
        self._refresh_state()

        self.update_idletasks()
        w = max(520, self.winfo_reqwidth() + 12)
        h = max(480, self.winfo_reqheight() + 14)
        px, py = self._owner.winfo_rootx(), self._owner.winfo_rooty()
        pw, ph = self._owner.winfo_width(), self._owner.winfo_height()
        x = max(20, px + (pw - w) // 2)
        y = max(20, py + (ph - h) // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.after(25, lambda: _safe_focus_dialog(self))

    def _on_ctrl_keypress(self, event: tk.Event) -> Optional[str]:
        if event.state & 0x20000:
            return None
        widget = self.focus_get()
        if not isinstance(widget, (tk.Entry, tk.Text)):
            return None
        keycode = event.keycode
        keysym_lower = (event.keysym or "").lower()
        if keycode == 65:
            self.parent_app._select_all_in_widget(widget)
            return "break"
        if keysym_lower in ("c", "v", "x"):
            return None
        if keycode == 67:
            widget.event_generate("<<Copy>>")
            return "break"
        if keycode == 86:
            widget.event_generate("<<Paste>>")
            return "break"
        if keycode == 88:
            widget.event_generate("<<Cut>>")
            return "break"
        return None

    def _notify_changed(self) -> None:
        if self.on_changed is not None:
            try:
                self.on_changed()
            except Exception:
                pass

    def _close(self) -> None:
        owner = self._owner
        self.destroy()
        if owner is not None and owner is not self.parent_app and owner.winfo_exists():
            try:
                owner.grab_set()
                owner.focus_force()
            except tk.TclError:
                pass

    def _build_ui(self) -> None:
        palette = self.parent_app._get_palette()
        self.configure(fg_color=palette["app_bg"])

        box = ctk.CTkFrame(
            self,
            corner_radius=12,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        box.pack(fill="both", expand=True, padx=12, pady=12)
        box.grid_columnconfigure(0, weight=1)

        # Заголовок
        ctk.CTkLabel(
            box,
            text="  Защита запуска (PIN-код / пароль)",
            image=get_ui_icon("lock", "violet", 18),
            compound="left",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 6))

        # Карточка режима входа (включение / отключение запроса PIN + свободный вход)
        self.mode_card = ctk.CTkFrame(
            box,
            corner_radius=10,
            border_width=1,
            fg_color=palette["scroll_bg"],
            border_color=palette["surface_border"],
        )
        self.mode_card.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 10))
        self.mode_card.grid_columnconfigure(0, weight=1)

        self.lbl_status = ctk.CTkLabel(
            self.mode_card,
            text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
            justify="left",
            wraplength=455,
        )
        self.lbl_status.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 6))

        self.var_lock_enabled = tk.BooleanVar(value=self.parent_app.db.is_app_lock_enabled())
        self.sw_lock_enabled = ctk.CTkSwitch(
            self.mode_card,
            text="Запрашивать PIN-код / пароль при входе в программу",
            variable=self.var_lock_enabled,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=palette["label_fg"],
            progress_color=("#6d48c7", "#7c3aed"),
            button_color=("#ffffff", "#f8fafc"),
            button_hover_color=("#e2e8f0", "#cbd5e1"),
            command=self._on_toggle_lock_switch,
        )
        self.sw_lock_enabled.grid(row=1, column=0, sticky="w", padx=12, pady=(2, 4))

        self.lbl_switch_note = ctk.CTkLabel(
            self.mode_card,
            text="Выключите переключатель, чтобы программа открывалась сразу без ввода PIN-кода.",
            font=ctk.CTkFont(size=11),
            text_color=palette["muted_text"],
            anchor="w",
            justify="left",
            wraplength=455,
        )
        self.lbl_switch_note.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 8))

        self.btn_clear_pin = ctk.CTkButton(
            self.mode_card,
            text="Отключить и удалить PIN (свободный вход без PIN)",
            image=get_ui_icon("unlock", "red", 15),
            compound="left",
            height=32,
            corner_radius=8,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#fcecef", "#361720"),
            hover_color=("#f9d4dc", "#4a1e2b"),
            border_width=1,
            border_color=("#e6a8b5", "#7f293b"),
            text_color=("#b91c1c", "#fda4af"),
            command=self._clear_pin_completely,
        )
        self.btn_clear_pin.grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 10))

        # Карточка установки / смены PIN-кода
        form_card = ctk.CTkFrame(
            box,
            corner_radius=10,
            border_width=1,
            fg_color=palette["scroll_bg"],
            border_color=palette["surface_border"],
        )
        form_card.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 10))
        form_card.grid_columnconfigure(0, weight=1)

        form_head = ctk.CTkFrame(form_card, fg_color="transparent")
        form_head.grid(row=0, column=0, sticky="ew", padx=12, pady=(9, 4))
        form_head.grid_columnconfigure(0, weight=1)

        self.lbl_form_title = ctk.CTkLabel(
            form_head,
            text="Установка / смена PIN-кода или пароля",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        )
        self.lbl_form_title.grid(row=0, column=0, sticky="w")

        self.btn_toggle_show = ctk.CTkButton(
            form_head,
            text="Показать",
            image=get_ui_icon("eye", "slate", 13),
            compound="left",
            width=96,
            height=24,
            corner_radius=6,
            font=ctk.CTkFont(size=11),
            fg_color=("#e2e8f0", "#263247"),
            hover_color=("#cbd5e1", "#334155"),
            text_color=("#0f172a", "#e2e8f0"),
            command=self._toggle_show_secret,
        )
        self.btn_toggle_show.grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            form_card,
            text="Новый PIN / пароль (от 4 символов):",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=palette["muted_text"],
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=12)

        self.entry_new1 = ctk.CTkEntry(
            form_card, height=30, show="•", fg_color=INPUT_BG, border_color=INPUT_BORDER
        )
        self.entry_new1.grid(row=2, column=0, sticky="ew", padx=12, pady=(2, 6))
        self.parent_app._bind_context_menu(self.entry_new1)

        ctk.CTkLabel(
            form_card,
            text="Повторите PIN / пароль:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=palette["muted_text"],
            anchor="w",
        ).grid(row=3, column=0, sticky="ew", padx=12)

        self.entry_new2 = ctk.CTkEntry(
            form_card, height=30, show="•", fg_color=INPUT_BG, border_color=INPUT_BORDER
        )
        self.entry_new2.grid(row=4, column=0, sticky="ew", padx=12, pady=(2, 6))
        self.parent_app._bind_context_menu(self.entry_new2)

        ctk.CTkLabel(
            form_card,
            text="Подсказка (необязательно):",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=palette["muted_text"],
            anchor="w",
        ).grid(row=5, column=0, sticky="ew", padx=12)

        self.entry_hint = ctk.CTkEntry(
            form_card,
            height=30,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            placeholder_text="Например: рабочий PIN для флешки",
        )
        cur_hint = self.parent_app.db.get_app_lock_hint()
        if cur_hint:
            self.entry_hint.insert(0, cur_hint)
        self.entry_hint.grid(row=6, column=0, sticky="ew", padx=12, pady=(2, 10))
        self.parent_app._bind_context_menu(self.entry_hint)

        for ent in (self.entry_new1, self.entry_new2, self.entry_hint):
            ent.bind("<Return>", lambda _e: self._save_lock())

        # Нижняя панель кнопок (всегда видна)
        btns = ctk.CTkFrame(box, fg_color="transparent")
        btns.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 12))
        btns.grid_columnconfigure(0, weight=1)

        self.btn_save = ctk.CTkButton(
            btns,
            text="Сохранить PIN и включить защиту",
            image=get_ui_icon("lock", "white", 15),
            compound="left",
            height=36,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#1e40af"),
            text_color="#ffffff",
            command=self._save_lock,
        )
        self.btn_save.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        ctk.CTkButton(
            btns,
            text="Закрыть",
            width=100,
            height=36,
            fg_color=("#cbd5e1", "#3b4252"),
            hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=self._close,
        ).grid(row=0, column=1)

    def _toggle_show_secret(self) -> None:
        self._show_secret = not self._show_secret
        ch = "" if self._show_secret else "•"
        self.entry_new1.configure(show=ch)
        self.entry_new2.configure(show=ch)
        self.btn_toggle_show.configure(text="Скрыть" if self._show_secret else "Показать")

    def _refresh_state(self) -> None:
        db = self.parent_app.db
        is_on = db.is_app_lock_enabled()
        has_secret = db.has_app_lock_secret()

        self._syncing_switch = True
        try:
            self.var_lock_enabled.set(is_on)
        finally:
            self._syncing_switch = False

        if is_on:
            self.lbl_status.configure(
                text="Статус: 🔒 ЗАЩИТА ВКЛЮЧЕНА — при запуске запрашивается PIN / пароль",
                text_color=("#6d28d9", "#c4b5fd"),
            )
            self.lbl_switch_note.configure(
                text="Переведите переключатель влево для свободного входа без PIN (или удалите PIN кнопкой ниже)."
            )
            self.lbl_form_title.configure(text="Сменить действующий PIN-код / пароль")
            self.btn_save.configure(text="Сохранить новый PIN / пароль")
            self.btn_clear_pin.configure(
                state="normal",
                text="Отключить и удалить PIN (свободный вход без PIN)",
            )
        elif has_secret:
            self.lbl_status.configure(
                text="Статус: 🔓 СВОБОДНЫЙ ВХОД — ввод PIN отключён (сохранённый PIN в базе есть)",
                text_color=("#15803d", "#4ade80"),
            )
            self.lbl_switch_note.configure(
                text="Программа открывается сразу без PIN-кода. Можно снова включить защиту переключателем выше или удалить PIN полностью."
            )
            self.lbl_form_title.configure(text="Задать другой PIN-код / пароль")
            self.btn_save.configure(text="Сохранить новый PIN и включить защиту")
            self.btn_clear_pin.configure(
                state="normal",
                text="Удалить сохранённый PIN из базы полностью",
            )
        else:
            self.lbl_status.configure(
                text="Статус: 🔓 СВОБОДНЫЙ ВХОД — PIN-код не установлен, вход без пароля",
                text_color=("#15803d", "#4ade80"),
            )
            self.lbl_switch_note.configure(
                text="Программа открывается свободно без ввода PIN-кода. Чтобы включить защиту, задайте PIN ниже."
            )
            self.lbl_form_title.configure(text="Установить PIN-код / пароль (необязательно)")
            self.btn_save.configure(text="Сохранить PIN и включить защиту")
            self.btn_clear_pin.configure(
                state="disabled",
                text="PIN-код не установлен (включён свободный вход)",
            )

    def _on_toggle_lock_switch(self) -> None:
        if self._syncing_switch:
            return
        db = self.parent_app.db
        want_on = bool(self.var_lock_enabled.get())
        if not want_on:
            db.set_app_lock_enabled(False)
            self._refresh_state()
            self._notify_changed()
            self.parent_app._set_status("Ввод PIN-кода отключён: включён свободный вход в программу без PIN.")
            return

        if db.has_app_lock_secret():
            db.set_app_lock_enabled(True)
            self._refresh_state()
            self._notify_changed()
            self.parent_app._set_status("Защита входа по сохранённому PIN-коду снова включена.")
        else:
            self._syncing_switch = True
            try:
                self.var_lock_enabled.set(False)
            finally:
                self._syncing_switch = False
            self.lbl_switch_note.configure(
                text="PIN-код ещё не задан: введите новый PIN (от 4 символов) ниже и нажмите «Сохранить PIN и включить защиту».",
                text_color=("#b45309", "#fbbf24"),
            )
            self.entry_new1.focus_set()

    def _save_lock(self) -> None:
        p1 = self.entry_new1.get().strip()
        p2 = self.entry_new2.get().strip()
        if not p1 and not p2:
            if self.parent_app.db.has_app_lock_secret():
                self.parent_app.db.set_setting("app_lock_hint", self.entry_hint.get().strip())
                self.parent_app._set_status("Подсказка для PIN-кода обновлена.")
                messagebox.showinfo("Сохранено", "Подсказка для PIN-кода обновлена.", parent=self)
                return
            messagebox.showwarning(
                "Введите PIN / пароль",
                "Укажите новый PIN-код или пароль (от 4 символов), чтобы включить защиту входа.\n"
                "Для свободного входа без PIN оставьте переключатель выключенным.",
                parent=self,
            )
            self.entry_new1.focus_set()
            return
        if p1 != p2:
            messagebox.showwarning("Несовпадение", "Введённые PIN-коды / пароли не совпадают.", parent=self)
            return
        try:
            self.parent_app.db.set_app_lock(p1, hint=self.entry_hint.get().strip(), enable=True)
            self.entry_new1.delete(0, "end")
            self.entry_new2.delete(0, "end")
            self._refresh_state()
            self._notify_changed()
            self.parent_app._set_status("Защита входа PIN-кодом / паролем включена (PBKDF2-SHA256).")
            messagebox.showinfo(
                "Защита сохранена",
                "Вход по PIN-коду / паролю активирован.\n"
                "При следующем запуске программа запросит его перед открытием базы.\n\n"
                "Вы в любой момент можете отключить запрос PIN или удалить его в этом окне.",
                parent=self,
            )
        except ValueError as exc:
            messagebox.showwarning("Проверка", str(exc), parent=self)

    def _clear_pin_completely(self) -> None:
        if not self.parent_app.db.has_app_lock_secret() and not self.parent_app.db.is_app_lock_enabled():
            return
        if not messagebox.askyesno(
            "Включить свободный вход без PIN",
            "Отключить запрос PIN-кода и полностью удалить установленный PIN / пароль из базы?\n\n"
            "После этого программа будет открываться сразу — без запроса PIN-кода.",
            parent=self,
        ):
            return
        self.parent_app.db.clear_app_lock()
        self.entry_new1.delete(0, "end")
        self.entry_new2.delete(0, "end")
        self.entry_hint.delete(0, "end")
        self._refresh_state()
        self._notify_changed()
        self.parent_app._set_status("PIN-код удалён. Включён свободный вход в программу без PIN-кода.")
        messagebox.showinfo(
            "Свободный вход включён",
            "PIN-код удалён. При следующем запуске программа откроется сразу без запроса пароля.",
            parent=self,
        )


# =============================================================================
# Нативный Drag & Drop файлов из Проводника Windows (без внешних библиотек) — v3.8
# =============================================================================

def _install_win32_file_drop(
    window: tk.Misc,
    on_drop_files: Callable[[list[str]], None],
) -> Optional[Any]:
    """
    Включает приём перетаскиваемых файлов из Проводника Windows (WM_DROPFILES)
    через чистый ctypes (64-bit safe). Возвращает ссылку на callback для сохранения от GC.
    """
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        hwnd = int(window.winfo_id())
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        shell32 = ctypes.WinDLL("shell32", use_last_error=True)

        user32.GetParent.argtypes = [ctypes.c_void_p]
        user32.GetParent.restype = ctypes.c_void_p
        parent_hwnd = user32.GetParent(ctypes.c_void_p(hwnd))
        target_hwnd = int(parent_hwnd) if parent_hwnd else hwnd

        shell32.DragAcceptFiles.argtypes = [ctypes.c_void_p, wintypes.BOOL]
        shell32.DragAcceptFiles.restype = None
        shell32.DragAcceptFiles(ctypes.c_void_p(target_hwnd), True)
        shell32.DragQueryFileW.argtypes = [ctypes.c_void_p, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT]
        shell32.DragQueryFileW.restype = wintypes.UINT
        shell32.DragFinish.argtypes = [ctypes.c_void_p]
        shell32.DragFinish.restype = None

        GWL_WNDPROC = -4
        WM_DROPFILES = 0x0233
        LRESULT = ctypes.c_ssize_t
        WPARAM = ctypes.c_size_t
        LPARAM = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_void_p, wintypes.UINT, WPARAM, LPARAM)

        is_64 = ctypes.sizeof(ctypes.c_void_p) == 8
        set_wnd_proc = user32.SetWindowLongPtrW if is_64 else user32.SetWindowLongW
        set_wnd_proc.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
        set_wnd_proc.restype = ctypes.c_void_p

        user32.CallWindowProcW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT, WPARAM, LPARAM]
        user32.CallWindowProcW.restype = LRESULT

        prev_proc_holder: list[Any] = [None]

        def _wnd_proc(h_wnd: Any, msg: int, wparam: int, lparam: int) -> int:
            if msg == WM_DROPFILES:
                hdrop = ctypes.c_void_p(wparam)
                paths: list[str] = []
                try:
                    count = shell32.DragQueryFileW(hdrop, 0xFFFFFFFF, None, 0)
                    for i in range(count):
                        length = shell32.DragQueryFileW(hdrop, i, None, 0)
                        if length > 0:
                            buf = ctypes.create_unicode_buffer(length + 2)
                            shell32.DragQueryFileW(hdrop, i, buf, length + 2)
                            if buf.value and os.path.isfile(buf.value):
                                paths.append(buf.value)
                finally:
                    shell32.DragFinish(hdrop)
                if paths:
                    window.after(10, lambda p=paths: on_drop_files(p))
                return 0
            return user32.CallWindowProcW(prev_proc_holder[0], h_wnd, msg, wparam, lparam)

        cb = WNDPROC(_wnd_proc)
        prev = set_wnd_proc(ctypes.c_void_p(target_hwnd), GWL_WNDPROC, ctypes.cast(cb, ctypes.c_void_p))
        prev_proc_holder[0] = prev
        return cb
    except Exception:
        return None


# =============================================================================
# Библиотека шаблонов дел и чек-листов (v3.8)
# =============================================================================

class TemplatesDialog(ctk.CTkToplevel):
    """
    Полноценная библиотека и редактор шаблонов юридических дел и чек-листов (v4.1):
      - Поиск и фильтрация шаблонов по категориям;
      - Создание с нуля, редактирование, копирование и удаление любых шаблонов;
      - Сохранение текущей задачи как шаблона (с этапами, комментариями и сроками);
      - Редактор форматированного описания/правовой позиции (RichTextToolbar);
      - Интерактивный конструктор этапов: добавление, правка, ▲/▼ перестановка, удаление,
        относительные сроки (+N раб. дн. РФ / кал. дн.) и комментарии к этапам;
      - Срок дела по умолчанию (+N р.д. / кал. дн.) с авторасчётом по календарю РФ (ст. 112 ТК РФ);
      - Создание новой задачи по шаблону ИЛИ добавление чек-листа шаблона в текущую открытую задачу;
      - Экспорт и импорт библиотеки шаблонов в .json и восстановление базовых шаблонов.
    """

    MODE_USE: str = "Создать дело"
    MODE_EDIT: str = "Редактор шаблона"

    def __init__(self, parent: "LegalPlannerApp") -> None:
        super().__init__(parent)
        self.parent_app = parent
        self._templates: list[dict[str, Any]] = []
        self._selected_id: Optional[int] = None
        self._editing_new: bool = False
        self._editor_stages: list[dict[str, Any]] = []
        self._editing_stage_index: Optional[int] = None
        self._mode: str = self.MODE_USE

        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self._win_w = min(1080, max(920, sw - 90))
        self._win_h = min(710, max(600, sh - 90))

        self.title("Библиотека и редактор шаблонов дел и чек-листов")
        self.geometry(f"{self._win_w}x{self._win_h}")
        self.minsize(900, 580)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)
        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Control-KeyPress>", self._on_ctrl_keypress)

        self._build_ui()
        self._reload_templates()
        self._center_near_parent(parent)
        self.after(25, lambda: _safe_focus_dialog(self))

    def _on_ctrl_keypress(self, event: tk.Event) -> Optional[str]:
        if event.state & 0x20000:
            return None
        widget = self.focus_get()
        if not isinstance(widget, (tk.Entry, tk.Text)):
            return None
        keycode = event.keycode
        keysym_lower = (event.keysym or "").lower()
        if keycode == 65:
            self.parent_app._select_all_in_widget(widget)
            return "break"
        if isinstance(widget, tk.Text) and hasattr(self, "txt_edit_desc") and widget is self.txt_edit_desc._textbox:
            if keycode == 66:
                self.edit_desc_toolbar._apply("bold")
                return "break"
            if keycode == 73:
                self.edit_desc_toolbar._apply("italic")
                return "break"
            if keycode == 85:
                self.edit_desc_toolbar._apply("underline")
                return "break"
        if keysym_lower in ("c", "v", "x"):
            return None
        if keycode == 67:
            widget.event_generate("<<Copy>>")
            return "break"
        if keycode == 86:
            widget.event_generate("<<Paste>>")
            return "break"
        if keycode == 88:
            widget.event_generate("<<Cut>>")
            return "break"
        return None

    def _center_near_parent(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        w, h = self._win_w, self._win_h
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        self.geometry(f"{w}x{h}+{max(16, px + (pw - w) // 2)}+{max(16, py + (ph - h) // 2)}")

    @staticmethod
    def _format_offset_badge(days: int, mode: str) -> str:
        n = max(0, int(days or 0))
        if n <= 0:
            return ""
        unit = "кал. дн." if str(mode).lower() == "calendar" else "р.д."
        return f"+{n} {unit}"

    def _build_ui(self) -> None:
        palette = self.parent_app._get_palette()
        self.configure(fg_color=palette["app_bg"])

        self.grid_columnconfigure(0, weight=5, uniform="tpl_split")
        self.grid_columnconfigure(1, weight=9, uniform="tpl_split")
        self.grid_rowconfigure(1, weight=1)

        # ROW 0: Верхняя панель инструментов библиотеки шаблонов
        top = ctk.CTkFrame(
            self,
            corner_radius=12,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        top.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(10, 8))
        top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            top,
            text="  Библиотека и редактор шаблонов юридических дел",
            image=get_ui_icon("templates", "olive", 20),
            compound="left",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=12, pady=8)

        top_acts = ctk.CTkFrame(top, fg_color="transparent")
        top_acts.grid(row=0, column=1, sticky="e", padx=10, pady=8)

        ctk.CTkButton(
            top_acts,
            text="Новый шаблон",
            image=get_ui_icon("plus", "white", 15),
            compound="left",
            width=136,
            height=30,
            corner_radius=8,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#1e824c", "#1b5e3c"),
            hover_color=("#166c3e", "#22744a"),
            text_color="#ffffff",
            command=self._start_new_template,
        ).pack(side="left", padx=(0, 5))

        cur_tid = self.parent_app.current_task_id
        save_cur_txt = f"Из задачи #{cur_tid}" if cur_tid is not None else "Из текущей задачи"
        self.btn_save_cur = ctk.CTkButton(
            top_acts,
            text=save_cur_txt,
            image=get_ui_icon("templates", "green", 14),
            compound="left",
            width=148,
            height=30,
            corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#e7f5ed", "#162923"),
            hover_color=("#d2edde", "#1e3a30"),
            border_width=1,
            border_color=("#9ecfb6", "#2d5246"),
            text_color=("#166534", "#86efac"),
            state="normal" if cur_tid is not None else "disabled",
            command=self._save_current_as_template,
        )
        self.btn_save_cur.pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            top_acts,
            text="Экспорт .json",
            image=get_ui_icon("export", "blue", 14),
            compound="left",
            width=114,
            height=30,
            corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            border_width=1,
            border_color=("#9ebce4", "#304a6e"),
            text_color=("#1e40af", "#93c5fd"),
            command=self._export_templates_json,
        ).pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            top_acts,
            text="Импорт .json",
            image=get_ui_icon("import", "violet", 14),
            compound="left",
            width=112,
            height=30,
            corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#f1ebfa", "#241d36"),
            hover_color=("#e3d6f6", "#31274a"),
            border_width=1,
            border_color=("#c3afe2", "#473a66"),
            text_color=("#5b21b6", "#d8b4fe"),
            command=self._import_templates_json,
        ).pack(side="left")

        # ROW 1 COL 0: Левая колонка — Список шаблонов, поиск и действия
        left = ctk.CTkFrame(
            self,
            corner_radius=12,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        left.grid(row=1, column=0, sticky="nsew", padx=(12, 6), pady=(0, 12))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(3, weight=1)

        left_head = ctk.CTkFrame(left, fg_color="transparent")
        left_head.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))
        left_head.grid_columnconfigure(0, weight=1)

        self.lbl_tpl_list_title = ctk.CTkLabel(
            left_head,
            text="Доступные шаблоны (0)",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        )
        self.lbl_tpl_list_title.grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            left_head,
            text="Базовые",
            image=get_ui_icon("restore", "slate", 12),
            compound="left",
            width=82,
            height=24,
            corner_radius=6,
            font=ctk.CTkFont(size=10, weight="bold"),
            fg_color=("#f1f5f9", "#1e293b"),
            hover_color=("#e2e8f0", "#334155"),
            border_width=1,
            border_color=("#cbd5e1", "#334155"),
            text_color=("#334155", "#cbd5e1"),
            command=self._restore_defaults,
        ).grid(row=0, column=1, sticky="e")

        self.var_tpl_search = tk.StringVar()
        self.entry_tpl_search = ctk.CTkEntry(
            left,
            textvariable=self.var_tpl_search,
            height=29,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            placeholder_text="🔍 Поиск по названию или этапам...",
        )
        self.entry_tpl_search.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 5))
        self.parent_app._bind_context_menu(self.entry_tpl_search)
        self.var_tpl_search.trace_add("write", lambda *_a: self._reload_templates())

        self.var_tpl_cat_filter = tk.StringVar(value="Все")
        cat_f_wrap, self.opt_tpl_cat_filter = create_bordered_option_menu(
            left,
            values=["Все", *self.parent_app.db.get_directory_names("category")],
            variable=self.var_tpl_cat_filter,
            theme_mode=self.parent_app.appearance_mode,
            height=29,
            command=lambda _v: self._reload_templates(),
        )
        cat_f_wrap.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 7))

        self.scroll_tpls = SmoothScrollableFrame(
            left,
            corner_radius=9,
            border_width=1,
            fg_color=palette["scroll_bg"],
            bg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        self.scroll_tpls.grid(row=3, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.scroll_tpls.grid_columnconfigure(0, weight=1)

        left_btns = ctk.CTkFrame(left, fg_color="transparent")
        left_btns.grid(row=4, column=0, sticky="ew", padx=8, pady=(0, 10))
        left_btns.grid_columnconfigure(0, weight=1, uniform="lt_b")
        left_btns.grid_columnconfigure(1, weight=1, uniform="lt_b")

        self.btn_dup_tpl = ctk.CTkButton(
            left_btns,
            text="Копировать",
            image=get_ui_icon("copy", "blue", 14),
            compound="left",
            height=30,
            corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            border_width=1,
            border_color=("#9ebce4", "#304a6e"),
            text_color=("#1e40af", "#93c5fd"),
            command=self._duplicate_selected,
        )
        self.btn_dup_tpl.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.btn_del_tpl = ctk.CTkButton(
            left_btns,
            text="Удалить",
            image=get_ui_icon("trash", "red", 14),
            compound="left",
            height=30,
            corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#fcecef", "#361720"),
            hover_color=("#f9d4dc", "#4a1e2b"),
            border_width=1,
            border_color=("#e6a8b5", "#7f293b"),
            text_color=("#b91c1c", "#fda4af"),
            command=self._delete_selected,
        )
        self.btn_del_tpl.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        # ROW 1 COL 1: Правая колонка — 2 режима (Создать дело / Редактор шаблона)
        right = ctk.CTkFrame(
            self,
            corner_radius=12,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        right.grid(row=1, column=1, sticky="nsew", padx=(6, 12), pady=(0, 12))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)

        mode_bar = ctk.CTkFrame(right, fg_color="transparent")
        mode_bar.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 6))
        mode_bar.grid_columnconfigure(0, weight=1)

        self.var_mode = tk.StringVar(value=self.MODE_USE)
        self.mode_switch = DistinctButtonGroup(
            mode_bar,
            values=[self.MODE_USE, self.MODE_EDIT],
            variable=self.var_mode,
            command=self._on_mode_changed,
            height=32,
            corner_radius=9,
            gap=8,
            button_widths={self.MODE_USE: 158, self.MODE_EDIT: 190},
            style_keys={self.MODE_USE: "green", self.MODE_EDIT: "blue"},
            theme_mode=self.parent_app.appearance_mode,
            surface_bg=palette["surface_bg"],
        )
        self.mode_switch.set_button_icons(self.MODE_USE, *get_ui_icon_pair("check_circle", "green", 15))
        self.mode_switch.set_button_icons(self.MODE_EDIT, *get_ui_icon_pair("edit", "blue", 15))
        self.mode_switch.grid(row=0, column=0, sticky="w")

        self.lbl_mode_hint = ctk.CTkLabel(
            mode_bar,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=palette["muted_text"],
            anchor="e",
        )
        self.lbl_mode_hint.grid(row=0, column=1, sticky="e")

        self.frame_use = ctk.CTkFrame(right, fg_color="transparent")
        self.frame_edit = ctk.CTkFrame(right, fg_color="transparent")

        self._build_use_panel(self.frame_use, palette)
        self._build_edit_panel(self.frame_edit, palette)

        self.frame_use.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))
        self.frame_edit.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))
        self.frame_edit.grid_remove()

    def _build_use_panel(self, box: ctk.CTkFrame, palette: dict[str, str]) -> None:
        box.grid_columnconfigure(0, weight=1)
        box.grid_rowconfigure(3, weight=1)

        self.lbl_use_name = ctk.CTkLabel(
            box,
            text="Выберите шаблон слева",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        )
        self.lbl_use_name.grid(row=0, column=0, sticky="ew", pady=(2, 2))

        self.lbl_use_meta = ctk.CTkLabel(
            box,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=palette["muted_text"],
            anchor="w",
        )
        self.lbl_use_meta.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        form = ctk.CTkFrame(
            box,
            corner_radius=9,
            border_width=1,
            fg_color=palette["scroll_bg"],
            border_color=palette["surface_border"],
        )
        form.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        form.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(form, text="Название дела:", font=ctk.CTkFont(size=11, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=(10, 8), pady=(8, 4)
        )
        self.entry_new_title = ctk.CTkEntry(form, height=30, fg_color=INPUT_BG, border_color=INPUT_BORDER)
        self.entry_new_title.grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=(8, 4))
        self.parent_app._bind_context_menu(self.entry_new_title)

        ctk.CTkLabel(form, text="Контрагент / Дело:", font=ctk.CTkFont(size=11, weight="bold")).grid(
            row=1, column=0, sticky="w", padx=(10, 8), pady=4
        )
        self.entry_new_entity = ctk.CTkEntry(
            form, height=30, fg_color=INPUT_BG, border_color=INPUT_BORDER, placeholder_text="Необязательно"
        )
        self.entry_new_entity.grid(row=1, column=1, sticky="ew", padx=(0, 10), pady=4)
        self.parent_app._bind_context_menu(self.entry_new_entity)

        ctk.CTkLabel(form, text="Дедлайн дела:", font=ctk.CTkFont(size=11, weight="bold")).grid(
            row=2, column=0, sticky="w", padx=(10, 8), pady=(4, 8)
        )
        dl_row = ctk.CTkFrame(form, fg_color="transparent")
        dl_row.grid(row=2, column=1, sticky="ew", padx=(0, 10), pady=(4, 8))

        self.entry_new_dl = ctk.CTkEntry(
            dl_row, width=124, height=30, fg_color=INPUT_BG, border_color=INPUT_BORDER, placeholder_text="ДД.ММ.ГГГГ"
        )
        self.entry_new_dl.pack(side="left", padx=(0, 4))
        self.parent_app._bind_context_menu(self.entry_new_dl)

        btn_tpl_cal = ctk.CTkButton(
            dl_row,
            text="",
            image=get_ui_icon("calendar", "blue", 15),
            width=32,
            height=30,
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            border_width=1,
            border_color=("#9ebce4", "#304a6e"),
            command=lambda: DatePickerDialog(self, self.entry_new_dl.get().strip(), self._set_tpl_dl),
        )
        btn_tpl_cal.pack(side="left", padx=(0, 4))
        attach_tooltip(btn_tpl_cal, "Выбрать дедлайн создаваемой задачи в календаре")

        ctk.CTkButton(
            dl_row,
            text="✕",
            width=26,
            height=30,
            fg_color="transparent",
            hover_color=("#fee2e2", "#334155"),
            text_color=("#64748b", "#94a3b8"),
            command=lambda: self._set_tpl_dl(""),
        ).pack(side="left", padx=(0, 10))

        self.var_auto_calc_dl = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            dl_row,
            text="Авторасчёт сроков этапов (РФ)",
            variable=self.var_auto_calc_dl,
            font=ctk.CTkFont(size=11),
            border_width=2,
            border_color=("#64748b", "#64748b"),
            fg_color=("#2563eb", "#2563eb"),
        ).pack(side="left")

        self.txt_preview = ctk.CTkTextbox(
            box,
            wrap="word",
            corner_radius=9,
            border_width=1,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            font=ctk.CTkFont(size=12),
        )
        self.txt_preview.grid(row=3, column=0, sticky="nsew", pady=(0, 8))
        self.txt_preview.configure(state="disabled")

        btns = ctk.CTkFrame(box, fg_color="transparent")
        btns.grid(row=4, column=0, sticky="ew")
        btns.grid_columnconfigure(0, weight=1)

        self.btn_use_tpl = ctk.CTkButton(
            btns,
            text="Создать новую задачу по шаблону",
            image=get_ui_icon("check_circle", "white", 16),
            compound="left",
            height=36,
            corner_radius=9,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#1e824c", "#1b5e3c"),
            hover_color=("#166c3e", "#22744a"),
            text_color="#ffffff",
            command=self._create_from_selected,
        )
        self.btn_use_tpl.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        cur_tid = self.parent_app.current_task_id
        apply_txt = f"Этапы в дело #{cur_tid}" if cur_tid is not None else "Этапы в текущее дело"
        self.btn_apply_to_cur = ctk.CTkButton(
            btns,
            text=apply_txt,
            image=get_ui_icon("subtasks", "teal", 15),
            compound="left",
            width=192,
            height=36,
            corner_radius=9,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#e5f4f6", "#15282f"),
            hover_color=("#cee9ed", "#1d3740"),
            border_width=1,
            border_color=("#88c1ca", "#305c6b"),
            text_color=("#0e5c70", "#a5f3fc"),
            state="normal" if cur_tid is not None else "disabled",
            command=self._apply_to_current_task,
        )
        self.btn_apply_to_cur.grid(row=0, column=1)

    def _build_edit_panel(self, box: ctk.CTkFrame, palette: dict[str, str]) -> None:
        box.grid_columnconfigure(0, weight=1)
        box.grid_rowconfigure(0, weight=1)

        self.scroll_editor = SmoothScrollableFrame(
            box,
            corner_radius=9,
            border_width=1,
            fg_color=palette["scroll_bg"],
            bg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        self.scroll_editor.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        self.scroll_editor.grid_columnconfigure(0, weight=1)

        ed = self.scroll_editor

        ctk.CTkLabel(
            ed, text="Название шаблона *:", font=ctk.CTkFont(size=11, weight="bold"),
            text_color=palette["label_fg"], anchor="w"
        ).grid(row=0, column=0, sticky="ew", padx=6, pady=(4, 2))

        self.entry_edit_name = ctk.CTkEntry(
            ed, height=30, fg_color=INPUT_BG, border_color=INPUT_BORDER,
            placeholder_text="Например: Согласование перепланировки / Допсоглашение об аренде..."
        )
        self.entry_edit_name.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 7))
        self.parent_app._bind_context_menu(self.entry_edit_name)

        meta_row = ctk.CTkFrame(ed, fg_color="transparent")
        meta_row.grid(row=2, column=0, sticky="ew", padx=6, pady=(0, 7))
        meta_row.grid_columnconfigure(0, weight=5)
        meta_row.grid_columnconfigure(1, weight=5)
        meta_row.grid_columnconfigure(2, weight=4)

        ctk.CTkLabel(meta_row, text="Категория:", font=ctk.CTkFont(size=11, weight="bold"), anchor="w").grid(
            row=0, column=0, sticky="w", padx=(0, 6)
        )
        ctk.CTkLabel(meta_row, text="Приоритет:", font=ctk.CTkFont(size=11, weight="bold"), anchor="w").grid(
            row=0, column=1, sticky="w", padx=(0, 6)
        )
        ctk.CTkLabel(meta_row, text="Срок дела по умолчанию:", font=ctk.CTkFont(size=11, weight="bold"), anchor="w").grid(
            row=0, column=2, sticky="w"
        )

        init_cats = self.parent_app.db.get_directory_names("category")
        init_prios = self.parent_app.db.get_directory_names("priority")
        self.var_edit_cat = tk.StringVar(value=init_cats[0] if init_cats else CATEGORIES[0])
        w_cat, self.opt_edit_cat = create_bordered_option_menu(
            meta_row, init_cats, self.var_edit_cat,
            theme_mode=self.parent_app.appearance_mode, height=30
        )
        w_cat.grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=(2, 0))

        def_prio = PRIORITIES[1] if PRIORITIES[1] in init_prios else (init_prios[0] if init_prios else PRIORITIES[1])
        self.var_edit_prio = tk.StringVar(value=def_prio)
        w_prio, self.opt_edit_prio = create_bordered_option_menu(
            meta_row, init_prios, self.var_edit_prio,
            theme_mode=self.parent_app.appearance_mode, height=30
        )
        w_prio.grid(row=1, column=1, sticky="ew", padx=(0, 6), pady=(2, 0))

        term_box = ctk.CTkFrame(meta_row, fg_color="transparent")
        term_box.grid(row=1, column=2, sticky="ew", pady=(2, 0))
        self.entry_edit_days = ctk.CTkEntry(
            term_box, width=52, height=30, justify="center", fg_color=INPUT_BG, border_color=INPUT_BORDER
        )
        self.entry_edit_days.insert(0, "0")
        self.entry_edit_days.pack(side="left", padx=(0, 4))
        self.var_edit_days_mode = tk.StringVar(value="раб. дн.")
        w_dm, _o_dm = create_bordered_option_menu(
            term_box, ["раб. дн.", "кал. дн."], self.var_edit_days_mode,
            theme_mode=self.parent_app.appearance_mode, width=92, height=30
        )
        w_dm.pack(side="left")

        ctk.CTkLabel(
            ed, text="Структура описания / правовой позиции (поддерживает форматирование и маркеры):",
            font=ctk.CTkFont(size=11, weight="bold"), text_color=palette["label_fg"], anchor="w"
        ).grid(row=3, column=0, sticky="ew", padx=6, pady=(2, 2))

        self.txt_edit_desc = ctk.CTkTextbox(
            ed, height=118, wrap="word", corner_radius=8, border_width=1,
            fg_color=INPUT_BG, border_color=INPUT_BORDER, font=ctk.CTkFont(size=12)
        )
        self.edit_desc_toolbar = RichTextToolbar(
            ed,
            target_textbox=self.txt_edit_desc,
            get_theme=lambda: self.parent_app.appearance_mode,
            compact=True,
        )
        self.edit_desc_toolbar.grid(row=4, column=0, sticky="ew", padx=6, pady=(0, 4))
        self.txt_edit_desc.grid(row=5, column=0, sticky="ew", padx=6, pady=(0, 9))
        self.parent_app._bind_context_menu(self.txt_edit_desc)

        st_head = ctk.CTkFrame(ed, fg_color="transparent")
        st_head.grid(row=6, column=0, sticky="ew", padx=6, pady=(0, 4))
        st_head.grid_columnconfigure(0, weight=1)

        self.lbl_edit_stages_hdr = ctk.CTkLabel(
            st_head, text="Чек-лист этапов шаблона (0):",
            font=ctk.CTkFont(size=12, weight="bold"), text_color=palette["label_fg"], anchor="w"
        )
        self.lbl_edit_stages_hdr.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            st_head, text="Смещение срока (0 = без срока)",
            font=ctk.CTkFont(size=10), text_color=palette["muted_text"], anchor="e"
        ).grid(row=0, column=1, sticky="e")

        add_card = ctk.CTkFrame(
            ed, corner_radius=8, border_width=1,
            fg_color=palette["surface_bg"], border_color=palette["surface_border"]
        )
        add_card.grid(row=7, column=0, sticky="ew", padx=6, pady=(0, 6))
        add_card.grid_columnconfigure(0, weight=1)

        self.entry_stage_title = ctk.CTkEntry(
            add_card, height=30, fg_color=INPUT_BG, border_color=INPUT_BORDER,
            placeholder_text="Текст нового этапа (Enter — добавить в чек-лист)..."
        )
        self.entry_stage_title.grid(row=0, column=0, columnspan=4, sticky="ew", padx=8, pady=(8, 5))
        self.parent_app._bind_context_menu(self.entry_stage_title)
        self.entry_stage_title.bind("<Return>", lambda _e: self._add_or_update_stage())

        self.entry_stage_comment = ctk.CTkEntry(
            add_card, height=27, fg_color=INPUT_BG, border_color=INPUT_BORDER,
            placeholder_text="Примечание / подсказка к этапу (необязательно)"
        )
        self.entry_stage_comment.grid(row=1, column=0, sticky="ew", padx=(8, 5), pady=(0, 8))
        self.parent_app._bind_context_menu(self.entry_stage_comment)

        self.entry_stage_days = ctk.CTkEntry(
            add_card, width=48, height=27, justify="center", fg_color=INPUT_BG, border_color=INPUT_BORDER
        )
        self.entry_stage_days.insert(0, "0")
        self.entry_stage_days.grid(row=1, column=1, padx=(0, 4), pady=(0, 8))

        self.var_stage_mode = tk.StringVar(value="р.д.")
        w_sm, _o_sm = create_bordered_option_menu(
            add_card, ["р.д.", "кал."], self.var_stage_mode,
            theme_mode=self.parent_app.appearance_mode, width=68, height=27
        )
        w_sm.grid(row=1, column=2, padx=(0, 5), pady=(0, 8))

        self.btn_stage_add = ctk.CTkButton(
            add_card,
            text="Добавить этап",
            image=get_ui_icon("plus", "white", 13),
            compound="left",
            width=132,
            height=27,
            corner_radius=7,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#1e40af"),
            text_color="#ffffff",
            command=self._add_or_update_stage,
        )
        self.btn_stage_add.grid(row=1, column=3, padx=(0, 8), pady=(0, 8))

        self.stages_list_frame = ctk.CTkFrame(ed, fg_color="transparent")
        self.stages_list_frame.grid(row=8, column=0, sticky="ew", padx=6, pady=(0, 6))
        self.stages_list_frame.grid_columnconfigure(0, weight=1)

        ed_btns = ctk.CTkFrame(box, fg_color="transparent")
        ed_btns.grid(row=1, column=0, sticky="ew")
        ed_btns.grid_columnconfigure(0, weight=1)

        self.btn_save_tpl = ctk.CTkButton(
            ed_btns,
            text="Сохранить шаблон",
            image=get_ui_icon("save", "white", 16),
            compound="left",
            height=36,
            corner_radius=9,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#1e40af"),
            text_color="#ffffff",
            command=self._save_template_from_editor,
        )
        self.btn_save_tpl.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            ed_btns,
            text="Отмена",
            width=96,
            height=36,
            corner_radius=9,
            fg_color=("#cbd5e1", "#3b4252"),
            hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=self._cancel_editor,
        ).grid(row=0, column=1)

    def _set_mode(self, mode: str) -> None:
        self._mode = mode
        self.mode_switch.set(mode)
        if mode == self.MODE_EDIT:
            self.frame_use.grid_remove()
            self.frame_edit.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))
            self._populate_editor()
        else:
            self._editing_new = False
            self.frame_edit.grid_remove()
            self.frame_use.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))
            self._render_use_preview()

    def _on_mode_changed(self, chosen: str) -> None:
        if chosen == self.MODE_EDIT and self._selected_id is None and not self._editing_new:
            self._editing_new = True
        self._set_mode(chosen)

    def _set_tpl_dl(self, val: str) -> None:
        self.entry_new_dl.delete(0, "end")
        if val:
            self.entry_new_dl.insert(0, val)

    def _reload_templates(self) -> None:
        for ch in self.scroll_tpls.winfo_children():
            ch.destroy()

        q = self.var_tpl_search.get().strip() if hasattr(self, "var_tpl_search") else ""
        cat_f = self.var_tpl_cat_filter.get() if hasattr(self, "var_tpl_cat_filter") else "Все"
        self._templates = self.parent_app.db.get_templates(search_query=q, category=cat_f)
        self.lbl_tpl_list_title.configure(text=f"Доступные шаблоны ({len(self._templates)})")

        palette = self.parent_app._get_palette()
        is_dark = self.parent_app.appearance_mode == "Dark"

        if not self._templates:
            if not self._editing_new:
                self._selected_id = None
            ctk.CTkLabel(
                self.scroll_tpls,
                text="Шаблонов по фильтру не найдено.\nНажмите «+ Новый шаблон» вверху.",
                text_color=palette["muted_text"],
                justify="center",
            ).grid(row=0, column=0, pady=28, padx=10)
            self.btn_dup_tpl.configure(state="disabled")
            self.btn_del_tpl.configure(state="disabled")
            if self._mode == self.MODE_USE:
                self._render_use_preview()
            return

        if not self._editing_new and self._selected_id not in [t["id"] for t in self._templates]:
            self._selected_id = self._templates[0]["id"]

        has_sel = self._selected_id is not None and not self._editing_new
        self.btn_dup_tpl.configure(state="normal" if has_sel else "disabled")
        self.btn_del_tpl.configure(state="normal" if has_sel else "disabled")

        for idx, tpl in enumerate(self._templates):
            tid = int(tpl["id"])
            is_sel = (not self._editing_new) and (tid == self._selected_id)
            bg = ("#172438" if is_dark else "#e8f1fc") if is_sel else palette["item_bg"]
            bd = ("#60a5fa" if is_dark else "#2563eb") if is_sel else palette["item_border"]

            box = ctk.CTkFrame(
                self.scroll_tpls,
                corner_radius=9,
                border_width=2 if is_sel else 1,
                fg_color=bg,
                border_color=bd,
                cursor="hand2",
            )
            box.grid(row=idx, column=0, sticky="ew", padx=2, pady=(0, 6))
            box.grid_columnconfigure(0, weight=1)

            l1 = ctk.CTkLabel(
                box,
                text=tpl["name"],
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=bg,
                text_color=palette["label_fg"],
                anchor="w",
                justify="left",
                wraplength=290,
                cursor="hand2",
            )
            l1.grid(row=0, column=0, sticky="ew", padx=10, pady=(7, 2))

            term_badge = self._format_offset_badge(
                int(tpl.get("default_days") or 0),
                str(tpl.get("default_days_mode") or "business"),
            )
            meta_parts = [tpl["category"], f"Этапов: {len(tpl['subtasks_detailed'])}"]
            if term_badge:
                meta_parts.append(f"Срок: {term_badge}")

            l2 = ctk.CTkLabel(
                box,
                text="  •  ".join(meta_parts),
                font=ctk.CTkFont(size=10),
                fg_color=bg,
                text_color=palette["muted_text"],
                anchor="w",
                justify="left",
                wraplength=290,
                cursor="hand2",
            )
            l2.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 7))

            for w in (box, l1, l2):
                w.bind("<Button-1>", lambda _e, i=tid: self._select_tpl(i))
                w.bind("<Double-Button-1>", lambda _e, i=tid: self._edit_tpl(i))

        self.scroll_tpls.sync_layout(reset_scroll=False)
        if self._mode == self.MODE_EDIT:
            self._populate_editor()
        else:
            self._render_use_preview()

    def _select_tpl(self, tpl_id: int) -> None:
        self._editing_new = False
        self._selected_id = tpl_id
        self._reload_templates()

    def _edit_tpl(self, tpl_id: int) -> None:
        self._editing_new = False
        self._selected_id = tpl_id
        self._set_mode(self.MODE_EDIT)
        self._reload_templates()

    def _render_use_preview(self) -> None:
        tpl = next((t for t in self._templates if t["id"] == self._selected_id), None)
        self.txt_preview.configure(state="normal")
        self.txt_preview.delete("1.0", "end")
        if tpl is None:
            self.lbl_use_name.configure(text="Шаблон не выбран")
            self.lbl_use_meta.configure(text="Создайте новый шаблон кнопкой «+ Новый шаблон» вверху.")
            self.lbl_mode_hint.configure(text="")
            self.btn_use_tpl.configure(state="disabled")
            self.btn_apply_to_cur.configure(state="disabled")
            self.txt_preview.configure(state="disabled")
            return

        self.btn_use_tpl.configure(state="normal")
        self.btn_apply_to_cur.configure(
            state="normal" if self.parent_app.current_task_id is not None else "disabled"
        )
        self.lbl_use_name.configure(text=tpl["name"])
        term_str = self._format_offset_badge(
            int(tpl.get("default_days") or 0),
            str(tpl.get("default_days_mode") or "business"),
        )
        meta_txt = f"Категория: {tpl['category']}   •   Приоритет: {tpl['priority']}"
        if term_str:
            meta_txt += f"   •   Срок по умолчанию: {term_str}"
        self.lbl_use_meta.configure(text=meta_txt)
        self.lbl_mode_hint.configure(text="Двойной клик по шаблону открывает редактор")

        self.entry_new_title.delete(0, "end")
        self.entry_new_title.insert(0, tpl["name"])

        self.entry_new_dl.delete(0, "end")
        if int(tpl.get("default_days") or 0) > 0:
            iso_auto = self.parent_app.db._calc_relative_deadline_iso(
                int(tpl["default_days"]),
                str(tpl.get("default_days_mode") or "business"),
            )
            if iso_auto:
                self.entry_new_dl.insert(0, datetime.strptime(iso_auto, "%Y-%m-%d").strftime(DATE_FORMAT_RU))

        lines: list[str] = []
        subs = tpl.get("subtasks_detailed") or []
        if subs:
            lines.append(f"ЧЕК-ЛИСТ ЭТАПОВ ({len(subs)}):")
            for i, s in enumerate(subs, start=1):
                off_lbl = self._format_offset_badge(int(s.get("offset_days") or 0), str(s.get("days_mode") or "business"))
                off_tag = f"  [срок: {off_lbl}]" if off_lbl else ""
                lines.append(f"  {i}. {strip_rich_markup(s['title'])}{off_tag}")
                if (s.get("comment") or "").strip():
                    lines.append(f"      ↳ примечание: {strip_rich_markup(s['comment'])}")
            lines.append("")
        desc = strip_rich_markup(tpl.get("description") or "").strip()
        if desc:
            lines.append("СТРУКТУРА ПРАВОВОЙ ПОЗИЦИИ:")
            lines.append(desc)
        self.txt_preview.insert("1.0", "\n".join(lines) if lines else "Пустой шаблон (можно наполнить в «✎ Редактор шаблона»).")
        self.txt_preview.configure(state="disabled")

    def _start_new_template(self) -> None:
        self._editing_new = True
        self._editing_stage_index = None
        self._editor_stages = []
        self._set_mode(self.MODE_EDIT)
        self.entry_edit_name.focus_set()

    def _populate_editor(self) -> None:
        self._editing_stage_index = None
        self._reset_stage_inputs()

        if self._editing_new:
            self.lbl_mode_hint.configure(text="Создание нового шаблона с нуля")
            self.btn_save_tpl.configure(text="Создать шаблон")
            self.entry_edit_name.delete(0, "end")
            live_cats = self.parent_app.db.get_directory_names("category")
            live_prios = self.parent_app.db.get_directory_names("priority")
            self.var_edit_cat.set(live_cats[0] if live_cats else CATEGORIES[0])
            self.var_edit_prio.set(PRIORITIES[1] if PRIORITIES[1] in live_prios else (live_prios[0] if live_prios else PRIORITIES[1]))
            self.entry_edit_days.delete(0, "end")
            self.entry_edit_days.insert(0, "0")
            self.var_edit_days_mode.set("раб. дн.")
            load_rich_text_into_widget(
                self.txt_edit_desc._textbox, "", self.parent_app.appearance_mode, fallback_px=12
            )
            self._render_editor_stages()
            return

        tpl = next((t for t in self._templates if t["id"] == self._selected_id), None)
        if tpl is None:
            self._editing_new = True
            self._editor_stages = []
            self._populate_editor()
            return

        self.lbl_mode_hint.configure(text=f"Редактирование шаблона #{tpl['id']}")
        self.btn_save_tpl.configure(text="Сохранить изменения шаблона")
        self.entry_edit_name.delete(0, "end")
        self.entry_edit_name.insert(0, tpl["name"])
        live_cats = self.parent_app.db.get_directory_names("category")
        live_prios = self.parent_app.db.get_directory_names("priority")
        self.var_edit_cat.set(tpl["category"] if tpl["category"] in live_cats else (live_cats[0] if live_cats else CATEGORIES[0]))
        self.var_edit_prio.set(tpl["priority"] if tpl["priority"] in live_prios else (live_prios[0] if live_prios else PRIORITIES[1]))
        self.entry_edit_days.delete(0, "end")
        self.entry_edit_days.insert(0, str(int(tpl.get("default_days") or 0)))
        self.var_edit_days_mode.set(
            "кал. дн." if str(tpl.get("default_days_mode") or "business") == "calendar" else "раб. дн."
        )
        load_rich_text_into_widget(
            self.txt_edit_desc._textbox,
            tpl.get("description") or "",
            self.parent_app.appearance_mode,
            fallback_px=12,
        )
        self._editor_stages = [dict(s) for s in (tpl.get("subtasks_detailed") or [])]
        self._render_editor_stages()

    def _reset_stage_inputs(self) -> None:
        self._editing_stage_index = None
        self.entry_stage_title.delete(0, "end")
        self.entry_stage_comment.delete(0, "end")
        self.entry_stage_days.delete(0, "end")
        self.entry_stage_days.insert(0, "0")
        self.var_stage_mode.set("р.д.")
        self.btn_stage_add.configure(
            text="Добавить этап",
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#1e40af"),
        )

    def _add_or_update_stage(self) -> bool:
        title = self.entry_stage_title.get().strip()
        if not title:
            self.entry_stage_title.focus_set()
            return False
        comment = self.entry_stage_comment.get().strip()
        raw_days = self.entry_stage_days.get().strip()
        try:
            days = max(0, int(raw_days)) if raw_days else 0
        except ValueError:
            messagebox.showwarning("Срок этапа", "Смещение срока должно быть целым числом (0 или больше).", parent=self)
            self.entry_stage_days.focus_set()
            return False
        mode = "calendar" if self.var_stage_mode.get().startswith("кал") else "business"
        item = {"title": title, "offset_days": days, "days_mode": mode, "comment": comment}

        if self._editing_stage_index is not None and 0 <= self._editing_stage_index < len(self._editor_stages):
            self._editor_stages[self._editing_stage_index] = item
        else:
            self._editor_stages.append(item)

        self._reset_stage_inputs()
        self._render_editor_stages()
        self.entry_stage_title.focus_set()
        return True

    def _begin_edit_stage(self, idx: int) -> None:
        if not (0 <= idx < len(self._editor_stages)):
            return
        st = self._editor_stages[idx]
        self._editing_stage_index = idx
        self.entry_stage_title.delete(0, "end")
        self.entry_stage_title.insert(0, strip_rich_markup(st["title"]))
        self.entry_stage_comment.delete(0, "end")
        self.entry_stage_comment.insert(0, strip_rich_markup(st.get("comment") or ""))
        self.entry_stage_days.delete(0, "end")
        self.entry_stage_days.insert(0, str(int(st.get("offset_days") or 0)))
        self.var_stage_mode.set("кал." if st.get("days_mode") == "calendar" else "р.д.")
        self.btn_stage_add.configure(
            text=f"✓ Сохранить №{idx + 1}",
            fg_color=("#1e824c", "#1b5e3c"),
            hover_color=("#166c3e", "#22744a"),
        )
        self.entry_stage_title.focus_set()

    def _move_stage(self, idx: int, delta: int) -> None:
        target = idx + delta
        if not (0 <= idx < len(self._editor_stages) and 0 <= target < len(self._editor_stages)):
            return
        self._editor_stages[idx], self._editor_stages[target] = self._editor_stages[target], self._editor_stages[idx]
        if self._editing_stage_index == idx:
            self._editing_stage_index = target
        elif self._editing_stage_index == target:
            self._editing_stage_index = idx
        self._render_editor_stages()

    def _remove_stage(self, idx: int) -> None:
        if not (0 <= idx < len(self._editor_stages)):
            return
        self._editor_stages.pop(idx)
        if self._editing_stage_index == idx:
            self._reset_stage_inputs()
        elif self._editing_stage_index is not None and self._editing_stage_index > idx:
            self._editing_stage_index -= 1
        self._render_editor_stages()

    def _render_editor_stages(self) -> None:
        for ch in self.stages_list_frame.winfo_children():
            ch.destroy()

        palette = self.parent_app._get_palette()
        is_dark = self.parent_app.appearance_mode == "Dark"
        self.lbl_edit_stages_hdr.configure(text=f"Чек-лист этапов шаблона ({len(self._editor_stages)}):")

        if not self._editor_stages:
            ctk.CTkLabel(
                self.stages_list_frame,
                text="Этапы пока не добавлены — введите текст этапа в строке выше и нажмите «+ Добавить этап».",
                font=ctk.CTkFont(size=11),
                text_color=palette["muted_text"],
                anchor="w",
            ).grid(row=0, column=0, sticky="ew", pady=8, padx=4)
            self.scroll_editor.sync_layout(reset_scroll=False)
            return

        total = len(self._editor_stages)
        for idx, st in enumerate(self._editor_stages):
            is_ed = idx == self._editing_stage_index
            bg = ("#172438" if is_dark else "#e8f1fc") if is_ed else palette["item_bg"]
            bd = ("#60a5fa" if is_dark else "#2563eb") if is_ed else palette["item_border"]

            row = ctk.CTkFrame(
                self.stages_list_frame, corner_radius=7, border_width=2 if is_ed else 1,
                fg_color=bg, border_color=bd
            )
            row.grid(row=idx, column=0, sticky="ew", pady=(0, 4))
            row.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(
                row, text=f"{idx + 1}.", width=24, font=ctk.CTkFont(size=11, weight="bold"),
                fg_color=bg, text_color=("#1e40af", "#93c5fd"), anchor="center"
            ).grid(row=0, column=0, padx=(6, 4), pady=5, sticky="nw")

            txt_box = ctk.CTkFrame(row, fg_color=bg)
            txt_box.grid(row=0, column=1, sticky="ew", padx=(0, 6), pady=4)
            txt_box.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                txt_box,
                text=strip_rich_markup(st["title"]),
                font=ctk.CTkFont(size=11, weight="bold"),
                fg_color=bg,
                text_color=palette["label_fg"],
                anchor="w",
                justify="left",
                wraplength=360,
            ).grid(row=0, column=0, sticky="ew")

            sub_meta = []
            off_lbl = self._format_offset_badge(int(st.get("offset_days") or 0), str(st.get("days_mode") or "business"))
            if off_lbl:
                sub_meta.append(f"⏱ Срок: {off_lbl}")
            if (st.get("comment") or "").strip():
                sub_meta.append(f"💬 {strip_rich_markup(st['comment'])}")
            if sub_meta:
                ctk.CTkLabel(
                    txt_box,
                    text="   •   ".join(sub_meta),
                    font=ctk.CTkFont(size=10),
                    fg_color=bg,
                    text_color=("#9a5b0c", "#fbbf24"),
                    anchor="w",
                    justify="left",
                    wraplength=360,
                ).grid(row=1, column=0, sticky="ew")

            act = ctk.CTkFrame(row, fg_color=bg)
            act.grid(row=0, column=2, sticky="ne", padx=(0, 5), pady=4)

            sm_btn: dict[str, Any] = {
                "width": 24, "height": 23, "corner_radius": 5,
                "font": ctk.CTkFont(size=10, weight="bold"),
                "fg_color": ("#f1f5f9", "#1e293b"), "hover_color": ("#dbeafe", "#334155"),
                "text_color": ("#334155", "#e2e8f0"),
            }
            ctk.CTkButton(
                act, text="▲", state="normal" if idx > 0 else "disabled",
                command=lambda i=idx: self._move_stage(i, -1), **sm_btn
            ).pack(side="left", padx=1)
            ctk.CTkButton(
                act, text="▼", state="normal" if idx < total - 1 else "disabled",
                command=lambda i=idx: self._move_stage(i, 1), **sm_btn
            ).pack(side="left", padx=1)
            ctk.CTkButton(
                act, text="✎", command=lambda i=idx: self._begin_edit_stage(i), **sm_btn
            ).pack(side="left", padx=1)
            ctk.CTkButton(
                act, text="✕", width=24, height=23, corner_radius=5,
                font=ctk.CTkFont(size=10, weight="bold"),
                fg_color=("#fcecef", "#361720"), hover_color=("#f9d4dc", "#4a1e2b"),
                text_color=("#b91c1c", "#fda4af"),
                command=lambda i=idx: self._remove_stage(i),
            ).pack(side="left", padx=(2, 0))

        self.scroll_editor.sync_layout(reset_scroll=False)

    def _save_template_from_editor(self) -> None:
        name = self.entry_edit_name.get().strip()
        if not name:
            messagebox.showwarning("Проверка", "Введите название шаблона.", parent=self)
            self.entry_edit_name.focus_set()
            return
        raw_days = self.entry_edit_days.get().strip()
        try:
            default_days = max(0, int(raw_days)) if raw_days else 0
        except ValueError:
            messagebox.showwarning("Срок дела", "Срок по умолчанию должен быть целым числом (0 или больше).", parent=self)
            return

        pending_stage = self.entry_stage_title.get().strip()
        if pending_stage and not self._add_or_update_stage():
            return

        days_mode = "calendar" if self.var_edit_days_mode.get().startswith("кал") else "business"
        desc_markup = serialize_rich_text_from_widget(self.txt_edit_desc._textbox)

        try:
            if self._editing_new or self._selected_id is None:
                new_id = self.parent_app.db.create_template(
                    name=name,
                    category=self.var_edit_cat.get(),
                    priority=self.var_edit_prio.get(),
                    description=desc_markup,
                    subtasks=self._editor_stages,
                    default_days=default_days,
                    default_days_mode=days_mode,
                )
                self._selected_id = new_id
                self._editing_new = False
                self.parent_app._set_status(f"Создан новый шаблон «{name}» (этапов: {len(self._editor_stages)}).")
            else:
                self.parent_app.db.update_template(
                    template_id=self._selected_id,
                    name=name,
                    category=self.var_edit_cat.get(),
                    priority=self.var_edit_prio.get(),
                    description=desc_markup,
                    subtasks=self._editor_stages,
                    default_days=default_days,
                    default_days_mode=days_mode,
                )
                self.parent_app._set_status(f"Шаблон «{name}» сохранён.")
            self._set_mode(self.MODE_USE)
            self._reload_templates()
        except Exception as exc:
            messagebox.showerror("Сохранение шаблона", str(exc), parent=self)

    def _cancel_editor(self) -> None:
        self._editing_new = False
        self._set_mode(self.MODE_USE)
        self._reload_templates()

    def _create_from_selected(self) -> None:
        if self._selected_id is None:
            return
        try:
            new_id = self.parent_app.db.create_task_from_template(
                template_id=self._selected_id,
                custom_title=self.entry_new_title.get().strip(),
                entity_ref=self.entry_new_entity.get().strip(),
                deadline=self.entry_new_dl.get().strip(),
                auto_calc_deadlines=bool(self.var_auto_calc_dl.get()),
            )
            self.destroy()
            self.parent_app._refresh_all(keep_selection_id=new_id, keep_scroll=False)
            self.parent_app._navigate_to_task(new_id, target_tab=self.parent_app.TAB_CARD)
            self.parent_app._set_status(f"Создана задача #{new_id} по шаблону.")
        except Exception as exc:
            messagebox.showwarning("Создание по шаблону", str(exc), parent=self)

    def _apply_to_current_task(self) -> None:
        tid = self.parent_app.current_task_id
        if self._selected_id is None or tid is None:
            return
        tpl = next((t for t in self._templates if t["id"] == self._selected_id), None)
        if tpl is None:
            return
        if not messagebox.askyesno(
            "Добавить этапы шаблона",
            f"Добавить этапы шаблона «{tpl['name']}» ({len(tpl['subtasks_detailed'])} шт.) в текущую задачу #{tid}?",
            parent=self,
        ):
            return
        try:
            added = self.parent_app.db.apply_template_to_task(
                template_id=self._selected_id,
                task_id=tid,
                append_description=False,
                auto_calc_deadlines=bool(self.var_auto_calc_dl.get()),
            )
            self.destroy()
            self.parent_app._refresh_all(keep_selection_id=tid, keep_scroll=True)
            self.parent_app._navigate_to_task(tid, target_tab=self.parent_app.TAB_SUBTASKS)
            self.parent_app._set_status(f"В задачу #{tid} добавлены этапы шаблона «{tpl['name']}» ({added} шт.).")
        except Exception as exc:
            messagebox.showerror("Применение шаблона", str(exc), parent=self)

    def _duplicate_selected(self) -> None:
        if self._selected_id is None:
            return
        try:
            new_id = self.parent_app.db.duplicate_template(self._selected_id)
            self._editing_new = False
            self._selected_id = new_id
            self._set_mode(self.MODE_EDIT)
            self._reload_templates()
            self.parent_app._set_status("Создана копия шаблона — можно сразу отредактировать её.")
        except Exception as exc:
            messagebox.showerror("Копирование шаблона", str(exc), parent=self)

    def _save_current_as_template(self) -> None:
        tid = self.parent_app.current_task_id
        if tid is None:
            return
        task = self.parent_app.db.get_task_by_id(tid)
        if task is None:
            return
        dlg = ctk.CTkInputDialog(
            text=f"Введите название нового шаблона на основе задачи #{tid}:",
            title="Сохранить задачу как шаблон",
        )
        name = (dlg.get_input() or "").strip()
        if not name:
            return
        try:
            new_tpl_id = self.parent_app.db.save_task_as_template(tid, name)
            self._editing_new = False
            self._selected_id = new_tpl_id
            self._set_mode(self.MODE_EDIT)
            self._reload_templates()
            self.parent_app._set_status(f"Шаблон «{name}» сохранён из задачи #{tid} и открыт для доработки.")
        except Exception as exc:
            messagebox.showerror("Ошибка шаблона", str(exc), parent=self)

    def _delete_selected(self) -> None:
        if self._selected_id is None:
            return
        tpl = next((t for t in self._templates if t["id"] == self._selected_id), None)
        if tpl is None:
            return
        if not messagebox.askyesno("Удаление шаблона", f"Удалить шаблон «{tpl['name']}» безвозвратно?", parent=self):
            return
        self.parent_app.db.delete_template(self._selected_id)
        self._selected_id = None
        self._editing_new = False
        self._set_mode(self.MODE_USE)
        self._reload_templates()
        self.parent_app._set_status(f"Шаблон «{tpl['name']}» удалён.")

    def _export_templates_json(self) -> None:
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Экспорт библиотеки шаблонов (.json)",
            initialfile=f"LegalPlanner_Templates_{date.today().strftime('%Y%m%d')}.json",
            defaultextension=".json",
            filetypes=[("Шаблоны JSON (*.json)", "*.json")],
        )
        if not path:
            return
        try:
            res = self.parent_app.db.export_templates_to_json(path)
            messagebox.showinfo(
                "Экспорт завершён",
                f"Сохранено шаблонов: {res['count']}\nФайл: {res['path']}",
                parent=self,
            )
            self.parent_app._set_status(f"Экспортировано шаблонов в JSON: {res['count']}.")
        except Exception as exc:
            messagebox.showerror("Ошибка экспорта", str(exc), parent=self)

    def _import_templates_json(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Импорт шаблонов из файла (.json)",
            filetypes=[("Шаблоны JSON (*.json)", "*.json"), ("Все файлы (*.*)", "*.*")],
        )
        if not path:
            return
        try:
            res = self.parent_app.db.import_templates_from_json(path)
            self._refresh_directory_dropdowns()
            self.parent_app._reload_directories_ui(sync_opened_task=False)
            if res["imported_ids"]:
                self._selected_id = res["imported_ids"][0]
            self._editing_new = False
            self._set_mode(self.MODE_USE)
            self._reload_templates()
            messagebox.showinfo(
                "Импорт завершён",
                f"Импортировано шаблонов: {res['imported_count']}.",
                parent=self,
            )
            self.parent_app._set_status(f"Импортировано шаблонов из JSON: {res['imported_count']}.")
        except Exception as exc:
            messagebox.showerror("Ошибка импорта", str(exc), parent=self)

    def _refresh_directory_dropdowns(self) -> None:
        live_cats = self.parent_app.db.get_directory_names("category")
        live_prios = self.parent_app.db.get_directory_names("priority")
        if hasattr(self, "opt_tpl_cat_filter") and self.opt_tpl_cat_filter.winfo_exists():
            f_vals = ["Все", *live_cats]
            self.opt_tpl_cat_filter.configure(values=f_vals)
            if self.var_tpl_cat_filter.get() not in f_vals:
                self.var_tpl_cat_filter.set("Все")
        if hasattr(self, "opt_edit_cat") and self.opt_edit_cat.winfo_exists():
            self.opt_edit_cat.configure(values=live_cats)
            if self.var_edit_cat.get() not in live_cats and live_cats:
                self.var_edit_cat.set(live_cats[0])
        if hasattr(self, "opt_edit_prio") and self.opt_edit_prio.winfo_exists():
            self.opt_edit_prio.configure(values=live_prios)
            if self.var_edit_prio.get() not in live_prios and live_prios:
                self.var_edit_prio.set(live_prios[0])

    def _restore_defaults(self) -> None:
        added = self.parent_app.db.restore_default_templates()
        self._reload_templates()
        if added > 0:
            messagebox.showinfo(
                "Базовые шаблоны восстановлены",
                f"Добавлено недостающих встроенных шаблонов: {added}.\nПользовательские шаблоны не затронуты.",
                parent=self,
            )
        else:
            messagebox.showinfo(
                "Базовые шаблоны",
                "Все 4 встроенных юридических шаблона уже присутствуют в библиотеке.",
                parent=self,
            )


# =============================================================================
# Быстрое добавление записи в справочник и редактор справочников планера (v4.3)
# =============================================================================

DIRECTORY_TYPE_META: dict[str, dict[str, str]] = {
    "category": {
        "tab": "Категории",
        "title": "Категории дел",
        "singular": "категорию",
        "placeholder": "Например: Корпоративное право / Кадры и трудовые споры...",
        "style_key": "blue",
    },
    "status": {
        "tab": "Статусы",
        "title": "Статусы задач",
        "singular": "статус",
        "placeholder": "Например: Передано на подпись / Приостановлено...",
        "style_key": "green",
    },
    "priority": {
        "tab": "Приоритеты",
        "title": "Приоритеты задач",
        "singular": "приоритет",
        "placeholder": "Например: Срочный (контроль руководства)...",
        "style_key": "amber",
    },
    "counterparty": {
        "tab": "Контрагенты / Объекты",
        "title": "Справочник контрагентов, договоров и объектов",
        "singular": "контрагента / объект",
        "placeholder": "Например: ООО «СтройИнвест» / КН 23:43:0141005:279...",
        "style_key": "teal",
    },
}


class QuickAddDirectoryItemDialog(ctk.CTkToplevel):
    """Компактное модальное окно быстрого добавления новой записи справочника прямо из карточки задачи."""

    def __init__(
        self,
        parent: "LegalPlannerApp",
        dir_type: str,
        initial_name: str = "",
        on_created: Optional[Callable[[str], None]] = None,
    ) -> None:
        super().__init__(parent)
        self.parent_app = parent
        self.dir_type = dir_type
        self.on_created = on_created
        self._selected_color = "teal" if dir_type == "counterparty" else "blue"
        self._swatch_btns: dict[str, ctk.CTkButton] = {}

        meta = DIRECTORY_TYPE_META[dir_type]
        self.title(f"Добавить {meta['singular']}")
        self.geometry("460x255" if dir_type != "counterparty" else "480x195")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)
        self.bind("<Escape>", lambda _e: self.destroy())
        _bind_dialog_ru_hotkeys(self)

        palette = parent._get_palette()
        self.configure(fg_color=palette["app_bg"])

        box = ctk.CTkFrame(
            self,
            corner_radius=12,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        box.pack(fill="both", expand=True, padx=12, pady=12)
        box.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            box,
            text=f"Новая запись в справочник «{meta['tab']}»:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))

        self.entry_name = ctk.CTkEntry(
            box,
            height=32,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            placeholder_text=meta["placeholder"],
        )
        if initial_name.strip():
            self.entry_name.insert(0, initial_name.strip())
        self.entry_name.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
        self.parent_app._bind_context_menu(self.entry_name)
        self.entry_name.bind("<Return>", lambda _e: self._save())

        row_next = 2
        if dir_type != "counterparty":
            ctk.CTkLabel(
                box,
                text="Цвет пастельного бейджа:",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=palette["muted_text"],
                anchor="w",
            ).grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 4))

            sw_row = ctk.CTkFrame(box, fg_color="transparent")
            sw_row.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 10))
            is_dark = parent.appearance_mode == "Dark"
            for cspec in DIRECTORY_BADGE_COLORS:
                ck = cspec["key"]
                bg_c = cspec["dark_bg"] if is_dark else cspec["light_bg"]
                fg_c = cspec["dark_fg"] if is_dark else cspec["light_fg"]
                b = ctk.CTkButton(
                    sw_row,
                    text="●",
                    width=34,
                    height=26,
                    corner_radius=7,
                    font=ctk.CTkFont(size=13, weight="bold"),
                    fg_color=bg_c,
                    hover_color=bg_c,
                    text_color=fg_c,
                    border_width=2 if ck == self._selected_color else 1,
                    border_color=("#2563eb", "#60a5fa") if ck == self._selected_color else ("#94a3b8", "#475569"),
                    command=lambda k=ck: self._pick_color(k),
                )
                b.pack(side="left", padx=(0, 4))
                self._swatch_btns[ck] = b
            row_next = 4

        btns = ctk.CTkFrame(box, fg_color="transparent")
        btns.grid(row=row_next, column=0, sticky="ew", padx=14, pady=(2, 12))
        btns.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            btns,
            text="Добавить и выбрать",
            image=get_ui_icon("plus", "white", 15),
            compound="left",
            height=34,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#1e824c", "#1b5e3c"),
            hover_color=("#166c3e", "#22744a"),
            text_color="#ffffff",
            command=self._save,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            btns,
            text="Отмена",
            width=92,
            height=34,
            fg_color=("#cbd5e1", "#3b4252"),
            hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=self.destroy,
        ).grid(row=0, column=1)

        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        self.geometry(f"+{max(20, px + (pw - w) // 2)}+{max(20, py + (ph - h) // 2)}")
        self.after(25, lambda: _safe_focus_dialog(self, self.entry_name))

    def _pick_color(self, key: str) -> None:
        self._selected_color = key
        for ck, btn in self._swatch_btns.items():
            if btn.winfo_exists():
                btn.configure(
                    border_width=2 if ck == key else 1,
                    border_color=("#2563eb", "#60a5fa") if ck == key else ("#94a3b8", "#475569"),
                )

    def _save(self) -> None:
        raw = self.entry_name.get().strip()
        try:
            self.parent_app.db.add_directory_item(self.dir_type, raw, color_key=self._selected_color)
            clean_name = " ".join(raw.split()).strip()
            self.parent_app._reload_directories_ui(sync_opened_task=False)
            if self.on_created is not None:
                self.on_created(clean_name)
            self.parent_app._set_status(f"В справочник «{DIRECTORY_TYPE_META[self.dir_type]['tab']}» добавлено: «{clean_name}».")
            self.destroy()
        except Exception as exc:
            messagebox.showwarning("Справочник", str(exc), parent=self)


class CounterpartyPickerDialog(ctk.CTkToplevel):
    """Быстрый выбор контрагента, договора или кадастрового объекта из справочника."""

    def __init__(
        self,
        parent: "LegalPlannerApp",
        on_select: Callable[[str], None],
    ) -> None:
        super().__init__(parent)
        self.parent_app = parent
        self.on_select = on_select

        self.title("Выбор из справочника «Контрагенты / Объекты»")
        self.geometry("580x440")
        self.minsize(480, 360)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)
        self.bind("<Escape>", lambda _e: self.destroy())
        _bind_dialog_ru_hotkeys(self)

        palette = parent._get_palette()
        self.configure(fg_color=palette["app_bg"])
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 6))
        top.grid_columnconfigure(0, weight=1)

        self.var_q = tk.StringVar()
        self.entry_q = ctk.CTkEntry(
            top,
            textvariable=self.var_q,
            height=32,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            placeholder_text="🔍 Поиск по контрагенту, номеру договора, дела или кадастровому №...",
        )
        self.entry_q.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.parent_app._bind_context_menu(self.entry_q)
        self.var_q.trace_add("write", lambda *_a: self._render())

        ctk.CTkButton(
            top,
            text="Справочник",
            image=get_ui_icon("book", "indigo", 14),
            compound="left",
            width=116,
            height=32,
            fg_color=("#eceffd", "#1d2238"),
            hover_color=("#dce2fb", "#272e4c"),
            border_width=1,
            border_color=("#b4bfe8", "#3c4673"),
            text_color=("#3730a3", "#a5b4fc"),
            command=self._open_full_dir,
        ).grid(row=0, column=1)

        self.scroll_list = SmoothScrollableFrame(
            self,
            corner_radius=10,
            border_width=1,
            fg_color=palette["scroll_bg"],
            border_color=palette["surface_border"],
        )
        self.scroll_list.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
        self.scroll_list.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            self,
            text="Закрыть",
            width=96,
            height=30,
            fg_color=("#cbd5e1", "#3b4252"),
            hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=self.destroy,
        ).grid(row=2, column=0, sticky="e", padx=12, pady=(0, 10))

        self._render()
        self.update_idletasks()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        self.geometry(f"580x440+{max(20, px + (pw - 580) // 2)}+{max(20, py + (ph - 440) // 2)}")
        self.after(25, lambda: _safe_focus_dialog(self, self.entry_q))

    def _open_full_dir(self) -> None:
        self.destroy()
        DirectoriesDialog(self.parent_app, initial_type="counterparty")

    def _render(self) -> None:
        for ch in self.scroll_list.winfo_children():
            ch.destroy()
        palette = self.parent_app._get_palette()
        items = self.parent_app.db.get_directory_items("counterparty", search_query=self.var_q.get().strip())
        if not items:
            ctk.CTkLabel(
                self.scroll_list,
                text="Записей в справочнике контрагентов/объектов пока нет.\nВведите значение в карточке и нажмите кнопку «+» рядом с полем.",
                text_color=palette["muted_text"],
                justify="center",
            ).grid(row=0, column=0, pady=36, padx=12)
            return

        for idx, it in enumerate(items):
            box = ctk.CTkFrame(
                self.scroll_list,
                corner_radius=8,
                border_width=1,
                fg_color=palette["item_bg"],
                border_color=palette["item_border"],
                cursor="hand2",
            )
            box.grid(row=idx, column=0, sticky="ew", padx=2, pady=(0, 5))
            box.grid_columnconfigure(0, weight=1)

            l1 = ctk.CTkLabel(
                box,
                text=it["name"],
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=palette["item_bg"],
                text_color=palette["label_fg"],
                anchor="w",
                justify="left",
                wraplength=450,
                cursor="hand2",
            )
            l1.grid(row=0, column=0, sticky="ew", padx=10, pady=7)

            l2 = ctk.CTkLabel(
                box,
                text=f"Дел: {it['tasks_count']}",
                font=ctk.CTkFont(size=10),
                fg_color=palette["item_bg"],
                text_color=palette["muted_text"],
                anchor="e",
                cursor="hand2",
            )
            l2.grid(row=0, column=1, sticky="e", padx=(4, 10), pady=7)

            for w in (box, l1, l2):
                w.bind("<Button-1>", lambda _e, nm=it["name"]: self._choose(nm))

        self.scroll_list.sync_layout(reset_scroll=True)

    def _choose(self, name: str) -> None:
        self.on_select(name)
        self.destroy()


class DirectoriesDialog(ctk.CTkToplevel):
    """
    Полноценный редактор всех справочников планера (v4.3):
      - 4 справочника: Категории, Статусы, Приоритеты, Контрагенты / Объекты;
      - Добавление новых записей, переименование (с автообновлением во всех задачах и шаблонах),
        выбор пастельного цвета бейджа, изменение порядка (▲/▼) и безопасное удаление
        с переносом привязанных задач/шаблонов на другую запись справочника;
      - Защита системных значений статусов/приоритетов от случайного удаления;
      - Восстановление базовых значений и обмен справочниками через .json.
    """

    TAB_NAMES: dict[str, str] = {
        "category": "Категории",
        "status": "Статусы",
        "priority": "Приоритеты",
        "counterparty": "Контрагенты / Объекты",
    }
    TAB_TO_TYPE: dict[str, str] = {v: k for k, v in TAB_NAMES.items()}

    def __init__(
        self,
        parent: "LegalPlannerApp",
        initial_type: str = "category",
        owner: Optional[tk.Misc] = None,
    ) -> None:
        self._owner = owner if owner is not None else parent
        super().__init__(self._owner)
        self.parent_app = parent
        self._cur_type: str = initial_type if initial_type in DIRECTORY_TYPE_META else "category"
        self._items: list[dict[str, Any]] = []
        self._editing_item: Optional[dict[str, Any]] = None
        self._selected_color: str = "blue"
        self._swatch_btns: dict[str, ctk.CTkButton] = {}

        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self._win_w = min(1020, max(880, sw - 100))
        self._win_h = min(680, max(560, sh - 100))

        self.title("Справочники Юридического планера")
        self.geometry(f"{self._win_w}x{self._win_h}")
        self.minsize(860, 540)
        self.transient(self._owner)
        self.grab_set()
        apply_window_icon(self)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.bind("<Escape>", lambda _e: self._close())
        self.bind("<Control-KeyPress>", self._on_ctrl_keypress)

        self._build_ui()
        self.dir_tabs.set(self.TAB_NAMES[self._cur_type])
        self._reload_list()

        self.update_idletasks()
        px, py = self._owner.winfo_rootx(), self._owner.winfo_rooty()
        pw, ph = self._owner.winfo_width(), self._owner.winfo_height()
        self.geometry(
            f"{self._win_w}x{self._win_h}+{max(16, px + (pw - self._win_w) // 2)}+{max(16, py + (ph - self._win_h) // 2)}"
        )
        self.after(25, lambda: _safe_focus_dialog(self))

    def _close(self) -> None:
        owner = self._owner
        self.destroy()
        if owner is not None and owner is not self.parent_app and owner.winfo_exists():
            try:
                owner.grab_set()
                owner.focus_force()
            except tk.TclError:
                pass

    def _on_ctrl_keypress(self, event: tk.Event) -> Optional[str]:
        if event.state & 0x20000:
            return None
        widget = self.focus_get()
        if not isinstance(widget, (tk.Entry, tk.Text)):
            return None
        keycode = event.keycode
        keysym_lower = (event.keysym or "").lower()
        if keycode == 65:
            self.parent_app._select_all_in_widget(widget)
            return "break"
        if keysym_lower in ("c", "v", "x"):
            return None
        if keycode == 67:
            widget.event_generate("<<Copy>>")
            return "break"
        if keycode == 86:
            widget.event_generate("<<Paste>>")
            return "break"
        if keycode == 88:
            widget.event_generate("<<Cut>>")
            return "break"
        return None

    def _build_ui(self) -> None:
        palette = self.parent_app._get_palette()
        self.configure(fg_color=palette["app_bg"])

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        top = ctk.CTkFrame(
            self,
            corner_radius=12,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        top.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 8))
        top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            top,
            text="  Редактор справочников планера",
            image=get_ui_icon("book", "indigo", 20),
            compound="left",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=12, pady=8)

        top_acts = ctk.CTkFrame(top, fg_color="transparent")
        top_acts.grid(row=0, column=1, sticky="e", padx=10, pady=8)

        ctk.CTkButton(
            top_acts,
            text="Базовые значения",
            image=get_ui_icon("restore", "slate", 14),
            compound="left",
            width=142,
            height=30,
            corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#f1f5f9", "#1e293b"),
            hover_color=("#e2e8f0", "#334155"),
            border_width=1,
            border_color=("#cbd5e1", "#334155"),
            text_color=("#334155", "#cbd5e1"),
            command=self._restore_defaults,
        ).pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            top_acts,
            text="Экспорт .json",
            image=get_ui_icon("export", "blue", 14),
            compound="left",
            width=114,
            height=30,
            corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            border_width=1,
            border_color=("#9ebce4", "#304a6e"),
            text_color=("#1e40af", "#93c5fd"),
            command=self._export_json,
        ).pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            top_acts,
            text="Импорт .json",
            image=get_ui_icon("import", "violet", 14),
            compound="left",
            width=112,
            height=30,
            corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#f1ebfa", "#241d36"),
            hover_color=("#e3d6f6", "#31274a"),
            border_width=1,
            border_color=("#c3afe2", "#473a66"),
            text_color=("#5b21b6", "#d8b4fe"),
            command=self._import_json,
        ).pack(side="left")

        tab_bar_wrap = ctk.CTkFrame(
            self,
            corner_radius=11,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        tab_bar_wrap.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))
        tab_bar_wrap.grid_columnconfigure(0, weight=1)

        self.var_dir_tab = tk.StringVar(value=self.TAB_NAMES[self._cur_type])
        self.dir_tabs = DistinctButtonGroup(
            tab_bar_wrap,
            values=list(self.TAB_NAMES.values()),
            variable=self.var_dir_tab,
            command=self._on_tab_changed,
            height=34,
            corner_radius=9,
            gap=8,
            button_widths={
                "Категории": 152,
                "Статусы": 142,
                "Приоритеты": 154,
                "Контрагенты / Объекты": 218,
            },
            style_keys={
                "Категории": "blue",
                "Статусы": "green",
                "Приоритеты": "amber",
                "Контрагенты / Объекты": "teal",
            },
            theme_mode=self.parent_app.appearance_mode,
            surface_bg=palette["surface_bg"],
        )
        self.dir_tabs.set_button_icons("Категории", *get_ui_icon_pair("cards", "blue", 15))
        self.dir_tabs.set_button_icons("Статусы", *get_ui_icon_pair("check_circle", "green", 15))
        self.dir_tabs.set_button_icons("Приоритеты", *get_ui_icon_pair("bell", "amber", 15))
        self.dir_tabs.set_button_icons("Контрагенты / Объекты", *get_ui_icon_pair("book", "teal", 15))
        self.dir_tabs.grid(row=0, column=0, sticky="w", padx=10, pady=8)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))
        body.grid_columnconfigure(0, weight=7, uniform="dir_cols")
        body.grid_columnconfigure(1, weight=5, uniform="dir_cols")
        body.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(
            body,
            corner_radius=12,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(2, weight=1)

        self.lbl_list_hdr = ctk.CTkLabel(
            left,
            text="Записи справочника (0)",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        )
        self.lbl_list_hdr.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 6))

        self.var_search = tk.StringVar()
        self.entry_search = ctk.CTkEntry(
            left,
            textvariable=self.var_search,
            height=30,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            placeholder_text="🔍 Поиск по справочнику...",
        )
        self.entry_search.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 7))
        self.parent_app._bind_context_menu(self.entry_search)
        self.var_search.trace_add("write", lambda *_a: self._reload_list())

        self.scroll_items = SmoothScrollableFrame(
            left,
            corner_radius=9,
            border_width=1,
            fg_color=palette["scroll_bg"],
            bg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        self.scroll_items.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0, 10))
        self.scroll_items.grid_columnconfigure(0, weight=1)

        right = ctk.CTkFrame(
            body,
            corner_radius=12,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        right.grid_columnconfigure(0, weight=1)

        self.lbl_form_hdr = ctk.CTkLabel(
            right,
            text="Добавить новую запись",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        )
        self.lbl_form_hdr.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))

        self.lbl_form_note = ctk.CTkLabel(
            right,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=palette["muted_text"],
            anchor="w",
            justify="left",
            wraplength=360,
        )
        self.lbl_form_note.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))

        ctk.CTkLabel(
            right,
            text="Наименование *:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        ).grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 3))

        self.entry_name = ctk.CTkEntry(
            right,
            height=32,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
        )
        self.entry_name.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 10))
        self.parent_app._bind_context_menu(self.entry_name)
        self.entry_name.bind("<Return>", lambda _e: self._save_item())
        self.entry_name.bind("<KeyRelease>", lambda _e: self._update_badge_preview())

        self.color_section = ctk.CTkFrame(right, fg_color="transparent")
        self.color_section.grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 10))
        self.color_section.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.color_section,
            text="Цвет пастельного бейджа:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 5))

        sw_grid = ctk.CTkFrame(self.color_section, fg_color="transparent")
        sw_grid.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        is_dark = self.parent_app.appearance_mode == "Dark"
        for cspec in DIRECTORY_BADGE_COLORS:
            ck = cspec["key"]
            bg_c = cspec["dark_bg"] if is_dark else cspec["light_bg"]
            fg_c = cspec["dark_fg"] if is_dark else cspec["light_fg"]
            b = ctk.CTkButton(
                sw_grid,
                text="●",
                width=34,
                height=26,
                corner_radius=7,
                font=ctk.CTkFont(size=13, weight="bold"),
                fg_color=bg_c,
                hover_color=bg_c,
                text_color=fg_c,
                border_width=1,
                border_color=("#94a3b8", "#475569"),
                command=lambda k=ck: self._select_color(k),
            )
            b.pack(side="left", padx=(0, 4))
            self._swatch_btns[ck] = b

        prev_box = ctk.CTkFrame(
            self.color_section,
            corner_radius=8,
            border_width=1,
            fg_color=palette["scroll_bg"],
            border_color=palette["surface_border"],
        )
        prev_box.grid(row=2, column=0, sticky="ew")
        ctk.CTkLabel(
            prev_box,
            text="Предпросмотр бейджа:",
            font=ctk.CTkFont(size=11),
            text_color=palette["muted_text"],
        ).pack(side="left", padx=(10, 8), pady=8)

        self.lbl_badge_preview = ctk.CTkLabel(
            prev_box,
            text=" Пример записи ",
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=6,
            height=22,
        )
        self.lbl_badge_preview.pack(side="left", pady=8)

        self.var_propagate = tk.BooleanVar(value=True)
        self.chk_propagate = ctk.CTkCheckBox(
            right,
            text="Обновить во всех существующих задачах и шаблонах",
            variable=self.var_propagate,
            font=ctk.CTkFont(size=11),
            text_color=palette["label_fg"],
            border_width=2,
            border_color=("#64748b", "#64748b"),
            fg_color=("#2563eb", "#2563eb"),
        )
        self.chk_propagate.grid(row=5, column=0, sticky="w", padx=14, pady=(0, 10))

        form_btns = ctk.CTkFrame(right, fg_color="transparent")
        form_btns.grid(row=6, column=0, sticky="ew", padx=14, pady=(0, 10))
        form_btns.grid_columnconfigure(0, weight=1)

        self.btn_save = ctk.CTkButton(
            form_btns,
            text="Добавить в справочник",
            image=get_ui_icon("plus", "white", 15),
            compound="left",
            height=36,
            corner_radius=9,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#1e824c", "#1b5e3c"),
            hover_color=("#166c3e", "#22744a"),
            text_color="#ffffff",
            command=self._save_item,
        )
        self.btn_save.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.btn_cancel_edit = ctk.CTkButton(
            form_btns,
            text="Отмена",
            width=90,
            height=36,
            corner_radius=9,
            fg_color=("#cbd5e1", "#3b4252"),
            hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=self._reset_form,
        )
        self.btn_cancel_edit.grid(row=0, column=1)
        self.btn_cancel_edit.grid_remove()

        ctk.CTkButton(
            right,
            text="Закрыть окно справочников",
            height=32,
            corner_radius=8,
            fg_color="transparent",
            border_width=1,
            border_color=("#94a3b8", "#475569"),
            hover_color=("#e2e8f0", "#334155"),
            text_color=("#334155", "#cbd5e1"),
            command=self._close,
        ).grid(row=7, column=0, sticky="sew", padx=14, pady=(16, 12))

    def _on_tab_changed(self, tab_label: str) -> None:
        self._cur_type = self.TAB_TO_TYPE.get(tab_label, "category")
        self.var_search.set("")
        self._reset_form()
        self._reload_list()

    def _select_color(self, key: str) -> None:
        self._selected_color = key
        for ck, btn in self._swatch_btns.items():
            if btn.winfo_exists():
                btn.configure(
                    border_width=2 if ck == key else 1,
                    border_color=("#2563eb", "#60a5fa") if ck == key else ("#94a3b8", "#475569"),
                )
        self._update_badge_preview()

    def _update_badge_preview(self) -> None:
        if not hasattr(self, "lbl_badge_preview") or not self.lbl_badge_preview.winfo_exists():
            return
        is_dark = self.parent_app.appearance_mode == "Dark"
        cspec = DIRECTORY_BADGE_COLOR_MAP.get(self._selected_color, DIRECTORY_BADGE_COLORS[1])
        bg_c = cspec["dark_bg"] if is_dark else cspec["light_bg"]
        fg_c = cspec["dark_fg"] if is_dark else cspec["light_fg"]
        txt = self.entry_name.get().strip() or "Пример записи"
        self.lbl_badge_preview.configure(text=f" {txt} ", fg_color=bg_c, text_color=fg_c)

    def _reset_form(self) -> None:
        self._editing_item = None
        meta = DIRECTORY_TYPE_META[self._cur_type]
        self.lbl_form_hdr.configure(text=f"Добавить {meta['singular']}")
        self.lbl_form_note.configure(
            text="Новая запись сразу станет доступна во всех выпадающих списках планера."
        )
        self.entry_name.configure(state="normal", placeholder_text=meta["placeholder"])
        self.entry_name.delete(0, "end")
        self.btn_save.configure(
            text="Добавить в справочник",
            image=get_ui_icon("plus", "white", 15),
            fg_color=("#1e824c", "#1b5e3c"),
            hover_color=("#166c3e", "#22744a"),
        )
        self.btn_cancel_edit.grid_remove()

        if self._cur_type == "counterparty":
            self.color_section.grid_remove()
        else:
            self.color_section.grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 10))
            default_ck = "teal" if self._cur_type == "counterparty" else "blue"
            self._select_color(default_ck)

    def _begin_edit(self, item: dict[str, Any]) -> None:
        self._editing_item = dict(item)
        is_sys = bool(item.get("is_system"))
        self.lbl_form_hdr.configure(
            text="Настройка системного элемента" if is_sys else "Редактирование записи справочника"
        )
        if is_sys:
            self.lbl_form_note.configure(
                text="Системное значение защищено от переименования (к нему привязаны счётчики дашборда), но вы можете выбрать любой цвет бейджа."
            )
        else:
            self.lbl_form_note.configure(
                text=f"Используется в задачах: {item['tasks_count']}, в шаблонах: {item['templates_count']}."
            )

        self.entry_name.configure(state="normal")
        self.entry_name.delete(0, "end")
        self.entry_name.insert(0, item["name"])
        if is_sys:
            self.entry_name.configure(state="disabled")

        if self._cur_type != "counterparty":
            self.color_section.grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 10))
            self._select_color(item.get("color_key") or "blue")
        else:
            self.color_section.grid_remove()

        self.btn_save.configure(
            text="Сохранить изменения",
            image=get_ui_icon("save", "white", 15),
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#1e40af"),
        )
        self.btn_cancel_edit.grid(row=0, column=1)
        if not is_sys:
            self.entry_name.focus_set()

    def _reload_list(self) -> None:
        for ch in self.scroll_items.winfo_children():
            ch.destroy()

        q = self.var_search.get().strip() if hasattr(self, "var_search") else ""
        self._items = self.parent_app.db.get_directory_items(self._cur_type, search_query=q)
        meta = DIRECTORY_TYPE_META[self._cur_type]
        self.lbl_list_hdr.configure(text=f"{meta['title']} ({len(self._items)})")

        palette = self.parent_app._get_palette()
        is_dark = self.parent_app.appearance_mode == "Dark"

        if not self._items:
            ctk.CTkLabel(
                self.scroll_items,
                text="Записей не найдено.\nДобавьте новую запись в форме справа.",
                text_color=palette["muted_text"],
                justify="center",
            ).grid(row=0, column=0, pady=34, padx=12)
            return

        total = len(self._items)
        can_reorder = not bool(q)

        for idx, it in enumerate(self._items):
            did = int(it["id"])
            is_ed = self._editing_item is not None and int(self._editing_item["id"]) == did
            bg = ("#172438" if is_dark else "#e8f1fc") if is_ed else palette["item_bg"]
            bd = ("#60a5fa" if is_dark else "#2563eb") if is_ed else palette["item_border"]

            row = ctk.CTkFrame(
                self.scroll_items,
                corner_radius=8,
                border_width=2 if is_ed else 1,
                fg_color=bg,
                border_color=bd,
            )
            row.grid(row=idx, column=0, sticky="ew", padx=2, pady=(0, 5))
            row.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(
                row,
                text=f"{idx + 1}.",
                width=24,
                font=ctk.CTkFont(size=11, weight="bold"),
                fg_color=bg,
                text_color=palette["muted_text"],
            ).grid(row=0, column=0, padx=(8, 4), pady=7)

            left_info = ctk.CTkFrame(row, fg_color=bg)
            left_info.grid(row=0, column=1, sticky="ew", padx=(0, 6), pady=5)
            left_info.grid_columnconfigure(0, weight=1)

            cspec = DIRECTORY_BADGE_COLOR_MAP.get(it.get("color_key") or "blue", DIRECTORY_BADGE_COLORS[1])
            p_bg = cspec["dark_bg"] if is_dark else cspec["light_bg"]
            p_fg = cspec["dark_fg"] if is_dark else cspec["light_fg"]

            top_l = ctk.CTkFrame(left_info, fg_color=bg)
            top_l.grid(row=0, column=0, sticky="w")

            if self._cur_type == "counterparty":
                ctk.CTkLabel(
                    top_l,
                    text=it["name"],
                    font=ctk.CTkFont(size=12, weight="bold"),
                    fg_color=bg,
                    text_color=palette["label_fg"],
                    anchor="w",
                    justify="left",
                    wraplength=330,
                ).pack(side="left")
            else:
                ctk.CTkLabel(
                    top_l,
                    text=f" {it['name']} ",
                    font=ctk.CTkFont(size=11, weight="bold"),
                    fg_color=p_bg,
                    bg_color=bg,
                    text_color=p_fg,
                    corner_radius=6,
                    height=22,
                ).pack(side="left")

            if it.get("is_system"):
                ctk.CTkLabel(
                    top_l,
                    text=" Системный ",
                    image=get_ui_icon("lock", "muted", 11),
                    compound="left",
                    font=ctk.CTkFont(size=10, weight="bold"),
                    fg_color=("#e2e8f0", "#1e293b"),
                    bg_color=bg,
                    text_color=("#475569", "#94a3b8"),
                    corner_radius=5,
                    height=20,
                ).pack(side="left", padx=(6, 0))

            trash_cnt = int(it.get("trash_tasks_count") or 0)
            tasks_lbl = (
                f"Задач: {it['tasks_count']} (+{trash_cnt} в корзине)"
                if trash_cnt > 0
                else f"Задач: {it['tasks_count']}"
            )
            usage_parts = [tasks_lbl]
            if self._cur_type in ("category", "priority"):
                usage_parts.append(f"Шаблонов: {it['templates_count']}")
            ctk.CTkLabel(
                left_info,
                text="  •  ".join(usage_parts),
                font=ctk.CTkFont(size=10),
                fg_color=bg,
                text_color=palette["muted_text"],
                anchor="w",
            ).grid(row=1, column=0, sticky="w", pady=(2, 0))

            act = ctk.CTkFrame(row, fg_color=bg)
            act.grid(row=0, column=2, sticky="e", padx=(0, 6), pady=6)

            sm_btn: dict[str, Any] = {
                "width": 24,
                "height": 24,
                "corner_radius": 5,
                "font": ctk.CTkFont(size=10, weight="bold"),
                "fg_color": ("#f1f5f9", "#1e293b"),
                "hover_color": ("#dbeafe", "#334155"),
                "text_color": ("#334155", "#e2e8f0"),
            }
            ctk.CTkButton(
                act,
                text="▲",
                state="normal" if (can_reorder and idx > 0) else "disabled",
                command=lambda i=did: self._move_item(i, -1),
                **sm_btn,
            ).pack(side="left", padx=1)

            ctk.CTkButton(
                act,
                text="▼",
                state="normal" if (can_reorder and idx < total - 1) else "disabled",
                command=lambda i=did: self._move_item(i, 1),
                **sm_btn,
            ).pack(side="left", padx=1)

            btn_dir_ed = ctk.CTkButton(
                act,
                text="",
                image=get_ui_icon("edit", "blue", 13),
                width=26,
                height=24,
                corner_radius=5,
                fg_color=("#e8f1fc", "#172438"),
                hover_color=("#d5e6fa", "#1e314d"),
                command=lambda item_obj=dict(it): self._begin_edit(item_obj),
            )
            btn_dir_ed.pack(side="left", padx=(3, 2))
            attach_tooltip(btn_dir_ed, f"Редактировать «{it['name']}»\nИзменить название или цвет пастельного бейджа")

            is_sys = bool(it.get("is_system"))
            btn_dir_del = ctk.CTkButton(
                act,
                text="",
                image=get_ui_icon("trash", "muted" if is_sys else "red", 13),
                width=26,
                height=24,
                corner_radius=5,
                fg_color="transparent" if is_sys else ("#fcecef", "#361720"),
                hover_color=("#f9d4dc", "#4a1e2b"),
                state="disabled" if is_sys else "normal",
                command=lambda item_obj=dict(it): self._delete_item(item_obj),
            )
            btn_dir_del.pack(side="left")
            attach_tooltip(
                btn_dir_del,
                f"Системное значение «{it['name']}» защищено от удаления"
                if is_sys
                else f"Удалить «{it['name']}» из справочника",
            )

        self.scroll_items.sync_layout(reset_scroll=False)

    def _move_item(self, item_id: int, delta: int) -> None:
        if self.parent_app.db.move_directory_item(item_id, delta):
            self._reload_list()
            self.parent_app._reload_directories_ui(sync_opened_task=False)

    def _save_item(self) -> None:
        raw_name = self.entry_name.get().strip()
        try:
            if self._editing_item is None:
                self.parent_app.db.add_directory_item(
                    self._cur_type,
                    raw_name,
                    color_key=self._selected_color,
                )
                self._reset_form()
                self._reload_list()
                self.parent_app._reload_directories_ui(sync_opened_task=False)
                self.parent_app._set_status(f"Добавлена новая запись в справочник: «{raw_name}».")
            else:
                res = self.parent_app.db.update_directory_item(
                    item_id=int(self._editing_item["id"]),
                    new_name=raw_name,
                    color_key=self._selected_color,
                    propagate=bool(self.var_propagate.get()),
                )
                self._reset_form()
                self._reload_list()
                self.parent_app._reload_directories_ui()
                extra = ""
                if res["updated_tasks"] > 0 or res["updated_templates"] > 0:
                    extra = f" (обновлено задач: {res['updated_tasks']}, шаблонов: {res['updated_templates']})"
                self.parent_app._set_status(f"Запись справочника сохранена: «{res['new_name']}»{extra}.")
        except Exception as exc:
            messagebox.showwarning("Справочники", str(exc), parent=self)

    def _delete_item(self, item: dict[str, Any]) -> None:
        did = int(item["id"])
        nm = str(item["name"])
        usage = int(item.get("usage_total") or 0)

        replacement: Optional[str] = None
        if usage > 0:
            others = [n for n in self.parent_app.db.get_directory_names(self._cur_type) if n != nm]
            if self._cur_type in ("category", "status", "priority"):
                if not others:
                    messagebox.showwarning("Удаление невозможно", "В справочнике должна остаться хотя бы одна запись.", parent=self)
                    return
                repl_dlg = _DirectoryReplacementDialog(
                    self,
                    item_name=nm,
                    tasks_cnt=int(item["tasks_count"]),
                    templates_cnt=int(item["templates_count"]),
                    candidates=others,
                    trash_tasks_cnt=int(item.get("trash_tasks_count") or 0),
                )
                self.wait_window(repl_dlg)
                if not repl_dlg.chosen_target:
                    return
                replacement = repl_dlg.chosen_target
            else:
                tr_c = int(item.get("trash_tasks_count") or 0)
                cnt_txt = (
                    f"{item['tasks_count']} шт. (+{tr_c} в корзине)"
                    if tr_c > 0
                    else f"{item['tasks_count']} шт."
                )
                if not messagebox.askyesno(
                    "Удаление контрагента / объекта",
                    f"Удалить «{nm}» из справочника?\n"
                    f"В существующих задачах ({cnt_txt}) текст поля останется без изменений.",
                    parent=self,
                ):
                    return
        else:
            if not messagebox.askyesno(
                "Удаление записи справочника",
                f"Удалить «{nm}» из справочника?",
                parent=self,
            ):
                return

        try:
            res = self.parent_app.db.delete_directory_item(did, replacement_name=replacement)
            if self._editing_item is not None and int(self._editing_item["id"]) == did:
                self._reset_form()
            self._reload_list()
            self.parent_app._reload_directories_ui()
            self.parent_app._set_status(f"Запись «{res['deleted_name']}» удалена из справочника.")
        except Exception as exc:
            messagebox.showerror("Ошибка удаления", str(exc), parent=self)

    def _restore_defaults(self) -> None:
        added = self.parent_app.db.restore_default_directories()
        self._reload_list()
        self.parent_app._reload_directories_ui(sync_opened_task=False)
        if added > 0:
            messagebox.showinfo(
                "Базовые справочники восстановлены",
                f"Добавлено недостающих базовых записей: {added}.\nПользовательские записи не затронуты.",
                parent=self,
            )
        else:
            messagebox.showinfo(
                "Базовые справочники",
                "Все базовые значения справочников уже присутствуют.",
                parent=self,
            )

    def _export_json(self) -> None:
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Экспорт справочников планера (.json)",
            initialfile=f"LegalPlanner_Directories_{date.today().strftime('%Y%m%d')}.json",
            defaultextension=".json",
            filetypes=[("Справочники JSON (*.json)", "*.json")],
        )
        if not path:
            return
        try:
            res = self.parent_app.db.export_directories_to_json(path)
            messagebox.showinfo(
                "Экспорт завершён",
                f"Сохранено записей справочников: {res['count']}\nФайл: {res['path']}",
                parent=self,
            )
        except Exception as exc:
            messagebox.showerror("Ошибка экспорта", str(exc), parent=self)

    def _import_json(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Импорт справочников из файла (.json)",
            filetypes=[("Справочники JSON (*.json)", "*.json"), ("Все файлы (*.*)", "*.*")],
        )
        if not path:
            return
        try:
            res = self.parent_app.db.import_directories_from_json(path)
            self._reload_list()
            self.parent_app._reload_directories_ui(sync_opened_task=False)
            messagebox.showinfo(
                "Импорт завершён",
                f"Добавлено новых записей в справочники: {res['imported_count']}.",
                parent=self,
            )
        except Exception as exc:
            messagebox.showerror("Ошибка импорта", str(exc), parent=self)


class _DirectoryReplacementDialog(ctk.CTkToplevel):
    """Выбор значения справочника для переноса привязанных задач/шаблонов перед удалением записи."""

    def __init__(
        self,
        parent: DirectoriesDialog,
        item_name: str,
        tasks_cnt: int,
        templates_cnt: int,
        candidates: list[str],
        trash_tasks_cnt: int = 0,
    ) -> None:
        super().__init__(parent)
        self._owner_parent = parent
        self.chosen_target: Optional[str] = None
        self.title("Перенос задач перед удалением")
        self.geometry("475x230")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.bind("<Escape>", lambda _e: self._close())

        box = ctk.CTkFrame(self, corner_radius=12)
        box.pack(fill="both", expand=True, padx=12, pady=12)
        box.grid_columnconfigure(0, weight=1)

        usage_bits = [f"активных задач: {tasks_cnt}"]
        if trash_tasks_cnt > 0:
            usage_bits.append(f"в корзине: {trash_tasks_cnt}")
        if templates_cnt > 0:
            usage_bits.append(f"шаблонов: {templates_cnt}")

        ctk.CTkLabel(
            box,
            text=f"Запись «{item_name}» используется ({', '.join(usage_bits)}).\nВыберите, на какое значение перенести их:",
            font=ctk.CTkFont(size=12),
            anchor="w",
            justify="left",
            wraplength=430,
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 8))

        self.var_target = tk.StringVar(value=candidates[0])
        wrap, _opt = create_bordered_option_menu(
            box,
            values=candidates,
            variable=self.var_target,
            theme_mode=parent.parent_app.appearance_mode,
            height=32,
        )
        wrap.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 12))

        btns = ctk.CTkFrame(box, fg_color="transparent")
        btns.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 12))
        btns.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            btns,
            text="Перенести и удалить",
            image=get_ui_icon("trash", "white", 14),
            compound="left",
            height=34,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#dc2626", "#b91c1c"),
            hover_color=("#b91c1c", "#991b1b"),
            text_color="#ffffff",
            command=self._confirm,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            btns,
            text="Отмена",
            width=92,
            height=34,
            fg_color=("#cbd5e1", "#3b4252"),
            hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=self._close,
        ).grid(row=0, column=1)

        self.update_idletasks()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        self.geometry(f"475x230+{max(20, px + (pw - 475) // 2)}+{max(20, py + (ph - 230) // 2)}")
        self.after(25, lambda: _safe_focus_dialog(self))

    def _close(self) -> None:
        owner = self._owner_parent
        self.destroy()
        if isinstance(owner, tk.Toplevel) and owner.winfo_exists():
            try:
                owner.grab_set()
                owner.focus_force()
            except tk.TclError:
                pass

    def _confirm(self) -> None:
        self.chosen_target = self.var_target.get().strip()
        self._close()


# =============================================================================
# Диалог клонирования (дублирования) задачи (v3.8)
# =============================================================================

class DuplicateTaskDialog(ctk.CTkToplevel):
    """Компактное окно настроек копирования задачи."""

    def __init__(self, parent: "LegalPlannerApp", task: dict[str, Any]) -> None:
        super().__init__(parent)
        self.parent_app = parent
        self.task = task

        self.title(f"Дублировать задачу #{task['id']}")
        self.geometry("480x270")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)
        self.bind("<Escape>", lambda _e: self.destroy())
        _bind_dialog_ru_hotkeys(self)

        box = ctk.CTkFrame(self, corner_radius=10)
        box.pack(fill="both", expand=True, padx=12, pady=12)
        box.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            box, text="Наименование новой копии:", font=ctk.CTkFont(size=12, weight="bold"), anchor="w"
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 3))

        self.entry_title = ctk.CTkEntry(box, height=30, fg_color=INPUT_BG, border_color=INPUT_BORDER)
        self.entry_title.insert(0, f"{task['title']} (копия)")
        self.entry_title.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 10))
        self.parent_app._bind_context_menu(self.entry_title)

        self.var_copy_subs = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            box, text=f"Копировать этапы задачи ({task.get('subtasks_total', 0)} шт.)",
            variable=self.var_copy_subs, font=ctk.CTkFont(size=12)
        ).grid(row=2, column=0, sticky="w", padx=12, pady=(0, 6))

        self.var_reset_done = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            box, text="Сбросить галочки выполнения у скопированных этапов",
            variable=self.var_reset_done, font=ctk.CTkFont(size=12)
        ).grid(row=3, column=0, sticky="w", padx=12, pady=(0, 6))

        self.var_clear_dl = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            box, text="Очистить дедлайн в новой копии",
            variable=self.var_clear_dl, font=ctk.CTkFont(size=12)
        ).grid(row=4, column=0, sticky="w", padx=12, pady=(0, 12))

        btns = ctk.CTkFrame(box, fg_color="transparent")
        btns.grid(row=5, column=0, sticky="ew", padx=12, pady=(0, 10))
        btns.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            btns, text="Создать копию", image=get_ui_icon("copy", "white", 15), compound="left",
            height=32, font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#2563eb", "#1d4ed8"), hover_color=("#1d4ed8", "#1e40af"),
            command=self._do_clone
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            btns, text="Отмена", width=92, height=32,
            fg_color=("#cbd5e1", "#3b4252"), hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"), command=self.destroy
        ).grid(row=0, column=1)

        self.update_idletasks()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        self.geometry(f"480x270+{max(20, px + (pw - 480) // 2)}+{max(20, py + (ph - 270) // 2)}")
        self.after(25, lambda: _safe_focus_dialog(self))

    def _do_clone(self) -> None:
        try:
            new_id = self.parent_app.db.duplicate_task(
                source_task_id=int(self.task["id"]),
                copy_subtasks=bool(self.var_copy_subs.get()),
                reset_subtasks_done=bool(self.var_reset_done.get()),
                clear_deadline=bool(self.var_clear_dl.get()),
                new_title=self.entry_title.get().strip(),
            )
            self.destroy()
            self.parent_app._refresh_all(keep_selection_id=new_id, keep_scroll=False)
            self.parent_app._navigate_to_task(new_id, target_tab=self.parent_app.TAB_CARD)
            self.parent_app._set_status(f"Создана копия задачи: #{new_id} (из #{self.task['id']}).")
        except Exception as exc:
            messagebox.showerror("Ошибка копирования", str(exc), parent=self)


# =============================================================================
# Диалог добавления связанного дела (блок «Связанные дела» — v3.8)
# =============================================================================

class LinkTaskDialog(ctk.CTkToplevel):
    """Быстрый выбор существующей задачи для двусторонней связи с текущим делом."""

    def __init__(self, parent: "LegalPlannerApp", source_task_id: int) -> None:
        super().__init__(parent)
        self.parent_app = parent
        self.source_task_id = int(source_task_id)
        already = {int(x["id"]) for x in parent.db.get_linked_tasks(self.source_task_id)}
        already.add(self.source_task_id)
        self._candidates = [t for t in parent.db.get_tasks(hide_completed=False) if int(t["id"]) not in already]

        self.title(f"Связать задачу #{self.source_task_id} с другим делом")
        self.geometry("620x480")
        self.minsize(520, 400)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)
        self.bind("<Escape>", lambda _e: self.destroy())
        _bind_dialog_ru_hotkeys(self)

        self._build_ui()
        self._render_list()
        self.update_idletasks()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        self.geometry(f"620x480+{max(20, px + (pw - 620) // 2)}+{max(20, py + (ph - 480) // 2)}")
        self.after(25, lambda: _safe_focus_dialog(self, self.entry_q))

    def _build_ui(self) -> None:
        palette = self.parent_app._get_palette()
        self.configure(fg_color=palette["app_bg"])
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 6))
        top.grid_columnconfigure(0, weight=1)

        self.var_q = tk.StringVar()
        self.entry_q = ctk.CTkEntry(
            top, textvariable=self.var_q, height=32, fg_color=INPUT_BG, border_color=INPUT_BORDER,
            placeholder_text="🔍 Найти задачу по #ID, наименованию или контрагенту..."
        )
        self.entry_q.grid(row=0, column=0, sticky="ew")
        self.parent_app._bind_context_menu(self.entry_q)
        self.var_q.trace_add("write", lambda *_a: self._render_list())

        self.scroll_cand = SmoothScrollableFrame(
            self, corner_radius=10, border_width=1,
            fg_color=palette["scroll_bg"], border_color=palette["surface_border"]
        )
        self.scroll_cand.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
        self.scroll_cand.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            self, text="Закрыть", width=96, height=30,
            fg_color=("#cbd5e1", "#3b4252"), hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"), command=self.destroy
        ).grid(row=2, column=0, sticky="e", padx=12, pady=(0, 10))

    def _render_list(self) -> None:
        for ch in self.scroll_cand.winfo_children():
            ch.destroy()
        palette = self.parent_app._get_palette()
        q = self.var_q.get().strip().casefold()
        shown = []
        for t in self._candidates:
            hay = f"#{t['id']} {t['title']} {t.get('entity_ref', '')} {t['category']}".casefold()
            if not q or q in hay:
                shown.append(t)

        if not shown:
            ctk.CTkLabel(
                self.scroll_cand, text="Подходящих задач для связи не найдено.",
                text_color=palette["muted_text"]
            ).grid(row=0, column=0, pady=28)
            return

        for idx, t in enumerate(shown[:60]):
            box = ctk.CTkFrame(
                self.scroll_cand, corner_radius=8, border_width=1,
                fg_color=palette["item_bg"], border_color=palette["item_border"], cursor="hand2"
            )
            box.grid(row=idx, column=0, sticky="ew", padx=2, pady=(0, 5))
            box.grid_columnconfigure(0, weight=1)

            l1 = ctk.CTkLabel(
                box, text=f"#{t['id']}  •  {t['title']}", font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=palette["item_bg"], text_color=palette["label_fg"], anchor="w", justify="left", wraplength=540
            )
            l1.grid(row=0, column=0, sticky="ew", padx=10, pady=(6, 1))

            l2 = ctk.CTkLabel(
                box, text=f"{t['status']}  •  {t['category']}" + (f"  •  {t['entity_ref']}" if t.get("entity_ref") else ""),
                font=ctk.CTkFont(size=10), fg_color=palette["item_bg"], text_color=palette["muted_text"], anchor="w"
            )
            l2.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))

            for w in (box, l1, l2):
                w.bind("<Button-1>", lambda _e, tid=int(t["id"]): self._pick(tid))

        self.scroll_cand.sync_layout(reset_scroll=True)

    def _pick(self, target_id: int) -> None:
        try:
            self.parent_app.db.add_task_link(self.source_task_id, target_id)
            self.destroy()
            self.parent_app._refresh_links_visuals()
            self.parent_app._dirty_tabs.add(self.parent_app.TAB_LOGS)
            l_cnt = self.parent_app.db.get_logs_count(self.source_task_id)
            self.parent_app._update_tab_badge(self.parent_app.TAB_LOGS, f"({l_cnt})" if l_cnt > 0 else "")
            self.parent_app._set_status(f"Дело #{self.source_task_id} связано с делом #{target_id}.")
        except Exception as exc:
            messagebox.showwarning("Связанные дела", str(exc), parent=self)


# =============================================================================
# Визуальный «Календарь дел и промежуточных сроков» в пастельном дизайн-коде (v4.0)
# =============================================================================

class CalendarOverviewDialog(ctk.CTkToplevel):
    """
    Интерактивный месячный календарь сроков задач и промежуточных этапов
    в едином нейтрально-пастельном дизайн-коде Юридического планера (Light / Dark).
    """

    def __init__(self, parent: "LegalPlannerApp") -> None:
        super().__init__(parent)
        self.parent_app = parent
        today_d = date.today()
        self.view_year = today_d.year
        self.view_month = today_d.month
        self.selected_iso = today_d.strftime("%Y-%m-%d")
        self._events_by_iso: dict[str, list[dict[str, Any]]] = {}

        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self._win_w = min(1180, max(980, sw - 80))
        self._win_h = min(700, max(580, sh - 100))

        self.title("Календарь дел и промежуточных сроков")
        self.geometry(f"{self._win_w}x{self._win_h}")
        self.minsize(960, 560)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)
        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Left>", lambda _e: self._shift_month(-1))
        self.bind("<Right>", lambda _e: self._shift_month(1))

        self._build_ui()
        self._render_month()
        self._center_near_parent(parent)
        self.after(25, lambda: _safe_focus_dialog(self))

    def _center_near_parent(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        w, h = self._win_w, self._win_h
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        x = max(16, px + (pw - w) // 2)
        y = max(16, py + (ph - h) // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _build_ui(self) -> None:
        palette = self.parent_app._get_palette()
        is_dark = self.parent_app.appearance_mode == "Dark"
        self.configure(fg_color=palette["app_bg"])

        # Гарантированное разделение 62% / 38% (uniform исключает выталкивание правой панели!)
        self.grid_columnconfigure(0, weight=13, uniform="cal_split")
        self.grid_columnconfigure(1, weight=8, uniform="cal_split")
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)

        # -----------------------------------------------------------------
        # ROW 0: Верхняя бренд-панель навигации и сводки за месяц
        # -----------------------------------------------------------------
        top_bar = ctk.CTkFrame(
            self,
            corner_radius=12,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        top_bar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(10, 8))
        top_bar.grid_columnconfigure(1, weight=1)

        # Тонкая верхняя акцентная полоска (фирменный стиль планера)
        ctk.CTkFrame(
            top_bar, height=4, corner_radius=2, fg_color=("#2563eb", "#3b82f6")
        ).grid(row=0, column=0, columnspan=3, sticky="ew", padx=12, pady=(6, 4))

        # Левая группа: компактная навигация по месяцам/годам + «Сегодня»
        nav_group = ctk.CTkFrame(top_bar, fg_color="transparent")
        nav_group.grid(row=1, column=0, sticky="w", padx=(12, 8), pady=(2, 9))

        nav_btn_kw: dict[str, Any] = {
            "width": 32,
            "height": 32,
            "corner_radius": 8,
            "border_width": 1,
            "font": ctk.CTkFont(size=14, weight="bold"),
            "fg_color": ("#e8f1fc", "#172438"),
            "hover_color": ("#d5e6fa", "#1e314d"),
            "border_color": ("#9ebce4", "#304a6e"),
            "text_color": ("#1e40af", "#93c5fd"),
        }
        ctk.CTkButton(nav_group, text="«", command=lambda: self._shift_year(-1), **nav_btn_kw).pack(side="left", padx=(0, 3))
        ctk.CTkButton(nav_group, text="‹", command=lambda: self._shift_month(-1), **nav_btn_kw).pack(side="left", padx=(0, 6))

        month_pill = ctk.CTkFrame(
            nav_group,
            corner_radius=9,
            border_width=1,
            height=32,
            fg_color=("#ffffff", "#0f1520"),
            border_color=("#9ebce4", "#304a6e"),
        )
        month_pill.pack(side="left", padx=(0, 6))
        self.lbl_month = ctk.CTkLabel(
            month_pill,
            text="",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=("#0f172a", "#f8fafc"),
            width=168,
            height=28,
            anchor="center",
        )
        self.lbl_month.pack(padx=6, pady=1)

        ctk.CTkButton(nav_group, text="›", command=lambda: self._shift_month(1), **nav_btn_kw).pack(side="left", padx=(0, 3))
        ctk.CTkButton(nav_group, text="»", command=lambda: self._shift_year(1), **nav_btn_kw).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            nav_group,
            text="Сегодня",
            image=get_ui_icon("calendar", "green", 15),
            compound="left",
            width=102,
            height=32,
            corner_radius=8,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#e7f5ed", "#162923"),
            hover_color=("#d2edde", "#1e3a30"),
            border_color=("#9ecfb6", "#2d5246"),
            text_color=("#166534", "#86efac"),
            command=self._go_today,
        ).pack(side="left")

        # Центральная группа: живые пастельные счётчики событий за открытый месяц
        self.month_kpi_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        self.month_kpi_box.grid(row=1, column=1, sticky="w", padx=6, pady=(2, 9))
        self._month_kpi_pills: dict[str, ctk.CTkLabel] = {}
        for k_key, k_bg, k_fg in (
            ("tasks",   ("#e8f1fc", "#172438"), ("#1e40af", "#93c5fd")),
            ("subtasks", ("#f1ebfa", "#241d36"), ("#5b21b6", "#d8b4fe")),
            ("burning", ("#fbf3e4", "#2a2216"), ("#b45309", "#fbbf24")),
            ("overdue", ("#fcecef", "#2e171f"), ("#be123c", "#fda4af")),
        ):
            pill = ctk.CTkLabel(
                self.month_kpi_box,
                text="",
                font=ctk.CTkFont(size=11, weight="bold"),
                fg_color=k_bg,
                text_color=k_fg,
                corner_radius=7,
                height=26,
            )
            pill.pack(side="left", padx=(0, 6))
            self._month_kpi_pills[k_key] = pill

        # Правая группа: чекбокс выполненных
        self.var_show_done = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            top_bar,
            text="Показывать выполненные",
            variable=self.var_show_done,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=palette["label_fg"],
            border_width=2,
            border_color=("#64748b", "#64748b"),
            fg_color=("#2563eb", "#2563eb"),
            hover_color=("#1d4ed8", "#3b82f6"),
            checkmark_color="#ffffff",
            command=self._render_month,
        ).grid(row=1, column=2, sticky="e", padx=(6, 14), pady=(2, 9))

        # -----------------------------------------------------------------
        # ROW 1 COL 0: Левая карточка — Сетка месяца + Цветная легенда
        # -----------------------------------------------------------------
        cal_card = ctk.CTkFrame(
            self,
            corner_radius=12,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        cal_card.grid(row=1, column=0, sticky="nsew", padx=(12, 6), pady=(0, 12))
        cal_card.grid_columnconfigure(0, weight=1)
        cal_card.grid_rowconfigure(1, weight=1)

        # Шапка дней недели в аккуратных пастельных плашках
        wk_row = ctk.CTkFrame(cal_card, fg_color="transparent")
        wk_row.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        for idx, wd in enumerate(RUSSIAN_WEEKDAYS):
            wk_row.grid_columnconfigure(idx, weight=1, uniform="cal_wk")
            is_wknd = idx >= 5
            wk_bg = ("#2c1c26" if is_dark else "#fcecef") if is_wknd else ("#192334" if is_dark else "#eaf0f8")
            wk_fg = ("#fda4af" if is_dark else "#be123c") if is_wknd else ("#cbd5e1" if is_dark else "#334155")
            ctk.CTkLabel(
                wk_row,
                text=wd,
                height=26,
                corner_radius=6,
                fg_color=wk_bg,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=wk_fg,
            ).grid(row=0, column=idx, sticky="ew", padx=2)

        # Сетка ячеек дней
        self.grid_days = ctk.CTkFrame(cal_card, fg_color="transparent")
        self.grid_days.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 6))

        # Разделитель + реальная цветная пастельная легенда (а не серый текст)
        ctk.CTkFrame(cal_card, height=1, fg_color=palette["divider_bg"]).grid(
            row=2, column=0, sticky="ew", padx=12, pady=(2, 6)
        )
        legend_bar = ctk.CTkFrame(cal_card, fg_color="transparent")
        legend_bar.grid(row=3, column=0, sticky="ew", padx=10, pady=(0, 9))

        legend_specs = (
            ("● Просрочено",     ("#fcecef", "#381620"), ("#be123c", "#fda4af")),
            ("● Горит ≤ 3 дн.",  ("#fbf3e4", "#36260d"), ("#b45309", "#fbbf24")),
            ("● Задача",         ("#e3effd", "#17273f"), ("#1e40af", "#93c5fd")),
            ("● Этап",           ("#f1ebfa", "#251d38"), ("#5b21b6", "#d8b4fe")),
            ("● Выполнено",      ("#e7f5ed", "#162923"), ("#15803d", "#86efac")),
            ("● Выходной / РФ",  ("#f9f1f4", "#241b25"), ("#be123c", "#fda4af")),
        )
        for leg_txt, leg_bg, leg_fg in legend_specs:
            ctk.CTkLabel(
                legend_bar,
                text=f" {leg_txt} ",
                font=ctk.CTkFont(size=10, weight="bold"),
                fg_color=leg_bg,
                text_color=leg_fg,
                corner_radius=6,
                height=22,
            ).pack(side="left", padx=(0, 5))

        # -----------------------------------------------------------------
        # ROW 1 COL 1: Правая карточка — «События дня» (всегда видима!)
        # -----------------------------------------------------------------
        day_card = ctk.CTkFrame(
            self,
            corner_radius=12,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        day_card.grid(row=1, column=1, sticky="nsew", padx=(6, 12), pady=(0, 12))
        day_card.grid_columnconfigure(0, weight=1)
        day_card.grid_rowconfigure(2, weight=1)

        self.day_accent_bar = ctk.CTkFrame(
            day_card, height=4, corner_radius=2, fg_color=("#2563eb", "#3b82f6")
        )
        self.day_accent_bar.grid(row=0, column=0, sticky="ew", padx=12, pady=(7, 4))

        day_head = ctk.CTkFrame(day_card, fg_color="transparent")
        day_head.grid(row=1, column=0, sticky="ew", padx=12, pady=(2, 6))
        day_head.grid_columnconfigure(0, weight=1)

        self.lbl_day_title = ctk.CTkLabel(
            day_head,
            text="События дня",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        )
        self.lbl_day_title.grid(row=0, column=0, sticky="w")

        self.lbl_day_badge = ctk.CTkLabel(
            day_head,
            text="",
            font=ctk.CTkFont(size=10, weight="bold"),
            corner_radius=6,
            height=22,
        )
        self.lbl_day_badge.grid(row=0, column=1, sticky="e", padx=(6, 0))

        self.lbl_day_subtitle = ctk.CTkLabel(
            day_head,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=palette["muted_text"],
            anchor="w",
        )
        self.lbl_day_subtitle.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 0))

        self.scroll_day_events = SmoothScrollableFrame(
            day_card,
            corner_radius=9,
            border_width=1,
            fg_color=palette["scroll_bg"],
            bg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        self.scroll_day_events.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 8))
        self.scroll_day_events.grid_columnconfigure(0, weight=1)

        day_footer = ctk.CTkFrame(day_card, fg_color="transparent")
        day_footer.grid(row=3, column=0, sticky="ew", padx=10, pady=(0, 10))
        day_footer.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            day_footer,
            text="Клик по карточке открывает дело",
            font=ctk.CTkFont(size=10),
            text_color=palette["muted_text"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            day_footer,
            text="Закрыть (Esc)",
            width=110,
            height=28,
            corner_radius=8,
            border_width=1,
            border_color=("#b2c3d9", "#2f3f59"),
            fg_color=("#ffffff", "#172132"),
            hover_color=("#e8f1fc", "#23324a"),
            text_color=("#1e293b", "#e2e8f0"),
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self.destroy,
        ).grid(row=0, column=1, sticky="e")

    def _shift_month(self, delta: int) -> None:
        m = self.view_month + delta
        y = self.view_year
        if m < 1:
            m, y = 12, y - 1
        elif m > 12:
            m, y = 1, y + 1
        self.view_year, self.view_month = y, m
        self._render_month()

    def _shift_year(self, delta: int) -> None:
        self.view_year = max(2020, min(2100, self.view_year + delta))
        self._render_month()

    def _go_today(self) -> None:
        t = date.today()
        self.view_year, self.view_month = t.year, t.month
        self.selected_iso = t.strftime("%Y-%m-%d")
        self._render_month()

    def _update_month_kpis(self) -> None:
        all_evs = [ev for evs in self._events_by_iso.values() for ev in evs]
        t_cnt = sum(1 for e in all_evs if e["kind"] == "task")
        s_cnt = sum(1 for e in all_evs if e["kind"] == "subtask")
        b_cnt = sum(1 for e in all_evs if e["is_burning"])
        o_cnt = sum(1 for e in all_evs if e["is_overdue"])

        self._month_kpi_pills["tasks"].configure(text=f"  Задач: {t_cnt}  ")
        self._month_kpi_pills["subtasks"].configure(text=f"  Этапов: {s_cnt}  ")
        self._month_kpi_pills["burning"].configure(text=f"  Горит: {b_cnt}  ")
        self._month_kpi_pills["overdue"].configure(text=f"  Просрочено: {o_cnt}  ")

    def _render_month(self) -> None:
        for ch in self.grid_days.winfo_children():
            ch.destroy()

        palette = self.parent_app._get_palette()
        is_dark = self.parent_app.appearance_mode == "Dark"
        self.lbl_month.configure(text=f"{RUSSIAN_MONTHS[self.view_month]} {self.view_year}")

        self._events_by_iso = self.parent_app.db.get_calendar_events(
            self.view_year, self.view_month, include_completed=bool(self.var_show_done.get())
        )
        self._update_month_kpis()

        cal = calendar.Calendar(firstweekday=0)
        weeks = cal.monthdayscalendar(self.view_year, self.view_month)
        today_d = date.today()

        for c in range(7):
            self.grid_days.grid_columnconfigure(c, weight=1, uniform="cal_c")
        for r in range(6):
            if r < len(weeks):
                self.grid_days.grid_rowconfigure(r, weight=1, uniform="cal_r")
            else:
                self.grid_days.grid_rowconfigure(r, weight=0, uniform="")

        empty_bg = "#101622" if is_dark else "#f1f5fb"
        empty_bd = "#1c2638" if is_dark else "#dde6f2"

        for r_idx, week in enumerate(weeks):
            for c_idx, day_num in enumerate(week):
                if day_num == 0:
                    # ВАЖНО: задаем компактные width/height, чтобы CTkFrame не брал дефолтные 200x200!
                    ctk.CTkFrame(
                        self.grid_days,
                        width=54,
                        height=54,
                        corner_radius=8,
                        border_width=1,
                        fg_color=empty_bg,
                        border_color=empty_bd,
                    ).grid(row=r_idx, column=c_idx, sticky="nsew", padx=2, pady=2)
                    continue

                cur_d = date(self.view_year, self.view_month, day_num)
                iso_str = cur_d.strftime("%Y-%m-%d")
                ev_list = self._events_by_iso.get(iso_str, [])
                is_today = cur_d == today_d
                is_sel = iso_str == self.selected_iso
                is_non_work = is_ru_non_working_day(cur_d)

                t_cnt = sum(1 for e in ev_list if e["kind"] == "task")
                s_cnt = sum(1 for e in ev_list if e["kind"] == "subtask")
                ov_cnt = sum(1 for e in ev_list if e["is_overdue"])
                burn_cnt = sum(1 for e in ev_list if e["is_burning"])
                active_cnt = sum(1 for e in ev_list if not e["is_completed"])

                # Определяем пастельную заливку, рамку и верхнюю полоску срочности
                strip_color: Optional[str] = None
                if ov_cnt > 0:
                    bg = "#381620" if is_dark else "#fde8ec"
                    bd = "#f43f5e" if is_sel else ("#8f2d44" if is_dark else "#e6a0af")
                    strip_color = "#dc2626"
                elif burn_cnt > 0:
                    bg = "#36260d" if is_dark else "#fef3db"
                    bd = "#f59e0b" if is_sel else ("#7c5821" if is_dark else "#e0be85")
                    strip_color = "#d97706"
                elif ev_list and active_cnt == 0:
                    bg = "#162923" if is_dark else "#e7f5ed"
                    bd = "#22c55e" if is_sel else ("#2d5246" if is_dark else "#9ecfb6")
                    strip_color = "#16a34a"
                elif t_cnt > 0:
                    bg = "#17273f" if is_dark else "#e3effd"
                    bd = "#3b82f6" if is_sel else ("#32517d" if is_dark else "#8cb4e8")
                    strip_color = "#2563eb"
                elif s_cnt > 0:
                    bg = "#251d38" if is_dark else "#f1ebfa"
                    bd = "#8b5cf6" if is_sel else ("#4e3e75" if is_dark else "#bfa7e6")
                    strip_color = "#7c3aed"
                elif is_today:
                    bg = "#162338" if is_dark else "#eef5ff"
                    bd = "#3b82f6" if is_dark else "#2563eb"
                    strip_color = "#2563eb"
                elif is_non_work:
                    bg = "#211922" if is_dark else "#faf2f5"
                    bd = ("#60a5fa" if is_dark else "#2563eb") if is_sel else ("#3b2b38" if is_dark else "#e0cbd3")
                else:
                    bg = "#161f2e" if is_dark else "#ffffff"
                    bd = ("#60a5fa" if is_dark else "#2563eb") if is_sel else ("#29374f" if is_dark else "#c8d6e8")

                cell = ctk.CTkFrame(
                    self.grid_days,
                    width=54,
                    height=54,
                    corner_radius=9,
                    border_width=2 if (is_sel or is_today) else 1,
                    fg_color=bg,
                    border_color=bd,
                    cursor="hand2",
                )
                cell.grid(row=r_idx, column=c_idx, sticky="nsew", padx=2, pady=2)
                cell.grid_columnconfigure(0, weight=1)
                cell.grid_rowconfigure(2, weight=1)

                # Верхняя цветная акцентная полоска (единый стиль с KPI-карточками)
                if strip_color is not None:
                    bar = ctk.CTkFrame(cell, height=4, corner_radius=2, fg_color=strip_color, bg_color=bg)
                    bar.grid(row=0, column=0, sticky="ew", padx=5, pady=(4, 2))
                else:
                    bar = ctk.CTkFrame(cell, height=3, fg_color=bg, bg_color=bg)
                    bar.grid(row=0, column=0, sticky="ew", padx=5, pady=(3, 0))

                # Верхняя строка: число дня (+ яркий бейдж Сегодня / пометка выходного)
                hdr = tk.Frame(cell, bg=bg, bd=0, highlightthickness=0, cursor="hand2")
                hdr.grid(row=1, column=0, sticky="ew", padx=5, pady=(1, 2))
                hdr.grid_columnconfigure(1, weight=1)

                click_widgets: list[Any] = [cell, bar, hdr]

                if is_today:
                    lbl_num = ctk.CTkLabel(
                        hdr,
                        text=f" {day_num} ",
                        font=ctk.CTkFont(size=12, weight="bold"),
                        fg_color="#2563eb",
                        bg_color=bg,
                        text_color="#ffffff",
                        corner_radius=6,
                        height=21,
                        cursor="hand2",
                    )
                    lbl_num.grid(row=0, column=0, sticky="w")
                    lbl_tag = ctk.CTkLabel(
                        hdr,
                        text="Сегодня",
                        font=ctk.CTkFont(size=9, weight="bold"),
                        fg_color=bg,
                        bg_color=bg,
                        text_color="#93c5fd" if is_dark else "#1d4ed8",
                        height=18,
                        anchor="e",
                        cursor="hand2",
                    )
                    lbl_tag.grid(row=0, column=1, sticky="e")
                    click_widgets.extend([lbl_num, lbl_tag])
                else:
                    day_fg = ("#fda4af" if is_dark else "#be123c") if is_non_work else ("#f1f5f9" if is_dark else "#0f172a")
                    lbl_num = ctk.CTkLabel(
                        hdr,
                        text=str(day_num),
                        font=ctk.CTkFont(size=13, weight="bold"),
                        fg_color=bg,
                        bg_color=bg,
                        text_color=day_fg,
                        height=20,
                        anchor="w",
                        cursor="hand2",
                    )
                    lbl_num.grid(row=0, column=0, sticky="w")
                    click_widgets.append(lbl_num)

                    if is_non_work and not ev_list:
                        wk_note = "вых." if cur_d.weekday() >= 5 else "празд."
                        lbl_wk = ctk.CTkLabel(
                            hdr,
                            text=wk_note,
                            font=ctk.CTkFont(size=9),
                            fg_color=bg,
                            bg_color=bg,
                            text_color="#d495a5" if is_dark else "#c06c84",
                            height=16,
                            anchor="e",
                            cursor="hand2",
                        )
                        lbl_wk.grid(row=0, column=1, sticky="e")
                        click_widgets.append(lbl_wk)

                # Нижняя зона ячейки: контрастные цветные пилюли-бейджи задач и этапов
                if ev_list:
                    pills_box = tk.Frame(cell, bg=bg, bd=0, highlightthickness=0, cursor="hand2")
                    pills_box.grid(row=2, column=0, sticky="nsew", padx=5, pady=(1, 4))
                    click_widgets.append(pills_box)

                    if t_cnt > 0:
                        if ov_cnt > 0:
                            t_pbg, t_pfg = ("#be123c", "#ffffff")
                            t_txt = f" 🔴 Зад: {t_cnt} "
                        elif burn_cnt > 0:
                            t_pbg, t_pfg = ("#d97706", "#ffffff")
                            t_txt = f" 🟠 Зад: {t_cnt} "
                        elif active_cnt == 0:
                            t_pbg, t_pfg = ("#15803d", "#ffffff")
                            t_txt = f" ✓ Зад: {t_cnt} "
                        else:
                            t_pbg, t_pfg = ("#2563eb", "#ffffff")
                            t_txt = f" 📋 Зад: {t_cnt} "
                        lbl_t = ctk.CTkLabel(
                            pills_box,
                            text=t_txt,
                            font=ctk.CTkFont(size=10, weight="bold"),
                            fg_color=t_pbg,
                            bg_color=bg,
                            text_color=t_pfg,
                            corner_radius=5,
                            height=20,
                            anchor="w",
                            cursor="hand2",
                        )
                        lbl_t.pack(anchor="w", pady=(0, 2))
                        click_widgets.append(lbl_t)

                    if s_cnt > 0:
                        s_pbg, s_pfg = ("#6d28d9", "#ffffff") if not is_dark else ("#7c3aed", "#ffffff")
                        lbl_s = ctk.CTkLabel(
                            pills_box,
                            text=f" ⏱ Этап: {s_cnt} ",
                            font=ctk.CTkFont(size=10, weight="bold"),
                            fg_color=s_pbg,
                            bg_color=bg,
                            text_color=s_pfg,
                            corner_radius=5,
                            height=20,
                            anchor="w",
                            cursor="hand2",
                        )
                        lbl_s.pack(anchor="w")
                        click_widgets.append(lbl_s)

                for w in click_widgets:
                    w.bind("<Button-1>", lambda _e, d=iso_str: self._select_day(d))
                    if len(ev_list) == 1:
                        only_ev = ev_list[0]
                        only_tab = (
                            self.parent_app.TAB_SUBTASKS
                            if only_ev["kind"] == "subtask"
                            else self.parent_app.TAB_CARD
                        )
                        w.bind(
                            "<Double-Button-1>",
                            lambda _e, tid=only_ev["task_id"], tab=only_tab: self._jump_to(tid, tab),
                        )

        self._render_selected_day()

    def _select_day(self, iso_str: str) -> None:
        self.selected_iso = iso_str
        self._render_month()

    def _render_selected_day(self) -> None:
        for ch in self.scroll_day_events.winfo_children():
            ch.destroy()

        palette = self.parent_app._get_palette()
        is_dark = self.parent_app.appearance_mode == "Dark"
        scroll_bg = palette["scroll_bg"]
        today_d = date.today()

        sel_date: Optional[date] = None
        try:
            sel_date = datetime.strptime(self.selected_iso, "%Y-%m-%d").date()
        except ValueError:
            sel_date = None

        if sel_date is not None:
            wd_name = RUSSIAN_WEEKDAYS[sel_date.weekday()]
            day_header_txt = f"{sel_date.day} {RUSSIAN_MONTHS_GENITIVE[sel_date.month]} {sel_date.year} ({wd_name})"
            if sel_date == today_d:
                self.lbl_day_badge.configure(
                    text=" Сегодня ",
                    fg_color=("#dbeafe", "#1e3a63"),
                    text_color=("#1d4ed8", "#93c5fd"),
                )
            elif is_ru_non_working_day(sel_date):
                self.lbl_day_badge.configure(
                    text=" Выходной / РФ ",
                    fg_color=("#fcecef", "#381620"),
                    text_color=("#be123c", "#fda4af"),
                )
            else:
                self.lbl_day_badge.configure(
                    text=" Рабочий день ",
                    fg_color=("#e7f5ed", "#162923"),
                    text_color=("#15803d", "#86efac"),
                )
        else:
            day_header_txt = self.selected_iso
            self.lbl_day_badge.configure(text="")

        ev_list = self._events_by_iso.get(self.selected_iso, [])
        self.lbl_day_title.configure(text=day_header_txt)

        if any(e["is_overdue"] for e in ev_list):
            self.day_accent_bar.configure(fg_color="#dc2626")
        elif any(e["is_burning"] for e in ev_list):
            self.day_accent_bar.configure(fg_color="#d97706")
        elif ev_list:
            self.day_accent_bar.configure(fg_color="#2563eb")
        else:
            self.day_accent_bar.configure(fg_color="#64748b" if is_dark else "#94a3b8")

        t_cnt = sum(1 for e in ev_list if e["kind"] == "task")
        s_cnt = sum(1 for e in ev_list if e["kind"] == "subtask")
        if ev_list:
            parts = []
            if t_cnt:
                parts.append(f"задач: {t_cnt}")
            if s_cnt:
                parts.append(f"этапов: {s_cnt}")
            self.lbl_day_subtitle.configure(text=f"Назначено событий — {len(ev_list)} ({', '.join(parts)})")
        else:
            self.lbl_day_subtitle.configure(text="На эту дату дедлайнов задач и этапов не назначено")

        if not ev_list:
            # Дружелюбная карточка + кликабельный список дат с делами в текущем месяце
            empty_card = ctk.CTkFrame(
                self.scroll_day_events,
                corner_radius=9,
                border_width=1,
                fg_color=palette["item_bg"],
                border_color=palette["item_border"],
                bg_color=scroll_bg,
            )
            empty_card.grid(row=0, column=0, sticky="ew", padx=3, pady=(4, 10))
            ctk.CTkLabel(
                empty_card,
                text="На выбранную дату сроков нет.",
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=palette["item_bg"],
                text_color=palette["label_fg"],
            ).pack(anchor="w", padx=12, pady=(10, 2))
            ctk.CTkLabel(
                empty_card,
                text="Выберите подсвеченную дату слева или кликните по дате ниже:",
                font=ctk.CTkFont(size=11),
                fg_color=palette["item_bg"],
                text_color=palette["muted_text"],
                justify="left",
                wraplength=340,
            ).pack(anchor="w", padx=12, pady=(0, 10))

            dated_days = sorted(self._events_by_iso.items())
            if dated_days:
                ctk.CTkLabel(
                    self.scroll_day_events,
                    text=f"ДАТЫ СО СРОКАМИ В ЭТОМ МЕСЯЦЕ ({len(dated_days)})",
                    font=ctk.CTkFont(size=10, weight="bold"),
                    fg_color=scroll_bg,
                    text_color=palette["muted_text"],
                    anchor="w",
                ).grid(row=1, column=0, sticky="ew", padx=5, pady=(2, 5))

                for d_idx, (d_iso, d_evs) in enumerate(dated_days, start=2):
                    try:
                        dd = datetime.strptime(d_iso, "%Y-%m-%d").date()
                        d_label = f"{dd.strftime(DATE_FORMAT_RU)} ({RUSSIAN_WEEKDAYS[dd.weekday()]})"
                    except ValueError:
                        d_label = d_iso
                    d_ov = any(x["is_overdue"] for x in d_evs)
                    d_burn = any(x["is_burning"] for x in d_evs)
                    d_bg = (
                        ("#381620" if is_dark else "#fde8ec")
                        if d_ov
                        else (("#36260d" if is_dark else "#fef3db") if d_burn else ("#17273f" if is_dark else "#e8f1fc"))
                    )
                    d_bd = (
                        ("#8f2d44" if is_dark else "#e6a0af")
                        if d_ov
                        else (("#7c5821" if is_dark else "#e0be85") if d_burn else ("#304a6e" if is_dark else "#9ebce4"))
                    )
                    d_fg = (
                        ("#fda4af" if is_dark else "#be123c")
                        if d_ov
                        else (("#fbbf24" if is_dark else "#b45309") if d_burn else ("#93c5fd" if is_dark else "#1e40af"))
                    )
                    dt_cnt = sum(1 for x in d_evs if x["kind"] == "task")
                    ds_cnt = sum(1 for x in d_evs if x["kind"] == "subtask")
                    summary_parts = []
                    if dt_cnt:
                        summary_parts.append(f"Зад: {dt_cnt}")
                    if ds_cnt:
                        summary_parts.append(f"Этап: {ds_cnt}")

                    row_btn = ctk.CTkFrame(
                        self.scroll_day_events,
                        corner_radius=8,
                        border_width=1,
                        fg_color=d_bg,
                        border_color=d_bd,
                        bg_color=scroll_bg,
                        cursor="hand2",
                    )
                    row_btn.grid(row=d_idx, column=0, sticky="ew", padx=3, pady=(0, 5))
                    row_btn.grid_columnconfigure(0, weight=1)

                    rl1 = ctk.CTkLabel(
                        row_btn,
                        text=f"📅  {d_label}",
                        font=ctk.CTkFont(size=12, weight="bold"),
                        fg_color=d_bg,
                        text_color=d_fg,
                        anchor="w",
                        cursor="hand2",
                    )
                    rl1.grid(row=0, column=0, sticky="w", padx=(10, 6), pady=7)

                    rl2 = ctk.CTkLabel(
                        row_btn,
                        text=" • ".join(summary_parts) + "  →",
                        font=ctk.CTkFont(size=11, weight="bold"),
                        fg_color=d_bg,
                        text_color=palette["label_fg"],
                        anchor="e",
                        cursor="hand2",
                    )
                    rl2.grid(row=0, column=1, sticky="e", padx=(4, 10), pady=7)

                    for w in (row_btn, rl1, rl2):
                        w.bind("<Button-1>", lambda _e, target_d=d_iso: self._select_day(target_d))

            self.scroll_day_events.sync_layout(reset_scroll=True)
            return

        # Карточки событий дня в точном пастельном дизайн-коде карточек реестра планера
        for idx, ev in enumerate(ev_list):
            is_sub = ev["kind"] == "subtask"
            is_comp = bool(ev.get("is_completed"))
            if is_comp:
                card_bg = "#162923" if is_dark else "#e7f5ed"
                card_bd = "#2d5246" if is_dark else "#9ecfb6"
                strip_c = "#16a34a"
            elif ev["is_overdue"]:
                card_bg = "#381620" if is_dark else "#fde8ec"
                card_bd = "#8f2d44" if is_dark else "#e6a0af"
                strip_c = "#dc2626"
            elif ev["is_burning"]:
                card_bg = "#36260d" if is_dark else "#fef3db"
                card_bd = "#7c5821" if is_dark else "#e0be85"
                strip_c = "#d97706"
            elif is_sub:
                card_bg = "#251d38" if is_dark else "#f1ebfa"
                card_bd = "#4e3e75" if is_dark else "#c3afe2"
                strip_c = "#7c3aed"
            else:
                card_bg = "#17273f" if is_dark else "#e8f1fc"
                card_bd = "#32517d" if is_dark else "#9ebce4"
                strip_c = "#2563eb"

            box = ctk.CTkFrame(
                self.scroll_day_events,
                corner_radius=10,
                border_width=1,
                fg_color=card_bg,
                bg_color=scroll_bg,
                border_color=card_bd,
                cursor="hand2",
            )
            box.grid(row=idx, column=0, sticky="ew", padx=3, pady=(0, 7))
            box.grid_columnconfigure(0, weight=0)
            box.grid_columnconfigure(1, weight=1)

            desc_raw = str(ev.get("description") or "").strip()
            if len(desc_raw) > 150:
                desc_preview = desc_raw[:147].rstrip() + "…"
            else:
                desc_preview = desc_raw
            has_desc = bool(desc_preview)

            strip = ctk.CTkFrame(box, width=5, corner_radius=3, fg_color=strip_c, bg_color=card_bg)
            strip.grid(row=0, column=0, rowspan=4 if has_desc else 3, sticky="ns", padx=(5, 8), pady=6)

            top_pills = tk.Frame(box, bg=card_bg, bd=0, highlightthickness=0, cursor="hand2")
            top_pills.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=(7, 3))

            id_bg, id_fg = ("#1e3a63", "#bfdbfe") if is_dark else ("#cfe2ff", "#1e40af")
            l_id = ctk.CTkLabel(
                top_pills,
                text=f" #{ev['task_id']} ",
                font=ctk.CTkFont(size=10, weight="bold"),
                fg_color=id_bg,
                bg_color=card_bg,
                text_color=id_fg,
                corner_radius=5,
                height=20,
                cursor="hand2",
            )
            l_id.pack(side="left", padx=(0, 5))

            k_bg = "#15803d" if is_comp else ("#6d28d9" if is_sub else "#2563eb")
            k_txt = (
                (" ✓ Этап выполнен " if is_sub else f" ✓ {ev['status']} ")
                if is_comp
                else (" ⏱ Этап " if is_sub else f" 📋 {ev['status']} ")
            )
            l_kind = ctk.CTkLabel(
                top_pills,
                text=k_txt,
                font=ctk.CTkFont(size=10, weight="bold"),
                fg_color=k_bg,
                bg_color=card_bg,
                text_color="#ffffff",
                corner_radius=5,
                height=20,
                cursor="hand2",
            )
            l_kind.pack(side="left", padx=(0, 5))

            d_left = ev.get("days_left")
            if is_comp:
                urg_txt, urg_bg, urg_fg = " Выполнено ", ("#1e4633" if is_dark else "#dcfce7"), ("#86efac" if is_dark else "#166534")
            elif d_left is not None and d_left < 0:
                urg_txt, urg_bg, urg_fg = f" Просрочено {abs(d_left)} дн. ", "#dc2626", "#ffffff"
            elif d_left == 0:
                urg_txt, urg_bg, urg_fg = " Сегодня ", "#d97706", "#ffffff"
            elif d_left is not None and d_left <= 3:
                urg_txt, urg_bg, urg_fg = f" Через {d_left} дн. ", "#d97706", "#ffffff"
            elif d_left is not None:
                urg_txt = f" Через {d_left} дн. "
                urg_bg, urg_fg = ("#263449", "#cbd5e1") if is_dark else ("#ffffff", "#334155")
            else:
                urg_txt, urg_bg, urg_fg = "", card_bg, card_bg

            click_targets: list[Any] = [box, strip, top_pills, l_id, l_kind]
            if urg_txt:
                l_urg = ctk.CTkLabel(
                    top_pills,
                    text=urg_txt,
                    font=ctk.CTkFont(size=10, weight="bold"),
                    fg_color=urg_bg,
                    bg_color=card_bg,
                    text_color=urg_fg,
                    corner_radius=5,
                    height=20,
                    cursor="hand2",
                )
                l_urg.pack(side="right")
                click_targets.append(l_urg)

            title_fg = ("#cbd5e1" if is_dark else "#334155") if is_comp else palette["label_fg"]
            l_title = ctk.CTkLabel(
                box,
                text=ev["title"],
                font=ctk.CTkFont(size=12, weight="bold", overstrike=is_comp),
                fg_color=card_bg,
                bg_color=card_bg,
                text_color=title_fg,
                anchor="w",
                justify="left",
                wraplength=330,
                cursor="hand2",
            )
            l_title.grid(row=1, column=1, sticky="ew", padx=(0, 8), pady=(0, 3))
            click_targets.append(l_title)

            meta_row_idx = 2
            if has_desc:
                l_desc = ctk.CTkLabel(
                    box,
                    text=desc_preview,
                    font=ctk.CTkFont(size=11),
                    fg_color=card_bg,
                    bg_color=card_bg,
                    text_color=palette["muted_text"],
                    anchor="w",
                    justify="left",
                    wraplength=330,
                    cursor="hand2",
                )
                l_desc.grid(row=2, column=1, sticky="ew", padx=(0, 8), pady=(0, 4))
                click_targets.append(l_desc)
                meta_row_idx = 3

            meta_row = tk.Frame(box, bg=card_bg, bd=0, highlightthickness=0, cursor="hand2")
            meta_row.grid(row=meta_row_idx, column=1, sticky="ew", padx=(0, 8), pady=(0, 7))
            meta_row.grid_columnconfigure(0, weight=1)

            if is_sub:
                meta_txt = f"Задача: {ev['task_title']}"
            else:
                meta_parts = [ev["category"]]
                if ev.get("entity_ref"):
                    meta_parts.append(ev["entity_ref"])
                meta_txt = "  •  ".join(meta_parts)

            l_meta = ctk.CTkLabel(
                meta_row,
                text=meta_txt,
                font=ctk.CTkFont(size=10),
                fg_color=card_bg,
                bg_color=card_bg,
                text_color=palette["muted_text"],
                anchor="w",
                justify="left",
                wraplength=260,
                cursor="hand2",
            )
            l_meta.grid(row=0, column=0, sticky="w")

            l_go = ctk.CTkLabel(
                meta_row,
                text="Открыть →",
                font=ctk.CTkFont(size=10, weight="bold"),
                fg_color=card_bg,
                bg_color=card_bg,
                text_color="#93c5fd" if is_dark else "#1d4ed8",
                anchor="e",
                cursor="hand2",
            )
            l_go.grid(row=0, column=1, sticky="e", padx=(6, 0))
            click_targets.extend([meta_row, l_meta, l_go])

            target_tab = self.parent_app.TAB_SUBTASKS if is_sub else self.parent_app.TAB_CARD
            for w in click_targets:
                w.bind("<Button-1>", lambda _e, tid=ev["task_id"], tab=target_tab: self._jump_to(tid, tab))

        self.scroll_day_events.sync_layout(reset_scroll=True)

    def _jump_to(self, task_id: int, target_tab: str) -> None:
        self.destroy()
        self.parent_app._navigate_to_task(task_id, target_tab=target_tab)


# =============================================================================
# «Утренний брифинг» — сводка на сегодня (просрочка, горящие, этапы, ожидание) — v3.7
# =============================================================================

class MorningBriefingDialog(ctk.CTkToplevel):
    """Компактная сводка на сегодня: что горит, что просрочено, по каким делам ждём ответ."""

    def __init__(self, parent: "LegalPlannerApp") -> None:
        super().__init__(parent)
        self.parent_app = parent
        self.data = parent.db.get_morning_briefing_data()

        self.title("Утренний брифинг — Оперативная сводка на сегодня")
        self.geometry("760x620")
        self.minsize(660, 520)
        self.transient(parent)
        self.grab_set()
        apply_window_icon(self)
        self.bind("<Escape>", lambda _e: self.destroy())

        self._build_ui()
        self._center_near_parent(parent)
        self.after(25, lambda: _safe_focus_dialog(self))

    def _center_near_parent(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        w, h = 760, 620
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        self.geometry(f"{w}x{h}+{max(20, px + (pw - w) // 2)}+{max(20, py + (ph - h) // 2)}")

    def _build_ui(self) -> None:
        palette = self.parent_app._get_palette()
        is_dark = self.parent_app.appearance_mode == "Dark"
        self.configure(fg_color=palette["app_bg"])
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(
            self,
            corner_radius=10,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        head.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 8))
        head.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            head,
            text=f"🔔  Утренний брифинг — {date.today().strftime(DATE_FORMAT_RU)}",
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 2))

        ctk.CTkLabel(
            head,
            text=(
                f"Просрочено задач: {len(self.data['overdue_tasks'])}   •   "
                f"Горит (≤ 3 дн.): {len(self.data['burning_tasks'])}   •   "
                f"Срочных этапов: {len(self.data['urgent_subtasks'])}   •   "
                f"Ожидание ответа: {len(self.data['waiting_tasks'])}"
            ),
            font=ctk.CTkFont(size=12),
            text_color=palette["muted_text"],
            anchor="w",
        ).grid(row=1, column=0, sticky="w", padx=14, pady=(0, 10))

        scroll = SmoothScrollableFrame(
            self,
            corner_radius=10,
            border_width=1,
            fg_color=palette["scroll_bg"],
            border_color=palette["surface_border"],
        )
        scroll.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
        scroll.grid_columnconfigure(0, weight=1)

        row_idx = 0

        def _add_section(title_txt: str, items: list[dict[str, Any]], kind: str, bg_l: str, bg_d: str, bd_l: str, bd_d: str, fg_l: str, fg_d: str) -> None:
            nonlocal row_idx
            if not items:
                return
            sec_bg = bg_d if is_dark else bg_l
            sec_bd = bd_d if is_dark else bd_l
            sec_fg = fg_d if is_dark else fg_l

            ctk.CTkLabel(
                scroll,
                text=f"{title_txt} ({len(items)})",
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=sec_fg,
                fg_color=palette["scroll_bg"],
                anchor="w",
            ).grid(row=row_idx, column=0, sticky="ew", padx=6, pady=(8 if row_idx > 0 else 2, 4))
            row_idx += 1

            for it in items:
                box = ctk.CTkFrame(
                    scroll,
                    corner_radius=8,
                    border_width=1,
                    fg_color=sec_bg,
                    border_color=sec_bd,
                    cursor="hand2",
                )
                box.grid(row=row_idx, column=0, sticky="ew", padx=4, pady=(0, 5))
                box.grid_columnconfigure(0, weight=1)
                row_idx += 1

                if kind == "subtask":
                    tid = int(it["task_id"])
                    d_left = it.get("days_left")
                    dl_tag = f"Просрочено {abs(d_left)} дн." if (d_left is not None and d_left < 0) else (
                        "Сегодня" if d_left == 0 else f"Осталось {d_left} дн."
                    )
                    head_line = f"⏱ Этап задачи #{tid}  •  Срок: {it['deadline_ru']} ({dl_tag})"
                    body_line = f"{it['title']}\nЗадача: {it['task_title']}"
                    target_tab = self.parent_app.TAB_SUBTASKS
                elif kind == "waiting":
                    tid = int(it["id"])
                    w_days = int(it.get("waiting_days") or 0)
                    head_line = f"⏳ Задача #{tid}  •  Ожидание ответа: {w_days} дн. (дедлайн: {it.get('deadline_ru') or '—'})"
                    body_line = it["title"]
                    target_tab = self.parent_app.TAB_CARD
                else:
                    tid = int(it["id"])
                    d_left = it.get("days_left")
                    dl_tag = f"Просрочено {abs(d_left)} дн." if (d_left is not None and d_left < 0) else (
                        "Сегодня" if d_left == 0 else f"Осталось {d_left} дн."
                    )
                    head_line = f"#{tid}  •  {it['deadline_ru']} ({dl_tag})  •  {it['status']}"
                    body_line = it["title"]
                    target_tab = self.parent_app.TAB_CARD

                l1 = ctk.CTkLabel(
                    box, text=head_line, font=ctk.CTkFont(size=11, weight="bold"),
                    fg_color=sec_bg, text_color=sec_fg, anchor="w",
                )
                l1.grid(row=0, column=0, sticky="ew", padx=10, pady=(6, 1))

                l2 = ctk.CTkLabel(
                    box, text=body_line, font=ctk.CTkFont(size=12),
                    fg_color=sec_bg, text_color=palette["label_fg"],
                    anchor="w", justify="left", wraplength=660,
                )
                l2.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))

                for w in (box, l1, l2):
                    w.bind("<Button-1>", lambda _e, t_id=tid, tab=target_tab: self._open_task(t_id, tab))

        _add_section("🔴 Просроченные задачи", self.data["overdue_tasks"], "task", "#fcecef", "#2e171f", "#e6b5be", "#5e2d3e", "#be123c", "#fda4af")
        _add_section("🟠 Горящие задачи (≤ 3 дн.)", self.data["burning_tasks"], "task", "#fbf3e4", "#2a2216", "#e2c89d", "#54422a", "#b45309", "#fbbf24")
        _add_section("🟣 Срочные промежуточные этапы", self.data["urgent_subtasks"], "subtask", "#f3eefb", "#231c34", "#cab8e6", "#463966", "#6d28d9", "#c4b5fd")
        _add_section("⏳ На контроле «Ожидание ответа»", self.data["waiting_tasks"], "waiting", "#eaf5f7", "#14262d", "#a6cfd6", "#2a4d59", "#0e7490", "#67e8f9")

        if row_idx == 0:
            ctk.CTkLabel(
                scroll,
                text="✅ Отличные новости! Просроченных и горящих задач или этапов на сегодня нет.",
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=("#15803d", "#86efac"),
                fg_color=palette["scroll_bg"],
            ).grid(row=0, column=0, pady=48, padx=16)

        foot = ctk.CTkFrame(self, fg_color="transparent")
        foot.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 10))
        foot.grid_columnconfigure(0, weight=1)

        startup_on = self.parent_app.db.get_setting("show_morning_briefing_on_startup", "1").strip() != "0"
        self.var_startup = tk.BooleanVar(value=startup_on)
        ctk.CTkCheckBox(
            foot,
            text="Показывать «Утренний брифинг» при запуске программы (если есть срочные дела)",
            variable=self.var_startup,
            font=ctk.CTkFont(size=12),
            command=self._save_startup_pref,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            foot,
            text="Закрыть",
            width=104,
            height=30,
            fg_color=("#cbd5e1", "#3b4252"),
            hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=self.destroy,
        ).grid(row=0, column=1, sticky="e")

    def _save_startup_pref(self) -> None:
        try:
            self.parent_app.db.set_setting(
                "show_morning_briefing_on_startup",
                "1" if self.var_startup.get() else "0",
            )
        except Exception:
            pass

    def _open_task(self, task_id: int, target_tab: str) -> None:
        self.destroy()
        self.parent_app._navigate_to_task(task_id, target_tab=target_tab)


# =============================================================================
# Кликабельная карточка-фильтр верхнего дашборда
# =============================================================================

# =============================================================================
# Полноэкранный прозрачный оверлей (click-through, 64-bit safe, persistent pool) — v4.9
# =============================================================================

class FestiveBannerCanvas(ctk.CTkFrame):
    """
    Резервная праздничная панель над шапкой приложения (используется автоматически,
    если полноэкранный прозрачный Win32-оверлей недоступен в текущей ОС/среде).
    """

    FRAME_MS: int = 85

    def __init__(
        self,
        parent: tk.Misc,
        height: int = 38,
        on_double_click: Optional[Callable[[], None]] = None,
        before_widget: Optional[tk.Misc] = None,
    ) -> None:
        super().__init__(
            parent,
            height=height,
            corner_radius=10,
            border_width=1,
            fg_color="#07101e",
            border_color="#274469",
        )
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._before_widget = before_widget
        self._height = max(24, int(height))
        self._effect_key: Optional[str] = None
        self._is_light: bool = False
        self._density: int = 100
        self._animated: bool = True
        self._paused: bool = False
        self._tick_num: int = 0
        self._after_id: Optional[str] = None
        self._state: dict[str, Any] = {}
        self._last_w: int = -1
        self._bg_hex: str = "#07101e"

        self.canvas = tk.Canvas(
            self,
            height=max(20, self._height - 4),
            bd=0,
            highlightthickness=0,
            bg=self._bg_hex,
            cursor="hand2" if on_double_click else "arrow",
        )
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
        self.canvas.bind("<Configure>", self._on_resize, add="+")
        if on_double_click is not None:
            self.canvas.bind("<Double-Button-1>", lambda _e: on_double_click(), add="+")

    def configure_effect(
        self,
        effect_key: Optional[str],
        bg_hex: str = "#07101e",
        border_hex: str = "#274469",
        height: int = 38,
        animated: bool = True,
        is_light: bool = False,
        density: int = 100,
    ) -> None:
        self.stop()
        self._effect_key = effect_key if (effect_key and effect_key in FESTIVE_EFFECT_RENDERERS) else None
        self._animated = bool(animated)
        self._is_light = bool(is_light)
        self._density = clamp_festive_density(density)
        self._bg_hex = bg_hex
        self._height = max(24, int(height))

        if not self._effect_key:
            self.canvas.delete("all")
            if self._before_widget is not None:
                self.pack_forget()
            else:
                self.grid_remove()
            return

        self.configure(height=self._height, fg_color=bg_hex, border_color=border_hex)
        self.canvas.configure(height=max(20, self._height - 4), bg=bg_hex)
        if self._before_widget is not None and self._before_widget.winfo_exists():
            self.pack(side="top", fill="x", pady=(0, 6), before=self._before_widget)
        else:
            self.grid()
        self._last_w = -1
        self._tick_num = 0
        self._reinit_and_build()
        if self._animated and not self._paused:
            self._schedule_next()

    def set_animated(self, animated: bool) -> None:
        self._animated = bool(animated)
        self.stop()
        if self._effect_key and self._animated and not self._paused:
            self._schedule_next()

    def set_density(self, density: int) -> None:
        self._density = clamp_festive_density(density)
        if not self._effect_key:
            return
        self.stop()
        self._reinit_and_build()
        if self._animated and not self._paused:
            self._schedule_next()

    def pause(self) -> None:
        self._paused = True
        self.stop()

    def resume(self) -> None:
        self._paused = False
        if self._effect_key and self._animated and self._after_id is None:
            self._schedule_next()

    def stop(self) -> None:
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None

    def _on_resize(self, event: tk.Event) -> None:
        if not self._effect_key:
            return
        new_w = int(getattr(event, "width", 0) or 0)
        if new_w < 60 or abs(new_w - self._last_w) < 16:
            return
        self._reinit_and_build(width=new_w)

    def _reinit_and_build(self, width: Optional[int] = None) -> None:
        if not self._effect_key or self._effect_key not in FESTIVE_EFFECT_RENDERERS:
            return
        try:
            cw = int(width) if width is not None else max(int(self.canvas.winfo_width()), 900)
            ch = max(20, int(self.canvas.winfo_height()) or (self._height - 4))
        except tk.TclError:
            return
        self._last_w = cw
        init_fn, build_fn, _step_fn = FESTIVE_EFFECT_RENDERERS[self._effect_key]
        self._state = init_fn(cw, ch, is_light=self._is_light, density=self._density)
        build_fn(self.canvas, cw, ch, self._state, is_light=self._is_light)

    def _schedule_next(self) -> None:
        if not self.winfo_exists() or not self._effect_key or not self._animated or self._paused:
            return
        self._after_id = self.after(self.FRAME_MS, self._tick)

    def _tick(self) -> None:
        self._after_id = None
        if not self.winfo_exists() or not self._effect_key or not self._animated or self._paused:
            return
        try:
            if self.winfo_toplevel().wm_state() == "iconic":
                return
            cw = max(240, int(self.canvas.winfo_width()) or self._last_w or 900)
            ch = max(20, int(self.canvas.winfo_height()) or (self._height - 4))
        except tk.TclError:
            return
        if not self._state:
            self._reinit_and_build(width=cw)
        self._tick_num += 1
        _init_fn, _build_fn, step_fn = FESTIVE_EFFECT_RENDERERS[self._effect_key]
        try:
            step_fn(self.canvas, cw, ch, self._state, self._tick_num, is_light=self._is_light)
        except tk.TclError:
            return
        self._schedule_next()


class FestiveOverlayController:
    """
    Полноэкранный прозрачный click-through оверлей поверх клиентской области LegalPlanner (Windows 10/11).
    КРИТИЧЕСКИЕ ГАРАНТИИ БЕЗОПАСНОСТИ И ПРОИЗВОДИТЕЛЬНОСТИ:
      1. Использует изолированный ctypes.WinDLL("user32") и исключительно GetAncestor(hwnd, GA_ROOT)
         (НИКОГДА GetParent!) со строгой проверкой ov_hwnd != root_hwnd и (style & WS_CHILD) == 0,
         чтобы флаги WS_EX_TRANSPARENT|WS_EX_NOACTIVATE НИКОГДА не затронули главное окно приложения.
      2. Явно применяет SetLayeredWindowAttributes(LWA_COLORKEY) + SetWindowPos(SWP_FRAMECHANGED)
         после создания и после каждого показа/перемещения окна.
      3. Ставит Z-порядок строго сразу над self._root через Win32 GetWindow(root_hwnd, GW_HWNDPREV)
         + SetWindowPos(..., SWP_NOACTIVATE) — гирлянды и частицы никогда не проваливаются за главное
         окно и никогда не перекрывают диалоги (включая окно «Темы») и другие программы Windows.
      4. Безопасно переживает смену Dark <-> Light в CustomTkinter (pause_for_mode_switch /
         resume_after_mode_switch) и никогда не «умирает» при временном скрытии главного окна.
      5. Использует пул постоянных Canvas-объектов (canvas.move / itemconfigure, 0 delete("all") на тиках)
         и уступает CPU при переключении карточек/вкладок (defer_tick).
    """

    CHROMA_KEY: str = "#010203"
    CHROMA_COLORREF: int = 0x00030201  # BGR для #010203
    FRAME_MS: int = 85

    def __init__(self, root_app: tk.Misc) -> None:
        self._root = root_app
        self._win: Optional[tk.Toplevel] = None
        self._canvas: Optional[tk.Canvas] = None
        self._effect_key: Optional[str] = None
        self._is_light: bool = False
        self._density: int = 100
        self._animated: bool = True
        self._paused: bool = False
        self._mode_switching: bool = False
        self._tick_num: int = 0
        self._after_id: Optional[str] = None
        self._sync_after_id: Optional[str] = None
        self._retry_count: int = 0
        self._state: dict[str, Any] = {}
        self._last_geom: tuple[int, int, int, int] = (0, 0, 0, 0)
        self._supported: bool = sys.platform == "win32"

    @property
    def is_active(self) -> bool:
        return bool(self._effect_key and self._win is not None and self._win.winfo_exists())

    def _get_win32_user32(self) -> Any:
        import ctypes

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.GetAncestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        user32.GetAncestor.restype = ctypes.c_void_p
        user32.GetWindow.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        user32.GetWindow.restype = ctypes.c_void_p

        is_64 = ctypes.sizeof(ctypes.c_void_p) == 8
        get_wl = user32.GetWindowLongPtrW if is_64 else user32.GetWindowLongW
        set_wl = user32.SetWindowLongPtrW if is_64 else user32.SetWindowLongW
        get_wl.argtypes = [ctypes.c_void_p, ctypes.c_int]
        get_wl.restype = ctypes.c_ssize_t
        set_wl.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
        set_wl.restype = ctypes.c_ssize_t

        user32.SetLayeredWindowAttributes.argtypes = [
            ctypes.c_void_p, ctypes.c_uint32, ctypes.c_ubyte, ctypes.c_uint32,
        ]
        user32.SetLayeredWindowAttributes.restype = ctypes.c_int
        user32.SetWindowPos.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint,
        ]
        user32.SetWindowPos.restype = ctypes.c_int
        return user32, get_wl, set_wl

    def _apply_win32_click_through(
        self,
        win: tk.Toplevel,
        geom: Optional[tuple[int, int, int, int]] = None,
        show_window: bool = False,
    ) -> bool:
        if sys.platform != "win32":
            return False
        try:
            import ctypes

            win.update_idletasks()
            user32, get_wl, set_wl = self._get_win32_user32()
            GA_ROOT = 2
            GW_HWNDPREV = 3

            raw_ov = int(win.winfo_id())
            ov_hwnd = int(user32.GetAncestor(ctypes.c_void_p(raw_ov), GA_ROOT) or raw_ov)
            raw_root = int(self._root.winfo_id())
            root_hwnd = int(user32.GetAncestor(ctypes.c_void_p(raw_root), GA_ROOT) or raw_root)

            # Железная защита: оверлей НИКОГДА не смеет изменять стиль главного окна!
            if not ov_hwnd or not root_hwnd or ov_hwnd == root_hwnd:
                return False

            GWL_STYLE = -16
            GWL_EXSTYLE = -20
            WS_CHILD = 0x40000000
            WS_EX_LAYERED = 0x00080000
            WS_EX_TRANSPARENT = 0x00000020
            WS_EX_NOACTIVATE = 0x08000000
            WS_EX_TOOLWINDOW = 0x00000080
            LWA_COLORKEY = 0x00000001
            SWP_NOSIZE = 0x0001
            SWP_NOMOVE = 0x0002
            SWP_NOZORDER = 0x0004
            SWP_NOACTIVATE = 0x0010
            SWP_FRAMECHANGED = 0x0020
            SWP_SHOWWINDOW = 0x0040

            ov_style = int(get_wl(ctypes.c_void_p(ov_hwnd), GWL_STYLE))
            if ov_style & WS_CHILD:
                return False

            # Дополнительная страховка: главное окно всегда должно оставаться интерактивным
            root_ex = int(get_wl(ctypes.c_void_p(root_hwnd), GWL_EXSTYLE))
            if root_ex & (WS_EX_TRANSPARENT | WS_EX_NOACTIVATE):
                set_wl(
                    ctypes.c_void_p(root_hwnd),
                    GWL_EXSTYLE,
                    root_ex & ~(WS_EX_TRANSPARENT | WS_EX_NOACTIVATE),
                )

            cur_style = int(get_wl(ctypes.c_void_p(ov_hwnd), GWL_EXSTYLE))
            new_style = cur_style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
            if new_style != cur_style:
                set_wl(ctypes.c_void_p(ov_hwnd), GWL_EXSTYLE, new_style)
            user32.SetLayeredWindowAttributes(
                ctypes.c_void_p(ov_hwnd), self.CHROMA_COLORREF, 255, LWA_COLORKEY
            )

            # Точное размещение в Z-порядке: строго сразу НАД root_hwnd (и ПОД любыми диалогами!)
            prev_above_root = user32.GetWindow(ctypes.c_void_p(root_hwnd), GW_HWNDPREV)
            flags = SWP_NOACTIVATE | SWP_FRAMECHANGED
            if show_window:
                flags |= SWP_SHOWWINDOW
            if geom is not None:
                rx, ry, rw, rh = geom
            else:
                rx, ry, rw, rh = 0, 0, 0, 0
                flags |= SWP_NOMOVE | SWP_NOSIZE

            if prev_above_root and int(prev_above_root) == ov_hwnd:
                insert_after = None
                flags |= SWP_NOZORDER
            elif prev_above_root:
                insert_after = ctypes.c_void_p(int(prev_above_root))
            else:
                insert_after = ctypes.c_void_p(0)  # HWND_TOP

            user32.SetWindowPos(
                ctypes.c_void_p(ov_hwnd),
                insert_after,
                int(rx),
                int(ry),
                int(rw),
                int(rh),
                flags,
            )
            return True
        except Exception:
            return False

    def _ensure_window(self) -> bool:
        if not self._supported:
            return False
        if self._win is not None and self._win.winfo_exists():
            return True
        try:
            win = tk.Toplevel(self._root)
            win.withdraw()
            win.wm_overrideredirect(True)
            win.transient(self._root)
            win.configure(bg=self.CHROMA_KEY)
            win.wm_attributes("-transparentcolor", self.CHROMA_KEY)
            canvas = tk.Canvas(
                win,
                bg=self.CHROMA_KEY,
                bd=0,
                highlightthickness=0,
                takefocus=0,
            )
            canvas.pack(fill="both", expand=True)
            if not self._apply_win32_click_through(win):
                win.destroy()
                self._supported = False
                return False
            self._win = win
            self._canvas = canvas
            return True
        except Exception:
            self._supported = False
            self.destroy_overlay()
            return False

    def pause_for_mode_switch(self) -> None:
        """Временно скрывает оверлей на время смены Dark <-> Light в CustomTkinter (withdraw/deiconify)."""
        self._mode_switching = True
        self.stop()
        if self._win is not None and self._win.winfo_exists():
            try:
                self._win.withdraw()
            except tk.TclError:
                pass

    def configure_effect(
        self,
        effect_key: Optional[str],
        animated: bool = True,
        is_light: bool = False,
        density: int = 100,
    ) -> bool:
        self._mode_switching = False
        self.stop()
        clean_eff = effect_key if (effect_key and effect_key in FESTIVE_EFFECT_RENDERERS) else None
        self._effect_key = clean_eff
        self._animated = bool(animated)
        self._is_light = bool(is_light)
        self._density = clamp_festive_density(density)
        self._tick_num = 0
        self._retry_count = 0
        self._state = {}
        self._last_geom = (0, 0, 0, 0)

        if not clean_eff:
            self.destroy_overlay()
            return True

        if not self._ensure_window():
            return False

        self.sync_geometry(force=True)
        if self._animated and not self._paused and self._after_id is None:
            self._schedule_next()
        return True

    def set_animated(self, animated: bool) -> None:
        self._animated = bool(animated)
        self.stop()
        if self.is_active and self._animated and not self._paused:
            self._schedule_next()

    def set_density(self, density: int) -> None:
        self._density = clamp_festive_density(density)
        if not self.is_active:
            return
        self.stop()
        self._state = {}
        self.sync_geometry(force=True)
        if self._animated and not self._paused and self._after_id is None:
            self._schedule_next()

    def defer_tick(self, delay_ms: int = 160) -> None:
        """
        Уступает поток Tkinter при активных действиях пользователя (переключение карточек,
        вкладок, режимов Карточки/Таблица), чтобы UI откликался мгновенно без микрофризов.
        """
        if not self.is_active or not self._animated or self._paused or self._mode_switching:
            return
        if self._after_id is not None:
            try:
                self._root.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None
        try:
            self._after_id = self._root.after(max(self.FRAME_MS, int(delay_ms)), self._tick)
        except tk.TclError:
            self._after_id = None

    def pause(self) -> None:
        self._paused = True
        self.stop()
        if self._win is not None and self._win.winfo_exists():
            try:
                self._win.withdraw()
            except tk.TclError:
                pass

    def resume(self) -> None:
        self._paused = False
        if not self._effect_key or self._mode_switching:
            return
        if self._win is not None and self._win.winfo_exists():
            self.sync_geometry(force=True)
            if self._animated and self._after_id is None:
                self._schedule_next()

    def schedule_sync_geometry(self) -> None:
        if not self.is_active or self._mode_switching:
            return
        if self._sync_after_id is not None:
            try:
                self._root.after_cancel(self._sync_after_id)
            except tk.TclError:
                pass
        try:
            self._sync_after_id = self._root.after(45, self.sync_geometry)
        except tk.TclError:
            self._sync_after_id = None

    def sync_geometry(self, force: bool = False) -> None:
        self._sync_after_id = None
        if self._mode_switching or not self._effect_key or self._win is None or not self._win.winfo_exists():
            return
        if getattr(self._root, "_pin_locked", False):
            try:
                self._win.withdraw()
            except tk.TclError:
                pass
            return
        try:
            if self._root.wm_state() == "iconic" or not self._root.winfo_viewable():
                self._win.withdraw()
                if self._retry_count < 24:
                    self._retry_count += 1
                    self._sync_after_id = self._root.after(120, lambda: self.sync_geometry(force=True))
                return
            rx = int(self._root.winfo_rootx())
            ry = int(self._root.winfo_rooty())
            rw = int(self._root.winfo_width())
            rh = int(self._root.winfo_height())
        except tk.TclError:
            return

        if rw < 160 or rh < 120:
            if self._retry_count < 24:
                self._retry_count += 1
                self._sync_after_id = self._root.after(120, lambda: self.sync_geometry(force=True))
            return

        self._retry_count = 0
        geom = (rx, ry, rw, rh)
        size_changed = force or (rw != self._last_geom[2]) or (rh != self._last_geom[3])
        if force or geom != self._last_geom:
            self._last_geom = geom
            try:
                self._win.geometry(f"{rw}x{rh}{rx:+d}{ry:+d}")
                if not self._paused:
                    if not self._win.winfo_viewable():
                        self._win.deiconify()
                    self._apply_win32_click_through(self._win, geom=geom, show_window=True)
            except tk.TclError:
                return

        if (size_changed or not self._state) and self._effect_key in FESTIVE_EFFECT_RENDERERS and self._canvas is not None:
            init_fn, build_fn, _step_fn = FESTIVE_EFFECT_RENDERERS[self._effect_key]
            self._state = init_fn(rw, rh, is_light=self._is_light, density=self._density)
            try:
                build_fn(self._canvas, rw, rh, self._state, is_light=self._is_light)
            except tk.TclError:
                pass

        # Гарантируем, что цикл анимации снова активен после холодного старта или разблокировки PIN
        if self._animated and not self._paused and self._after_id is None:
            self._schedule_next()

    def _schedule_next(self, delay_ms: Optional[int] = None) -> None:
        if not self.is_active or not self._animated or self._paused or self._mode_switching:
            return
        try:
            wait = self.FRAME_MS if delay_ms is None else max(self.FRAME_MS, int(delay_ms))
            self._after_id = self._root.after(wait, self._tick)
        except tk.TclError:
            self._after_id = None

    def _tick(self) -> None:
        self._after_id = None
        if not self.is_active or not self._animated or self._paused or self._mode_switching:
            return
        if getattr(self._root, "_pin_locked", False):
            self._schedule_next(delay_ms=280)
            return
        try:
            if self._root.wm_state() == "iconic":
                return
            if not self._root.winfo_viewable():
                self._schedule_next(delay_ms=220)
                return
        except tk.TclError:
            return

        rw = max(240, self._last_geom[2] or int(self._root.winfo_width() or 1200))
        rh = max(140, self._last_geom[3] or int(self._root.winfo_height() or 760))
        if not self._state and self._effect_key in FESTIVE_EFFECT_RENDERERS and self._canvas is not None:
            init_fn, build_fn, _ = FESTIVE_EFFECT_RENDERERS[self._effect_key]
            self._state = init_fn(rw, rh, is_light=self._is_light, density=self._density)
            build_fn(self._canvas, rw, rh, self._state, is_light=self._is_light)

        self._tick_num += 1
        if self._effect_key in FESTIVE_EFFECT_RENDERERS and self._canvas is not None:
            _init_fn, _build_fn, step_fn = FESTIVE_EFFECT_RENDERERS[self._effect_key]
            try:
                step_fn(self._canvas, rw, rh, self._state, self._tick_num, is_light=self._is_light)
            except tk.TclError:
                return
        self._schedule_next()

    def stop(self) -> None:
        if self._after_id is not None:
            try:
                self._root.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None
        if self._sync_after_id is not None:
            try:
                self._root.after_cancel(self._sync_after_id)
            except tk.TclError:
                pass
            self._sync_after_id = None

    def destroy_overlay(self) -> None:
        self.stop()
        if self._win is not None:
            try:
                if self._win.winfo_exists():
                    self._win.destroy()
            except tk.TclError:
                pass
            self._win = None
            self._canvas = None


# =============================================================================
# Модальное окно выбора темы оформления (20 тем + плотность частиц + автоподсказка) — v4.9
# =============================================================================

class ThemeSelectorDialog(ctk.CTkToplevel):
    """
    Визуальный выбор из 20 готовых тем оформления (2 базовые + 9 праздничных/тематических
    в Тёмном и Светлом исполнении), ползунок плотности частиц (20%–150%), переключатель
    анимации и настройка автоподсказки темы по календарной дате запуска.
    """

    def __init__(self, parent: "LegalPlannerApp") -> None:
        super().__init__(parent)
        self.parent_app = parent
        self._density_after_id: Optional[str] = None
        self._pick_after_id: Optional[str] = None

        self.title("Темы оформления и праздничные эффекты (20 тем)")
        self.geometry("730x695")
        self.minsize(680, 620)
        self.resizable(False, False)
        self.transient(parent)
        # Важно: окно выбора тем работает БЕЗ grab_set(), чтобы смена Dark <-> Light в CustomTkinter
        # на Windows (withdraw/deiconify заголовка) НИКОГДА не блокировала клики и закрытие главного окна!
        apply_window_icon(self)

        self.protocol("WM_DELETE_WINDOW", self._close_dialog)
        self.bind("<Escape>", lambda _e: self._close_dialog())
        _bind_dialog_ru_hotkeys(self)

        self._build_ui()
        self._center_near_parent(parent)
        self.after(25, lambda: _safe_focus_dialog(self))

    def _close_dialog(self) -> None:
        for aid in (self._density_after_id, self._pick_after_id):
            if aid is not None:
                try:
                    self.after_cancel(aid)
                except tk.TclError:
                    pass
        self._density_after_id = None
        self._pick_after_id = None
        if getattr(self.parent_app, "_theme_selector_dialog", None) is self:
            self.parent_app._theme_selector_dialog = None
        if self.winfo_exists():
            self.destroy()

    def _center_near_parent(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        w, h = 730, 695
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        self.geometry(f"{w}x{h}+{max(20, px + (pw - w) // 2)}+{max(10, py + (ph - h) // 2)}")

    def _build_ui(self) -> None:
        palette = self.parent_app._get_palette()
        self.configure(fg_color=palette["app_bg"])
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._root_box = ctk.CTkFrame(
            self,
            corner_radius=12,
            border_width=1,
            fg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        self._root_box.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        self._root_box.grid_columnconfigure(0, weight=1)
        self._root_box.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(self._root_box, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 6))
        head.grid_columnconfigure(0, weight=1)

        self._lbl_head = ctk.CTkLabel(
            head,
            text="  Темы оформления и праздничные эффекты (20 готовых тем)",
            image=get_ui_icon("palette", "amber", 18),
            compound="left",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=palette["label_fg"],
            anchor="w",
        )
        self._lbl_head.grid(row=0, column=0, sticky="w")

        self._lbl_sub = ctk.CTkLabel(
            head,
            text="Палитры, мерцающие гирлянды по границам и анимация (снег, лепестки, листья, искры) применяются ко всему интерфейсу.",
            font=ctk.CTkFont(size=11),
            text_color=palette["muted_text"],
            anchor="w",
        )
        self._lbl_sub.grid(row=1, column=0, sticky="w", pady=(2, 0))

        self._scroll_body = SmoothScrollableFrame(
            self._root_box,
            corner_radius=9,
            border_width=1,
            fg_color=palette["scroll_bg"],
            bg_color=palette["surface_bg"],
            border_color=palette["surface_border"],
        )
        self._scroll_body.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
        self._scroll_body.grid_columnconfigure(0, weight=1)

        self._render_theme_list()

        # Панель настроек эффектов: анимация, плотность частиц (ползунок) и автоподсказка по дате
        self._settings_box = ctk.CTkFrame(
            self._root_box,
            corner_radius=9,
            border_width=1,
            fg_color=palette["scroll_bg"],
            border_color=palette["surface_border"],
        )
        self._settings_box.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 8))
        self._settings_box.grid_columnconfigure(0, weight=1)

        top_opts = ctk.CTkFrame(self._settings_box, fg_color="transparent")
        top_opts.grid(row=0, column=0, sticky="ew", padx=10, pady=(8, 4))
        top_opts.grid_columnconfigure(0, weight=1)

        self.var_anim = tk.BooleanVar(value=self.parent_app.festive_animations_enabled)
        self.chk_anim = ctk.CTkCheckBox(
            top_opts,
            text="Анимация по всему интерфейсу (движение частиц и мерцание гирлянд)",
            variable=self.var_anim,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=palette["label_fg"],
            border_width=2,
            border_color=("#64748b", "#64748b"),
            fg_color=("#0e7490", "#0284c7"),
            hover_color=("#0b5e75", "#38bdf8"),
            checkmark_color="#ffffff",
            command=self._on_anim_toggled,
        )
        self.chk_anim.grid(row=0, column=0, sticky="w")

        self.var_auto_suggest = tk.BooleanVar(value=self.parent_app.festive_auto_suggest_enabled)
        self.chk_auto_suggest = ctk.CTkCheckBox(
            top_opts,
            text="Автоподсказка праздничной темы по календарной дате при запуске",
            variable=self.var_auto_suggest,
            font=ctk.CTkFont(size=11),
            text_color=palette["muted_text"],
            border_width=2,
            border_color=("#64748b", "#64748b"),
            fg_color=("#2563eb", "#2563eb"),
            hover_color=("#1d4ed8", "#3b82f6"),
            checkmark_color="#ffffff",
            command=self._on_auto_suggest_toggled,
        )
        self.chk_auto_suggest.grid(row=1, column=0, sticky="w", pady=(5, 0))

        dens_row = ctk.CTkFrame(self._settings_box, fg_color="transparent")
        dens_row.grid(row=1, column=0, sticky="ew", padx=10, pady=(4, 8))
        dens_row.grid_columnconfigure(1, weight=1)

        cur_dens = clamp_festive_density(self.parent_app.festive_particle_density)
        self._lbl_density = ctk.CTkLabel(
            dens_row,
            text=f"Плотность частиц (снег / лепестки / листья / искры): {cur_dens}%",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=palette["label_fg"],
            width=330,
            anchor="w",
        )
        self._lbl_density.grid(row=0, column=0, sticky="w", padx=(0, 8))

        self.slider_density = ctk.CTkSlider(
            dens_row,
            from_=20,
            to=150,
            number_of_steps=13,
            command=self._on_density_slider,
        )
        self.slider_density.set(cur_dens)
        self.slider_density.grid(row=0, column=1, sticky="ew")

        footer = ctk.CTkFrame(self._root_box, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 12))
        footer.grid_columnconfigure(0, weight=1)

        self._lbl_hint = ctk.CTkLabel(
            footer,
            text="Совет: клик ПКМ по кнопке темы на верхней панели быстро переключает темы по кругу.",
            font=ctk.CTkFont(size=11),
            text_color=palette["muted_text"],
            anchor="w",
        )
        self._lbl_hint.grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            footer,
            text="Закрыть",
            width=108,
            height=32,
            corner_radius=8,
            fg_color=("#cbd5e1", "#3b4252"),
            hover_color=("#94a3b8", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=self._close_dialog,
        ).grid(row=0, column=1, sticky="e", padx=(8, 0))

    def _render_theme_list(self) -> None:
        for ch in self._scroll_body.winfo_children():
            ch.destroy()

        palette = self.parent_app._get_palette()
        is_dark = self.parent_app.appearance_mode == "Dark"
        active_key = self.parent_app.active_theme_key
        scroll_bg = palette["scroll_bg"]
        self._scroll_body.configure(
            fg_color=scroll_bg, bg_color=palette["surface_bg"], border_color=palette["surface_border"]
        )
        if hasattr(self._scroll_body, "_parent_canvas"):
            self._scroll_body._parent_canvas.configure(bg=scroll_bg)

        row_i = 0

        def _add_section_header(title: str) -> None:
            nonlocal row_i
            ctk.CTkLabel(
                self._scroll_body,
                text=title,
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=palette["muted_text"],
                fg_color=scroll_bg,
                anchor="w",
            ).grid(row=row_i, column=0, sticky="ew", padx=4, pady=(8 if row_i > 0 else 2, 4))
            row_i += 1

        # 1. Базовые темы (2 в ряд)
        _add_section_header("БАЗОВЫЕ ТЕМЫ (БЕЗ ПРАЗДНИЧНЫХ ЭФФЕКТОВ)")
        base_row = ctk.CTkFrame(self._scroll_body, fg_color=scroll_bg, bg_color=scroll_bg)
        base_row.grid(row=row_i, column=0, sticky="ew", padx=2, pady=(0, 6))
        base_row.grid_columnconfigure(0, weight=1, uniform="base_th")
        base_row.grid_columnconfigure(1, weight=1, uniform="base_th")
        row_i += 1

        for col_i, spec in enumerate(list_registered_themes(category="base")):
            tkey = spec["key"]
            is_sel = tkey == active_key
            card_bg = ("#172942" if is_dark else "#e6f0fe") if is_sel else palette["item_bg"]
            card_bd = ("#38bdf8" if is_dark else "#2563eb") if is_sel else palette["item_border"]

            card = ctk.CTkFrame(
                base_row,
                corner_radius=10,
                border_width=2 if is_sel else 1,
                fg_color=card_bg,
                bg_color=scroll_bg,
                border_color=card_bd,
                cursor="hand2",
            )
            card.grid(row=0, column=col_i, sticky="ew", padx=(0 if col_i == 0 else 4, 4 if col_i == 0 else 0))
            card.grid_columnconfigure(1, weight=1)

            ic_lbl = ctk.CTkLabel(
                card, text="", image=get_ui_icon(spec["icon_kind"], spec["icon_tone"], 20),
                width=34, height=34, fg_color=card_bg, bg_color=card_bg, cursor="hand2"
            )
            ic_lbl.grid(row=0, column=0, rowspan=2, padx=(10, 6), pady=8)

            nm = spec["name"] + ("  ✓" if is_sel else "")
            n_lbl = ctk.CTkLabel(
                card, text=nm, font=ctk.CTkFont(size=13, weight="bold"),
                fg_color=card_bg, bg_color=card_bg, text_color=palette["label_fg"], anchor="w", cursor="hand2"
            )
            n_lbl.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=(8, 1))

            d_lbl = ctk.CTkLabel(
                card, text=spec["description"], font=ctk.CTkFont(size=10),
                fg_color=card_bg, bg_color=card_bg, text_color=palette["muted_text"],
                anchor="w", justify="left", wraplength=255, cursor="hand2"
            )
            d_lbl.grid(row=1, column=1, sticky="ew", padx=(0, 8), pady=(0, 8))

            for w in (card, ic_lbl, n_lbl, d_lbl):
                w.bind("<Button-1>", lambda _e, k=tkey: self._pick_theme(k))

        # 2. Все 9 праздничных и тематических групп (18 тем: Тёмная и Светлая для каждой)
        _add_section_header("ПРАЗДНИЧНЫЕ И ТЕМАТИЧЕСКИЕ ТЕМЫ (ТЁМНАЯ И СВЕТЛАЯ ВЕРСИИ)")
        for grp in list_festive_holiday_groups():
            d_spec = grp["dark"]
            l_spec = grp["light"]
            grp_active = (
                (d_spec is not None and d_spec["key"] == active_key)
                or (l_spec is not None and l_spec["key"] == active_key)
            )
            card_bg = ("#172942" if is_dark else "#eef5ff") if grp_active else palette["item_bg"]
            card_bd = ("#38bdf8" if is_dark else "#2563eb") if grp_active else palette["item_border"]

            card = ctk.CTkFrame(
                self._scroll_body,
                corner_radius=10,
                border_width=2 if grp_active else 1,
                fg_color=card_bg,
                bg_color=scroll_bg,
                border_color=card_bd,
            )
            card.grid(row=row_i, column=0, sticky="ew", padx=2, pady=(0, 6))
            card.grid_columnconfigure(1, weight=1)
            row_i += 1

            ctk.CTkLabel(
                card,
                text="",
                image=get_ui_icon(grp["icon_kind"], grp["icon_tone"], 22),
                width=36,
                height=36,
                fg_color=card_bg,
                bg_color=card_bg,
            ).grid(row=0, column=0, rowspan=2, padx=(10, 8), pady=7)

            top_line = ctk.CTkFrame(card, fg_color=card_bg, bg_color=card_bg)
            top_line.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=(7, 1))

            ctk.CTkLabel(
                top_line,
                text=grp["title"],
                font=ctk.CTkFont(size=13, weight="bold"),
                fg_color=card_bg,
                bg_color=card_bg,
                text_color=palette["label_fg"],
                anchor="w",
            ).pack(side="left", padx=(0, 8))

            if grp["season_label"]:
                ctk.CTkLabel(
                    top_line,
                    text=f" {grp['season_label']} ",
                    font=ctk.CTkFont(size=10, weight="bold"),
                    fg_color=("#e0f2fe", "#143047"),
                    bg_color=card_bg,
                    text_color=("#0369a1", "#7dd3fc"),
                    corner_radius=5,
                    height=19,
                ).pack(side="left")

            ctk.CTkLabel(
                card,
                text=grp["description"],
                font=ctk.CTkFont(size=11),
                fg_color=card_bg,
                bg_color=card_bg,
                text_color=palette["muted_text"],
                anchor="w",
                justify="left",
                wraplength=355,
            ).grid(row=1, column=1, sticky="ew", padx=(0, 8), pady=(0, 7))

            mode_btns = ctk.CTkFrame(card, fg_color=card_bg, bg_color=card_bg)
            mode_btns.grid(row=0, column=2, rowspan=2, sticky="e", padx=(4, 10), pady=7)

            for m_spec, m_lbl, m_icon in ((d_spec, "Тёмная", "moon"), (l_spec, "Светлая", "sun")):
                if m_spec is None:
                    continue
                mk = m_spec["key"]
                sel = mk == active_key
                sw = m_spec.get("swatches") or ()
                bg_btn = sw[1] if len(sw) > 1 else ("#162234" if m_spec["base_mode"] == "Dark" else "#f8fafd")
                acc_btn = sw[2] if len(sw) > 2 else "#2563eb"
                fg_txt = "#f8fafc" if m_spec["base_mode"] == "Dark" else "#0f172a"
                btn = ctk.CTkButton(
                    mode_btns,
                    text=f"{m_lbl}{' ✓' if sel else ''}",
                    image=get_ui_icon(m_icon, "amber", 13),
                    compound="left",
                    width=102,
                    height=30,
                    corner_radius=8,
                    border_width=2 if sel else 1,
                    border_color=("#22c55e" if sel else acc_btn),
                    fg_color=bg_btn,
                    hover_color=("#1e3a5f" if m_spec["base_mode"] == "Dark" else "#dbeafe"),
                    text_color=fg_txt,
                    font=ctk.CTkFont(size=11, weight="bold"),
                    command=lambda k=mk: self._pick_theme(k),
                )
                btn.pack(side="left", padx=(0, 5 if m_lbl == "Тёмная" else 0))

        self._scroll_body.sync_layout(reset_scroll=False)

    def _pick_theme(self, theme_key: str) -> None:
        # Откладываем применение на 15 мс, чтобы не разрушать нажатую CTkButton внутри её же клика
        if self._pick_after_id is not None:
            try:
                self.after_cancel(self._pick_after_id)
            except tk.TclError:
                pass
        self._pick_after_id = self.after(15, lambda k=theme_key: self._apply_picked_theme(k))

    def _ensure_on_top(self) -> None:
        if not self.winfo_exists():
            return
        try:
            self.deiconify()
            self.lift()
        except tk.TclError:
            pass

    def _apply_picked_theme(self, theme_key: str) -> None:
        self._pick_after_id = None
        if not self.winfo_exists():
            return
        self.parent_app._set_theme(theme_key)
        if not self.winfo_exists():
            return
        palette = self.parent_app._get_palette()
        self.configure(fg_color=palette["app_bg"])
        self._root_box.configure(fg_color=palette["surface_bg"], border_color=palette["surface_border"])
        self._settings_box.configure(fg_color=palette["scroll_bg"], border_color=palette["surface_border"])
        self._lbl_head.configure(text_color=palette["label_fg"])
        self._lbl_sub.configure(text_color=palette["muted_text"])
        self._lbl_hint.configure(text_color=palette["muted_text"])
        self._lbl_density.configure(text_color=palette["label_fg"])
        self.chk_anim.configure(text_color=palette["label_fg"])
        self.chk_auto_suggest.configure(text_color=palette["muted_text"])
        self._render_theme_list()
        self._ensure_on_top()
        self.after(130, self._ensure_on_top)

    def _on_anim_toggled(self) -> None:
        self.parent_app._set_festive_animations(bool(self.var_anim.get()))

    def _on_auto_suggest_toggled(self) -> None:
        self.parent_app._set_festive_auto_suggest(bool(self.var_auto_suggest.get()))

    def _on_density_slider(self, value: float) -> None:
        dens = clamp_festive_density(value)
        if hasattr(self, "_lbl_density") and self._lbl_density.winfo_exists():
            self._lbl_density.configure(
                text=f"Плотность частиц (снег / лепестки / листья / искры): {dens}%"
            )
        if self._density_after_id is not None:
            try:
                self.after_cancel(self._density_after_id)
            except tk.TclError:
                pass
        self._density_after_id = self.after(140, lambda d=dens: self._commit_density(d))

    def _commit_density(self, dens: int) -> None:
        self._density_after_id = None
        if not self.winfo_exists():
            return
        self.parent_app._set_festive_density(dens)


class DashboardCard(ctk.CTkFrame):
    """Пастельная карточка KPI с цветной верхней акцентной полосой и hover-откликом в единой гамме с реестром."""

    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        filter_key: str,
        accent_color: tuple[str, str],
        on_click: Callable[[str], None],
        pastel_style: Optional[dict[str, dict[str, str]]] = None,
    ) -> None:
        super().__init__(parent, corner_radius=11, border_width=1, cursor="hand2")
        self.filter_key = filter_key
        self.accent_color = accent_color
        self.pastel_style = pastel_style
        self.on_click = on_click
        self.is_active = False
        self._is_hovered = False
        self._last_palette: dict[str, str] = THEME_PALETTES["Dark"]
        self._theme_mode: str = "Dark"

        self.grid_columnconfigure(0, weight=1)

        # Верхняя цветная акцентная полоска
        self.accent_bar = ctk.CTkFrame(
            self,
            height=4,
            corner_radius=2,
            fg_color=accent_color,
        )
        self.accent_bar.grid(row=0, column=0, sticky="ew", padx=10, pady=(7, 4))

        self.lbl_title = ctk.CTkLabel(
            self,
            text=title.upper(),
            font=ctk.CTkFont(size=10, weight="bold"),
            anchor="w",
        )
        self.lbl_title.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 0))

        self.lbl_count = ctk.CTkLabel(
            self,
            text="0",
            font=ctk.CTkFont(size=25, weight="bold"),
            text_color=accent_color,
            anchor="w",
        )
        self.lbl_count.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 8))

        for widget in (self, self.accent_bar, self.lbl_title, self.lbl_count):
            widget.bind("<Button-1>", self._handle_click)
            widget.bind("<Enter>", self._handle_enter)
            widget.bind("<Leave>", self._handle_leave)

    def _handle_click(self, _event: tk.Event) -> None:
        self.on_click(self.filter_key)

    def _handle_enter(self, _event: tk.Event) -> None:
        self._is_hovered = True
        self._apply_visual_state()

    def _handle_leave(self, _event: tk.Event) -> None:
        self._is_hovered = False
        self._apply_visual_state()

    def set_count(self, value: int) -> None:
        self.lbl_count.configure(text=str(value))

    def _apply_visual_state(self) -> None:
        palette = self._last_palette
        mode_key = "Dark" if self._theme_mode == "Dark" else "Light"
        accent_hex = self.accent_color[1] if mode_key == "Dark" else self.accent_color[0]
        p_cfg = self.pastel_style.get(mode_key) if self.pastel_style else None

        if p_cfg:
            if self.is_active:
                bg = p_cfg["active_bg"]
                border = accent_hex
                bw = 2
            elif self._is_hovered:
                bg = p_cfg["hover_bg"]
                border = accent_hex
                bw = 1
            else:
                bg = p_cfg["bg"]
                border = p_cfg["border"]
                bw = 1
            title_fg = p_cfg["title_fg"]
        else:
            if self.is_active:
                bg = palette["card_active_bg"]
                border = accent_hex
                bw = 2
            elif self._is_hovered:
                bg = palette["card_hover_bg"]
                border = palette["card_hover_border"]
                bw = 1
            else:
                bg = palette["card_bg"]
                border = palette["card_border"]
                bw = 1
            title_fg = palette["muted_text"]

        self.configure(fg_color=bg, border_color=border, border_width=bw)
        self.accent_bar.configure(bg_color=bg, fg_color=accent_hex)
        self.lbl_title.configure(fg_color=bg, bg_color=bg, text_color=title_fg)
        self.lbl_count.configure(fg_color=bg, bg_color=bg, text_color=accent_hex)

    def set_active(
        self,
        active: bool,
        palette: dict[str, str],
        theme_mode: Optional[str] = None,
    ) -> None:
        self.is_active = active
        self._last_palette = palette
        if theme_mode is not None:
            self._theme_mode = theme_mode
        else:
            self._theme_mode = "Light" if palette.get("app_bg") == THEME_PALETTES["Light"]["app_bg"] else "Dark"
        self._apply_visual_state()


# =============================================================================
# Главное окно приложения «Юридический планер / Задачник юрисконсульта»
# =============================================================================

class LegalPlannerApp(ctk.CTk):
    """Главное окно Master-Detail задачника юрисконсульта."""

    TAB_CARD: str = "Карточка"
    TAB_SUBTASKS: str = "Этапы"
    TAB_DOCS: str = "Документы"
    TAB_LOGS: str = "Ход работы"

    TREE_COLUMNS: tuple[tuple[str, str, int, str], ...] = (
        ("id", "ID", 44, "center"),
        ("updated_at", "Изменена", 108, "center"),
        ("created_at", "Создана", 84, "center"),
        ("priority", "Приоритет", 118, "w"),
        ("deadline", "Дедлайн", 96, "center"),
        ("category", "Категория", 132, "w"),
        ("title", "Задача", 224, "w"),
        ("entity_ref", "Контрагент / Дело", 160, "w"),
        ("status", "Статус", 104, "w"),
        ("subtasks", "Этапы", 56, "center"),
    )

    CARD_SORT_OPTIONS: tuple[tuple[str, str], ...] = (
        ("updated_at", "Последнее изменение"),
        ("id", "№ (ID)"),
        ("deadline", "Дедлайн"),
        ("priority", "Приоритет"),
        ("created_at", "Дата создания"),
        ("status", "Статус"),
        ("category", "Категория"),
        ("title", "Наименование задачи"),
        ("entity_ref", "Контрагент / Дело"),
        ("subtasks", "Прогресс этапов"),
    )

    def __init__(self) -> None:
        # Инициализируем БД (с защитным откатом на путь по умолчанию, если внешняя папка/флешка недоступна)
        # и применяем сохраненную тему ДО создания окна CTk.
        self._startup_db_warning: Optional[str] = None
        configured_path = load_configured_db_path()
        try:
            self.db = DatabaseManager(db_path=configured_path)
        except Exception as exc:
            fallback_path = get_default_db_path()
            self._startup_db_warning = (
                f"Не удалось открыть сохраненную базу данных:\n{configured_path}\n"
                f"Причина: {exc}\n\n"
                f"Временно открыта база по умолчанию:\n{fallback_path}\n\n"
                "Вы можете выбрать другой путь через кнопку «База данных» на верхней панели."
            )
            self.db = DatabaseManager(db_path=fallback_path)

        self._dir_color_maps: dict[str, dict[str, str]] = {
            dt: self.db.get_directory_color_map(dt) for dt in ("category", "status", "priority", "counterparty")
        }

        raw_app_theme = self.db.get_setting("app_theme", "").strip()
        if not raw_app_theme:
            raw_app_theme = self.db.get_setting("appearance_mode", "Dark").strip()
        self.active_theme_key: str = resolve_theme_key(raw_app_theme)
        self.appearance_mode: str = get_theme_spec(self.active_theme_key)["base_mode"]
        saved_anim = self.db.get_setting("festive_animations_enabled", "1").strip().lower()
        self.festive_animations_enabled: bool = saved_anim not in ("0", "false", "no", "off")
        self.festive_particle_density: int = clamp_festive_density(
            self.db.get_setting("festive_particle_density", "100").strip(), default=100
        )
        saved_auto_sug = self.db.get_setting("festive_auto_suggest_enabled", "1").strip().lower()
        self.festive_auto_suggest_enabled: bool = saved_auto_sug not in ("0", "false", "no", "off")
        self._active_holiday_suggestion: Optional[dict[str, str]] = None
        self._theme_selector_dialog: Optional[ThemeSelectorDialog] = None
        self._overlay_finalize_after_id: Optional[str] = None

        saved_reg_view = self.db.get_setting("registry_view_mode", "cards").strip().lower()
        self.registry_view_mode: str = "table" if saved_reg_view == "table" else "cards"

        try:
            raw_ratio = float(self.db.get_setting("workspace_split_ratio", "0.60").strip())
            self._split_ratio: float = max(0.42, min(0.74, raw_ratio))
        except (ValueError, TypeError):
            self._split_ratio = 0.60

        saved_meta_coll = self.db.get_setting("card_meta_collapsed", "0").strip().lower()
        self.card_meta_collapsed: bool = saved_meta_coll in ("1", "true", "yes")

        configure_windows_app_id()
        ctk.set_appearance_mode(self.appearance_mode)
        ctk.set_default_color_theme("blue")

        super().__init__()
        apply_window_icon(self, is_root=True)
        _GLOBAL_TOOLTIP_MANAGER.bind_app(self, lambda: self.appearance_mode)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.festive_overlay: FestiveOverlayController = FestiveOverlayController(self)
        self.bind("<Unmap>", self._on_app_unmap, add="+")
        self.bind("<Map>", self._on_app_map, add="+")
        self.bind("<Configure>", self._on_app_configure, add="+")

        self.current_task_id: Optional[int] = None
        self.is_creating_new: bool = False
        self.active_dashboard_filter: str = "all"
        self.task_view_mode: str = "Активные"
        self.focus_mode: bool = False
        self._pre_focus_state: Optional[dict[str, str]] = None
        self.active_date_preset: Optional[int] = 1
        self._date_preset_buttons: dict[Optional[int], ctk.CTkButton] = {}
        self._suppress_date_trace: bool = False
        self._suppress_search_trace: bool = False
        self._focus_icons: dict[str, Any] = {}
        self._active_sync_dialog: Optional[PortableSyncDialog] = None
        self._pin_locked: bool = self.db.is_app_lock_enabled()
        self.sort_column: str = "updated_at"
        self.sort_reverse: bool = True
        self.displayed_tasks: list[dict[str, Any]] = []
        self._search_after_id: Optional[str] = None
        self._suppress_tree_select: bool = False
        self._task_card_widgets: dict[int, dict[str, Any]] = {}
        self._displayed_tasks_by_id: dict[int, dict[str, Any]] = {}
        self._selected_card_id: Optional[int] = None
        self._task_links_map: dict[int, list[int]] = {}
        self._task_link_cluster_color: dict[int, int] = {}
        self._visible_link_groups: list[dict[str, Any]] = []
        self._link_rail_canvas: Optional[tk.Canvas] = None
        self._link_rail_width: int = 0
        self._link_rail_redraw_after_id: Optional[str] = None
        self._cards_dirty: bool = True
        self._table_dirty: bool = True
        self._dirty_tabs: set[str] = set()
        self._secondary_tabs_enabled: Optional[bool] = None
        self._tab_refresh_after_id: Optional[str] = None
        self._ui_fonts: dict[str, ctk.CTkFont] = {}
        self._cards_wrap_after_id: Optional[str] = None
        self._last_cards_wrap_width: int = -1
        self._cards_scroll_restore_gen: int = 0
        self._tree_col_widths: dict[str, int] = {cid: w for cid, _lbl, w, _anc in self.TREE_COLUMNS}
        self._tree_resize_after_id: Optional[str] = None
        self._last_tree_width: int = -1
        self._tree_tooltip: Optional[TreeviewRowTooltip] = None

        # Реестры виджетов для гарантированной перекраски при переключении Темной/Светлой темы
        self._surface_frames: list[ctk.CTkFrame] = []
        self._divider_frames: list[ctk.CTkFrame] = []
        self._tonal_option_menus: list[ctk.CTkOptionMenu] = []
        self._option_menu_wrappers: list[ctk.CTkFrame] = []
        self._card_labels: list[ctk.CTkLabel] = []
        self._card_bg_widgets: list[Any] = []
        self._card_row_frames: list[ctk.CTkFrame] = []
        self._detail_bg_frames: list[ctk.CTkFrame] = []
        self._detail_bg_labels: list[ctk.CTkLabel] = []
        self._detail_bg_muted_labels: list[ctk.CTkLabel] = []
        self._detail_bg_widgets: list[Any] = []
        self._detail_border_widgets: list[Any] = []
        self._active_detail_bg: str = self._get_palette()["scroll_bg"]
        self._active_detail_border: str = self._get_palette()["surface_border"]
        self._active_detail_strip: str = "#2563eb"
        self._title_placeholder_text: str = "Например: Подготовить отзыв на исковое заявление..."
        self._entity_placeholder_text: str = "ООО «Ромашка» / Дело № А32-12345/2026 / КН 23:43:..."
        self._title_placeholder_active: bool = False
        self._entity_placeholder_active: bool = False
        self._collapsed_wrap_after_id: Optional[str] = None
        self._last_collapsed_wrap_w: int = -1
        self._tab_counts: dict[str, str] = {
            self.TAB_SUBTASKS: "",
            self.TAB_DOCS: "",
            self.TAB_LOGS: "",
        }
        self._subtask_displays: list[RichTextDisplay] = []
        self._subtask_rows: list[tuple[int, ctk.CTkFrame]] = []
        self._drag_subtask_id: Optional[int] = None
        self._drag_start_index: int = -1
        self._drag_target_index: int = -1
        self._drag_start_y: int = 0
        self._drag_moved: bool = False
        self._drag_last_y_root: int = 0
        self._drag_highlight_index: int = -1
        self._drag_autoscroll_speed: float = 0.0
        self._drag_autoscroll_after_id: Optional[str] = None
        self._subtask_scroll_restore_gen: int = 0
        self._log_displays: list[RichTextDisplay] = []
        self._subtask_wrap_after_id: Optional[str] = None
        self._subtask_input_resize_after_id: Optional[str] = None
        self._subtask_placeholder_text: str = (
            "Введите промежуточный этап (Enter — добавить, Shift+Enter — новая строка)..."
        )
        self._subtask_placeholder_active: bool = False
        self._subtask_input_enabled: bool = True
        self._last_subtask_input_height: int = SUBTASK_INPUT_MIN_HEIGHT
        self._last_subtask_input_width: int = -1

        self.title(f"Юридический планер v{APP_VERSION} — Задачник юрисконсульта")
        self.geometry("1360x820")
        self.minsize(1100, 680)

        self.bind("<Control-KeyPress>", self._on_global_ctrl_keypress)

        self._context_target: Optional[tk.Widget] = None
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Вырезать", command=lambda: self._context_action("cut"))
        self.context_menu.add_command(label="Копировать", command=lambda: self._context_action("copy"))
        self.context_menu.add_command(label="Вставить", command=lambda: self._context_action("paste"))
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Выделить всё", command=lambda: self._context_action("select_all"))

        self.style = ttk.Style(self)
        self.dashboard_cards: dict[str, DashboardCard] = {}
        self._init_shared_ui_fonts()

        self._build_layout()
        # Повторно синхронизируем тему CustomTkinter после построения всех виджетов
        ctk.set_appearance_mode(self.appearance_mode)
        self._apply_theme_styles()
        # Разворачиваем окно на весь экран (оконный режим с заголовком и панелью задач)
        self.after(15, self._maximize_window)
        self.after(80, self._ensure_theme_synced)
        self.after(110, self._apply_saved_split_ratio)
        self.after(280, self._apply_saved_split_ratio)
        if self._startup_db_warning:
            self.after(
                220,
                lambda msg=self._startup_db_warning: messagebox.showwarning(
                    "База данных недоступна", msg
                ),
            )
        # Тихая автоочистка старых архивов в backups/ при запуске (если включена)
        try:
            auto_clean_res = self.db.run_auto_backup_cleanup()
            if auto_clean_res.get("deleted_count", 0) > 0:
                self.after(
                    180,
                    lambda r=auto_clean_res: self._set_status(
                        f"Автоочистка backups/: удалено старых архивов — {r['deleted_count']} (освобождено {r['freed_label']})."
                    ),
                )
        except Exception:
            pass

        # По умолчанию при открытии программы активен фильтр по дате создания: 1 мес
        self._apply_created_months_preset(1, refresh=False)
        self._refresh_all()

        if not self.displayed_tasks:
            self._start_new_task()
            total_in_db = self.db.get_dashboard_stats().get("total", 0)
            if total_in_db > 0:
                self._set_status(
                    f"Фильтр «1 мес»: задач за последний месяц не найдено (всего в базе: {total_in_db} — выберите 3/6/12 мес или «Все»)."
                )
        else:
            first_id = self.displayed_tasks[0]["id"]
            self._select_tree_row_by_id(first_id)
            self._load_task_into_detail(first_id)
        self._win32_drop_cb = None
        try:
            self.db.purge_expired_trash(30)
        except Exception:
            pass
        self.after(220, self._sync_festive_overlay_after_start)
        self.after(460, self._sync_festive_overlay_after_start)
        self.after(300, self._init_win32_drag_drop)
        self.after(420, self._maybe_show_startup_briefing)
        self.after(520, self._maybe_show_holiday_suggestion)

    def _maximize_window(self) -> None:
        """Разворачивает главное окно на весь экран в оконном режиме (с заголовком и панелью задач)."""
        if not self.winfo_exists() or getattr(self, "_pin_locked", False):
            return
        try:
            self.state("zoomed")
        except tk.TclError:
            try:
                self.attributes("-zoomed", True)
            except tk.TclError:
                w = self.winfo_screenwidth()
                h = self.winfo_screenheight()
                self.geometry(f"{w}x{h}+0+0")
        self.after(120, self._sync_festive_overlay_after_start)

    # -------------------------------------------------------------------------
    # Работа с горячими клавишами Windows (RU/EN) и контекстным меню ПКМ
    # -------------------------------------------------------------------------

    def _on_global_ctrl_keypress(self, event: tk.Event) -> Optional[str]:
        """
        Глобальный обработчик Ctrl+C / Ctrl+V / Ctrl+X / Ctrl+A и Ctrl+K по физическому keycode Windows.
        Устраняет проблему неработающих горячих клавиш на русской раскладке в Tkinter.
        """
        if event.state & 0x20000:
            return None

        # Ctrl+K (keycode 75 на RU/EN) — Глобальный поиск по всему содержимому (v3.9)
        if event.keycode == 75:
            self._open_global_search()
            return "break"

        widget = self.focus_get()
        if not isinstance(widget, (tk.Entry, tk.Text)):
            if event.keycode == 86 and hasattr(self, "tabview") and self.tabview.get() == self.TAB_DOCS:
                self._paste_attachment_from_clipboard()
                return "break"
            return None

        keycode = event.keycode
        keysym_lower = (event.keysym or "").lower()

        if keycode == 65:
            self._select_all_in_widget(widget)
            return "break"

        # Форматирование текста Ctrl+B / Ctrl+I / Ctrl+U (на RU и EN раскладках)
        if isinstance(widget, tk.Text):
            desc_inner = getattr(getattr(self, "txt_description", None), "_textbox", None)
            log_inner = getattr(getattr(self, "txt_new_log", None), "_textbox", None)
            if widget in (desc_inner, log_inner):
                if keycode == 66:
                    apply_rich_format_action(
                        widget, "bold", theme_mode=self.appearance_mode,
                        on_no_selection=lambda: self._set_status("Выделите фрагмент текста для форматирования."),
                    )
                    return "break"
                if keycode == 73:
                    apply_rich_format_action(
                        widget, "italic", theme_mode=self.appearance_mode,
                        on_no_selection=lambda: self._set_status("Выделите фрагмент текста для форматирования."),
                    )
                    return "break"
                if keycode == 85:
                    apply_rich_format_action(
                        widget, "underline", theme_mode=self.appearance_mode,
                        on_no_selection=lambda: self._set_status("Выделите фрагмент текста для форматирования."),
                    )
                    return "break"

        if keysym_lower in ("c", "v", "x"):
            return None

        if keycode == 67:  # C -> Copy
            widget.event_generate("<<Copy>>")
            return "break"
        if keycode == 86:  # V -> Paste
            sub_inner = getattr(getattr(self, "txt_new_subtask", None), "_textbox", None)
            title_inner = getattr(getattr(self, "txt_title", None), "_textbox", None)
            entity_inner = getattr(getattr(self, "txt_entity", None), "_textbox", None)
            if sub_inner is not None and widget is sub_inner:
                self._hide_subtask_placeholder()
            elif title_inner is not None and widget is title_inner:
                self._hide_card_field_placeholder("title")
            elif entity_inner is not None and widget is entity_inner:
                self._hide_card_field_placeholder("entity")
            widget.event_generate("<<Paste>>")
            if sub_inner is not None and widget is sub_inner:
                self.after(15, self._update_subtask_input_height)
            elif title_inner is not None and widget is title_inner:
                self.after(10, lambda: self._sanitize_single_paragraph_textbox("title"))
            elif entity_inner is not None and widget is entity_inner:
                self.after(10, lambda: self._sanitize_single_paragraph_textbox("entity"))
            return "break"
        if keycode == 88:  # X -> Cut
            widget.event_generate("<<Cut>>")
            sub_inner = getattr(getattr(self, "txt_new_subtask", None), "_textbox", None)
            if sub_inner is not None and widget is sub_inner:
                self.after(15, self._update_subtask_input_height)
            return "break"

        return None

    @staticmethod
    def _select_all_in_widget(widget: tk.Widget) -> None:
        if isinstance(widget, tk.Entry):
            widget.select_range(0, "end")
            widget.icursor("end")
        elif isinstance(widget, tk.Text):
            widget.tag_add("sel", "1.0", "end-1c")
            widget.mark_set("insert", "end-1c")
            widget.see("insert")

    def _bind_context_menu(self, ctk_widget: Any) -> None:
        """Привязывает контекстное меню ПКМ к внутреннему tk.Entry или tk.Text виджета CTk."""
        inner = getattr(ctk_widget, "_entry", None) or getattr(ctk_widget, "_textbox", None) or ctk_widget
        inner.bind("<Button-3>", lambda e, w=inner: self._show_context_menu(e, w), add="+")

    def _show_context_menu(self, event: tk.Event, target_widget: tk.Widget) -> None:
        self._context_target = target_widget
        target_widget.focus_set()
        try:
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()

    def _context_action(self, action: str) -> None:
        widget = self._context_target
        if widget is None or not widget.winfo_exists():
            return
        widget.focus_set()
        if action == "cut":
            widget.event_generate("<<Cut>>")
            sub_inner = getattr(getattr(self, "txt_new_subtask", None), "_textbox", None)
            if sub_inner is not None and widget is sub_inner:
                self.after(15, self._update_subtask_input_height)
        elif action == "copy":
            widget.event_generate("<<Copy>>")
        elif action == "paste":
            sub_inner = getattr(getattr(self, "txt_new_subtask", None), "_textbox", None)
            title_inner = getattr(getattr(self, "txt_title", None), "_textbox", None)
            entity_inner = getattr(getattr(self, "txt_entity", None), "_textbox", None)
            if sub_inner is not None and widget is sub_inner:
                self._hide_subtask_placeholder()
            elif title_inner is not None and widget is title_inner:
                self._hide_card_field_placeholder("title")
            elif entity_inner is not None and widget is entity_inner:
                self._hide_card_field_placeholder("entity")
            widget.event_generate("<<Paste>>")
            if sub_inner is not None and widget is sub_inner:
                self.after(15, self._update_subtask_input_height)
            elif title_inner is not None and widget is title_inner:
                self.after(10, lambda: self._sanitize_single_paragraph_textbox("title"))
            elif entity_inner is not None and widget is entity_inner:
                self.after(10, lambda: self._sanitize_single_paragraph_textbox("entity"))
        elif action == "select_all":
            self._select_all_in_widget(widget)

    # -------------------------------------------------------------------------
    # Построение основного интерфейса (Top Bar + Left 60% / Right 40%)
    # -------------------------------------------------------------------------

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)

        self._build_top_panel()
        self._build_main_workspace()
        self._build_status_bar()

    def _build_top_panel(self) -> None:
        top_container = ctk.CTkFrame(self, fg_color="transparent")
        top_container.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 8))
        self._top_container = top_container

        # 1. Верхняя бренд-панель и группа действий (всегда закреплена самой первой сверху через pack)
        header_card = ctk.CTkFrame(
            top_container,
            corner_radius=12,
            border_width=1,
            fg_color=SURFACE_BG,
            border_color=SURFACE_BORDER,
        )
        header_card.pack(side="top", fill="x", pady=(0, 8))
        self._surface_frames.append(header_card)
        self._header_card = header_card

        action_bar = ctk.CTkFrame(header_card, fg_color="transparent")
        action_bar.pack(side="top", fill="x", padx=10, pady=7)
        action_bar.grid_columnconfigure(0, weight=1)
        self._action_bar = action_bar

        # Тематическая акцентная полоса в шапке (подключается поверх action_bar только в праздничных темах)
        self._header_accent_strip = ctk.CTkFrame(header_card, height=3, corner_radius=2, fg_color="#2563eb")

        # Резервный праздничный баннер (подключается над header_card только если Win32-оверлей недоступен)
        self.festive_banner = FestiveBannerCanvas(
            top_container,
            height=38,
            on_double_click=self._open_theme_selector,
            before_widget=header_card,
        )
        attach_tooltip(
            self.festive_banner.canvas,
            "Праздничное оформление планера (гирлянда и анимация снега)\nДвойной клик или кнопка выбора темы — переключить тему или отключить анимацию",
        )

        # Ненавязчивая полоса автоподсказки праздничной темы по календарной дате (показывается над header_card по дате)
        self.holiday_suggest_bar = ctk.CTkFrame(
            top_container,
            corner_radius=10,
            border_width=1,
            fg_color=("#e0f2fe", "#122947"),
            border_color=("#38bdf8", "#38bdf8"),
        )
        self.holiday_suggest_bar.grid_columnconfigure(0, weight=1)
        self._lbl_holiday_suggest = ctk.CTkLabel(
            self.holiday_suggest_bar,
            text="",
            compound="left",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#0c4a6e", "#e0f2fe"),
            anchor="w",
        )
        self._lbl_holiday_suggest.grid(row=0, column=0, sticky="ew", padx=(12, 8), pady=6)
        sug_btns = ctk.CTkFrame(self.holiday_suggest_bar, fg_color="transparent")
        sug_btns.grid(row=0, column=1, sticky="e", padx=(0, 8), pady=5)
        self._btn_sug_dark = ctk.CTkButton(
            sug_btns, text="Включить (Тёмная)", image=get_ui_icon("moon", "amber", 13), compound="left",
            width=142, height=26, corner_radius=7, font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#142947", hover_color="#1d3c69", border_width=1, border_color="#38bdf8", text_color="#f8fafc",
            command=lambda: self._accept_holiday_suggestion("dark"),
        )
        self._btn_sug_dark.pack(side="left", padx=(0, 5))
        self._btn_sug_light = ctk.CTkButton(
            sug_btns, text="Включить (Светлая)", image=get_ui_icon("sun", "amber", 13), compound="left",
            width=146, height=26, corner_radius=7, font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#e0f2fe", hover_color="#bae6fd", border_width=1, border_color="#0284c7", text_color="#0c4a6e",
            command=lambda: self._accept_holiday_suggestion("light"),
        )
        self._btn_sug_light.pack(side="left", padx=(0, 6))
        self._btn_sug_dismiss = ctk.CTkButton(
            sug_btns, text="Скрыть", width=66, height=26, corner_radius=7, font=ctk.CTkFont(size=11),
            fg_color="transparent", hover_color=("#cbd5e1", "#1e3a5f"), border_width=1,
            border_color=("#64748b", "#475569"), text_color=("#334155", "#cbd5e1"),
            command=self._dismiss_holiday_suggestion,
        )
        self._btn_sug_dismiss.pack(side="left")

        title_box = ctk.CTkFrame(action_bar, fg_color="transparent")
        title_box.grid(row=0, column=0, sticky="w")

        # Фирменная HD-эмблема (Весы правосудия, PNG со сглаживанием)
        self._brand_emblem_img, is_ctk_emblem = create_brand_emblem_image(display_size=40)
        if self._brand_emblem_img is not None:
            if is_ctk_emblem:
                ctk.CTkLabel(
                    title_box,
                    text="",
                    image=self._brand_emblem_img,
                    fg_color="transparent",
                    width=40,
                    height=40,
                ).pack(side="left", padx=(0, 9))
            else:
                self._fallback_emblem_lbl = tk.Label(
                    title_box,
                    image=self._brand_emblem_img,
                    bd=0,
                    highlightthickness=0,
                    bg=self._get_palette()["surface_bg"],
                )
                self._fallback_emblem_lbl.pack(side="left", padx=(0, 9))

        title_text_col = ctk.CTkFrame(title_box, fg_color="transparent")
        title_text_col.pack(side="left")

        title_top_line = ctk.CTkFrame(title_text_col, fg_color="transparent")
        title_top_line.pack(anchor="w")

        ctk.CTkLabel(
            title_top_line,
            text="Юридический планер",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=LABEL_TEXT_COLOR,
        ).pack(side="left")

        self._ver_pill_frame = ctk.CTkFrame(
            title_top_line,
            corner_radius=9,
            border_width=1,
            height=26,
            fg_color=("#dbeafe", "#1e3a5f"),
            border_color=("#60a5fa", "#3b82f6"),
            cursor="hand2",
        )
        self._ver_pill_frame.pack(side="left", padx=(8, 0), pady=(1, 0))

        self._ver_pill_lbl = ctk.CTkLabel(
            self._ver_pill_frame,
            text=f"v{APP_VERSION}",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="transparent",
            text_color=("#1d4ed8", "#93c5fd"),
            height=22,
            cursor="hand2",
        )
        self._ver_pill_lbl.pack(padx=10, pady=1)
        self._ver_pill_frame.bind("<Button-1>", lambda _e: self._open_user_guide())
        self._ver_pill_lbl.bind("<Button-1>", lambda _e: self._open_user_guide())
        attach_tooltip(
            self._ver_pill_frame,
            f"Версия LegalPlanner v{APP_VERSION}\nНажмите, чтобы открыть руководство пользователя и историю изменений",
        )

        ctk.CTkLabel(
            title_text_col,
            text="Рабочее место юрисконсульта • Сроки, этапы, документы",
            font=ctk.CTkFont(size=11),
            text_color=("#64748b", "#8b98ae"),
        ).pack(anchor="w")

        # Правая панель действий: гармоничные пастельно-тональные кнопки в едином цветовом коде с карточками реестра
        buttons_box = ctk.CTkFrame(action_bar, fg_color="transparent")
        buttons_box.grid(row=0, column=1, sticky="e")

        # 1. Главная CTA-кнопка — благородный изумрудно-шалфейный акцент
        btn_new_task = ctk.CTkButton(
            buttons_box,
            text="Новая",
            image=get_ui_icon("plus", "white", 15),
            compound="left",
            width=84,
            height=35,
            corner_radius=9,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#1e824c", "#1b5e3c"),
            hover_color=("#166c3e", "#22744a"),
            border_color=("#15803d", "#34a86e"),
            text_color=("#ffffff", "#ecfdf5"),
            command=self._start_new_task,
        )
        btn_new_task.pack(side="left", padx=(0, 5))
        attach_tooltip(
            btn_new_task,
            "Создать новую задачу\nОткрыть чистую карточку дела с автоматическим подбором свободного ID",
        )

        # 1а. Шаблоны дел — оливково-льняная пастель
        btn_templates = ctk.CTkButton(
            buttons_box,
            text="Шаблоны",
            image=get_ui_icon("templates", "olive", 15),
            compound="left",
            width=94,
            height=35,
            corner_radius=9,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#f1f5e5", "#23281a"),
            hover_color=("#e2ebc8", "#2f3723"),
            border_color=("#c2ce9b", "#454f33"),
            text_color=("#3f6212", "#bef264"),
            command=self._open_templates_dialog,
        )
        btn_templates.pack(side="left", padx=(0, 4))
        attach_tooltip(
            btn_templates,
            "Библиотека и редактор шаблонов\nСоздание типовых дел с готовыми этапами, расчётом сроков РФ и импортом/экспортом .json",
        )

        # 1б. Справочники планера — индиго-пастель (v4.3)
        btn_directories = ctk.CTkButton(
            buttons_box,
            text="Справочники",
            image=get_ui_icon("book", "indigo", 15),
            compound="left",
            width=112,
            height=35,
            corner_radius=9,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#eceffd", "#1d2238"),
            hover_color=("#dce2fb", "#272e4c"),
            border_color=("#b4bfe8", "#3c4673"),
            text_color=("#3730a3", "#a5b4fc"),
            command=self._open_directories_dialog,
        )
        btn_directories.pack(side="left", padx=(0, 4))
        attach_tooltip(
            btn_directories,
            "Редактор справочников планера\nУправление категориями, статусами, приоритетами, контрагентами/объектами и цветами бейджей",
        )

        # 1в. Календарь дел — мятно-зелёная пастель
        btn_calendar = ctk.CTkButton(
            buttons_box,
            text="Календарь",
            image=get_ui_icon("calendar", "green", 15),
            compound="left",
            width=102,
            height=35,
            corner_radius=9,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#e7f5ed", "#162923"),
            hover_color=("#d2edde", "#1e3a30"),
            border_color=("#9ecfb6", "#2d5246"),
            text_color=("#166534", "#86efac"),
            command=self._open_calendar_dialog,
        )
        btn_calendar.pack(side="left", padx=(0, 4))
        attach_tooltip(
            btn_calendar,
            "Календарь дел и промежуточных сроков\nОбзор дедлайнов задач и этапов по месяцам с учётом выходных и праздников РФ",
        )

        # 1г. Утренний брифинг — янтарно-кремовая пастель
        self.btn_briefing = ctk.CTkButton(
            buttons_box,
            text="Брифинг",
            image=get_ui_icon("bell", "amber", 15),
            compound="left",
            width=100,
            height=35,
            corner_radius=9,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#fbf3e4", "#2a2216"),
            hover_color=("#f5e5c7", "#3a2f20"),
            border_color=("#e2c89d", "#54422a"),
            text_color=("#92400e", "#fbbf24"),
            command=self._open_morning_briefing,
        )
        self.btn_briefing.pack(side="left", padx=(0, 4))
        attach_tooltip(
            self.btn_briefing,
            "Утренний брифинг юрисконсульта\nСводка на сегодня: просрочка, горящие сроки (≤ 3 дн.), срочные этапы и ожидание ответов",
        )

        sep1 = ctk.CTkFrame(buttons_box, width=1, height=24, fg_color=DIVIDER_BG)
        sep1.pack(side="left", padx=(0, 4))
        self._divider_frames.append(sep1)

        # 2. Excel (.xlsx) — небесно-голубая пастель
        btn_excel = ctk.CTkButton(
            buttons_box,
            text="Excel",
            image=get_ui_icon("excel", "blue", 15),
            compound="left",
            width=74,
            height=35,
            corner_radius=9,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            border_color=("#9ebce4", "#304a6e"),
            text_color=("#1e40af", "#93c5fd"),
            command=self._export_excel,
        )
        btn_excel.pack(side="left", padx=(0, 4))
        attach_tooltip(
            btn_excel,
            "Управленческий отчёт Excel (.xlsx)\nВыгрузка 3-листовой книги с KPI-дашбордом, диаграммами, реестром задач и этапами",
        )

        # 3. Печать (HTML) — пыльно-лавандовая пастель
        btn_print_html = ctk.CTkButton(
            buttons_box,
            text="Печать",
            image=get_ui_icon("print", "violet", 15),
            compound="left",
            width=82,
            height=35,
            corner_radius=9,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#f1ebfa", "#241d36"),
            hover_color=("#e4d8f7", "#31274a"),
            border_color=("#c3afe2", "#473a66"),
            text_color=("#5b21b6", "#d8b4fe"),
            command=self._export_html,
        )
        btn_print_html.pack(side="left", padx=(0, 4))
        attach_tooltip(
            btn_print_html,
            "Печать сводного реестра (HTML / A4)\nСформировать печатную форму текущей выборки задач и открыть в браузере",
        )

        # 4. Бэкап (.zip) — бирюзово-дымчатая пастель
        btn_backup = ctk.CTkButton(
            buttons_box,
            text="Бэкап",
            image=get_ui_icon("backup", "teal", 15),
            compound="left",
            width=78,
            height=35,
            corner_radius=9,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#e5f4f6", "#15282f"),
            hover_color=("#d0ebef", "#1d3740"),
            border_color=("#9acbd2", "#2b505d"),
            text_color=("#0e7490", "#67e8f9"),
            command=self._create_backup,
        )
        btn_backup.pack(side="left", padx=(0, 4))
        attach_tooltip(
            btn_backup,
            "Резервные копии (.zip) и очистка backups/\nСоздание полного архива базы данных и вложений, ручная и автоочистка старых копий",
        )

        # 5. Перенос / Облако — персиково-кремовая пастель
        btn_sync = ctk.CTkButton(
            buttons_box,
            text="Перенос",
            image=get_ui_icon("sync", "peach", 15),
            compound="left",
            width=88,
            height=35,
            corner_radius=9,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#faeee6", "#2e201b"),
            hover_color=("#f5dece", "#3d2b24"),
            border_color=("#e3ba9f", "#5a3e35"),
            text_color=("#9a3412", "#fdba74"),
            command=self._open_portable_sync,
        )
        btn_sync.pack(side="left", padx=(0, 4))
        attach_tooltip(
            btn_sync,
            "Перенос на носитель, другой ПК или в облако\nДвусторонняя синхронизация с USB-флешкой, внешним диском, папкой облака и Яндекс.Диском",
        )

        # 6. База данных — мягкая индиго-дымчатая пастель
        btn_db = ctk.CTkButton(
            buttons_box,
            text="База",
            image=get_ui_icon("database", "indigo", 15),
            compound="left",
            width=68,
            height=35,
            corner_radius=9,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#eceffd", "#1d2238"),
            hover_color=("#dce2fb", "#272e4c"),
            border_color=("#b4bfe8", "#3c4673"),
            text_color=("#3730a3", "#a5b4fc"),
            command=self._open_database_settings,
        )
        btn_db.pack(side="left", padx=(0, 4))
        attach_tooltip(
            btn_db,
            "Управление базой данных и безопасностью\nПодключение и перенос .db, восстановление из .zip, защита входа PIN/паролем",
        )

        # 7. Полноценная кнопка «Темы» (20 тем: 2 базовые + 9 праздничных и сезонных в тёмном и светлом исполнении)
        self.btn_theme = ctk.CTkButton(
            buttons_box,
            text="Темы",
            image=get_ui_icon("palette", "amber", 15),
            compound="left",
            width=86,
            height=35,
            corner_radius=9,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#f8f0e2", "#2b2318"),
            hover_color=("#efe1c8", "#3b3021"),
            border_color=("#dcc39b", "#55442e"),
            text_color=("#78350f", "#fde68a"),
            command=self._open_theme_selector,
        )
        self.btn_theme.pack(side="left")
        self.btn_theme.bind("<Button-3>", lambda _e: self._cycle_theme(), add="+")
        attach_tooltip(
            self.btn_theme,
            lambda: (
                f"Темы оформления и праздничные эффекты (20 тем)\n"
                f"Активная тема: {get_theme_spec(self.active_theme_key)['name']}\n"
                "ЛКМ — открыть окно «Темы» (выбор темы, плотность частиц, автоподсказка)\n"
                "ПКМ — быстро переключить на следующую тему"
            ),
        )

        # 2. Интерактивные KPI-карточки с мягкой пастельной заливкой в тон реестру
        cards_row = ctk.CTkFrame(top_container, fg_color="transparent")
        cards_row.pack(side="top", fill="x", pady=(0, 8))

        card_specs = [
            (
                "active",
                "Все в работе",
                ("#1d4ed8", "#60a5fa"),
                {
                    "Light": {"bg": "#eef4fc", "hover_bg": "#e3eefb", "active_bg": "#dce9fa", "border": "#b4cbe8", "title_fg": "#3b5270"},
                    "Dark":  {"bg": "#162234", "hover_bg": "#1d2d44", "active_bg": "#1d314d", "border": "#2c4466", "title_fg": "#94a9c7"},
                },
            ),
            (
                "burning",
                "Горит (<= 3 дн.)",
                ("#b45309", "#fbbf24"),
                {
                    "Light": {"bg": "#fbf3e4", "hover_bg": "#f7e9ce", "active_bg": "#f5e3be", "border": "#e2c89d", "title_fg": "#5c4728"},
                    "Dark":  {"bg": "#2a2216", "hover_bg": "#372c1d", "active_bg": "#3d301c", "border": "#54422a", "title_fg": "#b8a88a"},
                },
            ),
            (
                "overdue",
                "Просрочено",
                ("#be123c", "#fda4af"),
                {
                    "Light": {"bg": "#fcecef", "hover_bg": "#f9dde2", "active_bg": "#f7d0d8", "border": "#e6b5be", "title_fg": "#6b3844"},
                    "Dark":  {"bg": "#2e171f", "hover_bg": "#3c1e28", "active_bg": "#431e2b", "border": "#5e2d3e", "title_fg": "#c49ca7"},
                },
            ),
            (
                "procedural",
                "Процессуальный срок",
                ("#6d28d9", "#c4b5fd"),
                {
                    "Light": {"bg": "#f3eefb", "hover_bg": "#e9dff8", "active_bg": "#e2d4f6", "border": "#cab8e6", "title_fg": "#53416e"},
                    "Dark":  {"bg": "#231c34", "hover_bg": "#2e2545", "active_bg": "#33274e", "border": "#463966", "title_fg": "#aba1c7"},
                },
            ),
            (
                "approval",
                "На согласовании",
                ("#0e7490", "#67e8f9"),
                {
                    "Light": {"bg": "#eaf5f7", "hover_bg": "#dceef1", "active_bg": "#d1e9ee", "border": "#a6cfd6", "title_fg": "#395860"},
                    "Dark":  {"bg": "#14262d", "hover_bg": "#1b343d", "active_bg": "#1d3944", "border": "#2a4d59", "title_fg": "#8db4be"},
                },
            ),
            (
                "completed",
                "Выполнено",
                ("#15803d", "#86efac"),
                {
                    "Light": {"bg": "#ebf6f0", "hover_bg": "#ddf0e6", "active_bg": "#d1ecdd", "border": "#a6d4bc", "title_fg": "#375946"},
                    "Dark":  {"bg": "#152821", "hover_bg": "#1c362c", "active_bg": "#1d3b30", "border": "#2c5244", "title_fg": "#8fb8a3"},
                },
            ),
        ]
        kpi_tooltips = {
            "active": "Фильтр: Все в работе\nПоказать все незавершённые задачи (повторный клик снимает фильтр)",
            "burning": "Фильтр: Горит (≤ 3 дн.)\nПоказать задачи, срок исполнения которых наступает сегодня или в ближайшие 3 дня",
            "overdue": "Фильтр: Просрочено\nПоказать активные задачи с истёкшим сроком исполнения",
            "procedural": "Фильтр: Процессуальный срок\nПоказать задачи с критическим процессуальным приоритетом",
            "approval": "Фильтр: На согласовании\nПоказать дела, находящиеся на согласовании",
            "completed": "Раздел: Выполненные\nОткрыть список завершённых задач (повторный клик возвращает в «Активные»)",
        }
        for idx, (key, title, accent, p_style) in enumerate(card_specs):
            cards_row.grid_columnconfigure(idx, weight=1, uniform="kpi_cards")
            card = DashboardCard(
                cards_row,
                title=title,
                filter_key=key,
                accent_color=accent,
                on_click=self._on_dashboard_card_click,
                pastel_style=p_style,
            )
            pad_right = 0 if idx == len(card_specs) - 1 else 8
            card.grid(row=0, column=idx, sticky="ew", padx=(0, pad_right))
            self.dashboard_cards[key] = card
            if key in kpi_tooltips:
                attach_tooltip(card, kpi_tooltips[key])

        # 3. Панель поиска и фильтров (elevated-карточка)
        filter_bar = ctk.CTkFrame(
            top_container,
            corner_radius=12,
            border_width=1,
            fg_color=SURFACE_BG,
            border_color=SURFACE_BORDER,
        )
        filter_bar.pack(side="top", fill="x")
        filter_bar.grid_columnconfigure(0, weight=1)
        self._surface_frames.append(filter_bar)

        search_box = ctk.CTkFrame(filter_bar, fg_color="transparent")
        search_box.grid(row=0, column=0, sticky="ew", padx=(10, 6), pady=(9, 7))
        search_box.grid_columnconfigure(0, weight=1)

        self.var_search = tk.StringVar()
        self.entry_search = ctk.CTkEntry(
            search_box,
            textvariable=self.var_search,
            placeholder_text="🔍  Поиск по задаче, контрагенту, № дела, договору, описанию или ID...",
            height=34,
            corner_radius=8,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
        )
        self.entry_search.grid(row=0, column=0, sticky="ew")
        self._bind_context_menu(self.entry_search)
        self.entry_search.bind("<Escape>", lambda _e: self._clear_search_query())

        self.btn_clear_search = ctk.CTkButton(
            search_box,
            text="✕",
            width=32,
            height=34,
            corner_radius=8,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#ffffff", "#172132"),
            border_color=("#b2c3d9", "#2f3f59"),
            hover_color=("#fee2e2", "#3b1720"),
            text_color=("#64748b", "#94a3b8"),
            text_color_disabled=("#cbd5e1", "#334155"),
            state="disabled",
            command=self._clear_search_query,
        )
        self.btn_clear_search.grid(row=0, column=1, padx=(4, 0))
        attach_tooltip(
            self.btn_clear_search,
            "Очистить строку поиска (Esc)\nСбросить введённый поисковый запрос",
        )
        self.var_search.trace_add("write", self._on_search_changed)

        self.var_filter_cat = tk.StringVar(value="Все")
        wrap_fcat, self.opt_filter_cat = create_bordered_option_menu(
            filter_bar,
            values=["Все", *self.db.get_directory_names("category")],
            variable=self.var_filter_cat,
            theme_mode=self.appearance_mode,
            width=158,
            height=34,
            command=lambda _v: self._refresh_task_list(),
        )
        wrap_fcat.grid(row=0, column=1, padx=(0, 6), pady=(9, 7))
        self._option_menu_wrappers.append(wrap_fcat)
        self._tonal_option_menus.append(self.opt_filter_cat)

        self.var_filter_status = tk.StringVar(value="Все")
        wrap_fstat, self.opt_filter_status = create_bordered_option_menu(
            filter_bar,
            values=["Все", *self.db.get_directory_names("status")],
            variable=self.var_filter_status,
            theme_mode=self.appearance_mode,
            width=138,
            height=34,
            command=self._on_status_filter_changed,
        )
        wrap_fstat.grid(row=0, column=2, padx=(0, 6), pady=(9, 7))
        self._option_menu_wrappers.append(wrap_fstat)
        self._tonal_option_menus.append(self.opt_filter_status)

        self.var_filter_prio = tk.StringVar(value="Все")
        wrap_fprio, self.opt_filter_prio = create_bordered_option_menu(
            filter_bar,
            values=["Все", *self.db.get_directory_names("priority")],
            variable=self.var_filter_prio,
            theme_mode=self.appearance_mode,
            width=158,
            height=34,
            command=lambda _v: self._refresh_task_list(),
        )
        wrap_fprio.grid(row=0, column=3, padx=(0, 8), pady=(9, 7))
        self._option_menu_wrappers.append(wrap_fprio)
        self._tonal_option_menus.append(self.opt_filter_prio)

        self.var_view_mode = tk.StringVar(value="Активные")
        self.seg_view_mode = DistinctButtonGroup(
            filter_bar,
            values=["Активные", "Выполненные"],
            variable=self.var_view_mode,
            command=self._on_view_mode_changed,
            height=34,
            corner_radius=9,
            font=ctk.CTkFont(size=12, weight="bold"),
            gap=6,
            button_widths={"Активные": 106, "Выполненные": 128},
            style_keys={"Активные": "blue", "Выполненные": "green"},
            theme_mode=self.appearance_mode,
            surface_bg=self._get_palette()["surface_bg"],
        )
        self.seg_view_mode.set_button_icons("Активные", *get_ui_icon_pair("active", "blue", 14))
        self.seg_view_mode.set_button_icons("Выполненные", *get_ui_icon_pair("check_circle", "green", 14))
        self.seg_view_mode.set_button_tooltip(
            "Активные",
            "Раздел «Активные дела»\nПоказать текущие незавершённые задачи в работе",
        )
        self.seg_view_mode.set_button_tooltip(
            "Выполненные",
            "Раздел «Выполненные дела»\nПоказать архив завершённых задач со статусом «Выполнена»",
        )
        self.seg_view_mode.grid(row=0, column=4, padx=(0, 8), pady=(9, 7))

        # Кнопка «Режим концентрации» — оставляет только задачи со статусом «В работе»
        self._focus_icons = create_focus_icons()
        self.btn_focus_mode = ctk.CTkButton(
            filter_bar,
            text="Концентрация",
            image=self._focus_icons.get("inactive"),
            compound="left",
            width=136,
            height=34,
            corner_radius=12,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._toggle_focus_mode,
        )
        self.btn_focus_mode.grid(row=0, column=5, padx=(0, 8), pady=(9, 7))
        attach_tooltip(
            self.btn_focus_mode,
            lambda: (
                "Выключить режим концентрации\nВернуть прежние фильтры реестра"
                if self.focus_mode
                else "Режим концентрации\nОставить в списке только задачи со статусом «В работе»"
            ),
        )

        btn_reset_filters = ctk.CTkButton(
            filter_bar,
            text="Сбросить",
            image=get_ui_icon("reset", "slate", 14),
            compound="left",
            width=102,
            height=34,
            corner_radius=8,
            border_width=1,
            fg_color=("#ffffff", "#172132"),
            border_color=("#b2c3d9", "#2f3f59"),
            hover_color=("#e8f1fc", "#23324a"),
            text_color=("#1e293b", "#cbd5e1"),
            command=self._reset_filters,
        )
        btn_reset_filters.grid(row=0, column=6, padx=(0, 10), pady=(9, 7))
        attach_tooltip(
            btn_reset_filters,
            "Сбросить все фильтры\nОчистить строку поиска, категорию, статус, приоритет и срез дашборда",
        )

        # Тонкий разделитель между строками фильтров
        filter_div = ctk.CTkFrame(filter_bar, height=1, fg_color=DIVIDER_BG)
        filter_div.grid(row=1, column=0, columnspan=7, sticky="ew", padx=10, pady=(0, 6))
        self._divider_frames.append(filter_div)

        # Вторая строка панели фильтров: независимая выборка по дате создания (С / ПО / диапазон)
        date_filter_row = ctk.CTkFrame(filter_bar, fg_color="transparent")
        date_filter_row.grid(row=2, column=0, columnspan=7, sticky="ew", padx=10, pady=(0, 8))
        date_filter_row.grid_columnconfigure(10, weight=1)

        ctk.CTkLabel(
            date_filter_row,
            text="Дата создания:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#475569", "#94a3b8"),
        ).grid(row=0, column=0, sticky="w", padx=(0, 8))

        ctk.CTkLabel(
            date_filter_row,
            text="с",
            font=ctk.CTkFont(size=12),
            text_color=("#64748b", "#94a3b8"),
        ).grid(row=0, column=1, padx=(0, 4))

        self.var_created_from = tk.StringVar()
        self.entry_created_from = ctk.CTkEntry(
            date_filter_row,
            textvariable=self.var_created_from,
            placeholder_text="ДД.ММ.ГГГГ",
            width=100,
            height=28,
            corner_radius=7,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
        )
        self.entry_created_from.grid(row=0, column=2, padx=(0, 3))
        self._bind_context_menu(self.entry_created_from)
        self.var_created_from.trace_add("write", self._on_created_date_filter_changed)

        btn_cal_from = ctk.CTkButton(
            date_filter_row,
            text="",
            image=get_ui_icon("calendar", "blue", 15),
            width=28,
            height=28,
            corner_radius=7,
            border_width=1,
            border_color=("#9ebce4", "#304a6e"),
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            command=self._pick_created_from_date,
        )
        btn_cal_from.grid(row=0, column=3, padx=(0, 2))
        attach_tooltip(btn_cal_from, "Выбрать начальную дату создания задачи в календаре")

        btn_clr_from = ctk.CTkButton(
            date_filter_row,
            text="✕",
            width=24,
            height=28,
            corner_radius=7,
            fg_color="transparent",
            hover_color=("#e2e8f0", "#263247"),
            text_color=("#64748b", "#94a3b8"),
            command=lambda: self._set_created_from_date(""),
        )
        btn_clr_from.grid(row=0, column=4, padx=(0, 12))
        attach_tooltip(btn_clr_from, "Очистить начальную дату создания («с»)")

        ctk.CTkLabel(
            date_filter_row,
            text="по",
            font=ctk.CTkFont(size=12),
            text_color=("#64748b", "#94a3b8"),
        ).grid(row=0, column=5, padx=(0, 4))

        self.var_created_to = tk.StringVar()
        self.entry_created_to = ctk.CTkEntry(
            date_filter_row,
            textvariable=self.var_created_to,
            placeholder_text="ДД.ММ.ГГГГ",
            width=100,
            height=28,
            corner_radius=7,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
        )
        self.entry_created_to.grid(row=0, column=6, padx=(0, 3))
        self._bind_context_menu(self.entry_created_to)
        self.var_created_to.trace_add("write", self._on_created_date_filter_changed)

        btn_cal_to = ctk.CTkButton(
            date_filter_row,
            text="",
            image=get_ui_icon("calendar", "blue", 15),
            width=28,
            height=28,
            corner_radius=7,
            border_width=1,
            border_color=("#9ebce4", "#304a6e"),
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            command=self._pick_created_to_date,
        )
        btn_cal_to.grid(row=0, column=7, padx=(0, 2))
        attach_tooltip(btn_cal_to, "Выбрать конечную дату создания задачи в календаре")

        btn_clr_to = ctk.CTkButton(
            date_filter_row,
            text="✕",
            width=24,
            height=28,
            corner_radius=7,
            fg_color="transparent",
            hover_color=("#e2e8f0", "#263247"),
            text_color=("#64748b", "#94a3b8"),
            command=lambda: self._set_created_to_date(""),
        )
        btn_clr_to.grid(row=0, column=8, padx=(0, 10))
        attach_tooltip(btn_clr_to, "Очистить конечную дату создания («по»)")

        self.lbl_date_filter_hint = ctk.CTkLabel(
            date_filter_row,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=("#dc2626", "#f87171"),
            anchor="w",
        )
        self.lbl_date_filter_hint.grid(row=0, column=10, sticky="w", padx=(0, 8))

        quick_created_box = ctk.CTkFrame(date_filter_row, fg_color="transparent")
        quick_created_box.grid(row=0, column=11, sticky="e")

        self._date_preset_buttons.clear()
        for q_label, q_months in (
            ("1 мес", 1),
            ("3 мес", 3),
            ("6 мес", 6),
            ("12 мес", 12),
            ("Все", None),
        ):
            pbtn = ctk.CTkButton(
                quick_created_box,
                text=q_label,
                width=58 if q_months is not None else 48,
                height=26,
                corner_radius=10,
                border_width=1,
                font=ctk.CTkFont(size=11, weight="bold"),
                command=lambda m=q_months: self._apply_created_months_preset(m, refresh=True),
            )
            pbtn.pack(side="left", padx=(5, 0))
            self._date_preset_buttons[q_months] = pbtn
            attach_tooltip(
                pbtn,
                "Показать все задачи за всё время без ограничения по дате создания"
                if q_months is None
                else f"Показать задачи, созданные за последние {q_months} мес.",
            )

        # Кнопки Глобальный поиск (Ctrl+K) и Корзина с векторными Duotone-иконками
        btn_global_search = ctk.CTkButton(
            quick_created_box,
            text="Ctrl+K",
            image=get_ui_icon("search", "blue", 14),
            compound="left",
            width=82,
            height=26,
            corner_radius=10,
            border_width=1,
            border_color=("#9ebce4", "#304a6e"),
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            text_color=("#1e40af", "#93c5fd"),
            command=self._open_global_search,
        )
        btn_global_search.pack(side="left", padx=(10, 0))
        attach_tooltip(
            btn_global_search,
            "Глобальный поиск по всему планеру (Ctrl+K)\nПоиск по карточкам, этапам, всему журналу хода работы и именам файлов",
        )

        self.btn_trash = ctk.CTkButton(
            quick_created_box,
            text="Корзина",
            image=get_ui_icon("trash", "red", 14),
            compound="left",
            width=98,
            height=26,
            corner_radius=10,
            border_width=1,
            border_color=("#e6a8b5", "#7f293b"),
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#fcecef", "#361720"),
            hover_color=("#f9d4dc", "#4a1e2b"),
            text_color=("#b91c1c", "#fda4af"),
            command=self._open_trash_dialog,
        )
        self.btn_trash.pack(side="left", padx=(5, 0))
        attach_tooltip(
            self.btn_trash,
            "Корзина удалённых задач\nПросмотр, восстановление в 1 клик или окончательное удаление дел (хранение 30 дней)",
        )

    def _build_main_workspace(self) -> None:
        palette = self._get_palette()
        workspace = ctk.CTkFrame(self, fg_color="transparent")
        workspace.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 8))
        workspace.grid_rowconfigure(0, weight=1)
        workspace.grid_columnconfigure(0, weight=1)

        # Перетаскиваемый горизонтальный разделитель между Реестром задач и Карточкой
        self.workspace_paned = tk.PanedWindow(
            workspace,
            orient="horizontal",
            sashwidth=9,
            sashpad=2,
            sashrelief="flat",
            sashcursor="sb_h_double_arrow",
            bd=0,
            relief="flat",
            opaqueresize=True,
            bg=palette["app_bg"],
        )
        self.workspace_paned.grid(row=0, column=0, sticky="nsew")
        self.workspace_paned.bind("<ButtonRelease-1>", self._on_workspace_sash_release, add="+")

        self._left_pane_holder = ctk.CTkFrame(
            self.workspace_paned, fg_color=APP_BG, corner_radius=0
        )
        self._left_pane_holder.grid_rowconfigure(0, weight=1)
        self._left_pane_holder.grid_columnconfigure(0, weight=1)

        self._right_pane_holder = ctk.CTkFrame(
            self.workspace_paned, fg_color=APP_BG, corner_radius=0
        )
        self._right_pane_holder.grid_rowconfigure(0, weight=1)
        self._right_pane_holder.grid_columnconfigure(0, weight=1)

        self._build_left_table_panel(self._left_pane_holder)
        self._build_right_detail_panel(self._right_pane_holder)

        self.workspace_paned.add(self._left_pane_holder, minsize=460, stretch="always")
        self.workspace_paned.add(self._right_pane_holder, minsize=450, stretch="always")

    def _apply_saved_split_ratio(self) -> None:
        if not hasattr(self, "workspace_paned") or not self.workspace_paned.winfo_exists():
            return
        try:
            self.workspace_paned.update_idletasks()
            total_w = int(self.workspace_paned.winfo_width())
            if total_w < 920:
                return
            target_x = max(460, min(total_w - 450, int(round(total_w * self._split_ratio))))
            self.workspace_paned.sash_place(0, target_x, 0)
        except tk.TclError:
            pass

    def _on_workspace_sash_release(self, _event: tk.Event) -> None:
        if not hasattr(self, "workspace_paned") or not self.workspace_paned.winfo_exists():
            return
        try:
            total_w = int(self.workspace_paned.winfo_width())
            if total_w < 920:
                return
            sash_x, _sash_y = self.workspace_paned.sash_coord(0)
            new_ratio = max(0.42, min(0.74, float(sash_x) / float(total_w)))
            if abs(new_ratio - self._split_ratio) >= 0.005:
                self._split_ratio = new_ratio
                try:
                    self.db.set_setting("workspace_split_ratio", f"{self._split_ratio:.3f}")
                except Exception:
                    pass
        except tk.TclError:
            pass
        self._schedule_task_cards_wrap_update()
        self._schedule_tree_adaptive_resize()

    def _build_left_table_panel(self, parent: tk.Misc) -> None:
        left_frame = ctk.CTkFrame(
            parent,
            corner_radius=12,
            border_width=1,
            fg_color=SURFACE_BG,
            border_color=SURFACE_BORDER,
        )
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 2))
        left_frame.grid_rowconfigure(2, weight=1)
        left_frame.grid_columnconfigure(0, weight=1)
        self._surface_frames.append(left_frame)

        # 0. Шапка реестра: заголовок, активный срез, переключатель «Карточки | Таблица», «Нумерация 1..N»
        header_row = ctk.CTkFrame(left_frame, fg_color="transparent")
        header_row.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 6))
        header_row.grid_columnconfigure(0, weight=1)

        self.lbl_table_header = ctk.CTkLabel(
            header_row,
            text="Реестр задач (0)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=LABEL_TEXT_COLOR,
            anchor="w",
        )
        self.lbl_table_header.grid(row=0, column=0, sticky="w")

        self.lbl_active_slice = ctk.CTkLabel(
            header_row,
            text="",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=("#2563eb", "#60a5fa"),
            anchor="e",
        )
        self.lbl_active_slice.grid(row=0, column=1, sticky="e", padx=(4, 10))

        initial_reg_label = "Таблица" if self.registry_view_mode == "table" else "Карточки"
        self.var_registry_view = tk.StringVar(value=initial_reg_label)
        self.seg_registry_view = DistinctButtonGroup(
            header_row,
            values=["Карточки", "Таблица"],
            variable=self.var_registry_view,
            command=self._on_registry_view_changed,
            height=28,
            corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            gap=6,
            button_widths={"Карточки": 98, "Таблица": 92},
            style_keys={"Карточки": "blue", "Таблица": "indigo"},
            theme_mode=self.appearance_mode,
            surface_bg=self._get_palette()["surface_bg"],
        )
        self.seg_registry_view.set_button_icons("Карточки", *get_ui_icon_pair("cards", "blue", 14))
        self.seg_registry_view.set_button_icons("Таблица", *get_ui_icon_pair("table", "indigo", 14))
        self.seg_registry_view.set_button_tooltip(
            "Карточки",
            "Карточный вид реестра\nОтображать дела в виде наглядных пастельных карточек с бейджами и скобками связей",
        )
        self.seg_registry_view.set_button_tooltip(
            "Таблица",
            "Табличный вид реестра\nОтображать дела в виде многострочной таблицы с сортировкой по колонкам",
        )
        self.seg_registry_view.grid(row=0, column=2, sticky="e", padx=(0, 8))

        self.btn_renumber_ids = ctk.CTkButton(
            header_row,
            text="Нумерация 1..N",
            image=get_ui_icon("number", "slate", 13),
            compound="left",
            width=128,
            height=28,
            corner_radius=7,
            border_width=1,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#ffffff", "#1c2432"),
            hover_color=("#dbeafe", "#263247"),
            border_color=("#94a3b8", "#2f3b52"),
            text_color=("#0f172a", "#cbd5e1"),
            command=self._renumber_all_tasks,
        )
        self.btn_renumber_ids.grid(row=0, column=3, sticky="e")
        attach_tooltip(
            self.btn_renumber_ids,
            "Устранить пропуски в нумерации (1..N)\nПеренумеровать все задачи по порядку без пробелов с перепривязкой вложений и связей",
        )

        # 1. Панель сортировки (видна в режиме «Карточки»)
        self.cards_sort_bar = ctk.CTkFrame(left_frame, fg_color="transparent")
        self.cards_sort_bar.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 6))
        self.cards_sort_bar.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(
            self.cards_sort_bar,
            text="Сортировка:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=("#475569", "#94a3b8"),
        ).grid(row=0, column=0, sticky="w", padx=(0, 6))

        self._card_sort_label_to_col: dict[str, str] = {
            lbl: cid for cid, lbl in self.CARD_SORT_OPTIONS
        }
        self._card_sort_col_to_label: dict[str, str] = {
            cid: lbl for cid, lbl in self.CARD_SORT_OPTIONS
        }
        self.var_card_sort = tk.StringVar(
            value=self._card_sort_col_to_label.get(self.sort_column, "Последнее изменение")
        )
        wrap_csort, self.opt_card_sort = create_bordered_option_menu(
            self.cards_sort_bar,
            values=[lbl for _cid, lbl in self.CARD_SORT_OPTIONS],
            variable=self.var_card_sort,
            theme_mode=self.appearance_mode,
            width=190,
            height=28,
            command=self._on_card_sort_field_changed,
        )
        wrap_csort.grid(row=0, column=1, sticky="w", padx=(0, 6))
        self._option_menu_wrappers.append(wrap_csort)
        self._tonal_option_menus.append(self.opt_card_sort)

        self.btn_card_sort_dir = ctk.CTkButton(
            self.cards_sort_bar,
            text="▼ Сначала свежие",
            width=142,
            height=28,
            corner_radius=7,
            border_width=1,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#ffffff", "#1c2432"),
            hover_color=("#dbeafe", "#263247"),
            border_color=("#94a3b8", "#2f3b52"),
            text_color=("#0f172a", "#cbd5e1"),
            command=self._toggle_card_sort_direction,
        )
        self.btn_card_sort_dir.grid(row=0, column=2, sticky="w")
        attach_tooltip(
            self.btn_card_sort_dir,
            "Изменить направление сортировки\nПереключить между прямым (по возрастанию) и обратным (по убыванию) порядком",
        )

        ctk.CTkLabel(
            self.cards_sort_bar,
            text="Границу между реестром и карточкой можно двигать ↔",
            font=ctk.CTkFont(size=10),
            text_color=("#64748b", "#8b98ae"),
            anchor="e",
        ).grid(row=0, column=3, sticky="e", padx=(8, 0))

        # 2А. Контейнер режима «Карточки» (SmoothScrollableFrame)
        self.cards_container = ctk.CTkFrame(left_frame, fg_color="transparent")
        self.cards_container.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.cards_container.grid_rowconfigure(0, weight=1)
        self.cards_container.grid_columnconfigure(0, weight=1)

        self.scroll_task_cards = SmoothScrollableFrame(
            self.cards_container,
            corner_radius=8,
            border_width=1,
            fg_color=SCROLL_BG,
            bg_color=SURFACE_BG,
            border_color=SURFACE_BORDER,
        )
        self.scroll_task_cards.grid(row=0, column=0, sticky="nsew")
        self.scroll_task_cards.grid_columnconfigure(0, weight=1)
        if hasattr(self.scroll_task_cards, "_parent_canvas"):
            self.scroll_task_cards._parent_canvas.bind(
                "<Configure>", self._schedule_task_cards_wrap_update, add="+"
            )

        # 2Б. Контейнер режима «Таблица» (многострочный адаптивный ttk.Treeview + tooltip)
        self.tree_box = ctk.CTkFrame(left_frame, fg_color="transparent")
        self.tree_box.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.tree_box.grid_rowconfigure(0, weight=1)
        self.tree_box.grid_columnconfigure(0, weight=1)

        col_ids = [col[0] for col in self.TREE_COLUMNS]
        self.tree = ttk.Treeview(
            self.tree_box,
            columns=col_ids,
            show="headings",
            selectmode="browse",
            style="Legal.Treeview",
        )
        self.tree.grid(row=0, column=0, sticky="nsew")

        for col_id, col_label, col_width, anchor in self.TREE_COLUMNS:
            stretch = col_id in ("title", "entity_ref", "category", "priority", "status")
            self.tree.heading(
                col_id,
                text=col_label,
                anchor=anchor,
                command=lambda cid=col_id: self._on_column_sort(cid),
            )
            self.tree.column(
                col_id,
                width=col_width,
                minwidth=42,
                anchor=anchor,
                stretch=stretch,
            )

        y_scroll = ctk.CTkScrollbar(self.tree_box, orientation="vertical", command=self.tree.yview)
        y_scroll.grid(row=0, column=1, sticky="ns", padx=(4, 0))

        x_scroll = ctk.CTkScrollbar(self.tree_box, orientation="horizontal", command=self.tree.xview)
        x_scroll.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.tree.bind("<Configure>", self._schedule_tree_adaptive_resize, add="+")

        self._tree_tooltip = TreeviewRowTooltip(
            self.tree,
            get_task_by_iid=lambda iid: self._displayed_tasks_by_id.get(int(iid)) if iid.isdigit() else None,
            get_theme=lambda: self.appearance_mode,
        )

        # Показываем активный режим реестра (по умолчанию — Карточки)
        self._apply_registry_view_visibility()

    def _build_right_detail_panel(self, parent: tk.Misc) -> None:
        self.right_frame = ctk.CTkFrame(
            parent,
            corner_radius=12,
            border_width=1,
            fg_color=SURFACE_BG,
            border_color=SURFACE_BORDER,
        )
        self.right_frame.grid(row=0, column=0, sticky="nsew", padx=(2, 0))
        self.right_frame.grid_rowconfigure(2, weight=1)
        self.right_frame.grid_columnconfigure(0, weight=1)
        self._surface_frames.append(self.right_frame)

        # Тонкая верхняя акцентная полоска в тон активной карточки задачи
        self.right_accent_bar = ctk.CTkFrame(
            self.right_frame,
            height=4,
            corner_radius=2,
            fg_color="#2563eb",
        )
        self.right_accent_bar.grid(row=0, column=0, sticky="ew", padx=12, pady=(7, 2))

        detail_top = ctk.CTkFrame(self.right_frame, fg_color="transparent")
        detail_top.grid(row=1, column=0, sticky="ew", padx=12, pady=(2, 0))
        detail_top.grid_columnconfigure(1, weight=1)

        self.lbl_detail_id_pill = ctk.CTkLabel(
            detail_top,
            text=" #— ",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#cfe2ff", "#1e3a63"),
            text_color=("#1e40af", "#bfdbfe"),
            corner_radius=6,
            height=22,
        )
        self.lbl_detail_id_pill.grid(row=0, column=0, sticky="w", padx=(0, 7))

        self.lbl_detail_title = ctk.CTkLabel(
            detail_top,
            text="Карточка задачи",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=LABEL_TEXT_COLOR,
            anchor="w",
        )
        self.lbl_detail_title.grid(row=0, column=1, sticky="w")

        self.lbl_detail_meta = ctk.CTkLabel(
            detail_top,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=("#64748b", "#93a3ba"),
            anchor="e",
        )
        self.lbl_detail_meta.grid(row=0, column=2, sticky="e", padx=(8, 6))

        self.btn_pin_detail = ctk.CTkButton(
            detail_top,
            text="",
            image=get_ui_icon("pin_off", "muted", 14),
            width=30,
            height=24,
            corner_radius=6,
            border_width=1,
            fg_color=("#ffffff", "#192436"),
            hover_color=("#fef3c7", "#36260d"),
            border_color=("#cbd5e1", "#334155"),
            command=self._toggle_current_task_pin,
        )
        self.btn_pin_detail.grid(row=0, column=3, sticky="e")
        attach_tooltip(
            self.btn_pin_detail,
            "Закрепить / открепить дело наверху списка\nЗакреплённые задачи всегда отображаются первыми в реестре",
        )

        self.tabview = DistinctTabView(
            self.right_frame,
            corner_radius=11,
            border_width=1,
            border_color=SURFACE_BORDER,
            fg_color=SCROLL_BG,
            command=self._on_detail_tab_changed,
            theme_mode=self.appearance_mode,
            surface_bg=self._get_palette()["surface_bg"],
            tab_height=36,
            tab_font=ctk.CTkFont(size=12, weight="bold"),
            gap=6,
        )
        self.tabview.grid(row=2, column=0, sticky="nsew", padx=8, pady=(6, 8))

        self.tab_card = self.tabview.add(self.TAB_CARD, style_key="blue")
        self.tab_subtasks = self.tabview.add(self.TAB_SUBTASKS, style_key="green")
        self.tab_docs = self.tabview.add(self.TAB_DOCS, style_key="amber")
        self.tab_logs = self.tabview.add(self.TAB_LOGS, style_key="violet")
        self.tabview.set_tab_tooltip(self.TAB_CARD, "Карточка дела\nОсновные реквизиты, сроки, правовая позиция и связанные дела")
        self.tabview.set_tab_tooltip(self.TAB_SUBTASKS, "Этапы выполнения\nЧек-лист шагов, промежуточные дедлайны и комментарии к этапам")
        self.tabview.set_tab_tooltip(self.TAB_DOCS, "Документы и вложения\nПрикреплённые файлы, скриншоты (Ctrl+V) и папка дела")
        self.tabview.set_tab_tooltip(self.TAB_LOGS, "Журнал хода работы\nХронологическая история действий, звонков, писем и изменений")

        # Раздельные вкладки-кнопки с контрастными активными/неактивными HiDPI-иконками
        self._tab_icons: dict[str, dict[str, Any]] = create_tab_icons()
        for tab_name, icon_key in (
            (self.TAB_CARD, "card"),
            (self.TAB_SUBTASKS, "subtasks"),
            (self.TAB_DOCS, "docs"),
            (self.TAB_LOGS, "logs"),
        ):
            icon_pair = self._tab_icons.get(icon_key)
            if icon_pair is not None:
                self.tabview.set_tab_icons(tab_name, icon_pair["active"], icon_pair["inactive"])

        self._build_tab_card()
        self._build_tab_subtasks()
        self._build_tab_docs()
        self._build_tab_logs()

    def _init_shared_ui_fonts(self) -> None:
        """Создает единый кеш шрифтов для списков карточек, этапов, вложений и журнала."""
        self._ui_fonts = {
            "f10": ctk.CTkFont(size=10),
            "f10b": ctk.CTkFont(size=10, weight="bold"),
            "f11": ctk.CTkFont(size=11),
            "f11b": ctk.CTkFont(size=11, weight="bold"),
            "f12": ctk.CTkFont(size=12),
            "f12b": ctk.CTkFont(size=12, weight="bold"),
            "f13b": ctk.CTkFont(size=13, weight="bold"),
            "f13b_strike": ctk.CTkFont(size=13, weight="bold", overstrike=True),
        }

    def _update_tab_badge(self, tab_key: str, suffix: str = "") -> None:
        """Обновляет отображаемый счетчик на кнопке вкладки без лишних перерисовок."""
        if self._tab_counts.get(tab_key) == suffix:
            return
        self._tab_counts[tab_key] = suffix
        if not hasattr(self, "tabview"):
            return
        display_text = f"{tab_key} {suffix}" if suffix else tab_key
        self.tabview.set_tab_label(tab_key, display_text)

    def _on_detail_tab_changed(self) -> None:
        """
        Ленивая отрисовка и гарантированная синхронизация раскладки при переключении вкладок правой панели.
        Устраняет тормоза при переключении задач и пустую/некорректную отрисовку при переходе на «Этапы».
        """
        self._defer_festive_tick(180)
        active_tab = self.tabview.get()
        if active_tab == self.TAB_CARD:
            if self.card_meta_collapsed:
                self._schedule_collapsed_bar_wrap()
            return

        if self.current_task_id is None:
            sf_map = {
                self.TAB_SUBTASKS: self.scroll_subtasks,
                self.TAB_DOCS: self.scroll_docs,
                self.TAB_LOGS: self.scroll_logs,
            }
            sf = sf_map.get(active_tab)
            if sf is not None:
                sf.sync_layout(reset_scroll=True)
            return

        task_id = self.current_task_id
        was_dirty = active_tab in self._dirty_tabs
        if was_dirty:
            self._dirty_tabs.discard(active_tab)
            if active_tab == self.TAB_SUBTASKS:
                self._render_subtasks(task_id, keep_scroll=False)
            elif active_tab == self.TAB_DOCS:
                self._render_attachments(task_id)
            elif active_tab == self.TAB_LOGS:
                self._render_logs(task_id)
        self._schedule_visible_tab_layout_sync(active_tab, reset_scroll=was_dirty)

    def _schedule_visible_tab_layout_sync(
        self,
        tab_key: str,
        reset_scroll: bool = False,
    ) -> None:
        """Пересчитывает высоты RichTextDisplay и scrollregion активной вкладки после показа на экране."""
        if self._tab_refresh_after_id is not None:
            try:
                self.after_cancel(self._tab_refresh_after_id)
            except tk.TclError:
                pass
            self._tab_refresh_after_id = None

        def _sync_pass(reset_flag: bool) -> None:
            if not self.winfo_exists() or self.tabview.get() != tab_key:
                return
            if tab_key == self.TAB_SUBTASKS:
                self.scroll_subtasks.sync_layout(reset_scroll=reset_flag)
                self._update_subtask_wraplengths(force=True)
                self.scroll_subtasks.sync_layout(reset_scroll=reset_flag)
            elif tab_key == self.TAB_DOCS:
                self.scroll_docs.sync_layout(reset_scroll=reset_flag)
            elif tab_key == self.TAB_LOGS:
                self.scroll_logs.sync_layout(reset_scroll=reset_flag)
                self._update_log_wraplengths(force=True)
                self.scroll_logs.sync_layout(reset_scroll=reset_flag)

        _sync_pass(reset_scroll)
        self._tab_refresh_after_id = self.after(45, lambda: _sync_pass(reset_scroll))

    def _update_log_wraplengths(self, force: bool = False) -> None:
        alive_logs: list[RichTextDisplay] = []
        for disp in self._log_displays:
            if disp.winfo_exists():
                disp.update_height(force=force)
                alive_logs.append(disp)
        self._log_displays = alive_logs

    def _mark_secondary_tabs_dirty_and_refresh_active(self) -> None:
        """Помечает все вторичные вкладки к перерисовке и сразу обновляет только текущую активную."""
        if self.current_task_id is None:
            return
        self._dirty_tabs.update((self.TAB_SUBTASKS, self.TAB_DOCS, self.TAB_LOGS))
        active_tab = self.tabview.get()
        if active_tab in self._dirty_tabs:
            self._on_detail_tab_changed()

    def _make_card_label(self, parent: tk.Misc, text: str) -> ctk.CTkLabel:
        """Создает компактную подпись поля в карточке с явной поддержкой переключения тем."""
        lbl = ctk.CTkLabel(
            parent,
            text=text,
            anchor="w",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=SCROLL_BG,
            bg_color=SCROLL_BG,
            text_color=LABEL_TEXT_COLOR,
            height=16,
        )
        self._card_labels.append(lbl)
        return lbl

    def _build_tab_card(self) -> None:
        """
        Компактная Zero-Scroll форма карточки задачи (v3.3):
          - Все реквизиты видны на одном экране без внешнего вертикального скролла;
          - Наименование и Контрагент/Дело переносятся по словам в 2 строки внутри рамок;
          - Блок реквизитов сворачивается в 1 клик в компактную полосу-резюме с бейджами,
            отдавая максимум высоты под «Описание / Правовую позицию».
        """
        tab = self.tab_card
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=0)
        tab.grid_rowconfigure(1, weight=1)
        tab.grid_rowconfigure(2, weight=0)
        tab.grid_rowconfigure(3, weight=0)

        # -----------------------------------------------------------------
        # ROW 0A: Развернутый блок реквизитов (Zero-Scroll)
        # -----------------------------------------------------------------
        self.card_meta_frame = ctk.CTkFrame(tab, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        self.card_meta_frame.grid(row=0, column=0, sticky="ew", padx=4, pady=(2, 2))
        self.card_meta_frame.grid_columnconfigure(0, weight=1, uniform="meta_cols")
        self.card_meta_frame.grid_columnconfigure(1, weight=1, uniform="meta_cols")
        self._card_row_frames.append(self.card_meta_frame)

        # Строка 0-1: № (ID) + Наименование (2 строки с переносом) + кнопка «▲ Свернуть»
        id_title_row = ctk.CTkFrame(self.card_meta_frame, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        id_title_row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        id_title_row.grid_columnconfigure(0, weight=0)
        id_title_row.grid_columnconfigure(1, weight=1)
        self._card_row_frames.append(id_title_row)

        id_title_head = ctk.CTkFrame(id_title_row, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        id_title_head.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 2))
        id_title_head.grid_columnconfigure(1, weight=1)
        self._card_row_frames.append(id_title_head)

        lbl_id_h = self._make_card_label(id_title_head, "№ (ID) *")
        lbl_id_h.configure(width=66)
        lbl_id_h.grid(row=0, column=0, sticky="w", padx=(0, 6))

        self._make_card_label(id_title_head, "Наименование задачи *").grid(
            row=0, column=1, sticky="ew"
        )

        self.btn_collapse_meta = ctk.CTkButton(
            id_title_head,
            text="Свернуть реквизиты",
            image=get_ui_icon("chev_up", "slate", 12),
            compound="left",
            width=148,
            height=22,
            corner_radius=6,
            border_width=1,
            border_color=("#94a3b8", "#3b4c68"),
            font=ctk.CTkFont(size=11, weight="bold"),
            bg_color=SCROLL_BG,
            fg_color=("#ffffff", "#1c2432"),
            hover_color=("#dbeafe", "#263247"),
            text_color=("#1e293b", "#cbd5e1"),
            command=self._toggle_card_meta_collapsed,
        )
        self.btn_collapse_meta.grid(row=0, column=2, sticky="e", padx=(6, 0))
        attach_tooltip(
            self.btn_collapse_meta,
            "Свернуть верхние реквизиты\nОсвободить максимум высоты для поля «Описание / Правовая позиция»",
        )
        self._card_bg_widgets.append(self.btn_collapse_meta)

        self.entry_task_id = ctk.CTkEntry(
            id_title_row,
            width=66,
            height=46,
            corner_radius=8,
            justify="center",
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            bg_color=SCROLL_BG,
            placeholder_text="Авто",
        )
        self.entry_task_id.grid(row=1, column=0, sticky="nw", padx=(0, 6))
        self._bind_context_menu(self.entry_task_id)
        self._card_bg_widgets.append(self.entry_task_id)
        self._detail_border_widgets.append(self.entry_task_id)

        self.txt_title = ctk.CTkTextbox(
            id_title_row,
            height=46,
            wrap="word",
            corner_radius=8,
            border_width=1,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            bg_color=SCROLL_BG,
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.txt_title.grid(row=1, column=1, sticky="ew")
        self._bind_context_menu(self.txt_title)
        self._card_bg_widgets.append(self.txt_title)
        self._detail_border_widgets.append(self.txt_title)
        self._configure_single_paragraph_textbox("title")

        # Строка 2-3: Контрагент / № договора / № дела / Кадастровый № + кнопки справочника
        ent_head = ctk.CTkFrame(self.card_meta_frame, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        ent_head.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 2))
        ent_head.grid_columnconfigure(0, weight=1)
        self._card_row_frames.append(ent_head)

        self._make_card_label(
            ent_head, "Контрагент / № договора / № дела / Кадастровый №"
        ).grid(row=0, column=0, sticky="w")

        btn_pick_cp = ctk.CTkButton(
            ent_head,
            text="Из справочника",
            image=get_ui_icon("book", "teal", 12),
            compound="left",
            width=120,
            height=21,
            corner_radius=6,
            border_width=1,
            border_color=("#9acbd2", "#2b505d"),
            font=ctk.CTkFont(size=10, weight="bold"),
            fg_color=("#e5f4f6", "#15282f"),
            hover_color=("#d0ebef", "#1d3740"),
            text_color=("#0e7490", "#67e8f9"),
            bg_color=SCROLL_BG,
            command=self._open_counterparty_picker,
        )
        btn_pick_cp.grid(row=0, column=1, sticky="e", padx=(4, 3))
        attach_tooltip(btn_pick_cp, "Выбрать из справочника\nОткрыть список сохранённых контрагентов, договоров и кадастровых объектов")
        self._card_bg_widgets.append(btn_pick_cp)

        btn_add_cp = ctk.CTkButton(
            ent_head,
            text="",
            image=get_ui_icon("plus", "teal", 12),
            width=24,
            height=21,
            corner_radius=6,
            border_width=1,
            border_color=("#9acbd2", "#2b505d"),
            fg_color=("#e5f4f6", "#15282f"),
            hover_color=("#d0ebef", "#1d3740"),
            bg_color=SCROLL_BG,
            command=self._quick_save_current_counterparty,
        )
        btn_add_cp.grid(row=0, column=2, sticky="e")
        attach_tooltip(btn_add_cp, "Добавить в справочник контрагентов\nСохранить текущее значение или добавить нового контрагента / объект")
        self._card_bg_widgets.append(btn_add_cp)

        self.txt_entity = ctk.CTkTextbox(
            self.card_meta_frame,
            height=42,
            wrap="word",
            corner_radius=8,
            border_width=1,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            bg_color=SCROLL_BG,
            font=ctk.CTkFont(size=12),
        )
        self.txt_entity.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 5))
        self._bind_context_menu(self.txt_entity)
        self._card_bg_widgets.append(self.txt_entity)
        self._detail_border_widgets.append(self.txt_entity)
        self._configure_single_paragraph_textbox("entity")

        # Строка 4-5: Категория (+ кнопка добавления) | Статус (+ кнопка добавления)
        self._make_card_label(self.card_meta_frame, "Категория").grid(
            row=3, column=0, sticky="ew", padx=(0, 4), pady=(0, 2)
        )
        self._make_card_label(self.card_meta_frame, "Статус").grid(
            row=3, column=1, sticky="ew", padx=(4, 0), pady=(0, 2)
        )

        cat_box = ctk.CTkFrame(self.card_meta_frame, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        cat_box.grid(row=4, column=0, sticky="ew", padx=(0, 4), pady=(0, 5))
        cat_box.grid_columnconfigure(0, weight=1)
        self._card_row_frames.append(cat_box)

        live_cats = self.db.get_directory_names("category")
        self.var_category = tk.StringVar(value=live_cats[0] if live_cats else CATEGORIES[0])
        wrap_cat, self.opt_category = create_bordered_option_menu(
            cat_box,
            values=live_cats,
            variable=self.var_category,
            theme_mode=self.appearance_mode,
            height=30,
            bg_color=SCROLL_BG,
            command=lambda _v: self._refresh_card_collapsed_summary(),
        )
        wrap_cat.grid(row=0, column=0, sticky="ew", padx=(0, 3))
        self._card_bg_widgets.append(wrap_cat)
        self._option_menu_wrappers.append(wrap_cat)
        self._tonal_option_menus.append(self.opt_category)
        self._detail_border_widgets.append(wrap_cat)

        btn_quick_cat = ctk.CTkButton(
            cat_box,
            text="",
            image=get_ui_icon("plus", "blue", 13),
            width=28,
            height=30,
            corner_radius=7,
            border_width=1,
            border_color=("#9ebce4", "#304a6e"),
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            bg_color=SCROLL_BG,
            command=lambda: self._open_quick_add_directory("category"),
        )
        btn_quick_cat.grid(row=0, column=1)
        attach_tooltip(btn_quick_cat, "Добавить новую категорию\nБыстро пополнить справочник категорий и выбрать её для задачи")
        self._card_bg_widgets.append(btn_quick_cat)

        stat_box = ctk.CTkFrame(self.card_meta_frame, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        stat_box.grid(row=4, column=1, sticky="ew", padx=(4, 0), pady=(0, 5))
        stat_box.grid_columnconfigure(0, weight=1)
        self._card_row_frames.append(stat_box)

        live_stats = self.db.get_directory_names("status")
        self.var_status = tk.StringVar(value=live_stats[0] if live_stats else STATUSES[0])
        wrap_stat, self.opt_status = create_bordered_option_menu(
            stat_box,
            values=live_stats,
            variable=self.var_status,
            theme_mode=self.appearance_mode,
            height=30,
            bg_color=SCROLL_BG,
            command=lambda _v: self._refresh_card_collapsed_summary(),
        )
        wrap_stat.grid(row=0, column=0, sticky="ew", padx=(0, 3))
        self._card_bg_widgets.append(wrap_stat)
        self._option_menu_wrappers.append(wrap_stat)
        self._tonal_option_menus.append(self.opt_status)
        self._detail_border_widgets.append(wrap_stat)

        btn_quick_stat = ctk.CTkButton(
            stat_box,
            text="",
            image=get_ui_icon("plus", "green", 13),
            width=28,
            height=30,
            corner_radius=7,
            border_width=1,
            border_color=("#9ecfb6", "#2d5246"),
            fg_color=("#e7f5ed", "#162923"),
            hover_color=("#d2edde", "#1e3a30"),
            bg_color=SCROLL_BG,
            command=lambda: self._open_quick_add_directory("status"),
        )
        btn_quick_stat.grid(row=0, column=1)
        attach_tooltip(btn_quick_stat, "Добавить новый статус\nБыстро пополнить справочник статусов и выбрать его для задачи")
        self._card_bg_widgets.append(btn_quick_stat)

        # Строка 6-7: Приоритет (+ кнопка добавления) | Дедлайн
        self._make_card_label(self.card_meta_frame, "Приоритет").grid(
            row=5, column=0, sticky="ew", padx=(0, 4), pady=(0, 2)
        )
        self._make_card_label(self.card_meta_frame, "Дедлайн (ДД.ММ.ГГГГ)").grid(
            row=5, column=1, sticky="ew", padx=(4, 0), pady=(0, 2)
        )

        prio_box = ctk.CTkFrame(self.card_meta_frame, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        prio_box.grid(row=6, column=0, sticky="ew", padx=(0, 4), pady=(0, 4))
        prio_box.grid_columnconfigure(0, weight=1)
        self._card_row_frames.append(prio_box)

        live_prios = self.db.get_directory_names("priority")
        default_prio = PRIORITIES[1] if PRIORITIES[1] in live_prios else (live_prios[0] if live_prios else PRIORITIES[1])
        self.var_priority = tk.StringVar(value=default_prio)
        wrap_prio, self.opt_priority = create_bordered_option_menu(
            prio_box,
            values=live_prios,
            variable=self.var_priority,
            theme_mode=self.appearance_mode,
            height=30,
            bg_color=SCROLL_BG,
            command=lambda _v: self._refresh_card_collapsed_summary(),
        )
        wrap_prio.grid(row=0, column=0, sticky="ew", padx=(0, 3))
        self._card_bg_widgets.append(wrap_prio)
        self._option_menu_wrappers.append(wrap_prio)
        self._tonal_option_menus.append(self.opt_priority)
        self._detail_border_widgets.append(wrap_prio)

        btn_quick_prio = ctk.CTkButton(
            prio_box,
            text="",
            image=get_ui_icon("plus", "amber", 13),
            width=28,
            height=30,
            corner_radius=7,
            border_width=1,
            border_color=("#e2c89d", "#54422a"),
            fg_color=("#fbf3e4", "#2a2216"),
            hover_color=("#f5e5c7", "#3a2f20"),
            bg_color=SCROLL_BG,
            command=lambda: self._open_quick_add_directory("priority"),
        )
        btn_quick_prio.grid(row=0, column=1)
        attach_tooltip(btn_quick_prio, "Добавить новый приоритет\nБыстро пополнить справочник приоритетов и выбрать его для задачи")
        self._card_bg_widgets.append(btn_quick_prio)

        deadline_row = ctk.CTkFrame(self.card_meta_frame, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        deadline_row.grid(row=6, column=1, sticky="ew", padx=(4, 0), pady=(0, 4))
        deadline_row.grid_columnconfigure(0, weight=1)
        self._card_row_frames.append(deadline_row)

        self.entry_deadline = ctk.CTkEntry(
            deadline_row,
            height=30,
            corner_radius=8,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            bg_color=SCROLL_BG,
            placeholder_text="ДД.ММ.ГГГГ",
        )
        self.entry_deadline.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self._bind_context_menu(self.entry_deadline)
        self._card_bg_widgets.append(self.entry_deadline)
        self._detail_border_widgets.append(self.entry_deadline)

        btn_cal = ctk.CTkButton(
            deadline_row,
            text="",
            image=get_ui_icon("calendar", "blue", 15),
            width=32,
            height=30,
            corner_radius=8,
            border_width=1,
            border_color=("#9ebce4", "#304a6e"),
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            bg_color=SCROLL_BG,
            command=self._open_date_picker,
        )
        btn_cal.grid(row=0, column=1, padx=(0, 3))
        attach_tooltip(btn_cal, "Открыть календарь выбора срока\nВыбор даты с учётом рабочих и праздничных дней РФ")
        self._card_bg_widgets.append(btn_cal)

        btn_clear_dl = ctk.CTkButton(
            deadline_row,
            text="✕",
            width=28,
            height=30,
            corner_radius=8,
            border_width=1,
            border_color=("#94a3b8", "#475569"),
            bg_color=SCROLL_BG,
            fg_color=("#ffffff", "#263247"),
            hover_color=("#fee2e2", "#4c566a"),
            text_color=("#0f172a", "#f8fafc"),
            command=lambda: self._set_deadline_text(""),
        )
        btn_clear_dl.grid(row=0, column=2)
        attach_tooltip(btn_clear_dl, "Очистить дедлайн задачи")
        self._card_bg_widgets.append(btn_clear_dl)

        # Строка 8: Быстрый срок (компактная полоса на всю ширину)
        quick_dates = ctk.CTkFrame(self.card_meta_frame, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        quick_dates.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        self._card_row_frames.append(quick_dates)

        lbl_qd = ctk.CTkLabel(
            quick_dates,
            text="Срок:",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=SCROLL_BG,
            bg_color=SCROLL_BG,
            text_color=("#64748b", "#8b98ae"),
            width=38,
            anchor="w",
        )
        lbl_qd.grid(row=0, column=0, sticky="w", padx=(0, 4))
        self._card_labels.append(lbl_qd)

        for idx, (label, delta, is_biz) in enumerate(
            [
                ("Сегодня", 0, False),
                ("+3 р.д.", 3, True),
                ("+5 р.д.", 5, True),
                ("+10 р.д.", 10, True),
                ("+30 дн.", 30, False),
            ],
            start=1,
        ):
            quick_dates.grid_columnconfigure(idx, weight=1)
            qbtn = ctk.CTkButton(
                quick_dates,
                text=label,
                height=23,
                corner_radius=6,
                border_width=1,
                border_color=("#c3afe2", "#473a66") if is_biz else ("#94a3b8", "#334155"),
                bg_color=SCROLL_BG,
                font=ctk.CTkFont(size=11, weight="bold" if is_biz else "normal"),
                fg_color=("#f1ebfa", "#241d36") if is_biz else ("#ffffff", "#1e293b"),
                hover_color=("#e3d6f6", "#31274a") if is_biz else ("#dbeafe", "#334155"),
                text_color=("#5b21b6", "#d8b4fe") if is_biz else ("#0f172a", "#f8fafc"),
                command=lambda d=delta, b=is_biz: self._apply_quick_deadline(d, business_days=b),
            )
            qbtn.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 1 else 4, 0))
            attach_tooltip(
                qbtn,
                f"Установить дедлайн: {label} от текущей даты"
                + (" (по производственному календарю РФ)" if is_biz else ""),
            )
            self._card_bg_widgets.append(qbtn)

        # -----------------------------------------------------------------
        # ROW 0B: Свернутая полоса-резюме реквизитов (видна при card_meta_collapsed=True)
        # -----------------------------------------------------------------
        self.card_collapsed_bar = ctk.CTkFrame(
            tab,
            corner_radius=9,
            border_width=1,
            fg_color=SURFACE_BG,
            bg_color=SCROLL_BG,
            border_color=SURFACE_BORDER,
        )
        self.card_collapsed_bar.grid(row=0, column=0, sticky="ew", padx=4, pady=(2, 5))
        self.card_collapsed_bar.grid_columnconfigure(1, weight=1)
        self.card_collapsed_bar.bind(
            "<Configure>", self._schedule_collapsed_bar_wrap, add="+"
        )

        self._coll_strip = ctk.CTkFrame(
            self.card_collapsed_bar,
            width=5,
            height=16,
            corner_radius=3,
            fg_color="#2563eb",
        )
        self._coll_strip.grid(row=0, column=0, rowspan=3, sticky="ns", padx=(6, 8), pady=6)

        self._coll_top_row = ctk.CTkFrame(self.card_collapsed_bar, fg_color="transparent")
        self._coll_top_row.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=(6, 2))
        self._coll_top_row.grid_columnconfigure(0, weight=1)

        self._coll_pills_box = ctk.CTkFrame(self._coll_top_row, fg_color="transparent")
        self._coll_pills_box.grid(row=0, column=0, sticky="w")

        self._coll_pill_id = ctk.CTkLabel(
            self._coll_pills_box,
            text=" #— ",
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=5,
            height=20,
        )
        self._coll_pill_id.pack(side="left", padx=(0, 4))

        self._coll_pill_prio = ctk.CTkLabel(
            self._coll_pills_box,
            text=" Средний ",
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=5,
            height=20,
        )
        self._coll_pill_prio.pack(side="left", padx=(0, 4))

        self._coll_pill_status = ctk.CTkLabel(
            self._coll_pills_box,
            text=" В работе ",
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=5,
            height=20,
        )
        self._coll_pill_status.pack(side="left", padx=(0, 4))

        self._coll_pill_dl = ctk.CTkLabel(
            self._coll_pills_box,
            text=" Дедлайн: — ",
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=5,
            height=20,
        )
        self._coll_pill_dl.pack(side="left")

        self.btn_expand_meta = ctk.CTkButton(
            self._coll_top_row,
            text="Реквизиты",
            image=get_ui_icon("chev_down", "blue", 12),
            compound="left",
            width=106,
            height=22,
            corner_radius=6,
            border_width=1,
            border_color=("#2563eb", "#60a5fa"),
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#eff6ff", "#17253b"),
            hover_color=("#dbeafe", "#1e3a5f"),
            text_color=("#1d4ed8", "#93c5fd"),
            command=self._toggle_card_meta_collapsed,
        )
        self.btn_expand_meta.grid(row=0, column=1, sticky="e", padx=(6, 0))
        attach_tooltip(
            self.btn_expand_meta,
            "Развернуть реквизиты\nПоказать поля контрагента, категории, статуса, приоритета и дедлайна",
        )

        self._coll_lbl_title = ctk.CTkLabel(
            self.card_collapsed_bar,
            text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
            justify="left",
            wraplength=420,
        )
        self._coll_lbl_title.grid(row=1, column=1, sticky="ew", padx=(0, 8), pady=(0, 1))

        self._coll_lbl_meta = ctk.CTkLabel(
            self.card_collapsed_bar,
            text="",
            font=ctk.CTkFont(size=11),
            anchor="w",
            justify="left",
            wraplength=420,
        )
        self._coll_lbl_meta.grid(row=2, column=1, sticky="ew", padx=(0, 8), pady=(0, 6))

        for cw in (self.card_collapsed_bar, self._coll_lbl_title, self._coll_lbl_meta):
            cw.bind("<Double-Button-1>", lambda _e: self._toggle_card_meta_collapsed(), add="+")

        # -----------------------------------------------------------------
        # ROW 1: Блок «Описание / Правовая позиция» (растягивается на всю высоту)
        # -----------------------------------------------------------------
        self.card_desc_section = ctk.CTkFrame(tab, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        self.card_desc_section.grid(row=1, column=0, sticky="nsew", padx=4, pady=(0, 4))
        self.card_desc_section.grid_columnconfigure(0, weight=1)
        self.card_desc_section.grid_rowconfigure(2, weight=1)
        self._card_row_frames.append(self.card_desc_section)

        desc_header = ctk.CTkFrame(self.card_desc_section, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        desc_header.grid(row=0, column=0, sticky="ew", pady=(0, 2))
        desc_header.grid_columnconfigure(0, weight=1)
        self._card_row_frames.append(desc_header)

        self._make_card_label(desc_header, "Описание / Правовая позиция").grid(
            row=0, column=0, sticky="w"
        )

        btn_open_desc_modal = ctk.CTkButton(
            desc_header,
            text="Редактор",
            image=get_ui_icon("expand", "blue", 13),
            compound="left",
            width=96,
            height=24,
            corner_radius=6,
            border_width=1,
            border_color=("#9ebce4", "#304a6e"),
            font=ctk.CTkFont(size=11, weight="bold"),
            bg_color=SCROLL_BG,
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            text_color=("#1e40af", "#93c5fd"),
            command=self._open_description_modal,
        )
        btn_open_desc_modal.grid(row=0, column=1, sticky="e")
        attach_tooltip(
            btn_open_desc_modal,
            "Открыть расширенный редактор\nПолноэкранное окно для просмотра, форматирования и копирования правовой позиции",
        )
        self._card_bg_widgets.append(btn_open_desc_modal)

        self.txt_description = ctk.CTkTextbox(
            self.card_desc_section,
            height=64,
            wrap="word",
            corner_radius=8,
            border_width=1,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            bg_color=SCROLL_BG,
        )
        self.desc_toolbar = RichTextToolbar(
            self.card_desc_section,
            target_textbox=self.txt_description,
            get_theme=lambda: self.appearance_mode,
            on_hint=self._set_status,
            compact=True,
            bg_color=SCROLL_BG,
        )
        self.desc_toolbar.grid(row=1, column=0, sticky="ew", pady=(0, 3))
        self._card_bg_widgets.append(self.desc_toolbar)

        self.txt_description.grid(row=2, column=0, sticky="nsew")
        configure_rich_text_tags(self.txt_description._textbox, self.appearance_mode, fallback_px=13)
        self._bind_context_menu(self.txt_description)
        self._card_bg_widgets.append(self.txt_description)
        self._detail_border_widgets.append(self.txt_description)

        # -----------------------------------------------------------------
        # ROW 2: Компактный блок «Связанные дела» (v3.8)
        # -----------------------------------------------------------------
        self.linked_tasks_bar = ctk.CTkFrame(tab, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        self.linked_tasks_bar.grid(row=2, column=0, sticky="ew", padx=4, pady=(0, 3))
        self.linked_tasks_bar.grid_columnconfigure(1, weight=1)
        self._card_row_frames.append(self.linked_tasks_bar)

        lbl_lnk = ctk.CTkLabel(
            self.linked_tasks_bar,
            text=" Связи:",
            image=get_ui_icon("link", "teal", 13),
            compound="left",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=SCROLL_BG,
            bg_color=SCROLL_BG,
            text_color=("#475569", "#94a3b8"),
        )
        lbl_lnk.grid(row=0, column=0, sticky="w", padx=(0, 5))
        self._card_labels.append(lbl_lnk)

        self.linked_chips_frame = ctk.CTkFrame(self.linked_tasks_bar, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        self.linked_chips_frame.grid(row=0, column=1, sticky="ew")
        self._card_row_frames.append(self.linked_chips_frame)

        self.btn_add_link = ctk.CTkButton(
            self.linked_tasks_bar,
            text="Связать",
            image=get_ui_icon("link", "teal", 12),
            compound="left",
            width=88,
            height=24,
            corner_radius=6,
            border_width=1,
            border_color=("#9acbd2", "#2b505d"),
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#e5f4f6", "#15282f"),
            hover_color=("#d0ebef", "#1d3740"),
            text_color=("#0e7490", "#67e8f9"),
            bg_color=SCROLL_BG,
            command=self._open_link_task_dialog,
        )
        self.btn_add_link.grid(row=0, column=2, sticky="e", padx=(6, 0))
        attach_tooltip(
            self.btn_add_link,
            "Связать с другим делом\nСоздать двунаправленную связь с визуальной скобкой и переходом в 1 клик",
        )
        self._card_bg_widgets.append(self.btn_add_link)

        # -----------------------------------------------------------------
        # ROW 3: Нижние кнопки действий (Сохранить, Дублировать, Печать, Удалить)
        # -----------------------------------------------------------------
        card_actions = ctk.CTkFrame(tab, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        card_actions.grid(row=3, column=0, sticky="ew", padx=4, pady=(2, 2))
        card_actions.grid_columnconfigure(0, weight=1)
        self._card_row_frames.append(card_actions)

        self.btn_save_task = ctk.CTkButton(
            card_actions,
            text="Сохранить задачу",
            image=get_ui_icon("save", "white", 15),
            compound="left",
            height=34,
            corner_radius=8,
            border_width=1,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#2563eb", "#1d4ed8"),
            hover_color=("#1d4ed8", "#2563eb"),
            border_color=("#1d4ed8", "#3b82f6"),
            text_color="#ffffff",
            bg_color=SCROLL_BG,
            command=self._save_current_task,
        )
        self.btn_save_task.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        attach_tooltip(
            self.btn_save_task,
            "Сохранить изменения в карточке задачи\nЗаписать обновлённые реквизиты, статус, дедлайн и описание в базу данных",
        )
        self._card_bg_widgets.append(self.btn_save_task)

        self.btn_duplicate_task = ctk.CTkButton(
            card_actions,
            text="Дубл.",
            image=get_ui_icon("copy", "teal", 15),
            compound="left",
            width=86,
            height=34,
            corner_radius=8,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#e5f4f6", "#15282f"),
            hover_color=("#d0ebef", "#1d3740"),
            border_color=("#9acbd2", "#2b505d"),
            text_color=("#0e7490", "#67e8f9"),
            bg_color=SCROLL_BG,
            command=self._duplicate_current_task,
        )
        self.btn_duplicate_task.grid(row=0, column=1, padx=(0, 5))
        attach_tooltip(
            self.btn_duplicate_task,
            "Дублировать (клонировать) задачу\nСоздать копию текущего дела с переносом этапов и настройкой срока",
        )
        self._card_bg_widgets.append(self.btn_duplicate_task)

        self.btn_print_card = ctk.CTkButton(
            card_actions,
            text="Печать",
            image=get_ui_icon("print", "violet", 15),
            compound="left",
            width=96,
            height=34,
            corner_radius=8,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#f1ebfa", "#241d36"),
            hover_color=("#e4d8f7", "#31274a"),
            border_color=("#c3afe2", "#473a66"),
            text_color=("#5b21b6", "#d8b4fe"),
            bg_color=SCROLL_BG,
            command=self._print_task_card,
        )
        self.btn_print_card.grid(row=0, column=2, padx=(0, 5))
        attach_tooltip(
            self.btn_print_card,
            "Печать карточки задачи (HTML / A4)\nСформировать полную карточку дела с этапами и журналом для доклада руководству",
        )
        self._card_bg_widgets.append(self.btn_print_card)

        self.btn_delete_task = ctk.CTkButton(
            card_actions,
            text="Удалить",
            image=get_ui_icon("trash", "red", 15),
            compound="left",
            width=96,
            height=34,
            corner_radius=8,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#fcecef", "#361720"),
            hover_color=("#f9d4dc", "#4a1e2b"),
            border_color=("#e6a8b5", "#7f293b"),
            text_color=("#b91c1c", "#fda4af"),
            bg_color=SCROLL_BG,
            command=self._delete_current_task,
        )
        self.btn_delete_task.grid(row=0, column=3)
        attach_tooltip(
            self.btn_delete_task,
            "Удалить задачу в Корзину\nПереместить дело в корзину (хранится 30 дней с возможностью восстановления)",
        )
        self._card_bg_widgets.append(self.btn_delete_task)

        # Применяем начальное состояние свернутости реквизитов
        self._apply_card_meta_visibility()

    def _configure_single_paragraph_textbox(self, field_key: str) -> None:
        """Настраивает многострочное поле без переноса Enter (для Наименования и Контрагента/Дела)."""
        widget = self.txt_title if field_key == "title" else self.txt_entity
        inner = widget._textbox

        def _on_focus_in(_e: tk.Event) -> None:
            self._hide_card_field_placeholder(field_key)

        def _on_focus_out(_e: tk.Event) -> None:
            self._sanitize_single_paragraph_textbox(field_key)
            if not self._get_card_field_text(field_key):
                self._show_card_field_placeholder(field_key)
            self._refresh_card_collapsed_summary()

        def _on_return(_e: tk.Event) -> str:
            if field_key == "title":
                self.txt_entity.focus_set()
            else:
                self.entry_deadline.focus_set()
            return "break"

        def _on_tab(event: tk.Event) -> str:
            shift = bool(event.state & 0x0001)
            if field_key == "title":
                (self.entry_task_id if shift else self.txt_entity).focus_set()
            else:
                (self.txt_title if shift else self.entry_deadline).focus_set()
            return "break"

        def _on_paste(_e: tk.Event) -> None:
            self._hide_card_field_placeholder(field_key)
            self.after(10, lambda: self._sanitize_single_paragraph_textbox(field_key))

        inner.bind("<FocusIn>", _on_focus_in, add="+")
        inner.bind("<FocusOut>", _on_focus_out, add="+")
        inner.bind("<Return>", _on_return)
        inner.bind("<KP_Enter>", _on_return)
        inner.bind("<Tab>", _on_tab)
        inner.bind("<ISO_Left_Tab>", _on_tab)
        inner.bind("<<Paste>>", _on_paste, add="+")

    def _refresh_card_textbox_placeholders(self) -> None:
        palette = self._get_palette()
        for field_key, widget_attr, flag_attr in (
            ("title", "txt_title", "_title_placeholder_active"),
            ("entity", "txt_entity", "_entity_placeholder_active"),
        ):
            w = getattr(self, widget_attr, None)
            if w is None or not w.winfo_exists():
                continue
            is_ph = bool(getattr(self, flag_attr, False))
            w.configure(text_color=palette["muted_text"] if is_ph else palette["label_fg"])

    def _show_card_field_placeholder(self, field_key: str) -> None:
        if field_key == "title":
            w, ph_text = self.txt_title, self._title_placeholder_text
            self._title_placeholder_active = True
        else:
            w, ph_text = self.txt_entity, self._entity_placeholder_text
            self._entity_placeholder_active = True
        w.delete("1.0", "end")
        w.insert("1.0", ph_text)
        self._refresh_card_textbox_placeholders()
        try:
            w._textbox.yview_moveto(0.0)
        except tk.TclError:
            pass

    def _hide_card_field_placeholder(self, field_key: str) -> None:
        if field_key == "title":
            if not self._title_placeholder_active:
                return
            self._title_placeholder_active = False
            w = self.txt_title
        else:
            if not self._entity_placeholder_active:
                return
            self._entity_placeholder_active = False
            w = self.txt_entity
        w.delete("1.0", "end")
        self._refresh_card_textbox_placeholders()

    def _sanitize_single_paragraph_textbox(self, field_key: str) -> None:
        is_ph = self._title_placeholder_active if field_key == "title" else self._entity_placeholder_active
        if is_ph:
            return
        w = self.txt_title if field_key == "title" else self.txt_entity
        raw = w.get("1.0", "end-1c")
        if "\n" in raw or "\r" in raw or "\t" in raw:
            cleaned = " ".join(raw.split())
            w.delete("1.0", "end")
            if cleaned:
                w.insert("1.0", cleaned)

    def _get_card_field_text(self, field_key: str) -> str:
        is_ph = self._title_placeholder_active if field_key == "title" else self._entity_placeholder_active
        if is_ph:
            return ""
        w = self.txt_title if field_key == "title" else self.txt_entity
        return " ".join(w.get("1.0", "end-1c").split())

    def _set_card_field_text(self, field_key: str, value: str) -> None:
        cleaned = " ".join(str(value or "").split())
        if not cleaned:
            self._show_card_field_placeholder(field_key)
            return
        if field_key == "title":
            self._title_placeholder_active = False
            w = self.txt_title
        else:
            self._entity_placeholder_active = False
            w = self.txt_entity
        w.delete("1.0", "end")
        w.insert("1.0", cleaned)
        self._refresh_card_textbox_placeholders()
        try:
            w._textbox.yview_moveto(0.0)
        except tk.TclError:
            pass

    def _apply_card_meta_visibility(self) -> None:
        """Переключает видимость между развернутым блоком реквизитов и компактной полосой-резюме."""
        if self.card_meta_collapsed:
            self.card_meta_frame.grid_remove()
            self.card_collapsed_bar.grid()
            self._refresh_card_collapsed_summary()
            self._schedule_collapsed_bar_wrap()
        else:
            self.card_collapsed_bar.grid_remove()
            self.card_meta_frame.grid()

    def _toggle_card_meta_collapsed(self) -> None:
        self.card_meta_collapsed = not self.card_meta_collapsed
        try:
            self.db.set_setting("card_meta_collapsed", "1" if self.card_meta_collapsed else "0")
        except Exception:
            pass
        self._apply_card_meta_visibility()
        state_msg = "свёрнуты (максимум места под Описание)" if self.card_meta_collapsed else "развёрнуты"
        self._set_status(f"Реквизиты карточки {state_msg}.")

    def _schedule_collapsed_bar_wrap(self, _event: Optional[tk.Event] = None) -> None:
        if self._collapsed_wrap_after_id is not None:
            try:
                self.after_cancel(self._collapsed_wrap_after_id)
            except tk.TclError:
                pass
        self._collapsed_wrap_after_id = self.after(45, self._update_collapsed_bar_wrap)

    def _update_collapsed_bar_wrap(self) -> None:
        self._collapsed_wrap_after_id = None
        if not hasattr(self, "card_collapsed_bar") or not self.card_collapsed_bar.winfo_exists():
            return
        try:
            bw = int(self.card_collapsed_bar.winfo_width())
        except tk.TclError:
            return
        if bw < 140:
            return
        wrap_px = max(220, bw - 34)
        if abs(wrap_px - self._last_collapsed_wrap_w) < 6:
            return
        self._last_collapsed_wrap_w = wrap_px
        self._coll_lbl_title.configure(wraplength=wrap_px)
        self._coll_lbl_meta.configure(wraplength=wrap_px)

    def _refresh_card_collapsed_summary(self) -> None:
        """Обновляет компактную полосу-резюме реквизитов текущими значениями карточки и темы."""
        if not hasattr(self, "card_collapsed_bar") or not self.card_collapsed_bar.winfo_exists():
            return
        palette = self._get_palette()
        is_dark = self.appearance_mode == "Dark"

        id_txt = self.entry_task_id.get().strip() or "—"
        title_txt = self._get_card_field_text("title") or "Без наименования"
        entity_txt = self._get_card_field_text("entity")
        cat_txt = self.var_category.get()
        prio_txt = self.var_priority.get()
        status_txt = self.var_status.get()
        dl_raw = self.entry_deadline.get().strip()

        is_completed = status_txt == STATUS_COMPLETED
        days_left: Optional[int] = None
        if dl_raw:
            try:
                iso_dl = parse_date_to_iso(dl_raw)
                if iso_dl:
                    dt_dl = datetime.strptime(iso_dl, "%Y-%m-%d").date()
                    days_left = (dt_dl - date.today()).days
            except Exception:
                days_left = None
        is_overdue = (not is_completed) and (days_left is not None) and (days_left < 0)
        is_burning = (not is_completed) and (days_left is not None) and (0 <= days_left <= 3)

        synth_task = {
            "is_completed": is_completed,
            "is_overdue": is_overdue,
            "is_burning": is_burning,
            "priority": prio_txt,
            "status": status_txt,
            "days_left": days_left,
        }
        card_pal = self._get_task_card_palette(synth_task, is_selected=False)
        bg = palette["surface_bg"]
        self.card_collapsed_bar.configure(
            fg_color=bg,
            bg_color=self._active_detail_bg or palette["scroll_bg"],
            border_color=self._active_detail_border or palette["surface_border"],
        )
        self._coll_strip.configure(fg_color=card_pal["strip"], bg_color=bg)
        self._coll_top_row.configure(fg_color=bg, bg_color=bg)
        self._coll_pills_box.configure(fg_color=bg, bg_color=bg)

        id_bg, id_fg = ("#1e3a5f", "#93c5fd") if is_dark else ("#dbeafe", "#1d4ed8")
        self._coll_pill_id.configure(text=f" #{id_txt} ", fg_color=id_bg, bg_color=bg, text_color=id_fg)

        prio_short = "Проц. срок" if prio_txt == PRIORITY_PROCEDURAL else prio_txt
        p_bg, p_fg = self._get_badge_colors("priority", prio_txt, synth_task)
        self._coll_pill_prio.configure(text=f" {prio_short} ", fg_color=p_bg, bg_color=bg, text_color=p_fg)

        st_bg, st_fg = self._get_badge_colors("status", status_txt, synth_task)
        self._coll_pill_status.configure(text=f" {status_txt} ", fg_color=st_bg, bg_color=bg, text_color=st_fg)

        dl_disp = dl_raw or "не задан"
        if is_overdue and days_left is not None:
            dl_disp = f"{dl_disp} ({days_left}д)"
        elif is_burning and days_left is not None:
            dl_disp = f"{dl_disp} (сег.)" if days_left == 0 else f"{dl_disp} (+{days_left}д)"
        dl_bg, dl_fg = self._get_badge_colors("deadline", dl_disp, synth_task)
        self._coll_pill_dl.configure(text=f" {dl_disp} ", fg_color=dl_bg, bg_color=bg, text_color=dl_fg)

        self._coll_lbl_title.configure(
            text=title_txt,
            fg_color=bg,
            bg_color=bg,
            text_color=palette["label_fg"],
        )
        meta_parts = [cat_txt]
        if entity_txt:
            meta_parts.append(entity_txt)
        self._coll_lbl_meta.configure(
            text="  •  ".join(meta_parts),
            fg_color=bg,
            bg_color=bg,
            text_color=palette["muted_text"],
        )

    def _build_tab_subtasks(self) -> None:
        tab = self.tab_subtasks
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(3, weight=1)

        prog_box = ctk.CTkFrame(tab, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        prog_box.grid(row=0, column=0, sticky="ew", padx=4, pady=(2, 4))
        prog_box.grid_columnconfigure(0, weight=1)
        prog_box.grid_columnconfigure(1, weight=0)
        self._detail_bg_frames.append(prog_box)

        self.lbl_subtask_progress = ctk.CTkLabel(
            prog_box,
            text="Прогресс этапов: 0 из 0 (0%)",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=SCROLL_BG,
            bg_color=SCROLL_BG,
            text_color=LABEL_TEXT_COLOR,
            anchor="w",
        )
        self.lbl_subtask_progress.grid(row=0, column=0, sticky="ew", pady=(0, 3))
        self._detail_bg_labels.append(self.lbl_subtask_progress)

        lbl_order_hint = ctk.CTkLabel(
            prog_box,
            text="Порядок: ▲▼, перетаскивание «⋮ №» или «Ред.»",
            font=ctk.CTkFont(size=10),
            fg_color=SCROLL_BG,
            bg_color=SCROLL_BG,
            text_color=("#475569", "#93a3ba"),
            anchor="e",
        )
        lbl_order_hint.grid(row=0, column=1, sticky="e", padx=(8, 0), pady=(0, 3))
        self._detail_bg_muted_labels.append(lbl_order_hint)

        self.progress_subtasks = ctk.CTkProgressBar(
            prog_box,
            height=10,
            fg_color=("#ffffff", "#192436"),
            progress_color=("#2563eb", "#60a5fa"),
            border_width=1,
            border_color=("#b2c3d9", "#2f3f59"),
            bg_color=SCROLL_BG,
        )
        self.progress_subtasks.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.progress_subtasks.set(0.0)
        self._detail_bg_widgets.append(self.progress_subtasks)
        self._detail_border_widgets.append(self.progress_subtasks)

        add_row = ctk.CTkFrame(tab, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        add_row.grid(row=1, column=0, sticky="ew", padx=4, pady=(2, 5))
        add_row.grid_columnconfigure(0, weight=1)
        self._detail_bg_frames.append(add_row)

        self.txt_new_subtask = ctk.CTkTextbox(
            add_row,
            height=SUBTASK_INPUT_MIN_HEIGHT,
            wrap="word",
            corner_radius=8,
            border_width=1,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            bg_color=SCROLL_BG,
            font=ctk.CTkFont(size=13),
        )
        self.txt_new_subtask.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self._bind_context_menu(self.txt_new_subtask)
        self._detail_bg_widgets.append(self.txt_new_subtask)
        self._detail_border_widgets.append(self.txt_new_subtask)
        self._show_subtask_placeholder()

        sub_inner = self.txt_new_subtask._textbox
        sub_inner.bind("<FocusIn>", self._on_subtask_input_focus_in, add="+")
        sub_inner.bind("<FocusOut>", self._on_subtask_input_focus_out, add="+")
        sub_inner.bind("<KeyRelease>", self._schedule_subtask_input_resize, add="+")
        sub_inner.bind("<Configure>", self._on_subtask_input_configure, add="+")
        sub_inner.bind("<<Paste>>", self._on_subtask_input_paste, add="+")
        sub_inner.bind("<<Cut>>", self._schedule_subtask_input_resize, add="+")
        sub_inner.bind("<Return>", self._on_subtask_input_return)
        sub_inner.bind("<Control-Return>", self._on_subtask_ctrl_return)

        self.btn_add_subtask = ctk.CTkButton(
            add_row,
            text="",
            image=get_ui_icon("plus", "blue", 20),
            width=46,
            height=SUBTASK_INPUT_MIN_HEIGHT,
            corner_radius=8,
            border_width=1,
            fg_color=("#d5e6fc", "#1e3a63"),
            hover_color=("#bdd7fb", "#284c80"),
            border_color=("#8cb4e8", "#3b82f6"),
            text_color=("#1e40af", "#dbeafe"),
            bg_color=SCROLL_BG,
            command=self._add_subtask,
        )
        self.btn_add_subtask.grid(row=0, column=1, sticky="n")
        attach_tooltip(self.btn_add_subtask, "Добавить этап в чек-лист (Enter)")
        self._detail_bg_widgets.append(self.btn_add_subtask)

        sub_dl_row = ctk.CTkFrame(add_row, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        sub_dl_row.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        self._detail_bg_frames.append(sub_dl_row)

        lbl_sdl = ctk.CTkLabel(
            sub_dl_row,
            text="Срок этапа (необяз.):",
            font=ctk.CTkFont(size=11),
            fg_color=SCROLL_BG,
            bg_color=SCROLL_BG,
            text_color=("#475569", "#94a3b8"),
        )
        lbl_sdl.pack(side="left", padx=(0, 6))
        self._detail_bg_muted_labels.append(lbl_sdl)

        self.entry_new_subtask_deadline = ctk.CTkEntry(
            sub_dl_row,
            width=102,
            height=25,
            corner_radius=6,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            bg_color=SCROLL_BG,
            placeholder_text="ДД.ММ.ГГГГ",
            font=ctk.CTkFont(size=11),
        )
        self.entry_new_subtask_deadline.pack(side="left", padx=(0, 4))
        self._bind_context_menu(self.entry_new_subtask_deadline)
        self._detail_bg_widgets.append(self.entry_new_subtask_deadline)
        self._detail_border_widgets.append(self.entry_new_subtask_deadline)

        self.btn_pick_new_sub_dl = ctk.CTkButton(
            sub_dl_row,
            text="",
            image=get_ui_icon("calendar", "blue", 14),
            width=28,
            height=25,
            corner_radius=6,
            border_width=1,
            border_color=("#9ebce4", "#304a6e"),
            fg_color=("#e8f1fc", "#172438"),
            hover_color=("#d5e6fa", "#1e314d"),
            text_color=("#1e40af", "#93c5fd"),
            bg_color=SCROLL_BG,
            command=self._pick_new_subtask_deadline,
        )
        self.btn_pick_new_sub_dl.pack(side="left", padx=(0, 3))
        attach_tooltip(self.btn_pick_new_sub_dl, "Выбрать промежуточный срок этапа в календаре")
        self._detail_bg_widgets.append(self.btn_pick_new_sub_dl)

        btn_clr_nsdl = ctk.CTkButton(
            sub_dl_row,
            text="✕",
            width=24,
            height=25,
            corner_radius=6,
            fg_color="transparent",
            hover_color=("#fee2e2", "#334155"),
            text_color=("#64748b", "#94a3b8"),
            bg_color=SCROLL_BG,
            command=lambda: self._set_new_subtask_deadline(""),
        )
        btn_clr_nsdl.pack(side="left")
        attach_tooltip(btn_clr_nsdl, "Очистить промежуточный срок этапа")
        self._detail_bg_widgets.append(btn_clr_nsdl)

        self.lbl_subtask_hint = ctk.CTkLabel(
            tab,
            text="",
            font=ctk.CTkFont(size=11),
            fg_color=SCROLL_BG,
            bg_color=SCROLL_BG,
            text_color=("#b45309", "#fbbf24"),
            wraplength=420,
            justify="left",
        )
        self.lbl_subtask_hint.grid(row=2, column=0, sticky="ew", padx=4)
        self.lbl_subtask_hint.grid_remove()
        self._detail_bg_widgets.append(self.lbl_subtask_hint)

        self.scroll_subtasks = SmoothScrollableFrame(
            tab, corner_radius=8, fg_color=SCROLL_BG, bg_color=SCROLL_BG
        )
        self.scroll_subtasks.grid(row=3, column=0, sticky="nsew", padx=4, pady=(2, 2))
        self.scroll_subtasks.grid_columnconfigure(0, weight=1)
        if hasattr(self.scroll_subtasks, "_parent_canvas"):
            self.scroll_subtasks._parent_canvas.bind(
                "<Configure>", self._schedule_subtask_wrap_update, add="+"
            )

    def _build_tab_docs(self) -> None:
        tab = self.tab_docs
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(2, weight=1)

        btn_row = ctk.CTkFrame(tab, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        btn_row.grid(row=0, column=0, sticky="ew", padx=4, pady=(2, 4))
        btn_row.grid_columnconfigure(0, weight=1)
        btn_row.grid_columnconfigure(1, weight=1)
        btn_row.grid_columnconfigure(2, weight=1)
        self._detail_bg_frames.append(btn_row)

        self.btn_attach_files = ctk.CTkButton(
            btn_row,
            text="Прикрепить",
            image=get_ui_icon("attach", "blue", 15),
            compound="left",
            height=32,
            corner_radius=8,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#d5e6fc", "#1e3a63"),
            hover_color=("#bdd7fb", "#284c80"),
            border_color=("#8cb4e8", "#3b82f6"),
            text_color=("#1e40af", "#dbeafe"),
            bg_color=SCROLL_BG,
            command=self._attach_files,
        )
        self.btn_attach_files.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        attach_tooltip(
            self.btn_attach_files,
            "Прикрепить документы с диска\nСкопировать файлы в портативную папку задачи (поддерживается также Drag & Drop)",
        )
        self._detail_bg_widgets.append(self.btn_attach_files)

        self.btn_paste_clipboard = ctk.CTkButton(
            btn_row,
            text="Скрин (Ctrl+V)",
            image=get_ui_icon("clipboard", "violet", 15),
            compound="left",
            height=32,
            corner_radius=8,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#f1ebfa", "#241d36"),
            hover_color=("#e4d8f7", "#31274a"),
            border_color=("#c3afe2", "#473a66"),
            text_color=("#5b21b6", "#d8b4fe"),
            bg_color=SCROLL_BG,
            command=self._paste_attachment_from_clipboard,
        )
        self.btn_paste_clipboard.grid(row=0, column=1, sticky="ew", padx=(2, 2))
        attach_tooltip(
            self.btn_paste_clipboard,
            "Вставить скриншот или файл из буфера (Ctrl+V)\nСохранить снимок экрана или скопированный в Проводнике файл во вложения",
        )
        self._detail_bg_widgets.append(self.btn_paste_clipboard)

        self.btn_open_folder = ctk.CTkButton(
            btn_row,
            text="Папка задачи",
            image=get_ui_icon("folder", "slate", 15),
            compound="left",
            height=32,
            corner_radius=8,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#ffffff", "#192436"),
            hover_color=("#e8f1fc", "#23324a"),
            border_color=("#b2c3d9", "#33455f"),
            text_color=("#1e293b", "#e2e8f0"),
            bg_color=SCROLL_BG,
            command=self._open_task_folder,
        )
        self.btn_open_folder.grid(row=0, column=2, sticky="ew", padx=(4, 0))
        attach_tooltip(
            self.btn_open_folder,
            "Открыть папку вложений задачи в Проводнике Windows",
        )
        self._detail_bg_widgets.append(self.btn_open_folder)

        self.lbl_docs_hint = ctk.CTkLabel(
            tab,
            text="",
            font=ctk.CTkFont(size=11),
            fg_color=SCROLL_BG,
            bg_color=SCROLL_BG,
            text_color=("#b45309", "#fbbf24"),
            wraplength=420,
            justify="left",
        )
        self.lbl_docs_hint.grid(row=1, column=0, sticky="ew", padx=4)
        self.lbl_docs_hint.grid_remove()
        self._detail_bg_widgets.append(self.lbl_docs_hint)

        self.scroll_docs = SmoothScrollableFrame(
            tab, corner_radius=8, fg_color=SCROLL_BG, bg_color=SCROLL_BG
        )
        self.scroll_docs.grid(row=2, column=0, sticky="nsew", padx=4, pady=(2, 2))
        self.scroll_docs.grid_columnconfigure(0, weight=1)

    def _build_tab_logs(self) -> None:
        tab = self.tab_logs
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(3, weight=1)

        lbl_log_hdr = ctk.CTkLabel(
            tab,
            text="Новая запись (звонок, письмо, подача документа, согласование):",
            anchor="w",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=SCROLL_BG,
            bg_color=SCROLL_BG,
            text_color=LABEL_TEXT_COLOR,
        )
        lbl_log_hdr.grid(row=0, column=0, sticky="ew", padx=4, pady=(2, 2))
        self._detail_bg_labels.append(lbl_log_hdr)

        input_frame = ctk.CTkFrame(tab, fg_color=SCROLL_BG, bg_color=SCROLL_BG)
        input_frame.grid(row=1, column=0, sticky="ew", padx=4, pady=(0, 4))
        input_frame.grid_columnconfigure(0, weight=1)
        self._detail_bg_frames.append(input_frame)

        self.txt_new_log = ctk.CTkTextbox(
            input_frame,
            height=60,
            wrap="word",
            corner_radius=8,
            border_width=1,
            fg_color=INPUT_BG,
            border_color=INPUT_BORDER,
            bg_color=SCROLL_BG,
        )
        self.log_toolbar = RichTextToolbar(
            input_frame,
            target_textbox=self.txt_new_log,
            get_theme=lambda: self.appearance_mode,
            on_hint=self._set_status,
            compact=True,
            bg_color=SCROLL_BG,
        )
        self.log_toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 3))

        self.txt_new_log.grid(row=1, column=0, sticky="ew", pady=(0, 4))
        configure_rich_text_tags(self.txt_new_log._textbox, self.appearance_mode, fallback_px=12)
        self._bind_context_menu(self.txt_new_log)
        self.txt_new_log._textbox.bind("<Control-Return>", lambda _e: self._add_log_entry())
        self._detail_bg_widgets.append(self.txt_new_log)
        self._detail_border_widgets.append(self.txt_new_log)

        self.btn_add_log = ctk.CTkButton(
            input_frame,
            text="Записать в журнал (Ctrl+Enter)",
            image=get_ui_icon("send", "blue", 14),
            compound="left",
            height=30,
            corner_radius=8,
            border_width=1,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#d5e6fc", "#1e3a63"),
            hover_color=("#bdd7fb", "#284c80"),
            border_color=("#8cb4e8", "#3b82f6"),
            text_color=("#1e40af", "#dbeafe"),
            bg_color=SCROLL_BG,
            command=self._add_log_entry,
        )
        self.btn_add_log.grid(row=2, column=0, sticky="ew")
        attach_tooltip(
            self.btn_add_log,
            "Добавить запись в журнал хода работы (Ctrl+Enter)\nЗафиксировать событие с текущей датой и временем",
        )
        self._detail_bg_widgets.append(self.btn_add_log)

        self.lbl_logs_hint = ctk.CTkLabel(
            tab,
            text="",
            font=ctk.CTkFont(size=11),
            fg_color=SCROLL_BG,
            bg_color=SCROLL_BG,
            text_color=("#b45309", "#fbbf24"),
            wraplength=420,
            justify="left",
        )
        self.lbl_logs_hint.grid(row=2, column=0, sticky="ew", padx=4)
        self.lbl_logs_hint.grid_remove()
        self._detail_bg_widgets.append(self.lbl_logs_hint)

        self.scroll_logs = SmoothScrollableFrame(
            tab, corner_radius=8, fg_color=SCROLL_BG, bg_color=SCROLL_BG
        )
        self.scroll_logs.grid(row=3, column=0, sticky="nsew", padx=4, pady=(2, 2))
        self.scroll_logs.grid_columnconfigure(0, weight=1)

    def _build_status_bar(self) -> None:
        self.status_bar_frame = ctk.CTkFrame(self, height=30, corner_radius=0)
        self.status_bar_frame.grid(row=2, column=0, sticky="ew")
        self.status_bar_frame.grid_columnconfigure(0, weight=1)
        self.status_bar_frame.grid_columnconfigure(1, weight=0)

        top_line = ctk.CTkFrame(self.status_bar_frame, height=1, fg_color=DIVIDER_BG)
        top_line.grid(row=0, column=0, columnspan=2, sticky="ew")
        self._divider_frames.append(top_line)

        self.lbl_status_bar = ctk.CTkLabel(
            self.status_bar_frame,
            text=f"●  База данных: {self.db.db_path}",
            font=ctk.CTkFont(size=11),
            text_color=("#475569", "#8b98ae"),
            anchor="w",
        )
        self.lbl_status_bar.grid(row=1, column=0, sticky="ew", padx=(14, 8), pady=4)

        self.lbl_copyright = ctk.CTkLabel(
            self.status_bar_frame,
            text=f"Версия {APP_VERSION} (Справка)   •   © Разработчик: {DEVELOPER_COPYRIGHT}",
            font=ctk.CTkFont(size=11),
            text_color=("#475569", "#8b98ae"),
            anchor="e",
            cursor="hand2",
        )
        self.lbl_copyright.grid(row=1, column=1, sticky="e", padx=(8, 14), pady=4)
        self.lbl_copyright.bind("<Button-1>", lambda _e: self._open_user_guide())

    # -------------------------------------------------------------------------
    # Тема и стилизация ttk.Treeview и CTkScrollableFrame под CustomTkinter
    # -------------------------------------------------------------------------

    def _ensure_theme_synced(self) -> None:
        """Гарантирует, что CustomTkinter применил сохраненную тему после старта окна Windows."""
        try:
            current_ctk = (ctk.get_appearance_mode() or "").strip().lower()
        except Exception:
            current_ctk = ""
        if current_ctk != self.appearance_mode.lower():
            ctk.set_appearance_mode(self.appearance_mode)
        self._apply_theme_styles()
        if self.registry_view_mode == "cards":
            self._cards_dirty = True
            self._render_task_cards(keep_selection_id=self.current_task_id, keep_scroll=True)
        if self.current_task_id is not None:
            self._mark_secondary_tabs_dirty_and_refresh_active()

    def _get_palette(self) -> dict[str, str]:
        """Возвращает актуальную палитру цветов с учётом активной (в т.ч. праздничной) темы."""
        return get_effective_palette(self.active_theme_key)

    def _on_app_configure(self, event: tk.Event) -> None:
        if event.widget is not self:
            return
        ov = getattr(self, "festive_overlay", None)
        if ov is not None:
            ov.schedule_sync_geometry()

    def _on_app_unmap(self, event: tk.Event) -> None:
        if event.widget is not self:
            return
        try:
            is_min = self.wm_state() == "iconic"
        except tk.TclError:
            is_min = False
        if not is_min:
            return
        ov = getattr(self, "festive_overlay", None)
        if ov is not None:
            ov.pause()
        banner = getattr(self, "festive_banner", None)
        if banner is not None and banner.winfo_exists():
            banner.pause()

    def _on_app_map(self, event: tk.Event) -> None:
        if event.widget is not self:
            return
        try:
            is_min = self.wm_state() == "iconic"
        except tk.TclError:
            is_min = False
        if is_min:
            return
        ov = getattr(self, "festive_overlay", None)
        if ov is not None:
            ov.resume()
        banner = getattr(self, "festive_banner", None)
        if banner is not None and banner.winfo_exists():
            banner.resume()

    def _on_close(self) -> None:
        """Сохраняет текущую тему оформления и сбрасывает WAL-журнал перед закрытием окна."""
        dlg = getattr(self, "_active_sync_dialog", None)
        if dlg is not None and dlg.winfo_exists() and dlg._sync_in_progress:
            dlg._ensure_visible_for_messagebox()
            messagebox.showinfo(
                "Идет перенос данных",
                "Дождитесь завершения переноса или нажмите кнопку «Отмена» в окне переноса.",
                parent=dlg,
            )
            return
        ov = getattr(self, "festive_overlay", None)
        if ov is not None:
            ov.destroy_overlay()
        banner = getattr(self, "festive_banner", None)
        if banner is not None and banner.winfo_exists():
            banner.stop()
        try:
            self.db.set_setting("app_theme", self.active_theme_key)
            self.db.set_setting("appearance_mode", self.appearance_mode)
            self.db.set_setting("festive_animations_enabled", "1" if self.festive_animations_enabled else "0")
            self.db.set_setting("festive_particle_density", str(self.festive_particle_density))
            self.db.set_setting("festive_auto_suggest_enabled", "1" if self.festive_auto_suggest_enabled else "0")
            self.db.set_setting("registry_view_mode", self.registry_view_mode)
            self.db.set_setting("workspace_split_ratio", f"{self._split_ratio:.3f}")
            self.db.set_setting("card_meta_collapsed", "1" if self.card_meta_collapsed else "0")
        except Exception:
            pass
        self.destroy()

    def _refresh_theme_button(self) -> None:
        if not hasattr(self, "btn_theme") or not self.btn_theme.winfo_exists():
            return
        spec = get_theme_spec(self.active_theme_key)
        custom_btn = spec.get("btn_theme_colors")
        if custom_btn and len(custom_btn) == 4:
            self.btn_theme.configure(
                text="Темы",
                image=get_ui_icon(spec["icon_kind"], spec["icon_tone"], 15),
                fg_color=custom_btn[0],
                hover_color=custom_btn[1],
                border_color=custom_btn[2],
                text_color=custom_btn[3],
            )
        else:
            self.btn_theme.configure(
                text="Темы",
                image=get_ui_icon("palette", "amber", 15),
                fg_color=("#f8f0e2", "#2b2318"),
                hover_color=("#efe1c8", "#3b3021"),
                border_color=("#dcc39b", "#55442e"),
                text_color=("#78350f", "#fde68a"),
            )

    def _open_theme_selector(self) -> None:
        existing = getattr(self, "_theme_selector_dialog", None)
        if existing is not None and existing.winfo_exists():
            try:
                existing.deiconify()
                existing.lift()
                existing.focus_force()
            except tk.TclError:
                pass
            return
        self._theme_selector_dialog = ThemeSelectorDialog(self)

    def _defer_festive_tick(self, delay_ms: int = 160) -> None:
        ov = getattr(self, "festive_overlay", None)
        if ov is not None:
            ov.defer_tick(delay_ms)

    def _sync_festive_overlay_after_start(self) -> None:
        if not self.winfo_exists() or getattr(self, "_pin_locked", False):
            return
        ov = getattr(self, "festive_overlay", None)
        if ov is not None and ov.is_active:
            ov.sync_geometry(force=True)

    def _apply_festive_visuals(self) -> None:
        """Применяет или обновляет полноэкранный праздничный оверлей (или резервный баннер)."""
        if not self.winfo_exists():
            return
        palette = self._get_palette()
        spec = get_theme_spec(self.active_theme_key)
        is_light_theme = spec["base_mode"] == "Light"
        eff_key = spec.get("festive_effect")

        overlay_ok = False
        ov = getattr(self, "festive_overlay", None)
        if ov is not None:
            overlay_ok = ov.configure_effect(
                effect_key=eff_key,
                animated=self.festive_animations_enabled,
                is_light=is_light_theme,
                density=self.festive_particle_density,
            )

        if hasattr(self, "festive_banner") and self.festive_banner.winfo_exists():
            self.festive_banner.configure_effect(
                effect_key=None if overlay_ok else eff_key,
                bg_hex=palette["app_bg"],
                border_hex=palette["surface_border"],
                height=int(spec.get("festive_banner_height") or 38),
                animated=self.festive_animations_enabled,
                is_light=is_light_theme,
                density=self.festive_particle_density,
            )

    def _finalize_festive_overlay_after_theme_change(self) -> None:
        self._overlay_finalize_after_id = None
        if not self.winfo_exists() or getattr(self, "_pin_locked", False):
            return
        self._apply_festive_visuals()
        dlg = getattr(self, "_theme_selector_dialog", None)
        if dlg is not None and dlg.winfo_exists():
            try:
                dlg.lift()
            except tk.TclError:
                pass

    def _set_theme(self, theme_key: str, persist: bool = True) -> None:
        resolved = resolve_theme_key(theme_key)
        spec = get_theme_spec(resolved)
        prev_mode = self.appearance_mode
        self.active_theme_key = resolved
        self.appearance_mode = spec["base_mode"]
        self._defer_festive_tick(220)
        try:
            current_ctk = (ctk.get_appearance_mode() or "").strip().lower()
        except Exception:
            current_ctk = ""
        mode_changed = (self.appearance_mode != prev_mode) or (current_ctk != self.appearance_mode.lower())
        if mode_changed:
            # Скрываем оверлей ДО переключения Dark <-> Light в CustomTkinter (withdraw/deiconify заголовка Windows)
            ov = getattr(self, "festive_overlay", None)
            if ov is not None:
                ov.pause_for_mode_switch()
            ctk.set_appearance_mode(self.appearance_mode)
        if persist:
            try:
                self.db.set_setting("app_theme", self.active_theme_key)
                self.db.set_setting("appearance_mode", self.appearance_mode)
            except Exception as exc:
                messagebox.showerror(
                    "Ошибка сохранения темы",
                    f"Не удалось сохранить выбранную тему в базе данных:\n{exc}",
                )
        if (
            self._active_holiday_suggestion is not None
            and spec.get("holiday_group") == self._active_holiday_suggestion.get("group_id")
            and hasattr(self, "holiday_suggest_bar")
            and self.holiday_suggest_bar.winfo_exists()
        ):
            self.holiday_suggest_bar.pack_forget()
            self._active_holiday_suggestion = None
        self._refresh_theme_button()
        self._apply_theme_styles(defer_overlay=mode_changed)
        if mode_changed:
            if self._overlay_finalize_after_id is not None:
                try:
                    self.after_cancel(self._overlay_finalize_after_id)
                except tk.TclError:
                    pass
            self._overlay_finalize_after_id = self.after(95, self._finalize_festive_overlay_after_theme_change)
            self.after(260, self._sync_festive_overlay_after_start)
        self._cards_dirty = True
        if self.registry_view_mode == "cards":
            self._render_task_cards(keep_selection_id=self.current_task_id, keep_scroll=True)
        if self.current_task_id is not None:
            self._mark_secondary_tabs_dirty_and_refresh_active()
        self._set_status(f"Тема оформления сохранена: {spec['name']}")

    def _cycle_theme(self) -> None:
        keys = list(THEME_REGISTRY.keys())
        if not keys:
            return
        idx = keys.index(self.active_theme_key) if self.active_theme_key in keys else 0
        next_key = keys[(idx + 1) % len(keys)]
        self._set_theme(next_key, persist=True)

    def _toggle_theme(self) -> None:
        self._cycle_theme()

    def _set_festive_animations(self, enabled: bool) -> None:
        self.festive_animations_enabled = bool(enabled)
        try:
            self.db.set_setting("festive_animations_enabled", "1" if self.festive_animations_enabled else "0")
        except Exception:
            pass
        ov = getattr(self, "festive_overlay", None)
        if ov is not None:
            ov.set_animated(self.festive_animations_enabled)
        banner = getattr(self, "festive_banner", None)
        if banner is not None and banner.winfo_exists():
            banner.set_animated(self.festive_animations_enabled)
        state_lbl = "включена" if self.festive_animations_enabled else "отключена (статичный режим)"
        self._set_status(f"Анимация праздничных эффектов {state_lbl}.")

    def _set_festive_density(self, density: int) -> None:
        dens = clamp_festive_density(density)
        self.festive_particle_density = dens
        try:
            self.db.set_setting("festive_particle_density", str(dens))
        except Exception:
            pass
        ov = getattr(self, "festive_overlay", None)
        if ov is not None:
            ov.set_density(dens)
        banner = getattr(self, "festive_banner", None)
        if banner is not None and banner.winfo_exists():
            banner.set_density(dens)
        self._set_status(f"Плотность праздничных частиц установлена: {dens}%.")

    def _set_festive_auto_suggest(self, enabled: bool) -> None:
        self.festive_auto_suggest_enabled = bool(enabled)
        try:
            self.db.set_setting("festive_auto_suggest_enabled", "1" if self.festive_auto_suggest_enabled else "0")
        except Exception:
            pass
        if not self.festive_auto_suggest_enabled:
            if hasattr(self, "holiday_suggest_bar") and self.holiday_suggest_bar.winfo_exists():
                self.holiday_suggest_bar.pack_forget()
            self._active_holiday_suggestion = None
        else:
            self._maybe_show_holiday_suggestion()
        lbl = "включена" if self.festive_auto_suggest_enabled else "отключена"
        self._set_status(f"Автоподсказка праздничной темы по дате {lbl}.")

    def _maybe_show_holiday_suggestion(self) -> None:
        if not self.winfo_exists() or getattr(self, "_pin_locked", False):
            return
        if not self.festive_auto_suggest_enabled:
            return
        if not hasattr(self, "holiday_suggest_bar") or not self.holiday_suggest_bar.winfo_exists():
            return
        sug = detect_holiday_theme_for_date()
        if sug is None:
            self.holiday_suggest_bar.pack_forget()
            self._active_holiday_suggestion = None
            return
        cur_spec = get_theme_spec(self.active_theme_key)
        if cur_spec.get("holiday_group") == sug["group_id"]:
            self.holiday_suggest_bar.pack_forget()
            self._active_holiday_suggestion = None
            return
        dismissed = self.db.get_setting("festive_dismissed_holiday", "").strip()
        if dismissed == sug["dismiss_id"]:
            return
        self._active_holiday_suggestion = sug
        self._lbl_holiday_suggest.configure(
            text=f"  {sug['banner_text']}",
            image=get_ui_icon(sug["icon_kind"], sug["icon_tone"], 16),
        )
        if hasattr(self, "_header_card") and self._header_card.winfo_exists():
            self.holiday_suggest_bar.pack(side="top", fill="x", pady=(0, 6), before=self._header_card)
        else:
            self.holiday_suggest_bar.pack(side="top", fill="x", pady=(0, 6))

    def _accept_holiday_suggestion(self, mode: str) -> None:
        sug = self._active_holiday_suggestion
        if not sug:
            return
        target_key = sug["light_key"] if mode == "light" else sug["dark_key"]
        if hasattr(self, "holiday_suggest_bar") and self.holiday_suggest_bar.winfo_exists():
            self.holiday_suggest_bar.pack_forget()
        self._active_holiday_suggestion = None
        self._set_theme(target_key, persist=True)

    def _dismiss_holiday_suggestion(self) -> None:
        sug = self._active_holiday_suggestion
        if sug:
            try:
                self.db.set_setting("festive_dismissed_holiday", sug["dismiss_id"])
            except Exception:
                pass
        if hasattr(self, "holiday_suggest_bar") and self.holiday_suggest_bar.winfo_exists():
            self.holiday_suggest_bar.pack_forget()
        self._active_holiday_suggestion = None

    def _resolve_task_card_index(self, task_id: int) -> int:
        """Возвращает индекс карточки задачи в текущем отображаемом реестре (или стабильный фолбэк по ID)."""
        info = self._task_card_widgets.get(task_id)
        if info is not None and "card_index" in info:
            return int(info["card_index"])
        for idx, t in enumerate(self.displayed_tasks):
            if int(t["id"]) == int(task_id):
                return idx
        return max(0, int(task_id) - 1)

    def _sync_detail_panel_palette(
        self,
        task: Optional[dict[str, Any]] = None,
        card_index: Optional[int] = None,
    ) -> None:
        """
        Синхронизирует пастельное оформление правой панели (фон вкладок, границы полей,
        верхнюю акцентную полосу и бейдж #ID) с цветовой палитрой выбранной карточки в реестре.
        """
        if not hasattr(self, "tabview") or not self.tabview.winfo_exists():
            return
        palette = self._get_palette()
        is_dark = self.appearance_mode == "Dark"

        if task is None and self.current_task_id is not None and not self.is_creating_new:
            task = self._displayed_tasks_by_id.get(self.current_task_id)
            if task is None:
                task = self.db.get_task_by_id(self.current_task_id)

        if task is not None:
            idx = card_index if card_index is not None else self._resolve_task_card_index(int(task["id"]))
            c = self._get_task_card_palette(task, is_selected=False, card_index=idx)
            detail_bg = c["bg"]
            detail_border = c["border"]
            detail_strip = c["strip"]
            pill_text = f" #{task['id']} "
            pill_bg, pill_fg = ("#1e3a63", "#bfdbfe") if is_dark else ("#cfe2ff", "#1e40af")
        else:
            # Режим «Новая задача» — спокойная мятно-шалфейная пастель в тон кнопке «+ Новая задача»
            detail_bg = "#152621" if is_dark else "#ebf5f0"
            detail_border = "#2c5043" if is_dark else "#a3d1bc"
            detail_strip = "#34a86e" if is_dark else "#1e824c"
            next_id = self.entry_task_id.get().strip() if hasattr(self, "entry_task_id") else ""
            pill_text = f" #{next_id} " if next_id else " НОВАЯ "
            pill_bg, pill_fg = ("#155730", "#bbf7d0") if is_dark else ("#ccf4da", "#166534")

        self._active_detail_bg = detail_bg
        self._active_detail_border = detail_border
        self._active_detail_strip = detail_strip

        if hasattr(self, "right_frame") and self.right_frame.winfo_exists():
            self.right_frame.configure(
                fg_color=palette["surface_bg"],
                border_color=detail_border,
            )
        if hasattr(self, "right_accent_bar") and self.right_accent_bar.winfo_exists():
            self.right_accent_bar.configure(
                fg_color=detail_strip,
                bg_color=palette["surface_bg"],
            )
        if hasattr(self, "lbl_detail_id_pill") and self.lbl_detail_id_pill.winfo_exists():
            self.lbl_detail_id_pill.configure(
                text=pill_text,
                fg_color=pill_bg,
                text_color=pill_fg,
                bg_color=palette["surface_bg"],
            )

        self.tabview.apply_theme(
            theme_mode=self.appearance_mode,
            content_bg=detail_bg,
            border_color=detail_border,
            surface_bg=palette["surface_bg"],
        )

        for sf in (self.scroll_subtasks, self.scroll_docs, self.scroll_logs):
            if sf.winfo_exists():
                sf.configure(fg_color=detail_bg, bg_color=detail_bg)
                if hasattr(sf, "_parent_canvas"):
                    sf._parent_canvas.configure(bg=detail_bg)

        for lbl in self._card_labels:
            if lbl.winfo_exists():
                lbl.configure(fg_color=detail_bg, bg_color=detail_bg, text_color=palette["label_fg"])
        for frame in self._card_row_frames:
            if frame.winfo_exists():
                frame.configure(fg_color=detail_bg, bg_color=detail_bg)
        for widget in self._card_bg_widgets:
            if widget.winfo_exists():
                widget.configure(bg_color=detail_bg)

        for frame in self._detail_bg_frames:
            if frame.winfo_exists():
                frame.configure(fg_color=detail_bg, bg_color=detail_bg)
        for lbl in self._detail_bg_labels:
            if lbl.winfo_exists():
                lbl.configure(fg_color=detail_bg, bg_color=detail_bg, text_color=palette["label_fg"])
        for lbl in self._detail_bg_muted_labels:
            if lbl.winfo_exists():
                lbl.configure(fg_color=detail_bg, bg_color=detail_bg, text_color=palette["muted_text"])
        for widget in self._detail_bg_widgets:
            if widget.winfo_exists():
                if isinstance(widget, ctk.CTkLabel):
                    widget.configure(fg_color=detail_bg, bg_color=detail_bg)
                else:
                    widget.configure(bg_color=detail_bg)
        for bw in self._detail_border_widgets:
            if bw.winfo_exists():
                bw.configure(border_color=detail_border)

        if hasattr(self, "desc_toolbar") and self.desc_toolbar.winfo_exists():
            self.desc_toolbar.set_surface_bg(detail_bg)
        if hasattr(self, "log_toolbar") and self.log_toolbar.winfo_exists():
            self.log_toolbar.set_surface_bg(detail_bg)
        if hasattr(self, "card_collapsed_bar") and self.card_collapsed_bar.winfo_exists():
            self.card_collapsed_bar.configure(
                bg_color=detail_bg,
                border_color=detail_border,
            )

    def _apply_theme_styles(self, defer_overlay: bool = False) -> None:
        palette = self._get_palette()
        scroll_bg = palette["scroll_bg"]

        self.configure(fg_color=palette["app_bg"])

        if hasattr(self, "workspace_paned") and self.workspace_paned.winfo_exists():
            self.workspace_paned.configure(bg=palette["app_bg"])
        for ph in ("_left_pane_holder", "_right_pane_holder"):
            holder = getattr(self, ph, None)
            if holder is not None and holder.winfo_exists():
                holder.configure(fg_color=palette["app_bg"])

        for surf in self._surface_frames:
            if surf.winfo_exists():
                surf.configure(
                    fg_color=palette["surface_bg"],
                    border_color=palette["surface_border"],
                )

        if hasattr(self, "_fallback_emblem_lbl") and self._fallback_emblem_lbl.winfo_exists():
            self._fallback_emblem_lbl.configure(bg=palette["surface_bg"])

        spec = get_theme_spec(self.active_theme_key)
        is_light_theme = spec["base_mode"] == "Light"
        self._refresh_theme_button()

        if not defer_overlay:
            self._apply_festive_visuals()

        if hasattr(self, "_header_accent_strip") and self._header_accent_strip.winfo_exists():
            h_acc = spec.get("header_accent")
            if h_acc:
                self._header_accent_strip.configure(fg_color=h_acc)
                if hasattr(self, "_action_bar") and self._action_bar.winfo_exists():
                    self._header_accent_strip.pack(
                        side="top", fill="x", padx=10, pady=(4, 0), before=self._action_bar
                    )
                else:
                    self._header_accent_strip.pack(side="top", fill="x", padx=10, pady=(4, 0))
            else:
                self._header_accent_strip.pack_forget()

        if hasattr(self, "holiday_suggest_bar") and self.holiday_suggest_bar.winfo_exists():
            self.holiday_suggest_bar.configure(
                fg_color=palette["card_active_bg"],
                border_color=palette["card_active_border"],
            )
            if hasattr(self, "_lbl_holiday_suggest") and self._lbl_holiday_suggest.winfo_exists():
                self._lbl_holiday_suggest.configure(text_color=palette["label_fg"])

        if hasattr(self, "_ver_pill_frame") and self._ver_pill_frame.winfo_exists():
            ver_suffix = str(spec.get("version_suffix") or "")
            self._ver_pill_lbl.configure(text=f"v{APP_VERSION}{ver_suffix}")
            pill_c = spec.get("pill_colors")
            if pill_c and len(pill_c) == 3:
                self._ver_pill_frame.configure(fg_color=pill_c[0], border_color=pill_c[1])
                self._ver_pill_lbl.configure(text_color=pill_c[2])
            elif is_light_theme:
                self._ver_pill_frame.configure(fg_color="#dbeafe", border_color="#60a5fa")
                self._ver_pill_lbl.configure(text_color="#1d4ed8")
            else:
                self._ver_pill_frame.configure(fg_color="#1e3a5f", border_color="#3b82f6")
                self._ver_pill_lbl.configure(text_color="#93c5fd")

        for div in self._divider_frames:
            if div.winfo_exists():
                div.configure(fg_color=palette["divider_bg"])

        if hasattr(self, "status_bar_frame") and self.status_bar_frame.winfo_exists():
            self.status_bar_frame.configure(fg_color=palette["status_bg"])

        for wrap in self._option_menu_wrappers:
            if wrap.winfo_exists():
                wrap.configure(
                    fg_color=palette["opt_fg"],
                    border_color=palette["opt_border"],
                )

        for opt in self._tonal_option_menus:
            if opt.winfo_exists():
                opt.configure(
                    fg_color=palette["opt_fg"],
                    button_color=palette["opt_btn"],
                    button_hover_color=palette["opt_btn_hover"],
                    text_color=palette["opt_text"],
                    dropdown_fg_color=palette["opt_dropdown_fg"],
                    dropdown_hover_color=palette["opt_dropdown_hover"],
                    dropdown_text_color=palette["opt_dropdown_text"],
                )

        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        try:
            _line_px = int(tkfont.Font(family="Segoe UI", size=10).metrics("linespace"))
        except Exception:
            _line_px = 19
        _multiline_row_h = max(60, min(84, _line_px * 3 + 12))

        self.style.configure(
            "Legal.Treeview",
            background=palette["tree_bg"],
            foreground=palette["tree_fg"],
            fieldbackground=palette["tree_field_bg"],
            borderwidth=0,
            rowheight=_multiline_row_h,
            font=("Segoe UI", 10),
        )
        self.style.map(
            "Legal.Treeview",
            background=[("selected", palette["tree_sel_bg"])],
            foreground=[("selected", palette["tree_sel_fg"])],
        )
        self.style.configure(
            "Legal.Treeview.Heading",
            background=palette["tree_head_bg"],
            foreground=palette["tree_head_fg"],
            relief="flat",
            borderwidth=0,
            padding=(8, 9),
            font=("Segoe UI", 10, "bold"),
        )
        self.style.map(
            "Legal.Treeview.Heading",
            background=[("active", palette["tree_head_active"])],
        )

        self.tree.tag_configure("overdue", background=palette["row_overdue_bg"], foreground=palette["row_overdue_fg"])
        self.tree.tag_configure("burning", background=palette["row_burning_bg"], foreground=palette["row_burning_fg"])
        self.tree.tag_configure("completed", background=palette["row_done_bg"], foreground=palette["row_done_fg"])
        self.tree.tag_configure("normal_even", background=palette["tree_bg"], foreground=palette["tree_fg"])
        self.tree.tag_configure("normal_odd", background=palette["row_alt_bg"], foreground=palette["tree_fg"])

        for key, card in self.dashboard_cards.items():
            card.set_active(
                key == self.active_dashboard_filter,
                palette,
                theme_mode=self.appearance_mode,
            )

        # Обновление раздельных кнопок-переключателей («Активные/Выполненные», «Карточки/Таблица»)
        for seg_attr in ("seg_view_mode", "seg_registry_view"):
            seg_w = getattr(self, seg_attr, None)
            if seg_w is not None and seg_w.winfo_exists():
                seg_w.apply_theme(self.appearance_mode, surface_bg=palette["surface_bg"])

        self._apply_focus_button_style()
        self._update_date_preset_styles()

        if hasattr(self, "scroll_task_cards") and self.scroll_task_cards.winfo_exists():
            self.scroll_task_cards.configure(
                fg_color=scroll_bg,
                bg_color=palette["surface_bg"],
            )
            if hasattr(self.scroll_task_cards, "_parent_frame"):
                self.scroll_task_cards._parent_frame.configure(
                    border_color=palette["surface_border"]
                )
            if hasattr(self.scroll_task_cards, "_parent_canvas"):
                self.scroll_task_cards._parent_canvas.configure(bg=scroll_bg)
            if self._link_rail_canvas is not None and self._link_rail_canvas.winfo_exists():
                self._link_rail_canvas.configure(bg=scroll_bg)
                self._schedule_link_rail_redraw(delay_ms=30)

        self._sync_detail_panel_palette()

        self._refresh_card_textbox_placeholders()
        self._refresh_card_collapsed_summary()
        self._refresh_subtask_input_colors()
        if hasattr(self, "txt_description"):
            configure_rich_text_tags(
                self.txt_description._textbox, self.appearance_mode, fallback_px=13
            )
        if hasattr(self, "txt_new_log"):
            configure_rich_text_tags(
                self.txt_new_log._textbox, self.appearance_mode, fallback_px=12
            )

        self.context_menu.configure(
            bg=palette["menu_bg"],
            fg=palette["menu_fg"],
            activebackground=palette["menu_active_bg"],
            activeforeground=palette["menu_active_fg"],
        )

    # -------------------------------------------------------------------------
    # Обновление дашборда, фильтрация и сортировка таблицы
    # -------------------------------------------------------------------------

    def _refresh_all(
        self,
        keep_selection_id: Optional[int] = None,
        keep_scroll: bool = True,
    ) -> None:
        self._refresh_dashboard_stats()
        self._refresh_task_list(keep_selection_id=keep_selection_id, keep_scroll=keep_scroll)

    def _refresh_dashboard_stats(self) -> None:
        stats = self.db.get_dashboard_stats()
        for key in ("active", "burning", "overdue", "procedural", "approval", "completed"):
            if key in self.dashboard_cards:
                self.dashboard_cards[key].set_count(stats.get(key, 0))
        self._refresh_briefing_badge()
        self._refresh_trash_badge()

    def _apply_focus_button_style(self) -> None:
        if not hasattr(self, "btn_focus_mode") or not self.btn_focus_mode.winfo_exists():
            return
        if self.focus_mode:
            self.btn_focus_mode.configure(
                text="Концентрация",
                image=self._focus_icons.get("active"),
                fg_color=("#d97706", "#b45309"),
                hover_color=("#b45309", "#d97706"),
                border_color=("#b45309", "#fbbf24"),
                text_color="#ffffff",
            )
        else:
            self.btn_focus_mode.configure(
                text="Концентрация",
                image=self._focus_icons.get("inactive"),
                fg_color=("#fbf3e4", "#2a2216"),
                hover_color=("#f5e5c7", "#382c1c"),
                border_color=("#e0c495", "#54422a"),
                text_color=("#92400e", "#fbbf24"),
            )

    def _toggle_focus_mode(self) -> None:
        if not self.focus_mode:
            self._pre_focus_state = {
                "view_mode": self.task_view_mode,
                "status": self.var_filter_status.get(),
                "dashboard_filter": self.active_dashboard_filter,
            }
            self.focus_mode = True
            self.task_view_mode = "Активные"
            self.seg_view_mode.set("Активные")
            self.var_filter_status.set(STATUS_IN_PROGRESS)
            if self.active_dashboard_filter in ("completed", "approval"):
                self.active_dashboard_filter = "all"
            self._set_status("Режим концентрации включён: показаны только задачи со статусом «В работе».")
        else:
            self.focus_mode = False
            prev = self._pre_focus_state or {}
            self._pre_focus_state = None
            prev_status = prev.get("status", "Все")
            if prev_status == STATUS_IN_PROGRESS:
                prev_status = "Все"
            self.var_filter_status.set(prev_status)
            prev_view = prev.get("view_mode", "Активные")
            self.task_view_mode = prev_view
            self.seg_view_mode.set(prev_view)
            prev_dash = prev.get("dashboard_filter", "all")
            if prev_view == "Выполненные":
                prev_dash = "completed"
            self.active_dashboard_filter = prev_dash
            self._set_status("Режим концентрации выключен.")

        self._apply_focus_button_style()
        palette = self._get_palette()
        for key, card in self.dashboard_cards.items():
            card.set_active(
                key == self.active_dashboard_filter,
                palette,
                theme_mode=self.appearance_mode,
            )
        self._refresh_task_list(keep_selection_id=self.current_task_id)

    def _on_status_filter_changed(self, chosen_status: str) -> None:
        if self.focus_mode and chosen_status != STATUS_IN_PROGRESS:
            self.focus_mode = False
            self._pre_focus_state = None
            self._apply_focus_button_style()
        self._refresh_task_list(keep_selection_id=self.current_task_id)

    def _on_view_mode_changed(self, value: str) -> None:
        self.task_view_mode = value
        if value == "Выполненные":
            self.active_dashboard_filter = "completed"
            if self.focus_mode:
                self.focus_mode = False
                self._pre_focus_state = None
                if self.var_filter_status.get() == STATUS_IN_PROGRESS:
                    self.var_filter_status.set("Все")
                self._apply_focus_button_style()
        elif self.active_dashboard_filter == "completed":
            self.active_dashboard_filter = "all"

        palette = self._get_palette()
        for key, card in self.dashboard_cards.items():
            card.set_active(
                key == self.active_dashboard_filter,
                palette,
                theme_mode=self.appearance_mode,
            )
        self._refresh_task_list(keep_selection_id=self.current_task_id)

    def _on_dashboard_card_click(self, filter_key: str) -> None:
        if self.active_dashboard_filter == filter_key:
            self.active_dashboard_filter = "all"
            if filter_key == "completed":
                self.task_view_mode = "Активные"
                self.seg_view_mode.set("Активные")
        else:
            self.active_dashboard_filter = filter_key
            if filter_key == "completed":
                self.task_view_mode = "Выполненные"
                self.seg_view_mode.set("Выполненные")
            elif self.task_view_mode == "Выполненные":
                self.task_view_mode = "Активные"
                self.seg_view_mode.set("Активные")

            if self.focus_mode and filter_key in ("completed", "approval"):
                self.focus_mode = False
                self._pre_focus_state = None
                if self.var_filter_status.get() == STATUS_IN_PROGRESS:
                    self.var_filter_status.set("Все")
                self._apply_focus_button_style()

        palette = self._get_palette()
        for key, card in self.dashboard_cards.items():
            card.set_active(
                key == self.active_dashboard_filter,
                palette,
                theme_mode=self.appearance_mode,
            )

        self._refresh_task_list(keep_selection_id=self.current_task_id)

    def _sync_search_clear_btn(self) -> None:
        if not (hasattr(self, "btn_clear_search") and self.btn_clear_search.winfo_exists()):
            return
        if self.var_search.get():
            self.btn_clear_search.configure(
                state="normal",
                text_color=("#b91c1c", "#fda4af"),
                border_color=("#e6a8b5", "#7f293b"),
            )
        else:
            self.btn_clear_search.configure(
                state="disabled",
                text_color=("#64748b", "#94a3b8"),
                border_color=("#b2c3d9", "#2f3f59"),
            )

    def _clear_search_silently(self) -> None:
        if self._search_after_id is not None:
            try:
                self.after_cancel(self._search_after_id)
            except tk.TclError:
                pass
            self._search_after_id = None
        self._suppress_search_trace = True
        try:
            self.var_search.set("")
        finally:
            self._suppress_search_trace = False
        self._sync_search_clear_btn()

    def _clear_search_query(self) -> None:
        had_text = bool(self.var_search.get())
        self._clear_search_silently()
        if had_text:
            self._refresh_task_list(keep_selection_id=self.current_task_id)
        if hasattr(self, "entry_search") and self.entry_search.winfo_exists():
            self.entry_search.focus_set()

    def _on_search_changed(self, *_args: Any) -> None:
        self._sync_search_clear_btn()
        if self._suppress_search_trace:
            return
        if self._search_after_id is not None:
            try:
                self.after_cancel(self._search_after_id)
            except tk.TclError:
                pass
        self._search_after_id = self.after(160, lambda: self._refresh_task_list(keep_selection_id=self.current_task_id))

    def _set_created_from_date(self, value: str) -> None:
        self.var_created_from.set(value)

    def _set_created_to_date(self, value: str) -> None:
        self.var_created_to.set(value)

    def _pick_created_from_date(self) -> None:
        DatePickerDialog(
            parent=self,
            initial_date_str=self.var_created_from.get(),
            on_select=self._set_created_from_date,
        )

    def _pick_created_to_date(self) -> None:
        DatePickerDialog(
            parent=self,
            initial_date_str=self.var_created_to.get(),
            on_select=self._set_created_to_date,
        )

    def _update_date_preset_styles(self) -> None:
        if not self._date_preset_buttons:
            return
        for preset_key, btn in self._date_preset_buttons.items():
            if not btn.winfo_exists():
                continue
            is_active = self.active_date_preset == preset_key
            if is_active:
                btn.configure(
                    fg_color=("#cfe2ff", "#1e3a63"),
                    hover_color=("#bdd7fb", "#284c80"),
                    border_color=("#7ca8e6", "#60a5fa"),
                    text_color=("#1e40af", "#dbeafe"),
                )
            else:
                btn.configure(
                    fg_color=("#ffffff", "#172132"),
                    hover_color=("#e8f1fc", "#23324a"),
                    border_color=("#b2c3d9", "#2f3f59"),
                    text_color=("#334155", "#cbd5e1"),
                )

    def _apply_created_months_preset(
        self,
        months: Optional[int],
        refresh: bool = True,
    ) -> None:
        self.active_date_preset = months
        self._suppress_date_trace = True
        try:
            if months is None:
                self.var_created_from.set("")
                self.var_created_to.set("")
            else:
                today = date.today()
                start_day = _subtract_months(today, months)
                self.var_created_from.set(start_day.strftime(DATE_FORMAT_RU))
                self.var_created_to.set(today.strftime(DATE_FORMAT_RU))
        finally:
            self._suppress_date_trace = False

        self._update_date_preset_styles()
        if refresh:
            if self._search_after_id is not None:
                self.after_cancel(self._search_after_id)
                self._search_after_id = None
            self._refresh_task_list(keep_selection_id=self.current_task_id)

    def _on_created_date_filter_changed(self, *_args: Any) -> None:
        if self._suppress_date_trace:
            return
        raw_from = self.var_created_from.get().strip()
        raw_to = self.var_created_to.get().strip()
        self.active_date_preset = None if (not raw_from and not raw_to) else -1
        self._update_date_preset_styles()
        if self._search_after_id is not None:
            self.after_cancel(self._search_after_id)
        self._search_after_id = self.after(
            180, lambda: self._refresh_task_list(keep_selection_id=self.current_task_id)
        )

    def _parse_created_date_filters(self) -> tuple[str, str]:
        """
        Разбирает независимые поля фильтра дат создания «с» и «по».
        Неполный ввод при наборе игнорируется до ввода 10 символов; некорректная дата подсвечивается подсказкой.
        """
        raw_from = self.var_created_from.get().strip() if hasattr(self, "var_created_from") else ""
        raw_to = self.var_created_to.get().strip() if hasattr(self, "var_created_to") else ""

        valid_from = ""
        valid_to = ""
        warnings: list[str] = []

        if raw_from:
            if len(raw_from) >= 10:
                try:
                    valid_from = parse_date_to_iso(raw_from)
                except ValueError:
                    warnings.append("Неверная дата «с» (ДД.ММ.ГГГГ)")
        if raw_to:
            if len(raw_to) >= 10:
                try:
                    valid_to = parse_date_to_iso(raw_to)
                except ValueError:
                    warnings.append("Неверная дата «по» (ДД.ММ.ГГГГ)")

        if valid_from and valid_to and valid_from > valid_to:
            warnings.append("Дата «с» позже даты «по»")

        if hasattr(self, "lbl_date_filter_hint"):
            self.lbl_date_filter_hint.configure(text="; ".join(warnings))

        return valid_from, valid_to

    def _reset_filters(self) -> None:
        self.focus_mode = False
        self._pre_focus_state = None
        self._clear_search_silently()
        self.var_filter_cat.set("Все")
        self.var_filter_status.set("Все")
        self.var_filter_prio.set("Все")
        self.task_view_mode = "Активные"
        self.seg_view_mode.set("Активные")
        self._apply_created_months_preset(None, refresh=False)
        self.active_dashboard_filter = "all"
        self._apply_focus_button_style()

        palette = self._get_palette()
        for card in self.dashboard_cards.values():
            card.set_active(False, palette, theme_mode=self.appearance_mode)

        self._refresh_task_list(keep_selection_id=self.current_task_id)
        self._set_status("Фильтры сброшены.")

    def _apply_registry_view_visibility(self) -> None:
        """Переключает видимость между режимами «Карточки» и «Таблица»."""
        if self._tree_tooltip is not None:
            self._tree_tooltip.hide()
        if self.registry_view_mode == "table":
            self.cards_sort_bar.grid_remove()
            self.cards_container.grid_remove()
            self.tree_box.grid()
        else:
            self.tree_box.grid_remove()
            self.cards_sort_bar.grid()
            self.cards_container.grid()

    def _on_registry_view_changed(self, value: str) -> None:
        self._defer_festive_tick(220)
        new_mode = "table" if value == "Таблица" else "cards"
        if new_mode == self.registry_view_mode:
            return
        self.registry_view_mode = new_mode
        try:
            self.db.set_setting("registry_view_mode", self.registry_view_mode)
        except Exception:
            pass
        self._apply_registry_view_visibility()
        if self.registry_view_mode == "cards":
            if self._cards_dirty:
                self._render_task_cards(keep_selection_id=self.current_task_id, keep_scroll=False)
            elif self.current_task_id is not None:
                self._highlight_selected_task_card(self.current_task_id, scroll_into_view=True)
            self._schedule_task_cards_wrap_update()
            self._set_status("Режим реестра: Карточки.")
        else:
            if self._table_dirty:
                self._populate_tree_widget(keep_selection_id=self.current_task_id)
            elif self.current_task_id is not None:
                self._select_tree_row_by_id(self.current_task_id)
            self._schedule_tree_adaptive_resize()
            self._set_status("Режим реестра: Таблица (многострочная).")

    def _sync_sort_controls_ui(self) -> None:
        if hasattr(self, "var_card_sort") and hasattr(self, "_card_sort_col_to_label"):
            lbl = self._card_sort_col_to_label.get(self.sort_column, "Последнее изменение")
            if self.var_card_sort.get() != lbl:
                self.var_card_sort.set(lbl)
        if hasattr(self, "btn_card_sort_dir") and self.btn_card_sort_dir.winfo_exists():
            if self.sort_column in ("updated_at", "created_at"):
                dir_txt = "▼ Сначала свежие" if self.sort_reverse else "▲ Сначала старые"
            else:
                dir_txt = "▼ По убыванию" if self.sort_reverse else "▲ По возрастанию"
            self.btn_card_sort_dir.configure(text=dir_txt)

    def _on_card_sort_field_changed(self, chosen_label: str) -> None:
        col_id = self._card_sort_label_to_col.get(chosen_label, "updated_at")
        if col_id != self.sort_column:
            self.sort_column = col_id
            self.sort_reverse = col_id in ("updated_at", "created_at", "priority")
        self._render_tree_rows(keep_selection_id=self.current_task_id, keep_scroll=False)

    def _toggle_card_sort_direction(self) -> None:
        self.sort_reverse = not self.sort_reverse
        self._render_tree_rows(keep_selection_id=self.current_task_id, keep_scroll=False)

    def _on_column_sort(self, col_id: str) -> None:
        if self.sort_column == col_id:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = col_id
            self.sort_reverse = col_id in ("updated_at", "created_at", "priority")
        self._render_tree_rows(keep_selection_id=self.current_task_id, keep_scroll=False)

    def _sort_tasks_in_place(self, tasks: list[dict[str, Any]]) -> None:
        col = self.sort_column
        rev = self.sort_reverse
        prio_order_map: dict[str, int] = {}
        if col == "priority":
            for _idx, _pnm in enumerate(self.db.get_directory_names("priority"), start=1):
                prio_order_map[_pnm] = _idx

        def sort_key(item: dict[str, Any]) -> Any:
            if col == "updated_at":
                return (
                    item.get("updated_at_sort") or item.get("created_at_sort") or "",
                    int(item["id"]),
                )
            if col == "id":
                return int(item["id"])
            if col == "created_at":
                return (item.get("created_at_sort") or "", int(item["id"]))
            if col == "priority":
                p_name = item["priority"]
                p_weight = prio_order_map.get(p_name, PRIORITY_WEIGHTS.get(p_name, 0))
                return (
                    p_weight,
                    item.get("updated_at_sort") or "",
                )
            if col == "deadline":
                iso = item.get("deadline") or ""
                if not iso:
                    return (1, "9999-99-99") if not rev else (0, "")
                return (0, iso) if not rev else (1, iso)
            if col == "subtasks":
                total = item.get("subtasks_total", 0)
                done = item.get("subtasks_done", 0)
                ratio = (done / total) if total > 0 else -1.0
                return (ratio, total)
            return str(item.get(col, "")).casefold()

        pinned_list = [t for t in tasks if t.get("is_pinned")]
        normal_list = [t for t in tasks if not t.get("is_pinned")]
        pinned_list.sort(key=sort_key, reverse=rev)
        normal_list.sort(key=sort_key, reverse=rev)
        tasks[:] = pinned_list + normal_list

    def _update_column_headings(self) -> None:
        for col_id, col_label, _w, anchor in self.TREE_COLUMNS:
            suffix = ""
            if col_id == self.sort_column:
                suffix = " ▼" if self.sort_reverse else " ▲"
            self.tree.heading(col_id, text=f"{col_label}{suffix}", anchor=anchor)

    def _schedule_tree_adaptive_resize(self, _event: Optional[tk.Event] = None) -> None:
        if self._tree_resize_after_id is not None:
            try:
                self.after_cancel(self._tree_resize_after_id)
            except tk.TclError:
                pass
        self._tree_resize_after_id = self.after(90, self._apply_tree_adaptive_columns)

    def _apply_tree_adaptive_columns(self) -> None:
        self._tree_resize_after_id = None
        if not hasattr(self, "tree") or not self.tree.winfo_exists():
            return
        if self.registry_view_mode != "table":
            return
        try:
            avail_w = int(self.tree.winfo_width())
        except tk.TclError:
            return
        if avail_w < 300 or abs(avail_w - self._last_tree_width) < 12:
            return
        self._last_tree_width = avail_w

        fixed_widths = {"id": 44, "updated_at": 108, "created_at": 84, "deadline": 98, "subtasks": 56}
        fixed_total = sum(fixed_widths.values())
        flex_avail = max(560, avail_w - fixed_total - 6)
        flex_specs = (
            ("priority", 0.14, 108),
            ("category", 0.17, 126),
            ("title", 0.34, 210),
            ("entity_ref", 0.22, 150),
            ("status", 0.13, 100),
        )

        new_widths = dict(fixed_widths)
        for cid, weight, min_w in flex_specs:
            new_widths[cid] = max(min_w, int(round(flex_avail * weight)))

        changed = False
        for cid, w in new_widths.items():
            if abs(self._tree_col_widths.get(cid, 0) - w) >= 6:
                changed = True
            self._tree_col_widths[cid] = w
            try:
                self.tree.column(cid, width=w)
            except tk.TclError:
                pass

        if changed and self.displayed_tasks:
            self._populate_tree_widget(keep_selection_id=self.current_task_id)

    def _refresh_task_list(
        self,
        keep_selection_id: Optional[int] = None,
        keep_scroll: bool = True,
    ) -> None:
        created_from_iso, created_to_iso = self._parse_created_date_filters()
        in_completed_view = (self.task_view_mode == "Выполненные") and (not self.focus_mode)
        effective_status = STATUS_IN_PROGRESS if self.focus_mode else self.var_filter_status.get()
        dashboard_filter = "completed" if in_completed_view else self.active_dashboard_filter
        self._reload_task_links_cache()
        self.displayed_tasks = self.db.get_tasks(
            search_query=self.var_search.get(),
            category=self.var_filter_cat.get(),
            status=effective_status,
            priority=self.var_filter_prio.get(),
            hide_completed=not in_completed_view,
            dashboard_filter=dashboard_filter,
            created_from=created_from_iso,
            created_to=created_to_iso,
        )
        for _t in self.displayed_tasks:
            _t["linked_ids"] = list(self._task_links_map.get(int(_t["id"]), ()))
        self._render_tree_rows(keep_selection_id=keep_selection_id, keep_scroll=keep_scroll)

    def _update_registry_header_labels(self) -> None:
        slice_names = {
            "all": "",
            "active": "Срез: Все в работе",
            "burning": "Срез: Горит (<= 3 дн.)",
            "overdue": "Срез: Просрочено",
            "procedural": "Срез: Процессуальный срок",
            "approval": "Срез: На согласовании",
            "completed": "Срез: Выполнено",
        }
        if self.focus_mode:
            self.lbl_table_header.configure(
                text=f"Концентрация — В работе ({len(self.displayed_tasks)})"
            )
            extra_slice = slice_names.get(self.active_dashboard_filter, "")
            focus_badge = "Режим концентрации: «В работе»"
            if extra_slice:
                focus_badge += f" • {extra_slice}"
            self.lbl_active_slice.configure(
                text=focus_badge,
                text_color=("#d97706", "#fbbf24"),
            )
        elif self.task_view_mode == "Выполненные":
            self.lbl_table_header.configure(text=f"Выполненные ({len(self.displayed_tasks)})")
            self.lbl_active_slice.configure(
                text="Раздел: Выполненные",
                text_color=("#15803d", "#4ade80"),
            )
        else:
            self.lbl_table_header.configure(text=f"Реестр задач ({len(self.displayed_tasks)})")
            self.lbl_active_slice.configure(
                text=slice_names.get(self.active_dashboard_filter, ""),
                text_color=("#2563eb", "#60a5fa"),
            )

    def _populate_tree_widget(self, keep_selection_id: Optional[int] = None) -> None:
        """Заполняет многострочный ttk.Treeview с автопереносом длинных значений под ширины колонок."""
        self._update_column_headings()
        w_map = self._tree_col_widths

        self._suppress_tree_select = True
        try:
            self.tree.delete(*self.tree.get_children())

            for idx, task in enumerate(self.displayed_tasks):
                if task["is_completed"]:
                    row_tag = "completed"
                elif task["is_overdue"]:
                    row_tag = "overdue"
                elif task["is_burning"]:
                    row_tag = "burning"
                else:
                    row_tag = "normal_even" if idx % 2 == 0 else "normal_odd"

                deadline_display = task.get("deadline_ru") or "—"
                if task["is_overdue"] and task["days_left"] is not None:
                    deadline_display = f"{deadline_display}\n({task['days_left']} дн.)"
                elif task["is_burning"] and task["days_left"] is not None:
                    if task["days_left"] == 0:
                        deadline_display = f"{deadline_display}\n(сегодня)"
                    else:
                        deadline_display = f"{deadline_display}\n(+{task['days_left']} дн.)"

                prio_text = (
                    "Критический\n(Проц. срок)"
                    if task["priority"] == PRIORITY_PROCEDURAL
                    else wrap_tree_cell_text(task["priority"], w_map.get("priority", 118), max_lines=2)
                )

                st_cell_txt = wrap_tree_cell_text(task["status"], w_map.get("status", 108), max_lines=2)
                t_links = self._task_links_map.get(int(task["id"]), [])
                if t_links:
                    l_short = ", ".join(f"#{lid}" for lid in t_links[:2])
                    if len(t_links) > 2:
                        l_short += f" +{len(t_links) - 2}"
                    st_cell_txt = f"{st_cell_txt}\n🔗 {l_short}"

                self.tree.insert(
                    "",
                    "end",
                    iid=str(task["id"]),
                    values=(
                        task["id"],
                        (task.get("updated_at_display") or task.get("created_date_ru") or "—").replace(" ", "\n"),
                        task.get("created_date_ru") or "—",
                        prio_text,
                        deadline_display,
                        wrap_tree_cell_text(task["category"], w_map.get("category", 136), max_lines=3),
                        wrap_tree_cell_text(task["title"], w_map.get("title", 230), max_lines=3),
                        wrap_tree_cell_text(task.get("entity_ref") or "—", w_map.get("entity_ref", 168), max_lines=3),
                        st_cell_txt,
                        task.get("subtasks_label", "—"),
                    ),
                    tags=(row_tag,),
                )

            if keep_selection_id is not None and self.tree.exists(str(keep_selection_id)):
                self.tree.selection_set(str(keep_selection_id))
                self.tree.focus(str(keep_selection_id))
        finally:
            self._suppress_tree_select = False
            self._table_dirty = False

    def _get_task_card_palette(
        self,
        task: dict[str, Any],
        is_selected: bool,
        card_index: int = 0,
    ) -> dict[str, str]:
        """
        Возвращает цвета карточки задачи (фон, рамка, левая полоса, текст) под текущую тему.
        Каждая карточка получает свой спокойный нейтрально-пастельный оттенок из 8-цветной
        палитры (отдельно для Светлой и Тёмной тем), чтобы соседние задачи заметно отличались.
        Просроченные и горящие задачи сохраняют сигнальную подсветку; выбранная карточка
        сохраняет свой оттенок и выделяется яркой 2px акцентной рамкой.
        """
        is_dark = self.appearance_mode == "Dark"
        if task["is_completed"]:
            strip = "#16a34a"
        elif task["is_overdue"]:
            strip = "#dc2626"
        elif task["is_burning"]:
            strip = "#d97706"
        elif task["priority"] == PRIORITY_PROCEDURAL:
            strip = "#7c3aed"
        elif task["status"] == STATUS_IN_PROGRESS:
            strip = "#2563eb"
        elif task["status"] == STATUS_APPROVAL:
            strip = "#0891b2"
        else:
            strip = "#64748b"

        if task["is_overdue"]:
            bg = "#38141c" if is_dark else "#fde2e2"
            base_border = "#b91c1c" if is_dark else "#ef4444"
            hover_border = "#f87171" if is_dark else "#dc2626"
        elif task["is_burning"]:
            bg = "#36260d" if is_dark else "#fef3c7"
            base_border = "#b45309" if is_dark else "#f59e0b"
            hover_border = "#fbbf24" if is_dark else "#d97706"
        else:
            pal = get_effective_card_pastel_palette(self.active_theme_key)
            bg, base_border = pal[int(card_index) % len(pal)]
            hover_border = "#60a5fa" if is_dark else "#2563eb"

        if is_selected:
            border = "#60a5fa" if is_dark else "#2563eb"
            hover_border = border
        else:
            border = base_border

        title_fg = (
            ("#94a3b8" if is_dark else "#64748b")
            if task["is_completed"]
            else ("#f1f5f9" if is_dark else "#0f172a")
        )
        meta_fg = "#a3b1c6" if is_dark else "#334155"
        return {
            "bg": bg,
            "border": border,
            "hover_border": hover_border,
            "strip": strip,
            "title_fg": title_fg,
            "meta_fg": meta_fg,
        }

    def _get_badge_colors(self, kind: str, value: str, task: dict[str, Any]) -> tuple[str, str]:
        """Возвращает (bg_hex, fg_hex) для бейджей с учётом настроенных цветов справочников."""
        is_dark = self.appearance_mode == "Dark"
        if kind in ("priority", "status", "category"):
            cmap = self._dir_color_maps.get(kind, {})
            ck = cmap.get(value)
            if ck and ck in DIRECTORY_BADGE_COLOR_MAP:
                cspec = DIRECTORY_BADGE_COLOR_MAP[ck]
                return (cspec["dark_bg"], cspec["dark_fg"]) if is_dark else (cspec["light_bg"], cspec["light_fg"])
        if kind == "priority":
            if value == PRIORITY_PROCEDURAL:
                return ("#43216b", "#e9d5ff") if is_dark else ("#e4d7fe", "#5b21b6")
            if value == "Высокий":
                return ("#4f200e", "#fed7aa") if is_dark else ("#ffe5c4", "#9a3412")
            if value == "Средний":
                return ("#2d3748", "#e2e8f0") if is_dark else ("#ffffff", "#334155")
            return ("#252f3f", "#cbd5e1") if is_dark else ("#ffffff", "#475569")

        if kind == "status":
            if value == STATUS_IN_PROGRESS:
                return ("#1e3a63", "#bfdbfe") if is_dark else ("#cfe2ff", "#1e40af")
            if value == STATUS_COMPLETED:
                return ("#155730", "#bbf7d0") if is_dark else ("#ccf4da", "#166534")
            if value == STATUS_APPROVAL:
                return ("#165166", "#a5f3fc") if is_dark else ("#c5f2f8", "#0e7490")
            if value == "Ожидание ответа":
                return ("#4f2607", "#fde68a") if is_dark else ("#fde9a8", "#92400e")
            if value == "Новая":
                return ("#34308a", "#c7d2fe") if is_dark else ("#d8e0ff", "#3730a3")
            return ("#2d3748", "#e2e8f0") if is_dark else ("#ffffff", "#334155")

        if kind == "deadline":
            if task["is_overdue"]:
                return ("#5c1420", "#fecdd3") if is_dark else ("#fecaca", "#991b1b")
            if task["is_burning"]:
                return ("#522e0a", "#fde68a") if is_dark else ("#fde68a", "#92400e")
            return ("#2d3748", "#e2e8f0") if is_dark else ("#ffffff", "#1e293b")

        if kind == "subtasks":
            total = int(task.get("subtasks_total") or 0)
            done = int(task.get("subtasks_done") or 0)
            if total > 0 and done >= total:
                return ("#155730", "#bbf7d0") if is_dark else ("#ccf4da", "#166534")
            return ("#2d3748", "#e2e8f0") if is_dark else ("#ffffff", "#1e293b")

        return ("#2d3748", "#e2e8f0") if is_dark else ("#ffffff", "#334155")

    def _schedule_task_cards_wrap_update(self, _event: Optional[tk.Event] = None) -> None:
        if self._cards_wrap_after_id is not None:
            try:
                self.after_cancel(self._cards_wrap_after_id)
            except tk.TclError:
                pass
        self._cards_wrap_after_id = self.after(45, self._update_task_cards_wraplength)

    def _update_task_cards_wraplength(self) -> None:
        self._cards_wrap_after_id = None
        if not hasattr(self, "scroll_task_cards") or not self.scroll_task_cards.winfo_exists():
            return
        canvas = getattr(self.scroll_task_cards, "_parent_canvas", None)
        if canvas is None or not canvas.winfo_exists():
            return
        try:
            cw = int(canvas.winfo_width())
        except tk.TclError:
            return
        if cw < 120:
            return
        wrap_px = max(220, cw - 52 - self._link_rail_width)
        if abs(wrap_px - self._last_cards_wrap_width) < 6:
            self._schedule_link_rail_redraw(delay_ms=25)
            return
        self._last_cards_wrap_width = wrap_px
        for info in self._task_card_widgets.values():
            for key in ("lbl_title", "lbl_meta"):
                lbl = info.get(key)
                if lbl is not None and lbl.winfo_exists():
                    lbl.configure(wraplength=wrap_px)
        self._schedule_link_rail_redraw(delay_ms=35)

    def _restore_cards_scroll(self, offset: float, generation: int) -> None:
        if generation != self._cards_scroll_restore_gen:
            return
        canvas = getattr(self.scroll_task_cards, "_parent_canvas", None)
        if canvas is not None and canvas.winfo_exists():
            canvas_scroll_to_offset(canvas, offset)

    def _scroll_task_card_into_view(self, task_id: int) -> None:
        info = self._task_card_widgets.get(task_id)
        if not info:
            return
        card = info.get("card")
        canvas = getattr(self.scroll_task_cards, "_parent_canvas", None)
        if card is None or canvas is None or not card.winfo_exists() or not canvas.winfo_exists():
            return
        try:
            canvas.update_idletasks()
            c_top = canvas.winfo_rooty()
            c_h = canvas.winfo_height()
            w_top = card.winfo_rooty()
            w_h = card.winfo_height()
            if w_top < c_top + 6:
                canvas_scroll_pixels(canvas, w_top - c_top - 10)
            elif w_top + w_h > c_top + c_h - 6:
                canvas_scroll_pixels(canvas, (w_top + w_h) - (c_top + c_h) + 10)
        except tk.TclError:
            pass

    def _reload_task_links_cache(self) -> None:
        """Обновляет кеш связей между задачами и назначает стабильные цветовые кластеры."""
        links_map = self.db.get_task_links_map()
        self._task_links_map = links_map

        # Выделяем связные компоненты (группы связанных дел) для стабильной цветовой маркировки
        visited: set[int] = set()
        components: list[list[int]] = []
        for tid in sorted(links_map.keys()):
            if tid in visited:
                continue
            comp: list[int] = []
            stack = [tid]
            visited.add(tid)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for nb in links_map.get(cur, ()):
                    if nb not in visited:
                        visited.add(nb)
                        stack.append(nb)
            comp.sort()
            components.append(comp)
        components.sort(key=lambda c: c[0])

        cluster_colors: dict[int, int] = {}
        for comp_idx, comp in enumerate(components):
            color_idx = comp_idx % len(LINK_GROUP_PALETTES["Light"])
            for tid in comp:
                cluster_colors[tid] = color_idx
        self._task_link_cluster_color = cluster_colors

    def _get_link_group_style(self, task_id: int) -> dict[str, str]:
        """Возвращает цветовую палитру связей (active/soft/pill_bg/pill_fg) для указанной задачи."""
        mode = "Dark" if self.appearance_mode == "Dark" else "Light"
        pal_list = LINK_GROUP_PALETTES[mode]
        c_idx = self._task_link_cluster_color.get(int(task_id), 0)
        return pal_list[c_idx % len(pal_list)]

    def _compute_visible_link_groups(self) -> tuple[list[dict[str, Any]], int]:
        """
        Вычисляет видимые в текущем списке группы связанных карточек и распределяет их
        по непересекающимся вертикальным дорожкам (lanes) на левой полосе связей.
        Возвращает (groups, rail_width_px).
        """
        pos_by_id = {int(t["id"]): idx for idx, t in enumerate(self.displayed_tasks)}
        if not pos_by_id or not self._task_links_map:
            return [], 0

        # Собираем связные компоненты, у которых в текущем списке видно >= 2 карточек
        visited: set[int] = set()
        raw_groups: list[dict[str, Any]] = []
        for tid in sorted(pos_by_id.keys()):
            if tid in visited or tid not in self._task_links_map:
                continue
            comp: list[int] = []
            stack = [tid]
            visited.add(tid)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for nb in self._task_links_map.get(cur, ()):
                    if nb not in visited:
                        visited.add(nb)
                        stack.append(nb)
            vis_ids = sorted(
                [x for x in comp if x in pos_by_id],
                key=lambda x: pos_by_id[x],
            )
            if len(vis_ids) >= 2:
                indices = [pos_by_id[x] for x in vis_ids]
                raw_groups.append(
                    {
                        "task_ids": vis_ids,
                        "all_ids": set(comp),
                        "min_idx": indices[0],
                        "max_idx": indices[-1],
                        "color_idx": self._task_link_cluster_color.get(vis_ids[0], 0),
                        "lane": 0,
                    }
                )

        if not raw_groups:
            return [], 0

        # Жадное распределение по дорожкам, чтобы вертикальные скобки не накладывались
        raw_groups.sort(key=lambda g: (g["min_idx"], g["max_idx"]))
        lane_ends: list[int] = []
        for grp in raw_groups:
            placed = False
            for l_idx, end_row in enumerate(lane_ends):
                if grp["min_idx"] > end_row:
                    grp["lane"] = l_idx
                    lane_ends[l_idx] = grp["max_idx"]
                    placed = True
                    break
            if not placed:
                grp["lane"] = len(lane_ends)
                lane_ends.append(grp["max_idx"])

        num_lanes = min(4, max(1, len(lane_ends)))
        for grp in raw_groups:
            grp["lane"] = grp["lane"] % num_lanes
        rail_w = 18 + num_lanes * 10
        return raw_groups, rail_w

    def _schedule_link_rail_redraw(self, delay_ms: int = 25) -> None:
        if self._link_rail_redraw_after_id is not None:
            try:
                self.after_cancel(self._link_rail_redraw_after_id)
            except tk.TclError:
                pass
        self._link_rail_redraw_after_id = self.after(delay_ms, self._redraw_link_rail)

    def _redraw_link_rail(self) -> None:
        """Отрисовывает графические цветные скобки и узлы связей слева от карточек в реестре."""
        self._link_rail_redraw_after_id = None
        rail = self._link_rail_canvas
        if rail is None or not rail.winfo_exists() or not self._visible_link_groups:
            return
        try:
            self.scroll_task_cards.update_idletasks()
            rail_y0 = rail.winfo_y()
            rail_w = max(self._link_rail_width, int(rail.winfo_width()))
        except tk.TclError:
            return

        palette = self._get_palette()
        scroll_bg = palette["scroll_bg"]
        is_dark = self.appearance_mode == "Dark"
        pal_list = LINK_GROUP_PALETTES["Dark" if is_dark else "Light"]
        sel_id = self._selected_card_id

        rail.configure(bg=scroll_bg)
        rail.delete("all")

        # Определяем, какие группы сейчас активны (включают выбранную карточку)
        inactive_groups: list[dict[str, Any]] = []
        active_groups: list[dict[str, Any]] = []
        for grp in self._visible_link_groups:
            if sel_id is not None and sel_id in grp["all_ids"]:
                active_groups.append(grp)
            else:
                inactive_groups.append(grp)

        x_right = rail_w - 1

        def _draw_group(grp: dict[str, Any], is_active: bool) -> None:
            lpal = pal_list[int(grp["color_idx"]) % len(pal_list)]
            stroke = lpal["active"] if is_active else lpal["soft"]
            line_w = 3.0 if is_active else 2.0
            dot_r = 4.5 if is_active else 3.5

            pts: list[tuple[int, float]] = []
            for tid in grp["task_ids"]:
                info = self._task_card_widgets.get(tid)
                if not info:
                    continue
                card = info.get("card")
                if card is None or not card.winfo_exists():
                    continue
                try:
                    cy = (card.winfo_y() - rail_y0) + card.winfo_height() / 2.0
                except tk.TclError:
                    continue
                if cy > 0:
                    pts.append((tid, cy))

            if len(pts) < 2:
                return

            lane = int(grp.get("lane", 0))
            x_lane = max(6, rail_w - 14 - lane * 10)
            y_top = pts[0][1]
            y_bot = pts[-1][1]

            # Главная вертикальная соединительная линия (скобка между связанными карточками)
            trunk_id = rail.create_line(
                x_lane, y_top, x_lane, y_bot,
                fill=stroke,
                width=line_w,
                capstyle="round",
                joinstyle="round",
            )
            # Клик по вертикальной линии переключает на следующую связанную карточку в группе
            vis_order = [tid for tid, _cy in pts]
            rail.tag_bind(
                trunk_id,
                "<Button-1>",
                lambda _e, ids=vis_order: self._cycle_linked_group_selection(ids),
            )

            for tid, cy in pts:
                is_cur = (sel_id is not None and tid == sel_id)
                branch_id = rail.create_line(
                    x_lane, cy, x_right - 3, cy,
                    fill=stroke,
                    width=line_w,
                    capstyle="round",
                )
                # Узел-точка у левого края карточки (для активной выбранной — с контрастным центром)
                r = dot_r + (0.8 if is_cur else 0.0)
                node_fill = ("#ffffff" if not is_dark else "#0f172a") if is_cur else stroke
                node_out = stroke
                node_w = 2.5 if is_cur else 1.0
                node_id = rail.create_oval(
                    x_right - 5 - r, cy - r, x_right - 5 + r, cy + r,
                    fill=node_fill,
                    outline=node_out,
                    width=node_w,
                )
                for item_id in (branch_id, node_id):
                    rail.tag_bind(
                        item_id,
                        "<Button-1>",
                        lambda _e, target=tid: self._on_task_card_click(target),
                    )

        for grp in inactive_groups:
            _draw_group(grp, is_active=False)
        for grp in active_groups:
            _draw_group(grp, is_active=True)

    def _cycle_linked_group_selection(self, group_task_ids: list[int]) -> None:
        """Переключает выбор на следующую связанную карточку в группе при клике по линии связи."""
        if not group_task_ids:
            return
        if self.current_task_id in group_task_ids:
            idx = group_task_ids.index(self.current_task_id)
            next_tid = group_task_ids[(idx + 1) % len(group_task_ids)]
        else:
            next_tid = group_task_ids[0]
        self._on_task_card_click(next_tid)
        self.after(20, lambda t=next_tid: self._scroll_task_card_into_view(t))

    def _refresh_links_visuals(self) -> None:
        """Мгновенно обновляет чипы связей в карточке и графическое выделение связей в реестре."""
        self._reload_task_links_cache()
        for t in self.displayed_tasks:
            t["linked_ids"] = list(self._task_links_map.get(int(t["id"]), ()))
        self._render_linked_tasks_bar(self.current_task_id)
        self._cards_dirty = True
        self._table_dirty = True
        if self.registry_view_mode == "cards":
            self._render_task_cards(keep_selection_id=self.current_task_id, keep_scroll=True)
        else:
            self._populate_tree_widget(keep_selection_id=self.current_task_id)

    def _apply_single_card_visuals(self, task_id: int, is_selected: bool, hovered: bool = False) -> None:
        info = self._task_card_widgets.get(task_id)
        task = self._displayed_tasks_by_id.get(task_id)
        if not info or not task:
            return
        card = info["card"]
        if not card.winfo_exists():
            return

        colors = self._get_task_card_palette(
            task, is_selected=is_selected, card_index=int(info.get("card_index", 0))
        )
        bg = colors["bg"]
        linked_ids = self._task_links_map.get(task_id, [])
        is_linked_partner = (
            self._selected_card_id is not None
            and task_id != self._selected_card_id
            and self._selected_card_id in linked_ids
        )
        link_style = self._get_link_group_style(task_id) if linked_ids else None

        if is_selected:
            border = colors["border"]
            bw = 2
        elif is_linked_partner and link_style is not None:
            border = link_style["active"]
            bw = 2
        else:
            border = colors["hover_border"] if hovered else colors["border"]
            bw = 1

        card.configure(fg_color=bg, border_color=border, border_width=bw)
        info["strip"].configure(fg_color=colors["strip"], bg_color=bg)
        for sub_f in info["bg_frames"]:
            if sub_f.winfo_exists():
                sub_f.configure(bg=bg)
        for lbl_key, fg_key in (
            ("lbl_title", "title_fg"),
            ("lbl_meta", "meta_fg"),
            ("lbl_updated", "meta_fg"),
            ("lbl_created", "meta_fg"),
        ):
            lbl = info.get(lbl_key)
            if lbl is not None and lbl.winfo_exists():
                lbl.configure(fg_color=bg, bg_color=bg, text_color=colors[fg_key])
        for pill in info["pills"]:
            if pill.winfo_exists():
                pill.configure(bg_color=bg)

        # Подсветка бейджа связи на выбранной карточке и её связанных партнёрах
        lbl_link = info.get("lbl_link")
        if lbl_link is not None and lbl_link.winfo_exists() and link_style is not None:
            if is_selected or is_linked_partner:
                lbl_link.configure(
                    fg_color=link_style["active"],
                    text_color="#ffffff",
                    image=get_ui_icon("link", "white", 12),
                    bg_color=bg,
                )
            else:
                lbl_link.configure(
                    fg_color=link_style["pill_bg"],
                    text_color=link_style["pill_fg"],
                    image=get_ui_icon("link", "teal", 12),
                    bg_color=bg,
                )

    def _highlight_selected_task_card(
        self,
        selected_id: Optional[int],
        scroll_into_view: bool = False,
    ) -> None:
        prev_id = self._selected_card_id
        self._selected_card_id = selected_id

        affected: set[int] = set()
        if prev_id is not None:
            affected.add(prev_id)
            affected.update(self._task_links_map.get(prev_id, ()))
        if selected_id is not None:
            affected.add(selected_id)
            affected.update(self._task_links_map.get(selected_id, ()))

        for tid in affected:
            if tid in self._task_card_widgets:
                self._apply_single_card_visuals(
                    tid, is_selected=(tid == selected_id), hovered=False
                )
        self._redraw_link_rail()
        if scroll_into_view and selected_id is not None:
            self.after(30, lambda tid=selected_id: self._scroll_task_card_into_view(tid))

    def _on_task_card_click(self, task_id: int) -> None:
        if task_id == self.current_task_id and not self.is_creating_new:
            if self.tabview.get() != self.TAB_CARD:
                self.tabview.set(self.TAB_CARD)
            return
        self._highlight_selected_task_card(task_id, scroll_into_view=False)
        iid = str(task_id)
        if self.tree.exists(iid):
            self._suppress_tree_select = True
            try:
                self.tree.selection_set(iid)
                self.tree.focus(iid)
            finally:
                self._suppress_tree_select = False
        self._load_task_into_detail(task_id)

    def _on_card_link_pill_click(self, target_task_id: int) -> str:
        """Переходит прямо к связанной задаче по клику на бейдж 🔗 #ID на карточке."""
        self._navigate_to_task(target_task_id, target_tab=self.TAB_CARD)
        return "break"

    def _render_task_cards(
        self,
        keep_selection_id: Optional[int] = None,
        keep_scroll: bool = True,
    ) -> None:
        """Рендерит реестр задач в виде карточек с пастельной заливкой, метками связей 🔗 и левой полосой коннекторов."""
        self._cards_scroll_restore_gen += 1
        restore_gen = self._cards_scroll_restore_gen
        saved_offset = 0.0
        canvas = getattr(self.scroll_task_cards, "_parent_canvas", None)
        if keep_scroll and canvas is not None:
            saved_offset = canvas_scroll_offset(canvas)

        self._task_card_widgets.clear()
        self._selected_card_id = keep_selection_id
        self._link_rail_canvas = None
        for child in self.scroll_task_cards.winfo_children():
            child.destroy()

        palette = self._get_palette()
        scroll_bg = palette["scroll_bg"]
        is_dark = self.appearance_mode == "Dark"
        fonts = self._ui_fonts

        if not self.displayed_tasks:
            self._visible_link_groups = []
            self._link_rail_width = 0
            self.scroll_task_cards.grid_columnconfigure(0, weight=1, minsize=0)
            self.scroll_task_cards.grid_columnconfigure(1, weight=0, minsize=0)
            ctk.CTkLabel(
                self.scroll_task_cards,
                text="Задач по выбранным условиям не найдено.\nПопробуйте изменить период дат, фильтры или нажмите «Сбросить».",
                fg_color=scroll_bg,
                bg_color=scroll_bg,
                text_color=palette["muted_text"],
                justify="center",
                font=fonts["f12"],
            ).grid(row=0, column=0, pady=36, padx=16)
            self._cards_dirty = False
            self.scroll_task_cards.sync_layout(reset_scroll=True)
            return

        # Вычисляем видимые группы связанных карточек и полосу графических скобок слева
        self._visible_link_groups, self._link_rail_width = self._compute_visible_link_groups()
        has_rail = self._link_rail_width > 0
        card_col = 1 if has_rail else 0

        if has_rail:
            self.scroll_task_cards.grid_columnconfigure(0, weight=0, minsize=self._link_rail_width)
            self.scroll_task_cards.grid_columnconfigure(1, weight=1, minsize=0)
            self._link_rail_canvas = tk.Canvas(
                self.scroll_task_cards,
                width=self._link_rail_width,
                bg=scroll_bg,
                bd=0,
                highlightthickness=0,
                takefocus=0,
                cursor="hand2",
            )
            self._link_rail_canvas.grid(
                row=0,
                column=0,
                rowspan=len(self.displayed_tasks),
                sticky="ns",
                padx=(2, 0),
                pady=(0, 8),
            )
            if canvas is not None:
                self._link_rail_canvas.bind(
                    "<MouseWheel>",
                    lambda e, c=canvas: smooth_wheel_scroll(c, e),
                    add="+",
                )
        else:
            self.scroll_task_cards.grid_columnconfigure(0, weight=1, minsize=0)
            self.scroll_task_cards.grid_columnconfigure(1, weight=0, minsize=0)

        cw = 620
        if canvas is not None and canvas.winfo_exists():
            try:
                actual_w = int(canvas.winfo_width())
                if actual_w >= 260:
                    cw = actual_w
            except tk.TclError:
                pass
        wrap_px = max(220, cw - 52 - self._link_rail_width)
        self._last_cards_wrap_width = wrap_px

        id_pill_bg, id_pill_fg = ("#1e3a63", "#bfdbfe") if is_dark else ("#cfe2ff", "#1e40af")
        file_pill_bg, file_pill_fg = ("#2d3748", "#e2e8f0") if is_dark else ("#ffffff", "#334155")

        for idx, task in enumerate(self.displayed_tasks):
            tid = int(task["id"])
            is_sel = (keep_selection_id is not None and tid == keep_selection_id)
            linked_ids = self._task_links_map.get(tid, [])
            is_linked_partner = (
                keep_selection_id is not None
                and tid != keep_selection_id
                and keep_selection_id in linked_ids
            )
            link_style = self._get_link_group_style(tid) if linked_ids else None

            colors = self._get_task_card_palette(task, is_selected=is_sel, card_index=idx)
            bg = colors["bg"]
            card_bd = (
                colors["border"]
                if is_sel
                else (link_style["active"] if (is_linked_partner and link_style) else colors["border"])
            )
            card_bw = 2 if (is_sel or is_linked_partner) else 1

            card = ctk.CTkFrame(
                self.scroll_task_cards,
                corner_radius=10,
                border_width=card_bw,
                fg_color=bg,
                bg_color=scroll_bg,
                border_color=card_bd,
                cursor="hand2",
            )
            card.grid(row=idx, column=card_col, sticky="ew", padx=(1 if has_rail else 3, 3), pady=(0, 8))
            card.grid_columnconfigure(1, weight=1)

            strip = ctk.CTkFrame(
                card,
                width=6,
                height=16,
                corner_radius=3,
                fg_color=colors["strip"],
                bg_color=bg,
            )
            strip.grid(row=0, column=0, rowspan=4, sticky="ns", padx=(6, 8), pady=7)

            # Строка 0: #ID, Приоритет, Статус, Метка связи 🔗 (слева) + Изменена (справа)
            top_row = tk.Frame(card, bg=bg, bd=0, highlightthickness=0, cursor="hand2")
            top_row.grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=(7, 3))
            top_row.grid_columnconfigure(1, weight=1)

            left_pills = tk.Frame(top_row, bg=bg, bd=0, highlightthickness=0, cursor="hand2")
            left_pills.grid(row=0, column=0, sticky="w")

            pills_list: list[ctk.CTkLabel] = []

            is_pinned = bool(task.get("is_pinned"))
            pin_bg, pin_fg = (
                (("#78350f", "#fde68a") if is_dark else ("#fef3c7", "#b45309"))
                if is_pinned
                else (bg, ("#64748b" if is_dark else "#94a3b8"))
            )
            lbl_pin = ctk.CTkLabel(
                left_pills,
                text="",
                image=get_ui_icon("pin", "amber", 13) if is_pinned else get_ui_icon("pin_off", "muted", 13),
                width=22,
                fg_color=pin_bg,
                bg_color=bg,
                text_color=pin_fg,
                corner_radius=6,
                height=21,
                cursor="hand2",
            )
            lbl_pin.pack(side="left", padx=(0, 4))
            lbl_pin.bind("<Button-1>", lambda _e, t_id=tid: self._toggle_task_pin_from_card(t_id))
            attach_tooltip(
                lbl_pin,
                "Открепить задачу от верха списка" if is_pinned else "Закрепить задачу наверху реестра",
            )

            lbl_id = ctk.CTkLabel(
                left_pills,
                text=f" #{tid} ",
                font=fonts["f11b"],
                fg_color=id_pill_bg,
                bg_color=bg,
                text_color=id_pill_fg,
                corner_radius=6,
                height=21,
                cursor="hand2",
            )
            lbl_id.pack(side="left", padx=(0, 5))
            pills_list.append(lbl_id)

            prio_label = (
                "Процессуальный срок"
                if task["priority"] == PRIORITY_PROCEDURAL
                else task["priority"]
            )
            p_bg, p_fg = self._get_badge_colors("priority", task["priority"], task)
            lbl_prio = ctk.CTkLabel(
                left_pills,
                text=f" {prio_label} ",
                font=fonts["f11b"],
                fg_color=p_bg,
                bg_color=bg,
                text_color=p_fg,
                corner_radius=6,
                height=21,
                cursor="hand2",
            )
            lbl_prio.pack(side="left", padx=(0, 5))
            pills_list.append(lbl_prio)

            st_bg, st_fg = self._get_badge_colors("status", task["status"], task)
            lbl_status = ctk.CTkLabel(
                left_pills,
                text=f" {task['status']} ",
                font=fonts["f11b"],
                fg_color=st_bg,
                bg_color=bg,
                text_color=st_fg,
                corner_radius=6,
                height=21,
                cursor="hand2",
            )
            lbl_status.pack(side="left")
            pills_list.append(lbl_status)

            # Кликабельная цветовая метка связи прямо на карточке с векторной Duotone-иконкой
            lbl_link: Optional[ctk.CTkLabel] = None
            if linked_ids and link_style is not None:
                if len(linked_ids) == 1:
                    link_txt = f" #{linked_ids[0]} "
                elif len(linked_ids) == 2:
                    link_txt = f" #{linked_ids[0]}, #{linked_ids[1]} "
                else:
                    link_txt = f" #{linked_ids[0]}, #{linked_ids[1]} +{len(linked_ids) - 2} "

                is_link_hl = is_sel or is_linked_partner
                lp_bg = link_style["active"] if is_link_hl else link_style["pill_bg"]
                lp_fg = "#ffffff" if is_link_hl else link_style["pill_fg"]
                lbl_link = ctk.CTkLabel(
                    left_pills,
                    text=link_txt,
                    image=get_ui_icon("link", "white" if is_link_hl else "teal", 12),
                    compound="left",
                    padx=5,
                    font=fonts["f11b"],
                    fg_color=lp_bg,
                    bg_color=bg,
                    text_color=lp_fg,
                    corner_radius=6,
                    height=21,
                    cursor="hand2",
                )
                lbl_link.pack(side="left", padx=(5, 0))
                lbl_link.bind(
                    "<Button-1>",
                    lambda _e, target=linked_ids[0]: self._on_card_link_pill_click(target),
                )
                attach_tooltip(
                    lbl_link,
                    "Связанные дела: " + ", ".join(f"#{x}" for x in linked_ids)
                    + f"\nНажмите, чтобы перейти к делу #{linked_ids[0]}",
                )

            upd_label_str = task.get("updated_at_display") or task.get("created_date_ru") or "—"
            lbl_updated = ctk.CTkLabel(
                top_row,
                text=f"Изм.: {upd_label_str}",
                font=fonts["f11"],
                fg_color=bg,
                bg_color=bg,
                text_color=colors["meta_fg"],
                anchor="e",
                cursor="hand2",
            )
            lbl_updated.grid(row=0, column=1, sticky="e", padx=(8, 0))

            # Строка 1: полное наименование задачи (многострочный перенос, без обрезаний)
            lbl_title = ctk.CTkLabel(
                card,
                text=task["title"],
                font=fonts["f13b_strike"] if task["is_completed"] else fonts["f13b"],
                fg_color=bg,
                bg_color=bg,
                text_color=colors["title_fg"],
                anchor="w",
                justify="left",
                wraplength=wrap_px,
                cursor="hand2",
            )
            lbl_title.grid(row=1, column=1, sticky="ew", padx=(0, 10), pady=(1, 3))

            # Строка 2: Категория + Контрагент / Дело / Объект (полный текст с переносом)
            meta_parts = [f"Категория: {task['category']}"]
            ent_ref = (task.get("entity_ref") or "").strip()
            if ent_ref:
                meta_parts.append(f"Контрагент / Дело: {ent_ref}")
            lbl_meta = ctk.CTkLabel(
                card,
                text="   •   ".join(meta_parts),
                font=fonts["f11"],
                fg_color=bg,
                bg_color=bg,
                text_color=colors["meta_fg"],
                anchor="w",
                justify="left",
                wraplength=wrap_px,
                cursor="hand2",
            )
            lbl_meta.grid(row=2, column=1, sticky="ew", padx=(0, 10), pady=(0, 5))

            # Строка 3: Дедлайн, Этапы, Файлы
            bottom_row = tk.Frame(card, bg=bg, bd=0, highlightthickness=0, cursor="hand2")
            bottom_row.grid(row=3, column=1, sticky="ew", padx=(0, 10), pady=(0, 7))

            dl_text = task.get("deadline_ru") or "не задан"
            if task["is_overdue"] and task["days_left"] is not None:
                dl_text = f"Дедлайн: {dl_text} (просрочено {abs(task['days_left'])} дн.)"
            elif task["is_burning"] and task["days_left"] is not None:
                if task["days_left"] == 0:
                    dl_text = f"Дедлайн: {dl_text} (сегодня)"
                else:
                    dl_text = f"Дедлайн: {dl_text} (ост. {task['days_left']} дн.)"
            else:
                dl_text = f"Дедлайн: {dl_text}"

            dl_bg, dl_fg = self._get_badge_colors("deadline", dl_text, task)
            lbl_dl = ctk.CTkLabel(
                bottom_row,
                text=f" {dl_text} ",
                font=fonts["f11b"] if (task["is_overdue"] or task["is_burning"]) else fonts["f11"],
                fg_color=dl_bg,
                bg_color=bg,
                text_color=dl_fg,
                corner_radius=6,
                height=21,
                cursor="hand2",
            )
            lbl_dl.pack(side="left", padx=(0, 6))
            pills_list.append(lbl_dl)

            sub_bg, sub_fg = self._get_badge_colors("subtasks", "", task)
            lbl_sub = ctk.CTkLabel(
                bottom_row,
                text=f" Этапы: {task.get('subtasks_label', '—')} ",
                font=fonts["f11b"],
                fg_color=sub_bg,
                bg_color=bg,
                text_color=sub_fg,
                corner_radius=6,
                height=21,
                cursor="hand2",
            )
            lbl_sub.pack(side="left", padx=(0, 6))
            pills_list.append(lbl_sub)

            if task.get("has_overdue_subtask") or task.get("has_burning_subtask"):
                ns_ru = task.get("next_subtask_deadline_ru") or ""
                ns_days = task.get("next_subtask_days_left")
                if task.get("has_overdue_subtask") and ns_days is not None:
                    ns_txt = f" ⏱ Этап: {ns_ru} (-{abs(ns_days)}д) "
                    ns_bg, ns_fg = ("#7f1d1d", "#fecdd3") if is_dark else ("#fee2e2", "#991b1b")
                else:
                    d_lbl = "сег." if ns_days == 0 else f"+{ns_days}д"
                    ns_txt = f" ⏱ Этап: {ns_ru} ({d_lbl}) "
                    ns_bg, ns_fg = ("#78350f", "#fde68a") if is_dark else ("#fef3c7", "#92400e")
                lbl_ns = ctk.CTkLabel(
                    bottom_row,
                    text=ns_txt,
                    font=fonts["f11b"],
                    fg_color=ns_bg,
                    bg_color=bg,
                    text_color=ns_fg,
                    corner_radius=6,
                    height=21,
                    cursor="hand2",
                )
                lbl_ns.pack(side="left", padx=(0, 6))
                pills_list.append(lbl_ns)

            att_cnt = int(task.get("attachments_count") or 0)
            lbl_files: Optional[ctk.CTkLabel] = None
            if att_cnt > 0:
                lbl_files = ctk.CTkLabel(
                    bottom_row,
                    text=f" Файлов: {att_cnt} ",
                    font=fonts["f11"],
                    fg_color=file_pill_bg,
                    bg_color=bg,
                    text_color=file_pill_fg,
                    corner_radius=6,
                    height=21,
                    cursor="hand2",
                )
                lbl_files.pack(side="left")
                pills_list.append(lbl_files)

            lbl_created = ctk.CTkLabel(
                bottom_row,
                text=f"Созд.: {task.get('created_date_ru') or '—'}",
                font=fonts["f10"],
                fg_color=bg,
                bg_color=bg,
                text_color=colors["meta_fg"],
                anchor="e",
                cursor="hand2",
            )
            lbl_created.pack(side="right", padx=(8, 0))

            clickable_widgets = [
                card, strip, top_row, left_pills, bottom_row,
                lbl_title, lbl_meta, lbl_updated, lbl_created, *pills_list,
            ]
            for w in clickable_widgets:
                w.bind("<Button-1>", lambda _e, t_id=tid: self._on_task_card_click(t_id), add="+")

            def _on_enter(_e: tk.Event, t_id: int = tid) -> None:
                if t_id != self.current_task_id:
                    self._apply_single_card_visuals(t_id, is_selected=False, hovered=True)

            def _on_leave(_e: tk.Event, t_id: int = tid, c_ref: ctk.CTkFrame = card) -> None:
                if t_id == self.current_task_id or not c_ref.winfo_exists():
                    return
                try:
                    px, py = c_ref.winfo_pointerxy()
                    rx, ry = c_ref.winfo_rootx(), c_ref.winfo_rooty()
                    if rx <= px <= rx + c_ref.winfo_width() and ry <= py <= ry + c_ref.winfo_height():
                        return
                except tk.TclError:
                    pass
                self._apply_single_card_visuals(t_id, is_selected=False, hovered=False)

            card.bind("<Enter>", _on_enter, add="+")
            card.bind("<Leave>", _on_leave, add="+")

            self._task_card_widgets[tid] = {
                "card": card,
                "strip": strip,
                "card_index": idx,
                "bg_frames": [top_row, left_pills, bottom_row],
                "lbl_title": lbl_title,
                "lbl_meta": lbl_meta,
                "lbl_updated": lbl_updated,
                "lbl_created": lbl_created,
                "lbl_subtasks": lbl_sub,
                "lbl_files": lbl_files,
                "lbl_link": lbl_link,
                "pills": pills_list,
            }

        self._cards_dirty = False
        if self.current_task_id is not None and not self.is_creating_new and self.current_task_id in self._displayed_tasks_by_id:
            self._sync_detail_panel_palette(task=self._displayed_tasks_by_id[self.current_task_id])
        self.scroll_task_cards.sync_layout(reset_scroll=not (keep_scroll and saved_offset > 0))
        if has_rail:
            self._schedule_link_rail_redraw(delay_ms=25)
            self.after(140, self._redraw_link_rail)
        if keep_scroll and saved_offset > 0:
            for delay_ms in (20, 120):
                self.after(
                    delay_ms,
                    lambda off=saved_offset, gen=restore_gen: self._restore_cards_scroll(off, gen),
                )

    def _render_tree_rows(
        self,
        keep_selection_id: Optional[int] = None,
        keep_scroll: bool = True,
    ) -> None:
        self._sort_tasks_in_place(self.displayed_tasks)
        self._displayed_tasks_by_id = {int(t["id"]): t for t in self.displayed_tasks}
        self._sync_sort_controls_ui()
        self._update_registry_header_labels()

        self._cards_dirty = True
        self._table_dirty = True

        if self.registry_view_mode == "cards":
            self._render_task_cards(keep_selection_id=keep_selection_id, keep_scroll=keep_scroll)
        else:
            self._populate_tree_widget(keep_selection_id=keep_selection_id)

    def _select_tree_row_by_id(self, task_id: int) -> None:
        iid = str(task_id)
        if self.tree.exists(iid):
            self._suppress_tree_select = True
            try:
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
            finally:
                self._suppress_tree_select = False
        if self.registry_view_mode == "cards":
            self._highlight_selected_task_card(task_id, scroll_into_view=True)

    def _on_tree_select(self, _event: tk.Event) -> None:
        if self._suppress_tree_select:
            return
        selected = self.tree.selection()
        if not selected:
            return
        try:
            task_id = int(selected[0])
        except ValueError:
            return
        if task_id == self.current_task_id and not self.is_creating_new:
            return
        self._load_task_into_detail(task_id)

    # -------------------------------------------------------------------------
    # Управление правой карточкой задачи (вкладка «Карточка»)
    # -------------------------------------------------------------------------

    def _start_new_task(self) -> None:
        self.current_task_id = None
        self.is_creating_new = True

        self._suppress_tree_select = True
        try:
            for item in self.tree.selection():
                self.tree.selection_remove(item)
        finally:
            self._suppress_tree_select = False
        if self.registry_view_mode == "cards":
            self._highlight_selected_task_card(None, scroll_into_view=False)

        next_free_id = self.db.get_next_free_task_id()
        self.lbl_detail_title.configure(text="Новая задача")
        self.lbl_detail_meta.configure(text="Не сохранена")

        self.entry_task_id.delete(0, "end")
        self.entry_task_id.insert(0, str(next_free_id))

        self._set_card_field_text("title", "")
        self._set_card_field_text("entity", "")
        live_cats = self.db.get_directory_names("category")
        live_prios = self.db.get_directory_names("priority")
        live_stats = self.db.get_directory_names("status")
        self.var_category.set(live_cats[0] if live_cats else CATEGORIES[0])
        self.var_priority.set(PRIORITIES[1] if PRIORITIES[1] in live_prios else (live_prios[0] if live_prios else PRIORITIES[1]))
        self.var_status.set(live_stats[0] if live_stats else STATUSES[0])
        self._set_deadline_text("")
        self.txt_description.delete("1.0", "end")

        # При создании новой задачи автоматически раскрываем реквизиты
        if self.card_meta_collapsed:
            self.card_meta_collapsed = False
            self._apply_card_meta_visibility()
        self._refresh_card_collapsed_summary()

        self.btn_save_task.configure(text="Создать задачу")
        self.btn_delete_task.configure(state="disabled")
        self.btn_print_card.configure(state="disabled")
        if hasattr(self, "btn_duplicate_task"):
            self.btn_duplicate_task.configure(state="disabled")
        if hasattr(self, "btn_add_link"):
            self.btn_add_link.configure(state="disabled")
        if hasattr(self, "btn_pin_detail"):
            self.btn_pin_detail.configure(state="disabled")
            self._update_detail_pin_style(False)
        self._render_linked_tasks_bar(None)
        self._sync_detail_panel_palette(task=None)

        self._dirty_tabs.clear()
        self._update_tab_badge(self.TAB_SUBTASKS, "")
        self._update_tab_badge(self.TAB_DOCS, "")
        self._update_tab_badge(self.TAB_LOGS, "")
        self._set_secondary_tabs_enabled(False)
        if self.tabview.get() != self.TAB_CARD:
            self.tabview.set(self.TAB_CARD)
        self.txt_title.focus_set()

    def _load_task_into_detail(self, task_id: int) -> None:
        self._defer_festive_tick(160)
        task = self.db.get_task_by_id(task_id)
        if task is None:
            self._start_new_task()
            return

        self.current_task_id = task_id
        self.is_creating_new = False

        self.lbl_detail_title.configure(text=f"Задача #{task['id']}")
        upd_disp = task.get("updated_at_display") or task.get("updated_at") or "—"
        self.lbl_detail_meta.configure(
            text=f"Созд.: {task['created_at']}  •  Обн.: {upd_disp}"
        )

        self.entry_task_id.delete(0, "end")
        self.entry_task_id.insert(0, str(task["id"]))

        self._set_card_field_text("title", task["title"])
        self._set_card_field_text("entity", task.get("entity_ref", ""))

        live_cats = self.db.get_directory_names("category")
        live_prios = self.db.get_directory_names("priority")
        live_stats = self.db.get_directory_names("status")
        self.var_category.set(
            task["category"] if task["category"] in live_cats else (live_cats[0] if live_cats else CATEGORIES[0])
        )
        self.var_priority.set(
            task["priority"] if task["priority"] in live_prios else (live_prios[0] if live_prios else PRIORITIES[1])
        )
        self.var_status.set(
            task["status"] if task["status"] in live_stats else (live_stats[0] if live_stats else STATUSES[0])
        )
        self._set_deadline_text(task.get("deadline_ru", ""))

        load_rich_text_into_widget(
            self.txt_description._textbox,
            markup=task.get("description", ""),
            theme_mode=self.appearance_mode,
            fallback_px=13,
        )

        self.btn_save_task.configure(text="Сохранить изменения")
        self.btn_delete_task.configure(state="normal")
        self.btn_print_card.configure(state="normal")
        if hasattr(self, "btn_duplicate_task"):
            self.btn_duplicate_task.configure(state="normal")
        if hasattr(self, "btn_add_link"):
            self.btn_add_link.configure(state="normal")
        if hasattr(self, "btn_pin_detail"):
            self.btn_pin_detail.configure(state="normal")
            self._update_detail_pin_style(bool(task.get("is_pinned")))
        self._render_linked_tasks_bar(task_id)
        self._sync_detail_panel_palette(task=task)

        if self.card_meta_collapsed:
            self._refresh_card_collapsed_summary()
        self._set_secondary_tabs_enabled(True)

        # Обновляем живые счетчики вкладок и прогресс-бар без пересоздания сотен скрытых виджетов
        done_cnt = int(task.get("subtasks_done") or 0)
        total_cnt = int(task.get("subtasks_total") or 0)
        att_cnt = int(task.get("attachments_count") or 0)
        logs_cnt = int(task.get("logs_count") or 0)
        self._update_subtasks_progress_widgets(done_cnt, total_cnt)
        self._update_tab_badge(self.TAB_DOCS, f"({att_cnt})" if att_cnt > 0 else "")
        self._update_tab_badge(self.TAB_LOGS, f"({logs_cnt})" if logs_cnt > 0 else "")

        # Вторичные вкладки помечаем к ленивой отрисовке: они построятся мгновенно при переходе на них
        self._dirty_tabs = {self.TAB_SUBTASKS, self.TAB_DOCS, self.TAB_LOGS}
        if self.tabview.get() != self.TAB_CARD:
            self.tabview.set(self.TAB_CARD)

    def _set_secondary_tabs_enabled(self, enabled: bool) -> None:
        if enabled and self._secondary_tabs_enabled is True:
            return
        self._secondary_tabs_enabled = enabled
        state = "normal" if enabled else "disabled"
        hint = (
            ""
            if enabled
            else "Сначала сохраните новую задачу на вкладке «Карточка», чтобы работать с этапами, документами и журналом."
        )

        self._subtask_input_enabled = enabled
        if not enabled:
            self._show_subtask_placeholder()
            self.txt_new_subtask.configure(state="disabled")
        else:
            self.txt_new_subtask.configure(state="normal")
            if not self._get_new_subtask_text():
                self._show_subtask_placeholder()
        self.btn_add_subtask.configure(state=state)
        if hasattr(self, 'entry_new_subtask_deadline'):
            self.entry_new_subtask_deadline.configure(state=state)
            self.btn_pick_new_sub_dl.configure(state=state)
        self.lbl_subtask_hint.configure(text=hint)
        if hint:
            self.lbl_subtask_hint.grid()
        else:
            self.lbl_subtask_hint.grid_remove()

        self.btn_attach_files.configure(state=state)
        if hasattr(self, 'btn_paste_clipboard'):
            self.btn_paste_clipboard.configure(state=state)
        self.btn_open_folder.configure(state=state)
        self.lbl_docs_hint.configure(text=hint)
        if hint:
            self.lbl_docs_hint.grid()
        else:
            self.lbl_docs_hint.grid_remove()

        self.txt_new_log.configure(state=state)
        self.log_toolbar.set_enabled(enabled)
        self.btn_add_log.configure(state=state)
        self.lbl_logs_hint.configure(text=hint)
        if hint:
            self.lbl_logs_hint.grid()
        else:
            self.lbl_logs_hint.grid_remove()

        if not enabled:
            self.progress_subtasks.set(0.0)
            self.lbl_subtask_progress.configure(text="Прогресс этапов: 0 из 0 (0%)")
            for container in (self.scroll_subtasks, self.scroll_docs, self.scroll_logs):
                for child in container.winfo_children():
                    child.destroy()

    def _set_deadline_text(self, value: str) -> None:
        self.entry_deadline.delete(0, "end")
        if value:
            self.entry_deadline.insert(0, value)
        self._refresh_card_collapsed_summary()

    def _open_date_picker(self) -> None:
        DatePickerDialog(
            parent=self,
            initial_date_str=self.entry_deadline.get(),
            on_select=self._set_deadline_text,
        )

    def _apply_quick_deadline(self, delta_days: int, business_days: bool = False) -> None:
        if delta_days == 0:
            target = date.today()
        else:
            base_dt = date.today()
            raw = self.entry_deadline.get().strip()
            if raw:
                try:
                    base_dt = datetime.strptime(raw, DATE_FORMAT_RU).date()
                except ValueError:
                    base_dt = date.today()
            if business_days:
                target = add_business_days_ru(base_dt, delta_days)
            else:
                target = base_dt + timedelta(days=delta_days)
        self._set_deadline_text(target.strftime(DATE_FORMAT_RU))
        if business_days:
            self._set_status(
                f"Срок рассчитан с учётом выходных и праздников РФ (+{delta_days} р.д.): {target.strftime(DATE_FORMAT_RU)}"
            )

    def _parse_task_id_field(self, allow_empty: bool) -> Optional[int]:
        raw = self.entry_task_id.get().strip()
        if not raw:
            if allow_empty:
                return None
            raise ValueError("Укажите порядковый номер (ID) задачи (целое число больше 0).")
        if not raw.isdigit() or int(raw) <= 0:
            raise ValueError(
                f"Некорректный номер (ID) задачи: «{raw}». Введите целое положительное число (1, 2, 3...)."
            )
        return int(raw)

    def _open_description_modal(self) -> None:
        current_markup = serialize_rich_text_from_widget(self.txt_description._textbox)
        task_label = f"Задача #{self.current_task_id}" if self.current_task_id is not None else "Новая задача"

        def _apply_description(new_markup: str) -> None:
            load_rich_text_into_widget(
                self.txt_description._textbox,
                markup=new_markup,
                theme_mode=self.appearance_mode,
                fallback_px=13,
            )
            self._set_status("Описание обновлено. Нажмите «Сохранить изменения», чтобы записать карточку в базу.")

        RichTextModalDialog(
            parent=self,
            window_title="Описание / Правовая позиция",
            heading="Редактирование и выделение текста (Описание / Правовая позиция)",
            initial_markup=current_markup,
            on_save=_apply_description,
            badge_text=task_label,
            save_btn_text="Применить в карточку (Ctrl+Enter)",
            allow_empty=True,
        )

    def _save_current_task(self) -> None:
        title = self._get_card_field_text("title")
        entity_ref = self._get_card_field_text("entity")
        category = self.var_category.get()
        priority = self.var_priority.get()
        status = self.var_status.get()
        deadline_raw = self.entry_deadline.get().strip()
        description = serialize_rich_text_from_widget(self.txt_description._textbox)

        if not title:
            messagebox.showwarning("Проверка данных", "Укажите наименование задачи.")
            if self.card_meta_collapsed:
                self.card_meta_collapsed = False
                self._apply_card_meta_visibility()
            self.txt_title.focus_set()
            return

        try:
            if self.is_creating_new or self.current_task_id is None:
                requested_id = self._parse_task_id_field(allow_empty=True)
                new_id = self.db.create_task(
                    title=title,
                    description=description,
                    category=category,
                    priority=priority,
                    status=status,
                    entity_ref=entity_ref,
                    deadline=deadline_raw,
                    task_id=requested_id,
                )
                scroll_top = (self.sort_column == "updated_at" and self.sort_reverse)
                self._refresh_all(keep_selection_id=new_id, keep_scroll=not scroll_top)
                self._load_task_into_detail(new_id)
                if status == STATUS_COMPLETED:
                    self._set_status(
                        f"Создана задача #{new_id} со статусом «{STATUS_COMPLETED}» (помещена в раздел «Выполненные»)."
                    )
                else:
                    self._set_status(f"Создана новая задача #{new_id}.")
            else:
                requested_id = self._parse_task_id_field(allow_empty=False)
                if requested_id is None:
                    raise ValueError("Порядковый номер (ID) задачи не может быть пустым.")

                # Предварительно проверяем формат даты до возможного изменения ID задачи
                parse_date_to_iso(deadline_raw)

                old_id = self.current_task_id
                target_id = old_id
                id_changed = False

                if requested_id != old_id:
                    existing_target = self.db.get_task_by_id(requested_id)
                    swap_allowed = False
                    if existing_target is not None:
                        in_trash = bool(str(existing_target.get("deleted_at") or "").strip())
                        if in_trash:
                            swap_prompt = (
                                f"Задача с порядковым номером (ID) #{requested_id} находится в «Корзине»:\n"
                                f"«{existing_target['title']}».\n\n"
                                f"Поменять номера местами (удалённая задача в корзине получит #{old_id}, "
                                f"а текущая станет #{requested_id})?"
                            )
                        else:
                            swap_prompt = (
                                f"Задача с порядковым номером (ID) #{requested_id} уже существует:\n"
                                f"«{existing_target['title']}».\n\n"
                                f"Поменять номера задач #{old_id} и #{requested_id} местами?"
                            )
                        swap_allowed = messagebox.askyesno(
                            "Номер задачи уже занят",
                            swap_prompt,
                        )
                        if not swap_allowed:
                            self.entry_task_id.focus_set()
                            return

                    target_id = self.db.change_task_id(
                        old_id=old_id,
                        new_id=requested_id,
                        swap_if_exists=swap_allowed,
                    )
                    self.current_task_id = target_id
                    id_changed = True

                old_status = (self.db.get_task_by_id(target_id) or {}).get("status", "")
                self.db.update_task(
                    task_id=target_id,
                    title=title,
                    description=description,
                    category=category,
                    priority=priority,
                    status=status,
                    entity_ref=entity_ref,
                    deadline=deadline_raw,
                )
                scroll_top = (self.sort_column == "updated_at" and self.sort_reverse)
                self._refresh_all(keep_selection_id=target_id, keep_scroll=not scroll_top)
                self._load_task_into_detail(target_id)
                if status == STATUS_COMPLETED and old_status != STATUS_COMPLETED:
                    if id_changed:
                        self._set_status(
                            f"Сохранено (#{old_id} -> #{target_id}). Задача #{target_id} выполнена и перемещена в раздел «Выполненные»."
                        )
                    else:
                        self._set_status(
                            f"Задача #{target_id} выполнена и перемещена в раздел «Выполненные»."
                        )
                elif old_status == STATUS_COMPLETED and status != STATUS_COMPLETED:
                    if id_changed:
                        self._set_status(
                            f"Сохранено (#{old_id} -> #{target_id}). Задача #{target_id} возвращена в раздел «Активные»."
                        )
                    else:
                        self._set_status(
                            f"Задача #{target_id} возвращена в раздел «Активные» (статус: «{status}»)."
                        )
                elif id_changed:
                    self._set_status(f"Сохранено. Номер задачи изменен: #{old_id} -> #{target_id}.")
                else:
                    self._set_status(f"Изменения по задаче #{target_id} сохранены.")
        except ValueError as exc:
            messagebox.showerror("Ошибка формата данных", str(exc))
        except Exception as exc:
            messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить задачу:\n{exc}")

    def _renumber_all_tasks(self) -> None:
        """Перенумеровывает все задачи в базе по порядку 1..N без пробелов."""
        if not self.db.has_id_gaps():
            messagebox.showinfo(
                "Нумерация в порядке",
                "Пробелов в нумерации нет — все задачи уже идут подряд (1..N).",
            )
            return

        confirmed = messagebox.askyesno(
            "Упорядочить номера задач (1..N)",
            "Перенумеровать все задачи в базе по порядку (1, 2, 3...) без пробелов?\n\n"
            "Все этапы, записи журнала и прикрепленные документы будут автоматически сохранены и перепривязаны к новым номерам.",
        )
        if not confirmed:
            return

        try:
            old_selected = self.current_task_id
            mapping = self.db.renumber_tasks_sequentially()
            new_selected = mapping.get(old_selected) if old_selected is not None else None

            self._refresh_all(keep_selection_id=new_selected)
            if new_selected is not None:
                self._select_tree_row_by_id(new_selected)
                self._load_task_into_detail(new_selected)
            elif self.displayed_tasks:
                first_id = self.displayed_tasks[0]["id"]
                self._select_tree_row_by_id(first_id)
                self._load_task_into_detail(first_id)
            else:
                self._start_new_task()

            self._set_status(f"Нумерация задач упорядочена без пробелов (всего задач: {len(mapping)}).")
        except Exception as exc:
            messagebox.showerror(
                "Ошибка перенумерации",
                f"Не удалось упорядочить номера задач:\n{exc}",
            )

    def _delete_current_task(self) -> None:
        if self.current_task_id is None:
            return
        task = self.db.get_task_by_id(self.current_task_id)
        if task is None:
            return

        confirmed = messagebox.askyesno(
            "Перемещение в корзину",
            f"Переместить задачу #{task['id']} «{task['title']}» в корзину?\n\n"
            "Все этапы, журнал и прикреплённые файлы сохранятся в корзине 30 дней — "
            "задачу можно будет восстановить в 1 клик через кнопку «🗑 Корзина».",
            icon="question",
        )
        if not confirmed:
            return

        deleted_id = self.current_task_id
        self.db.delete_task(deleted_id, permanent=False)
        self.current_task_id = None
        self._refresh_all()

        if self.displayed_tasks:
            next_id = self.displayed_tasks[0]["id"]
            self._select_tree_row_by_id(next_id)
            self._load_task_into_detail(next_id)
        else:
            self._start_new_task()

        self._set_status(f"Задача #{deleted_id} перемещена в корзину (хранение 30 дней).")

    # -------------------------------------------------------------------------
    # Вкладка 2: Промежуточные этапы (subtasks)
    # -------------------------------------------------------------------------

    def _schedule_subtask_wrap_update(self, _event: Optional[tk.Event] = None) -> None:
        if self._subtask_wrap_after_id is not None:
            self.after_cancel(self._subtask_wrap_after_id)
        self._subtask_wrap_after_id = self.after(40, self._update_subtask_wraplengths)

    def _update_subtask_wraplengths(self, force: bool = False) -> None:
        self._subtask_wrap_after_id = None
        alive_displays: list[RichTextDisplay] = []
        for disp in self._subtask_displays:
            if disp.winfo_exists():
                disp.update_height(force=force)
                alive_displays.append(disp)
        self._subtask_displays = alive_displays

    def _open_subtask_detail(
        self,
        subtask: dict[str, Any],
        current_index: int = 0,
        total_count: int = 1,
    ) -> None:
        SubtaskDetailDialog(
            parent=self,
            subtask=subtask,
            on_save=self._save_subtask_edit,
            current_index=current_index,
            total_count=total_count,
        )

    def _open_subtask_comment(
        self,
        subtask: dict[str, Any],
        current_index: int = 0,
    ) -> None:
        SubtaskCommentDialog(
            parent=self,
            subtask=subtask,
            on_save=self._save_subtask_comment,
            current_index=current_index,
        )

    def _save_subtask_comment(self, subtask_id: int, new_comment: str) -> None:
        task_id = self.db.update_subtask_comment(subtask_id, new_comment)
        if task_id is None:
            return
        self._render_subtasks(task_id, keep_scroll=True)
        self._on_task_modified_in_place(task_id)
        if strip_rich_markup(new_comment).strip():
            self._set_status(f"Комментарий к этапу сохранён (задача #{task_id}).")
        else:
            self._set_status(f"Комментарий к этапу очищен (задача #{task_id}).")

    def _save_subtask_edit(
        self,
        subtask_id: int,
        new_title: str,
        new_comment: str = "",
        target_index: Optional[int] = None,
        new_deadline: Optional[str] = None,
    ) -> None:
        try:
            task_id = self.db.update_subtask(
                subtask_id, new_title, comment=new_comment, deadline=new_deadline
            )
            if task_id is None:
                return
            moved = False
            if target_index is not None:
                if self.db.move_subtask_to_position(subtask_id, target_index) is not None:
                    moved = True
            self._render_subtasks(task_id, keep_scroll=True)
            self._on_task_modified_in_place(task_id)
            if moved and target_index is not None:
                self._set_status(
                    f"Этап обновлён и перемещён на позицию №{target_index + 1} (задача #{task_id})."
                )
            else:
                self._set_status(f"Этап в задаче #{task_id} обновлен.")
        except ValueError as exc:
            messagebox.showwarning("Этап", str(exc))

    def _move_subtask(self, subtask_id: int, direction: int) -> None:
        task_id = self.db.move_subtask(subtask_id, direction)
        if task_id is None:
            return
        self._render_subtasks(task_id, keep_scroll=True)
        self._on_task_modified_in_place(task_id)
        arrow_note = "вверх" if direction < 0 else "вниз"
        self._set_status(f"Этап перемещён {arrow_note} (задача #{task_id}).")

    def _move_subtask_to_index(self, subtask_id: int, target_index: int) -> None:
        task_id = self.db.move_subtask_to_position(subtask_id, target_index)
        if task_id is None:
            return
        self._render_subtasks(task_id, keep_scroll=True)
        self._on_task_modified_in_place(task_id)
        self._set_status(
            f"Этап переставлен на позицию №{target_index + 1} (задача #{task_id})."
        )

    def _reset_subtask_drag_visuals(self) -> None:
        palette = self._get_palette()
        for _sid, rf in self._subtask_rows:
            if rf.winfo_exists():
                rf.configure(border_width=1, border_color=self._active_detail_border or palette["item_border"])

    def _stop_drag_autoscroll(self) -> None:
        self._drag_autoscroll_speed = 0.0
        if self._drag_autoscroll_after_id is not None:
            try:
                self.after_cancel(self._drag_autoscroll_after_id)
            except (tk.TclError, ValueError):
                pass
            self._drag_autoscroll_after_id = None

    def _update_drag_autoscroll(self, y_root: int) -> None:
        """Плавная автопрокрутка при подведении курсора к верхнему/нижнему краю списка этапов."""
        canvas = getattr(self.scroll_subtasks, "_parent_canvas", None)
        if canvas is None or not canvas.winfo_exists():
            return
        zone = 44
        top = canvas.winfo_rooty()
        bottom = top + canvas.winfo_height()
        if y_root < top + zone:
            speed = -min(26.0, 4.0 + (top + zone - y_root) * 0.45)
        elif y_root > bottom - zone:
            speed = min(26.0, 4.0 + (y_root - (bottom - zone)) * 0.45)
        else:
            speed = 0.0
        self._drag_autoscroll_speed = speed
        if speed and self._drag_autoscroll_after_id is None:
            self._drag_autoscroll_after_id = self.after(
                DRAG_AUTOSCROLL_MS, self._drag_autoscroll_tick
            )

    def _drag_autoscroll_tick(self) -> None:
        self._drag_autoscroll_after_id = None
        if self._drag_subtask_id is None or not self._drag_autoscroll_speed:
            return
        canvas = getattr(self.scroll_subtasks, "_parent_canvas", None)
        if canvas is None or not canvas.winfo_exists():
            return
        if canvas_scroll_pixels(canvas, self._drag_autoscroll_speed):
            self._refresh_drag_target(self._drag_last_y_root)
        self._drag_autoscroll_after_id = self.after(
            DRAG_AUTOSCROLL_MS, self._drag_autoscroll_tick
        )

    def _on_subtask_drag_start(
        self,
        event: tk.Event,
        subtask_id: int,
        start_idx: int,
    ) -> None:
        if len(self._subtask_rows) < 2:
            return
        self._stop_drag_autoscroll()
        self._drag_subtask_id = subtask_id
        self._drag_start_index = start_idx
        self._drag_target_index = start_idx
        self._drag_highlight_index = start_idx
        self._drag_start_y = event.y_root
        self._drag_last_y_root = event.y_root
        self._drag_moved = False

        if 0 <= start_idx < len(self._subtask_rows):
            rf = self._subtask_rows[start_idx][1]
            if rf.winfo_exists():
                rf.configure(border_width=2, border_color="#2563eb")

    def _refresh_drag_target(self, y_root: int) -> None:
        """Определяет целевую позицию под курсором и подсвечивает рамки (только при смене цели)."""
        if self._drag_subtask_id is None or not self._drag_moved:
            return

        target_idx = len(self._subtask_rows) - 1
        for i, (_sid, rf) in enumerate(self._subtask_rows):
            if not rf.winfo_exists():
                continue
            if y_root <= rf.winfo_rooty() + rf.winfo_height():
                target_idx = i
                break

        self._drag_target_index = target_idx
        if target_idx == self._drag_highlight_index:
            return
        self._drag_highlight_index = target_idx

        palette = self._get_palette()
        for i, (_sid, rf) in enumerate(self._subtask_rows):
            if not rf.winfo_exists():
                continue
            if i == target_idx and target_idx != self._drag_start_index:
                rf.configure(border_width=2, border_color="#16a34a")
            elif i == self._drag_start_index:
                rf.configure(border_width=2, border_color="#2563eb")
            else:
                rf.configure(border_width=1, border_color=self._active_detail_border or palette["item_border"])

        if target_idx != self._drag_start_index:
            self._set_status(
                f"Перемещение этапа №{self._drag_start_index + 1} → на позицию №{target_idx + 1} (отпустите кнопку мыши)"
            )
        else:
            self._set_status(
                f"Этап №{self._drag_start_index + 1} остаётся на текущей позиции"
            )

    def _on_subtask_drag_motion(self, event: tk.Event) -> None:
        if self._drag_subtask_id is None or len(self._subtask_rows) < 2:
            return
        self._drag_last_y_root = event.y_root
        if abs(event.y_root - self._drag_start_y) > 6:
            self._drag_moved = True
        if not self._drag_moved:
            return

        self._update_drag_autoscroll(event.y_root)
        self._refresh_drag_target(event.y_root)

    def _on_subtask_drag_release(self, _event: tk.Event) -> None:
        self._stop_drag_autoscroll()
        sid = self._drag_subtask_id
        start_idx = self._drag_start_index
        target_idx = self._drag_target_index
        moved = self._drag_moved

        self._drag_subtask_id = None
        self._drag_start_index = -1
        self._drag_target_index = -1
        self._drag_highlight_index = -1
        self._drag_moved = False

        self._reset_subtask_drag_visuals()
        if sid is not None and moved and 0 <= target_idx != start_idx:
            self._move_subtask_to_index(sid, target_idx)

    def _restore_subtask_scroll(self, offset: float, generation: int) -> None:
        if generation != self._subtask_scroll_restore_gen:
            return
        canvas = getattr(self.scroll_subtasks, "_parent_canvas", None)
        if canvas is None:
            return
        try:
            if canvas.winfo_exists():
                canvas_scroll_to_offset(canvas, offset)
        except tk.TclError:
            pass

    def _render_subtasks(self, task_id: int, keep_scroll: bool = False) -> None:
        self._dirty_tabs.discard(self.TAB_SUBTASKS)
        # Запоминаем позицию прокрутки до пересоздания карточек (чекбокс, комментарий, ▲▼ и т.п.)
        self._subtask_scroll_restore_gen += 1
        restore_gen = self._subtask_scroll_restore_gen
        saved_offset = 0.0
        if keep_scroll:
            saved_canvas = getattr(self.scroll_subtasks, "_parent_canvas", None)
            if saved_canvas is not None:
                saved_offset = canvas_scroll_offset(saved_canvas)

        self._stop_drag_autoscroll()
        self._subtask_displays.clear()
        self._subtask_rows.clear()
        self._drag_subtask_id = None
        self._drag_start_index = -1
        self._drag_target_index = -1
        self._drag_highlight_index = -1
        self._drag_moved = False

        for child in self.scroll_subtasks.winfo_children():
            child.destroy()

        palette = self._get_palette()
        scroll_bg = self._active_detail_bg or palette["scroll_bg"]
        item_border = self._active_detail_border or palette["item_border"]
        scroll_canvas = getattr(self.scroll_subtasks, "_parent_canvas", None)

        subtasks = self.db.get_subtasks(task_id)
        done_cnt = sum(1 for s in subtasks if s["is_done"])
        total_cnt = len(subtasks)

        self._update_subtasks_progress_widgets(done_cnt, total_cnt)

        if not subtasks:
            ctk.CTkLabel(
                self.scroll_subtasks,
                text="Промежуточных этапов пока нет.\nДобавьте первый шаг выше (например: «Запросить выписку ЕГРН»).",
                fg_color=scroll_bg,
                bg_color=scroll_bg,
                text_color=palette["muted_text"],
                justify="center",
            ).grid(row=0, column=0, pady=24, padx=10)
            self.scroll_subtasks.sync_layout(reset_scroll=True)
            return

        def _forward_wheel(ev: tk.Event) -> str:
            if scroll_canvas is not None:
                smooth_wheel_scroll(scroll_canvas, ev)
            return "break"

        for idx, sub in enumerate(subtasks):
            sub_id = int(sub["id"])
            comment_markup = (sub.get("comment") or "").strip()
            has_comment = bool(strip_rich_markup(comment_markup).strip())

            row_frame = ctk.CTkFrame(
                self.scroll_subtasks,
                fg_color=palette["item_bg"],
                bg_color=scroll_bg,
                border_width=1,
                border_color=item_border,
                corner_radius=7,
            )
            row_frame.grid(row=idx, column=0, sticky="ew", pady=(0, 7), padx=2)
            row_frame.grid_columnconfigure(0, weight=1)
            self._subtask_rows.append((sub_id, row_frame))

            # Строка 0: компактная шапка этапа (номер/перетаскивание, чекбокс, статус и кнопки действий)
            fonts = self._ui_fonts
            item_bg = palette["item_bg"]
            top_bar = tk.Frame(row_frame, bg=item_bg, bd=0, highlightthickness=0)
            top_bar.grid(row=0, column=0, sticky="ew", padx=7, pady=(6, 3))
            top_bar.grid_columnconfigure(2, weight=1)

            drag_handle = ctk.CTkLabel(
                top_bar,
                text=f"⋮ {idx + 1}",
                width=36,
                height=24,
                corner_radius=5,
                fg_color=("#e2e8f0", "#263247"),
                bg_color=item_bg,
                text_color=("#334155", "#cbd5e1"),
                font=fonts["f11b"],
                cursor="fleur" if total_cnt > 1 else "arrow",
            )
            drag_handle.grid(row=0, column=0, sticky="w", padx=(0, 6))
            drag_handle.bind("<MouseWheel>", _forward_wheel, add="+")
            if total_cnt > 1:
                drag_handle.bind(
                    "<ButtonPress-1>",
                    lambda e, sid=sub_id, i=idx: self._on_subtask_drag_start(e, sid, i),
                    add="+",
                )
                drag_handle.bind("<B1-Motion>", self._on_subtask_drag_motion, add="+")
                drag_handle.bind("<ButtonRelease-1>", self._on_subtask_drag_release, add="+")

            var = tk.BooleanVar(value=bool(sub["is_done"]))
            text_color = (
                palette["muted_text"]
                if sub["is_done"]
                else palette["label_fg"]
            )

            cb = ctk.CTkCheckBox(
                top_bar,
                text="Выполнен" if sub["is_done"] else "В работе",
                checkbox_width=19,
                checkbox_height=19,
                border_width=2,
                border_color=("#64748b", "#64748b"),
                fg_color=("#16a34a", "#16a34a") if sub["is_done"] else ("#2563eb", "#2563eb"),
                hover_color=("#15803d", "#22c55e") if sub["is_done"] else ("#1d4ed8", "#3b82f6"),
                checkmark_color="#ffffff",
                font=fonts["f11b"] if sub["is_done"] else fonts["f11"],
                text_color=("#15803d", "#4ade80") if sub["is_done"] else palette["muted_text"],
                variable=var,
                bg_color=item_bg,
                command=lambda sid=sub_id, v=var: self._toggle_subtask(sid, v.get()),
            )
            cb.grid(row=0, column=1, sticky="w")

            sub_dl_ru = sub.get("deadline_ru") or ""
            is_dark_m = self.appearance_mode == "Dark"
            if sub_dl_ru:
                if sub.get("is_overdue"):
                    sdl_bg, sdl_fg = ("#7f1d1d", "#fecdd3") if is_dark_m else ("#fee2e2", "#991b1b")
                    sdl_lbl = f" ⏱ {sub_dl_ru} (-{abs(int(sub['days_left']))}д) "
                elif sub.get("is_burning"):
                    sdl_bg, sdl_fg = ("#78350f", "#fde68a") if is_dark_m else ("#fef3c7", "#92400e")
                    d_tag = "сег." if sub["days_left"] == 0 else f"+{sub['days_left']}д"
                    sdl_lbl = f" ⏱ {sub_dl_ru} ({d_tag}) "
                else:
                    sdl_bg, sdl_fg = ("#1e3a5f", "#93c5fd") if is_dark_m else ("#e8f1fc", "#1e40af")
                    sdl_lbl = f" 📅 {sub_dl_ru} "
            else:
                sdl_bg, sdl_fg = ("#1a2230", "#64748b") if is_dark_m else ("#f1f5f9", "#64748b")
                sdl_lbl = " + срок "

            lbl_sub_dl = ctk.CTkLabel(
                top_bar,
                text=sdl_lbl,
                font=fonts["f10b"] if sub_dl_ru else fonts["f10"],
                fg_color=sdl_bg,
                bg_color=item_bg,
                text_color=sdl_fg,
                corner_radius=5,
                height=21,
                cursor="hand2",
            )
            lbl_sub_dl.grid(row=0, column=2, sticky="w", padx=(8, 4))
            lbl_sub_dl.bind("<Button-1>", lambda _e, sid=sub_id, cur=sub_dl_ru: self._pick_existing_subtask_deadline(sid, cur))
            lbl_sub_dl.bind("<MouseWheel>", _forward_wheel, add="+")

            actions_box = tk.Frame(top_bar, bg=item_bg, bd=0, highlightthickness=0)
            actions_box.grid(row=0, column=3, sticky="e")

            is_first = idx == 0
            is_last = idx == total_cnt - 1

            btn_up = ctk.CTkButton(
                actions_box,
                text="▲",
                width=24,
                height=24,
                border_width=1,
                border_color=("#cbd5e1", "#2a3548") if is_first else ("#94a3b8", "#475569"),
                font=fonts["f10b"],
                fg_color=("#f1f5f9", "#1a2230") if is_first else ("#f8fafc", "#263247"),
                hover_color=("#dbeafe", "#334155"),
                text_color=("#0f172a", "#f8fafc"),
                text_color_disabled=("#cbd5e1", "#475569"),
                bg_color=item_bg,
                state="disabled" if is_first else "normal",
                command=lambda sid=sub_id: self._move_subtask(sid, -1),
            )
            btn_up.pack(side="left", padx=(0, 2))
            attach_tooltip(btn_up, "Переместить этап выше")

            btn_down = ctk.CTkButton(
                actions_box,
                text="▼",
                width=24,
                height=24,
                border_width=1,
                border_color=("#cbd5e1", "#2a3548") if is_last else ("#94a3b8", "#475569"),
                font=fonts["f10b"],
                fg_color=("#f1f5f9", "#1a2230") if is_last else ("#f8fafc", "#263247"),
                hover_color=("#dbeafe", "#334155"),
                text_color=("#0f172a", "#f8fafc"),
                text_color_disabled=("#cbd5e1", "#475569"),
                bg_color=item_bg,
                state="disabled" if is_last else "normal",
                command=lambda sid=sub_id: self._move_subtask(sid, +1),
            )
            btn_down.pack(side="left", padx=(0, 4))
            attach_tooltip(btn_down, "Переместить этап ниже")

            btn_comm = ctk.CTkButton(
                actions_box,
                text="Комм.",
                image=get_ui_icon("comment", "amber" if has_comment else "slate", 12),
                compound="left",
                width=70,
                height=24,
                border_width=1,
                border_color=("#d97706", "#b45309") if has_comment else ("#94a3b8", "#475569"),
                font=fonts["f11b"] if has_comment else fonts["f11"],
                fg_color=("#fef3c7", "#3b2c12") if has_comment else ("#f8fafc", "#263247"),
                hover_color=("#fde68a", "#4d3816") if has_comment else ("#dbeafe", "#334155"),
                text_color=("#92400e", "#fbbf24") if has_comment else ("#0f172a", "#f8fafc"),
                bg_color=item_bg,
                command=lambda s=dict(sub), i=idx: self._open_subtask_comment(s, i),
            )
            btn_comm.pack(side="left", padx=(0, 4))
            attach_tooltip(btn_comm, "Комментарий к выполнению этапа\nДобавить или изменить примечание о ходе исполнения шага")

            btn_view = ctk.CTkButton(
                actions_box,
                text="Ред.",
                image=get_ui_icon("edit", "slate", 12),
                compound="left",
                width=58,
                height=24,
                border_width=1,
                border_color=("#94a3b8", "#475569"),
                font=fonts["f11"],
                fg_color=("#f8fafc", "#263247"),
                hover_color=("#dbeafe", "#334155"),
                text_color=("#0f172a", "#f8fafc"),
                bg_color=item_bg,
                command=lambda s=dict(sub), i=idx, tot=total_cnt: self._open_subtask_detail(s, i, tot),
            )
            btn_view.pack(side="left", padx=(0, 4))
            attach_tooltip(btn_view, "Редактировать этап\nИзменить текст, форматирование, промежуточный срок и позицию этапа")

            btn_del = ctk.CTkButton(
                actions_box,
                text="",
                image=get_ui_icon("trash", "red", 13),
                width=26,
                height=24,
                fg_color="transparent",
                bg_color=palette["item_bg"],
                hover_color=("#fee2e2", "#7f1d1d"),
                command=lambda sid=sub_id: self._delete_subtask(sid),
            )
            btn_del.pack(side="left")
            attach_tooltip(btn_del, "Удалить этап из чек-листа")

            # Строка 1: текст этапа во всю ширину карточки
            rt_display = RichTextDisplay(
                row_frame,
                markup=sub["title"],
                theme_mode=self.appearance_mode,
                bg_color=palette["item_bg"],
                fg_color=text_color,
                is_done=bool(sub["is_done"]),
                on_click=lambda s=dict(sub), i=idx, tot=total_cnt: self._open_subtask_detail(s, i, tot),
                scroll_canvas=scroll_canvas,
                font_px=12,
            )
            rt_display.grid(
                row=1,
                column=0,
                sticky="ew",
                padx=10,
                pady=(2, 4 if has_comment else 7),
            )
            self._subtask_displays.append(rt_display)

            # Строка 2: блок пользовательского комментария к выполнению этапа (если заполнен)
            if has_comment:
                comm_frame = ctk.CTkFrame(
                    row_frame,
                    height=10,
                    fg_color=palette["comment_bg"],
                    bg_color=palette["item_bg"],
                    border_width=1,
                    border_color=palette["comment_border"],
                    corner_radius=6,
                )
                comm_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 8))
                comm_frame.grid_columnconfigure(1, weight=1)

                accent_strip = ctk.CTkFrame(
                    comm_frame,
                    width=4,
                    height=10,
                    corner_radius=2,
                    fg_color=palette["comment_border"],
                    bg_color=palette["comment_bg"],
                )
                accent_strip.grid(row=0, column=0, rowspan=2, sticky="ns", padx=(5, 6), pady=5)

                lbl_comm_hdr = ctk.CTkLabel(
                    comm_frame,
                    text="Комментарий к выполнению:",
                    height=16,
                    font=fonts["f10b"],
                    fg_color=palette["comment_bg"],
                    bg_color=palette["comment_bg"],
                    text_color=palette["comment_title"],
                    anchor="w",
                    cursor="hand2",
                )
                lbl_comm_hdr.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=(4, 1))
                lbl_comm_hdr.bind(
                    "<Button-1>",
                    lambda _e, s=dict(sub), i=idx: self._open_subtask_comment(s, i),
                    add="+",
                )
                lbl_comm_hdr.bind("<MouseWheel>", _forward_wheel, add="+")

                rt_comm = RichTextDisplay(
                    comm_frame,
                    markup=comment_markup,
                    theme_mode=self.appearance_mode,
                    bg_color=palette["comment_bg"],
                    fg_color=palette["comment_fg"],
                    is_done=False,
                    on_click=lambda s=dict(sub), i=idx: self._open_subtask_comment(s, i),
                    scroll_canvas=scroll_canvas,
                    font_px=12,
                )
                rt_comm.grid(row=1, column=1, sticky="ew", padx=(0, 8), pady=(0, 5))
                self._subtask_displays.append(rt_comm)

        self.scroll_subtasks.sync_layout(reset_scroll=not keep_scroll)
        self._update_subtask_wraplengths(force=True)
        self.scroll_subtasks.sync_layout(reset_scroll=not keep_scroll)
        self.after(45, lambda ks=keep_scroll: (self._update_subtask_wraplengths(force=True), self.scroll_subtasks.sync_layout(reset_scroll=not ks)))

        if keep_scroll and saved_offset > 0:
            # Высоты длинных текстов устаканиваются за 2 прохода, поэтому позицию возвращаем плавно
            for delay_ms in (20, 80, 180):
                self.after(
                    delay_ms,
                    lambda off=saved_offset, gen=restore_gen: self._restore_subtask_scroll(off, gen),
                )

    def _update_subtasks_progress_widgets(self, done_cnt: int, total_cnt: int) -> None:
        ratio = (done_cnt / total_cnt) if total_cnt > 0 else 0.0
        pct = int(round(ratio * 100))
        self.progress_subtasks.set(ratio)
        self.lbl_subtask_progress.configure(
            text=f"Прогресс этапов: {done_cnt} из {total_cnt} ({pct}%)"
        )
        self._update_tab_badge(self.TAB_SUBTASKS, f"({done_cnt}/{total_cnt})" if total_cnt > 0 else "")

    def _on_task_modified_in_place(self, task_id: int) -> None:
        """
        Синхронизирует метку последнего изменения, бейджи и порядок задачи в Реестре после
        правок в этапах, документах или журнале. Если включена сортировка по последнему изменению,
        изменённая карточка сразу поднимается на 1-е место (без лишней перерисовки, если она уже сверху).
        """
        fresh = self.db.get_task_by_id(task_id)
        if fresh is None:
            return

        if task_id == self.current_task_id and not self.is_creating_new:
            upd_disp = fresh.get("updated_at_display") or fresh.get("updated_at") or "—"
            self.lbl_detail_meta.configure(
                text=f"Созд.: {fresh['created_at']}  •  Обн.: {upd_disp}"
            )

        old_idx: Optional[int] = None
        old_att_cnt: int = 0
        for idx, item in enumerate(self.displayed_tasks):
            if int(item["id"]) == int(task_id):
                old_idx = idx
                old_att_cnt = int(item.get("attachments_count") or 0)
                item.update(
                    {
                        "updated_at": fresh["updated_at"],
                        "updated_at_sort": fresh["updated_at_sort"],
                        "updated_at_display": fresh["updated_at_display"],
                        "updated_date_ru": fresh["updated_date_ru"],
                        "subtasks_done": fresh["subtasks_done"],
                        "subtasks_total": fresh["subtasks_total"],
                        "subtasks_label": fresh["subtasks_label"],
                        "attachments_count": fresh["attachments_count"],
                        "logs_count": fresh["logs_count"],
                    }
                )
                break

        if old_idx is None:
            return

        new_att_cnt = int(fresh.get("attachments_count") or 0)
        att_visibility_changed = (old_att_cnt == 0) != (new_att_cnt == 0)

        reordered = False
        if self.sort_column in ("updated_at", "subtasks"):
            old_order = [int(t["id"]) for t in self.displayed_tasks]
            self._sort_tasks_in_place(self.displayed_tasks)
            new_order = [int(t["id"]) for t in self.displayed_tasks]
            reordered = (old_order != new_order)

        if reordered or att_visibility_changed:
            scroll_top = (self.sort_column == "updated_at" and self.sort_reverse)
            self._render_tree_rows(keep_selection_id=task_id, keep_scroll=not scroll_top)
            return

        iid = str(task_id)
        if self.tree.exists(iid):
            values = list(self.tree.item(iid, "values"))
            col_indices = {col[0]: i for i, col in enumerate(self.TREE_COLUMNS)}
            upd_col = col_indices.get("updated_at")
            if upd_col is not None and len(values) > upd_col:
                values[upd_col] = (fresh.get("updated_at_display") or "—").replace(" ", "\n")
            sub_col = col_indices.get("subtasks")
            if sub_col is not None and len(values) > sub_col:
                values[sub_col] = fresh.get("subtasks_label", "—")
            self.tree.item(iid, values=values)

        card_info = self._task_card_widgets.get(task_id)
        if card_info:
            lbl_upd = card_info.get("lbl_updated")
            if lbl_upd is not None and lbl_upd.winfo_exists():
                lbl_upd.configure(text=f"Изм.: {fresh.get('updated_at_display') or '—'}")
            lbl_sub = card_info.get("lbl_subtasks")
            if lbl_sub is not None and lbl_sub.winfo_exists():
                sub_bg, sub_fg = self._get_badge_colors("subtasks", "", fresh)
                lbl_sub.configure(
                    text=f" Этапы: {fresh.get('subtasks_label', '—')} ",
                    fg_color=sub_bg,
                    text_color=sub_fg,
                )
            lbl_files = card_info.get("lbl_files")
            if lbl_files is not None and lbl_files.winfo_exists() and new_att_cnt > 0:
                lbl_files.configure(text=f" Файлов: {new_att_cnt} ")

    def _sync_tree_subtasks_cell(self, task_id: int) -> None:
        self._on_task_modified_in_place(task_id)

    def _refresh_subtask_input_colors(self) -> None:
        if not hasattr(self, "txt_new_subtask"):
            return
        palette = self._get_palette()
        color = palette["muted_text"] if self._subtask_placeholder_active else palette["label_fg"]
        self.txt_new_subtask.configure(text_color=color)

    def _show_subtask_placeholder(self) -> None:
        if not hasattr(self, "txt_new_subtask"):
            return
        prev_state = self.txt_new_subtask.cget("state")
        if prev_state == "disabled":
            self.txt_new_subtask.configure(state="normal")
        self.txt_new_subtask.delete("1.0", "end")
        self.txt_new_subtask.insert("1.0", self._subtask_placeholder_text)
        self._subtask_placeholder_active = True
        self._refresh_subtask_input_colors()
        self._last_subtask_input_height = SUBTASK_INPUT_MIN_HEIGHT
        self.txt_new_subtask.configure(height=SUBTASK_INPUT_MIN_HEIGHT)
        try:
            self.txt_new_subtask._textbox.yview_moveto(0.0)
        except tk.TclError:
            pass
        if not self._subtask_input_enabled:
            self.txt_new_subtask.configure(state="disabled")

    def _hide_subtask_placeholder(self) -> None:
        if not self._subtask_placeholder_active or not self._subtask_input_enabled:
            return
        self.txt_new_subtask.configure(state="normal")
        self.txt_new_subtask.delete("1.0", "end")
        self._subtask_placeholder_active = False
        self._refresh_subtask_input_colors()

    def _get_new_subtask_text(self) -> str:
        if self._subtask_placeholder_active:
            return ""
        return self.txt_new_subtask.get("1.0", "end-1c").strip()

    def _on_subtask_input_focus_in(self, _event: tk.Event) -> None:
        self._hide_subtask_placeholder()
        self._schedule_subtask_input_resize()

    def _on_subtask_input_focus_out(self, _event: tk.Event) -> None:
        if not self._get_new_subtask_text():
            self._show_subtask_placeholder()

    def _on_subtask_input_paste(self, _event: tk.Event) -> None:
        self._hide_subtask_placeholder()
        self.after(15, self._update_subtask_input_height)

    def _on_subtask_input_configure(self, event: tk.Event) -> None:
        width = int(getattr(event, "width", 0) or 0)
        if width < 40 or width == self._last_subtask_input_width:
            return
        self._last_subtask_input_width = width
        self._schedule_subtask_input_resize()

    def _on_subtask_input_return(self, event: tk.Event) -> Optional[str]:
        # Shift+Enter — перенос строки внутри поля; обычный Enter — добавление этапа
        if event.state & 0x0001:
            self.after(10, self._update_subtask_input_height)
            return None
        self._add_subtask()
        return "break"

    def _on_subtask_ctrl_return(self, _event: tk.Event) -> str:
        self._add_subtask()
        return "break"

    def _schedule_subtask_input_resize(self, _event: Optional[tk.Event] = None) -> None:
        if self._subtask_input_resize_after_id is not None:
            self.after_cancel(self._subtask_input_resize_after_id)
        self._subtask_input_resize_after_id = self.after(12, self._update_subtask_input_height)

    def _update_subtask_input_height(self) -> None:
        self._subtask_input_resize_after_id = None
        if not hasattr(self, "txt_new_subtask") or not self.txt_new_subtask.winfo_exists():
            return

        inner = self.txt_new_subtask._textbox
        if self._subtask_placeholder_active:
            target_height = SUBTASK_INPUT_MIN_HEIGHT
        else:
            raw_text = inner.get("1.0", "end-1c")
            if not raw_text:
                target_height = SUBTASK_INPUT_MIN_HEIGHT
            else:
                display_lines = 0
                ypix_logical = 0.0
                scaling = 1.0
                try:
                    get_sc = getattr(self.txt_new_subtask, "_get_widget_scaling", None)
                    if callable(get_sc):
                        sc_val = float(get_sc())
                        if sc_val > 0:
                            scaling = sc_val
                except Exception:
                    scaling = 1.0

                try:
                    # "1.0" -> "end" включает финальный перенос строки tk.Text,
                    # поэтому для 2 перенесённых строк возвращает 2 (а не 1, как с "end-1c").
                    cnt = inner.count("1.0", "end", "displaylines")
                    if isinstance(cnt, tuple) and cnt and cnt[0]:
                        display_lines = int(cnt[0])
                    elif isinstance(cnt, int) and cnt > 0:
                        display_lines = cnt
                except Exception:
                    display_lines = 0

                try:
                    yp = inner.count("1.0", "end", "ypixels")
                    yp_val = int(yp[0]) if (isinstance(yp, tuple) and yp and yp[0]) else (
                        int(yp) if isinstance(yp, int) else 0
                    )
                    if yp_val > 0:
                        ypix_logical = yp_val / scaling
                except Exception:
                    ypix_logical = 0.0

                if display_lines <= 0:
                    width_px = max(180, inner.winfo_width())
                    try:
                        fnt = tkfont.Font(font=inner.cget("font"))
                        avg_char_px = max(6.0, fnt.measure("абвгдежзий") / 10.0)
                    except Exception:
                        avg_char_px = 8.0
                    cpl = max(18, int((width_px - 12) / avg_char_px))
                    display_lines = sum(
                        max(1, (len(line) + cpl - 1) // cpl) for line in raw_text.split("\n")
                    )

                display_lines = max(1, display_lines)
                height_by_lines = 26 + display_lines * 22
                height_by_px = int(round(ypix_logical)) + 26 if ypix_logical > 0 else 0
                target_height = min(
                    SUBTASK_INPUT_MAX_HEIGHT,
                    max(SUBTASK_INPUT_MIN_HEIGHT, height_by_lines, height_by_px),
                )

        if target_height != self._last_subtask_input_height:
            self._last_subtask_input_height = target_height
            self.txt_new_subtask.configure(height=target_height)

        def _sync_subtask_view(th: int = target_height) -> None:
            if not hasattr(self, "txt_new_subtask") or not self.txt_new_subtask.winfo_exists():
                return
            try:
                if th < SUBTASK_INPUT_MAX_HEIGHT:
                    self.txt_new_subtask._textbox.yview_moveto(0.0)
                else:
                    self.txt_new_subtask._textbox.see("insert")
            except tk.TclError:
                pass

        self.after_idle(_sync_subtask_view)

    def _add_subtask(self) -> None:
        if self.current_task_id is None:
            return
        text = self._get_new_subtask_text()
        if not text:
            return
        try:
            sub_dl = (
                self.entry_new_subtask_deadline.get().strip()
                if hasattr(self, "entry_new_subtask_deadline")
                else ""
            )
            self.db.add_subtask(self.current_task_id, text, deadline=sub_dl)
            self.txt_new_subtask.delete("1.0", "end")
            if hasattr(self, "entry_new_subtask_deadline"):
                self.entry_new_subtask_deadline.delete(0, "end")
            self._subtask_placeholder_active = False
            self._last_subtask_input_height = SUBTASK_INPUT_MIN_HEIGHT
            self.txt_new_subtask.configure(height=SUBTASK_INPUT_MIN_HEIGHT)
            self._refresh_subtask_input_colors()
            self._render_subtasks(self.current_task_id)
            self._sync_tree_subtasks_cell(self.current_task_id)
            self._set_status(f"Добавлен этап к задаче #{self.current_task_id}.")
        except ValueError as exc:
            messagebox.showwarning("Этап", str(exc))

    def _toggle_subtask(self, subtask_id: int, is_done: bool) -> None:
        task_id = self.db.toggle_subtask(subtask_id, is_done)
        if task_id is None:
            return
        self._render_subtasks(task_id, keep_scroll=True)
        self._refresh_all(keep_selection_id=task_id, keep_scroll=True)

    def _delete_subtask(self, subtask_id: int) -> None:
        task_id = self.db.delete_subtask(subtask_id)
        if task_id is None:
            return
        self._render_subtasks(task_id, keep_scroll=True)
        self._refresh_all(keep_selection_id=task_id, keep_scroll=True)

    # -------------------------------------------------------------------------
    # Вкладка 3: Документы и вложения (attachments)
    # -------------------------------------------------------------------------

    def _render_attachments(self, task_id: int) -> None:
        self._dirty_tabs.discard(self.TAB_DOCS)
        for child in self.scroll_docs.winfo_children():
            child.destroy()

        palette = self._get_palette()
        scroll_bg = self._active_detail_bg or palette["scroll_bg"]
        item_border = self._active_detail_border or palette["item_border"]
        item_bg = palette["item_bg"]
        fonts = self._ui_fonts

        attachments = self.db.get_attachments(task_id)
        self._update_tab_badge(self.TAB_DOCS, f"({len(attachments)})" if attachments else "")
        if not attachments:
            ctk.CTkLabel(
                self.scroll_docs,
                text="К задаче еще не прикреплены документы.\nФайлы автоматически копируются в портативную папку attachments/.",
                fg_color=scroll_bg,
                bg_color=scroll_bg,
                text_color=palette["muted_text"],
                justify="center",
            ).grid(row=0, column=0, pady=24, padx=10)
            self.scroll_docs.sync_layout(reset_scroll=True)
            return

        for idx, att in enumerate(attachments):
            row_frame = ctk.CTkFrame(
                self.scroll_docs,
                fg_color=item_bg,
                bg_color=scroll_bg,
                border_width=1,
                border_color=item_border,
                corner_radius=6,
            )
            row_frame.grid(row=idx, column=0, sticky="ew", pady=(0, 6), padx=2)
            row_frame.grid_columnconfigure(0, weight=1)

            info_box = tk.Frame(row_frame, bg=item_bg, bd=0, highlightthickness=0)
            info_box.grid(row=0, column=0, sticky="ew", padx=8, pady=6)
            info_box.grid_columnconfigure(0, weight=1)

            name_text = att["filename"] if att["exists"] else f"{att['filename']} [файл отсутствует]"
            name_color = palette["label_fg"] if att["exists"] else ("#dc2626", "#f87171")

            ctk.CTkLabel(
                info_box,
                text=name_text,
                font=fonts["f12b"],
                fg_color=item_bg,
                bg_color=item_bg,
                text_color=name_color,
                anchor="w",
                wraplength=230,
                justify="left",
            ).grid(row=0, column=0, sticky="w")

            ctk.CTkLabel(
                info_box,
                text=f"Добавлен: {att['added_at']}",
                font=fonts["f11"],
                fg_color=item_bg,
                bg_color=item_bg,
                text_color=palette["muted_text"],
                anchor="w",
            ).grid(row=1, column=0, sticky="w")

            actions_box = tk.Frame(row_frame, bg=item_bg, bd=0, highlightthickness=0)
            actions_box.grid(row=0, column=1, sticky="e", padx=(4, 8), pady=6)

            btn_att_open = ctk.CTkButton(
                actions_box,
                text="Открыть",
                image=get_ui_icon("folder", "white", 13),
                compound="left",
                width=88,
                height=28,
                bg_color=item_bg,
                font=fonts["f12"],
                command=lambda p=att["abs_path"]: open_path_in_os(p),
            )
            btn_att_open.pack(side="left", padx=(0, 4))
            attach_tooltip(btn_att_open, f"Открыть файл «{att['filename']}» в программе по умолчанию")

            btn_att_del = ctk.CTkButton(
                actions_box,
                text="Удалить",
                image=get_ui_icon("trash", "white", 13),
                compound="left",
                width=86,
                height=28,
                bg_color=item_bg,
                font=fonts["f12"],
                fg_color=("#dc2626", "#b91c1c"),
                hover_color=("#b91c1c", "#991b1b"),
                command=lambda aid=att["id"], fn=att["filename"]: self._delete_attachment(aid, fn),
            )
            btn_att_del.pack(side="left")
            attach_tooltip(btn_att_del, f"Удалить документ «{att['filename']}» из задачи")

        self.scroll_docs.sync_layout(reset_scroll=True)

    def _attach_files(self) -> None:
        if self.current_task_id is None:
            return
        file_paths = filedialog.askopenfilenames(
            title="Выберите документы для прикрепления к задаче"
        )
        if not file_paths:
            return

        added_count = 0
        errors: list[str] = []
        for path in file_paths:
            try:
                self.db.add_attachment(self.current_task_id, path)
                added_count += 1
            except Exception as exc:
                errors.append(f"{os.path.basename(path)}: {exc}")

        self._render_attachments(self.current_task_id)
        self._dirty_tabs.add(self.TAB_LOGS)
        l_cnt = self.db.get_logs_count(self.current_task_id)
        self._update_tab_badge(self.TAB_LOGS, f"({l_cnt})" if l_cnt > 0 else "")
        if added_count > 0:
            self._on_task_modified_in_place(self.current_task_id)
        self._set_status(f"Прикреплено файлов: {added_count} (задача #{self.current_task_id}).")

        if errors:
            messagebox.showerror(
                "Частичная ошибка копирования",
                "Не удалось прикрепить следующие файлы:\n\n" + "\n".join(errors),
            )

    def _open_task_folder(self) -> None:
        if self.current_task_id is None:
            return
        folder = self.db.get_task_attachments_dir(self.current_task_id, ensure_exists=True)
        open_path_in_os(folder)

    def _delete_attachment(self, attachment_id: int, filename: str) -> None:
        if self.current_task_id is None:
            return
        confirmed = messagebox.askyesno(
            "Удаление документа",
            f"Удалить прикрепленный файл «{filename}» с диска и из карточки задачи?",
        )
        if not confirmed:
            return
        self.db.delete_attachment(attachment_id)
        self._render_attachments(self.current_task_id)
        self._dirty_tabs.add(self.TAB_LOGS)
        l_cnt = self.db.get_logs_count(self.current_task_id)
        self._update_tab_badge(self.TAB_LOGS, f"({l_cnt})" if l_cnt > 0 else "")
        self._on_task_modified_in_place(self.current_task_id)
        self._set_status(f"Документ «{filename}» удален.")

    # -------------------------------------------------------------------------
    # Вкладка 4: Журнал хода работы (logs)
    # -------------------------------------------------------------------------

    def _open_log_detail(self, entry: dict[str, Any]) -> None:
        log_id = int(entry["id"])
        RichTextModalDialog(
            parent=self,
            window_title="Просмотр и редактирование записи журнала",
            heading="Запись журнала хода работы",
            initial_markup=entry.get("note", ""),
            on_save=lambda markup: self._save_log_edit(log_id, markup),
            badge_text=entry.get("created_at", ""),
            save_btn_text="Сохранить (Ctrl+Enter)",
            allow_empty=False,
            empty_warning="Текст записи в журнал не может быть пустым.",
        )

    def _save_log_edit(self, log_id: int, new_note: str) -> None:
        try:
            task_id = self.db.update_log(log_id, new_note)
            if task_id is None:
                return
            self._render_logs(task_id)
            self._on_task_modified_in_place(task_id)
            self._set_status(f"Запись журнала в задаче #{task_id} обновлена.")
        except ValueError as exc:
            messagebox.showwarning("Журнал", str(exc))

    def _render_logs(self, task_id: int) -> None:
        self._dirty_tabs.discard(self.TAB_LOGS)
        self._log_displays.clear()
        for child in self.scroll_logs.winfo_children():
            child.destroy()

        palette = self._get_palette()
        scroll_bg = self._active_detail_bg or palette["scroll_bg"]
        item_border = self._active_detail_border or palette["item_border"]
        log_bg = palette["log_bg"]
        scroll_canvas = getattr(self.scroll_logs, "_parent_canvas", None)
        fonts = self._ui_fonts

        logs = self.db.get_logs(task_id)
        self._update_tab_badge(self.TAB_LOGS, f"({len(logs)})" if logs else "")
        if not logs:
            ctk.CTkLabel(
                self.scroll_logs,
                text="Записей в журнале хода работы пока нет.",
                fg_color=scroll_bg,
                bg_color=scroll_bg,
                text_color=palette["muted_text"],
            ).grid(row=0, column=0, pady=24, padx=10)
            self.scroll_logs.sync_layout(reset_scroll=True)
            return

        for idx, entry in enumerate(logs):
            card = ctk.CTkFrame(
                self.scroll_logs,
                fg_color=log_bg,
                bg_color=scroll_bg,
                border_width=1,
                border_color=item_border,
                corner_radius=6,
            )
            card.grid(row=idx, column=0, sticky="ew", pady=(0, 6), padx=2)
            card.grid_columnconfigure(0, weight=1)

            top_row = tk.Frame(card, bg=log_bg, bd=0, highlightthickness=0)
            top_row.grid(row=0, column=0, sticky="ew", padx=8, pady=(6, 2))
            top_row.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                top_row,
                text=entry["created_at"],
                font=fonts["f11b"],
                fg_color=log_bg,
                bg_color=log_bg,
                text_color=("#2563eb", "#60a5fa"),
                anchor="w",
            ).grid(row=0, column=0, sticky="w")

            log_btns = tk.Frame(top_row, bg=log_bg, bd=0, highlightthickness=0)
            log_btns.grid(row=0, column=1, sticky="e")

            btn_log_ed = ctk.CTkButton(
                log_btns,
                text="Ред.",
                image=get_ui_icon("edit", "slate", 12),
                compound="left",
                width=56,
                height=22,
                border_width=1,
                border_color=("#94a3b8", "#475569"),
                font=fonts["f10"],
                fg_color=("#f8fafc", "#263247"),
                hover_color=("#dbeafe", "#334155"),
                text_color=("#0f172a", "#f8fafc"),
                bg_color=log_bg,
                command=lambda ent=dict(entry): self._open_log_detail(ent),
            )
            btn_log_ed.pack(side="left", padx=(0, 4))
            attach_tooltip(btn_log_ed, "Редактировать запись журнала\nОткрыть модальный редактор с форматированием")

            btn_log_del = ctk.CTkButton(
                log_btns,
                text="",
                image=get_ui_icon("trash", "muted", 12),
                width=24,
                height=22,
                fg_color="transparent",
                bg_color=log_bg,
                hover_color=("#fee2e2", "#7f1d1d"),
                command=lambda lid=entry["id"]: self._delete_log_entry(lid),
            )
            btn_log_del.pack(side="left")
            attach_tooltip(btn_log_del, "Удалить запись из журнала")

            rt_log = RichTextDisplay(
                card,
                markup=entry["note"],
                theme_mode=self.appearance_mode,
                bg_color=log_bg,
                fg_color=palette["label_fg"],
                is_done=False,
                on_click=lambda ent=dict(entry): self._open_log_detail(ent),
                scroll_canvas=scroll_canvas,
                font_px=12,
            )
            rt_log.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
            self._log_displays.append(rt_log)

        self.scroll_logs.sync_layout(reset_scroll=True)
        self._update_log_wraplengths(force=True)
        self.scroll_logs.sync_layout(reset_scroll=True)
        self.after(45, lambda: (self._update_log_wraplengths(force=True), self.scroll_logs.sync_layout(reset_scroll=True)))

    def _add_log_entry(self) -> str:
        if self.current_task_id is None:
            return "break"
        note = serialize_rich_text_from_widget(self.txt_new_log._textbox)
        if not strip_rich_markup(note).strip():
            messagebox.showwarning("Журнал", "Введите текст записи для журнала хода работы.")
            return "break"

        self.db.add_log(self.current_task_id, note)
        self.txt_new_log.delete("1.0", "end")
        configure_rich_text_tags(self.txt_new_log._textbox, self.appearance_mode, fallback_px=12)
        self._render_logs(self.current_task_id)
        self._on_task_modified_in_place(self.current_task_id)
        self._set_status(f"Добавлена запись в журнал задачи #{self.current_task_id}.")
        return "break"

    def _delete_log_entry(self, log_id: int) -> None:
        if self.current_task_id is None:
            return
        if not messagebox.askyesno("Удаление записи", "Удалить выбранную запись из журнала?"):
            return
        self.db.delete_log(log_id)
        self._render_logs(self.current_task_id)
        self._on_task_modified_in_place(self.current_task_id)

    # -------------------------------------------------------------------------
    # Экспорт отчетов (CSV, HTML) и резервное копирование (.zip)
    # -------------------------------------------------------------------------

    def _build_filter_summary(self) -> str:
        parts: list[str] = []
        slice_labels = {
            "active": "Все в работе",
            "burning": "Горит (<= 3 дн.)",
            "overdue": "Просрочено",
            "procedural": "Процессуальный срок",
            "approval": "На согласовании",
            "completed": "Выполнено",
        }
        if self.focus_mode:
            parts.append("Режим концентрации (только «В работе»)")
            if self.active_dashboard_filter in slice_labels:
                parts.append(slice_labels[self.active_dashboard_filter])
        elif self.task_view_mode == "Выполненные":
            parts.append("Раздел: Выполненные")
        elif self.active_dashboard_filter in slice_labels:
            parts.append(slice_labels[self.active_dashboard_filter])
        else:
            parts.append("Раздел: Активные")
        if self.var_filter_cat.get() != "Все":
            parts.append(f"Категория: {self.var_filter_cat.get()}")
        if (not self.focus_mode) and self.var_filter_status.get() != "Все":
            parts.append(f"Статус: {self.var_filter_status.get()}")
        if self.var_filter_prio.get() != "Все":
            parts.append(f"Приоритет: {self.var_filter_prio.get()}")
        c_from_iso, c_to_iso = self._parse_created_date_filters()
        if c_from_iso and c_to_iso:
            parts.append(
                f"Создана: с {self.var_created_from.get().strip()} по {self.var_created_to.get().strip()}"
            )
        elif c_from_iso:
            parts.append(f"Создана: с {self.var_created_from.get().strip()}")
        elif c_to_iso:
            parts.append(f"Создана: по {self.var_created_to.get().strip()}")
        if self.var_search.get().strip():
            parts.append(f"Поиск: «{self.var_search.get().strip()}»")
        return ", ".join(parts) if parts else "Все задачи"

    def _export_excel(self) -> None:
        """Выгружает полноценный управленческий отчёт Excel (.xlsx) в дизайн-коде планера (либо CSV по выбору)."""
        default_name = f"legal_report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        file_path = filedialog.asksaveasfilename(
            title="Экспорт управленческого отчёта в Excel (.xlsx / .csv)",
            initialdir=self.db.base_dir,
            initialfile=default_name,
            defaultextension=".xlsx",
            filetypes=[
                ("Книга Excel — Управленческий отчёт (*.xlsx)", "*.xlsx"),
                ("Таблица CSV для Excel (*.csv)", "*.csv"),
            ],
        )
        if not file_path:
            return
        try:
            if file_path.lower().endswith(".csv"):
                saved_path = self.db.export_to_csv(file_path, tasks=self.displayed_tasks)
                fmt_label = "CSV"
            else:
                if not file_path.lower().endswith(".xlsx"):
                    file_path += ".xlsx"
                saved_path = self.db.export_to_xlsx(
                    file_path,
                    tasks=self.displayed_tasks,
                    filter_summary=self._build_filter_summary(),
                )
                fmt_label = "Excel (.xlsx)"
            self._set_status(f"Экспорт {fmt_label} завершен: {saved_path}")
            if messagebox.askyesno(
                "Экспорт завершен",
                f"Выгружено задач: {len(self.displayed_tasks)}\n"
                f"Формат: {fmt_label}\n"
                f"Файл: {saved_path}\n\nОткрыть файл сейчас?",
            ):
                open_path_in_os(saved_path)
        except Exception as exc:
            messagebox.showerror("Ошибка экспорта в Excel", str(exc))

    def _export_csv(self) -> None:
        self._export_excel()

    def _export_html(self) -> None:
        """Формирует HTML-отчет во временном каталоге и сразу открывает его в браузере по умолчанию."""
        try:
            reports_dir = os.path.join(tempfile.gettempdir(), "LegalPlanner_PrintReports")
            os.makedirs(reports_dir, exist_ok=True)

            # Поддерживаем чистоту временной папки: оставляем не более 10 последних печатных форм
            try:
                existing = sorted(
                    (
                        os.path.join(reports_dir, fn)
                        for fn in os.listdir(reports_dir)
                        if fn.lower().endswith(".html")
                    ),
                    key=os.path.getmtime,
                    reverse=True,
                )
                for stale in existing[10:]:
                    try:
                        os.remove(stale)
                    except OSError:
                        pass
            except OSError:
                pass

            report_name = f"legal_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            temp_html_path = os.path.join(reports_dir, report_name)

            saved_path = self.db.export_to_html(
                temp_html_path,
                tasks=self.displayed_tasks,
                filter_summary=self._build_filter_summary(),
            )

            opened = False
            try:
                opened = webbrowser.open(Path(saved_path).as_uri(), new=2)
            except Exception:
                opened = False

            if not opened:
                open_path_in_os(saved_path)

            self._set_status(
                f"Печатная форма открыта в браузере (задач в отчёте: {len(self.displayed_tasks)})."
            )
        except Exception as exc:
            messagebox.showerror("Ошибка формирования отчета", str(exc))

    def _print_task_card(self) -> None:
        """Печатная карточка текущей задачи: все реквизиты, этапы, вложения и журнал (для доклада руководству)."""
        if self.current_task_id is None:
            messagebox.showinfo(
                "Печать карточки",
                "Сначала выберите задачу в списке или сохраните новую на вкладке «Карточка».",
            )
            return
        try:
            reports_dir = os.path.join(tempfile.gettempdir(), "LegalPlanner_PrintReports")
            os.makedirs(reports_dir, exist_ok=True)

            card_name = (
                f"legal_task_card_{self.current_task_id}_"
                f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            )
            temp_html_path = os.path.join(reports_dir, card_name)

            saved_path = self.db.export_task_to_html(
                temp_html_path,
                task_id=self.current_task_id,
            )

            opened = False
            try:
                opened = webbrowser.open(Path(saved_path).as_uri(), new=2)
            except Exception:
                opened = False

            if not opened:
                open_path_in_os(saved_path)

            self._set_status(
                f"Печатная карточка задачи #{self.current_task_id} открыта в браузере."
            )
        except Exception as exc:
            messagebox.showerror("Ошибка формирования карточки", str(exc))

    def _create_backup(self) -> None:
        BackupManagerDialog(self)

    def _open_portable_sync(self) -> None:
        dlg = getattr(self, "_active_sync_dialog", None)
        if dlg is not None and dlg.winfo_exists():
            dlg._ensure_visible_for_messagebox()
            return
        try:
            PortableSyncDialog(self)
        except Exception as exc:
            messagebox.showerror(
                "Ошибка открытия окна переноса",
                f"Не удалось открыть окно «Перенос / Облако»:\n{exc}",
            )

    # -------------------------------------------------------------------------
    # v3.8: Шаблоны, Закрепление (📌), Дублирование, Связанные дела, Скриншоты & Drag&Drop
    # -------------------------------------------------------------------------

    def _init_win32_drag_drop(self) -> None:
        if not self.winfo_exists():
            return
        self._win32_drop_cb = _install_win32_file_drop(self, self._on_win32_files_dropped)

    def _on_win32_files_dropped(self, file_paths: list[str]) -> None:
        if not file_paths:
            return
        if self.current_task_id is None:
            messagebox.showinfo(
                "Перетаскивание файлов",
                "Сначала выберите или сохраните задачу, чтобы прикрепить перетащенные файлы.",
            )
            return
        added = 0
        errors: list[str] = []
        for path in file_paths:
            try:
                self.db.add_attachment(self.current_task_id, path)
                added += 1
            except Exception as exc:
                errors.append(f"{os.path.basename(path)}: {exc}")
        if added > 0:
            if self.tabview.get() != self.TAB_DOCS:
                self.tabview.set(self.TAB_DOCS)
            self._render_attachments(self.current_task_id)
            self._dirty_tabs.add(self.TAB_LOGS)
            l_cnt = self.db.get_logs_count(self.current_task_id)
            self._update_tab_badge(self.TAB_LOGS, f"({l_cnt})" if l_cnt > 0 else "")
            self._on_task_modified_in_place(self.current_task_id)
            self._set_status(f"Перетаскиванием прикреплено файлов: {added} (задача #{self.current_task_id}).")
        if errors:
            messagebox.showerror("Ошибка прикрепления", "\n".join(errors))

    def _paste_attachment_from_clipboard(self) -> None:
        if self.current_task_id is None:
            messagebox.showinfo("Вставка из буфера", "Сначала выберите или сохраните задачу.")
            return
        if _PILImageGrab is None:
            messagebox.showwarning(
                "Вставка скриншота",
                "Для вставки изображений из буфера обмена требуется библиотека Pillow.",
            )
            return
        try:
            clip = _PILImageGrab.grabclipboard()
        except Exception as exc:
            messagebox.showerror("Буфер обмена", f"Не удалось прочитать буфер обмена:\n{exc}")
            return

        if clip is None:
            messagebox.showinfo(
                "Буфер обмена пуст",
                "В буфере обмена Windows нет скриншота (PrintScreen / Win+Shift+S) или скопированных файлов.",
            )
            return

        if isinstance(clip, list):
            valid_files = [str(p) for p in clip if os.path.isfile(str(p))]
            if not valid_files:
                messagebox.showinfo("Буфер обмена", "В буфере обмена не найдено файлов для прикрепления.")
                return
            self._on_win32_files_dropped(valid_files)
            return

        if _PILImage is not None and isinstance(clip, _PILImage.Image):
            buf = io.BytesIO()
            clip.save(buf, format="PNG")
            fname = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            try:
                att = self.db.add_attachment_bytes(self.current_task_id, fname, buf.getvalue())
                self._render_attachments(self.current_task_id)
                self._dirty_tabs.add(self.TAB_LOGS)
                l_cnt = self.db.get_logs_count(self.current_task_id)
                self._update_tab_badge(self.TAB_LOGS, f"({l_cnt})" if l_cnt > 0 else "")
                self._on_task_modified_in_place(self.current_task_id)
                self._set_status(f"Скриншот сохранён во вложения: {att['filename']} (задача #{self.current_task_id}).")
            except Exception as exc:
                messagebox.showerror("Ошибка сохранения скриншота", str(exc))
            return

        messagebox.showinfo("Буфер обмена", "Содержимое буфера обмена не является скриншотом или файлом.")

    def _open_templates_dialog(self) -> None:
        TemplatesDialog(self)

    def _duplicate_current_task(self) -> None:
        if self.current_task_id is None:
            return
        task = self.db.get_task_by_id(self.current_task_id)
        if task is None:
            return
        DuplicateTaskDialog(self, task)

    def _update_detail_pin_style(self, is_pinned: bool) -> None:
        if not hasattr(self, "btn_pin_detail") or not self.btn_pin_detail.winfo_exists():
            return
        if is_pinned:
            self.btn_pin_detail.configure(
                text="",
                image=get_ui_icon("pin", "amber", 14),
                fg_color=("#fef3c7", "#78350f"),
                border_color=("#f59e0b", "#fbbf24"),
            )
        else:
            self.btn_pin_detail.configure(
                text="",
                image=get_ui_icon("pin_off", "muted", 14),
                fg_color=("#ffffff", "#192436"),
                border_color=("#cbd5e1", "#334155"),
            )

    def _toggle_task_pin_from_card(self, task_id: int) -> str:
        new_state = self.db.toggle_task_pin(task_id)
        if new_state is None:
            return "break"
        if task_id == self.current_task_id:
            self._update_detail_pin_style(new_state)
        self._refresh_all(keep_selection_id=self.current_task_id, keep_scroll=True)
        self._set_status(
            f"Задача #{task_id} {'закреплена вверху реестра 📌' if new_state else 'откреплена'}."
        )
        return "break"

    def _toggle_current_task_pin(self) -> None:
        if self.current_task_id is None:
            return
        self._toggle_task_pin_from_card(self.current_task_id)

    def _open_link_task_dialog(self) -> None:
        if self.current_task_id is None:
            return
        LinkTaskDialog(self, self.current_task_id)

    def _render_linked_tasks_bar(self, task_id: Optional[int]) -> None:
        if not hasattr(self, "linked_chips_frame") or not self.linked_chips_frame.winfo_exists():
            return
        for ch in self.linked_chips_frame.winfo_children():
            ch.destroy()
        bg = self._active_detail_bg or self._get_palette()["scroll_bg"]
        is_dark = self.appearance_mode == "Dark"
        if task_id is None:
            ctk.CTkLabel(
                self.linked_chips_frame, text="Сохраните задачу для добавления связей",
                font=ctk.CTkFont(size=10), fg_color=bg, bg_color=bg, text_color=("#64748b", "#8b98ae")
            ).pack(side="left")
            return

        links = self.db.get_linked_tasks(task_id)
        if not links:
            ctk.CTkLabel(
                self.linked_chips_frame, text="Нет связанных дел",
                font=ctk.CTkFont(size=10), fg_color=bg, bg_color=bg, text_color=("#64748b", "#8b98ae")
            ).pack(side="left")
            return

        l_style = self._get_link_group_style(task_id)
        chip_bg = l_style["pill_bg"]
        chip_bd = l_style["active"]
        chip_fg = l_style["pill_fg"]

        for lt in links[:5]:
            lt_id = int(lt["id"])
            short_t = lt["title"] if len(lt["title"]) <= 22 else (lt["title"][:20].rstrip() + "…")
            chip = ctk.CTkFrame(
                self.linked_chips_frame, corner_radius=6, border_width=1,
                fg_color=chip_bg, bg_color=bg, border_color=chip_bd
            )
            chip.pack(side="left", padx=(0, 4))

            lbl = ctk.CTkLabel(
                chip, text=f"#{lt_id} {short_t}", font=ctk.CTkFont(size=10, weight="bold"),
                fg_color=chip_bg, text_color=chip_fg, cursor="hand2"
            )
            lbl.pack(side="left", padx=(6, 2), pady=1)
            lbl.bind("<Button-1>", lambda _e, target=lt_id: self._navigate_to_task(target, target_tab=self.TAB_CARD))

            btn_x = ctk.CTkLabel(
                chip, text="×", font=ctk.CTkFont(size=11, weight="bold"),
                fg_color=chip_bg, text_color=("#dc2626" if not is_dark else "#fda4af"), cursor="hand2"
            )
            btn_x.pack(side="left", padx=(2, 5), pady=1)
            btn_x.bind("<Button-1>", lambda _e, a=task_id, b=lt_id: self._unlink_tasks(a, b))

        if len(links) > 5:
            ctk.CTkLabel(
                self.linked_chips_frame, text=f"+{len(links) - 5}", font=ctk.CTkFont(size=10, weight="bold"),
                fg_color=bg, bg_color=bg, text_color=chip_fg
            ).pack(side="left", padx=(2, 0))

    def _unlink_tasks(self, task_id_a: int, task_id_b: int) -> None:
        self.db.remove_task_link(task_id_a, task_id_b)
        self._refresh_links_visuals()
        self._set_status(f"Связь между задачами #{task_id_a} и #{task_id_b} удалена.")

    def _open_global_search(self) -> None:
        GlobalSearchDialog(self)

    def _open_trash_dialog(self) -> None:
        TrashDialog(self)

    def _refresh_trash_badge(self) -> None:
        if not hasattr(self, "btn_trash") or not self.btn_trash.winfo_exists():
            return
        try:
            cnt = self.db.get_trash_count()
            self.btn_trash.configure(text=f"Корзина ({cnt})" if cnt > 0 else "Корзина")
        except Exception:
            pass

    def require_pin_unlock_if_enabled(self) -> bool:
        """Если включена защита PIN/паролем — скрывает окно до успешной авторизации."""
        if not self.db.is_app_lock_enabled():
            self._pin_locked = False
            return True
        self._pin_locked = True
        self.withdraw()
        dlg = PinUnlockDialog(self)
        self.wait_window(dlg)
        if not dlg.unlocked:
            self.destroy()
            return False
        self._pin_locked = False
        self.deiconify()
        self.after(20, self._maximize_window)
        self.after(240, self._sync_festive_overlay_after_start)
        self.after(300, self._maybe_show_startup_briefing)
        self.after(480, self._maybe_show_holiday_suggestion)
        return True

    def _refresh_briefing_badge(self) -> None:
        if not hasattr(self, "btn_briefing") or not self.btn_briefing.winfo_exists():
            return
        try:
            bdata = self.db.get_morning_briefing_data()
            cnt = int(bdata.get("total_attention") or 0)
            self.btn_briefing.configure(text=f"Брифинг ({cnt})" if cnt > 0 else "Брифинг")
        except Exception:
            pass

    def _open_calendar_dialog(self) -> None:
        CalendarOverviewDialog(self)

    def _open_morning_briefing(self) -> None:
        MorningBriefingDialog(self)

    def _maybe_show_startup_briefing(self) -> None:
        if not self.winfo_exists() or getattr(self, "_pin_locked", False):
            return
        if self.db.get_setting("show_morning_briefing_on_startup", "1").strip() == "0":
            return
        try:
            bdata = self.db.get_morning_briefing_data()
            if int(bdata.get("total_attention") or 0) > 0:
                MorningBriefingDialog(self)
        except Exception:
            pass

    def _navigate_to_task(self, task_id: int, target_tab: Optional[str] = None) -> None:
        """Открывает конкретную задачу (при необходимости сбрасывая скрывающие фильтры) и нужную вкладку."""
        task = self.db.get_task_by_id(task_id)
        if task is None:
            return
        if task_id not in self._displayed_tasks_by_id:
            self._clear_search_silently()
            self.var_filter_cat.set("Все")
            self.var_filter_status.set("Все")
            self.var_filter_prio.set("Все")
            self.focus_mode = False
            self._pre_focus_state = None
            self._apply_focus_button_style()
            self._apply_created_months_preset(None, refresh=False)
            if task.get("is_completed"):
                self.task_view_mode = "Выполненные"
                self.seg_view_mode.set("Выполненные")
                self.active_dashboard_filter = "completed"
            else:
                self.task_view_mode = "Активные"
                self.seg_view_mode.set("Активные")
                self.active_dashboard_filter = "all"
            palette = self._get_palette()
            for key, card in self.dashboard_cards.items():
                card.set_active(
                    key == self.active_dashboard_filter,
                    palette,
                    theme_mode=self.appearance_mode,
                )
            self._refresh_all(keep_selection_id=task_id, keep_scroll=False)
        else:
            self._select_tree_row_by_id(task_id)
        self._load_task_into_detail(task_id)
        if target_tab and target_tab in (self.TAB_CARD, self.TAB_SUBTASKS, self.TAB_DOCS, self.TAB_LOGS):
            self.tabview.set(target_tab)
            self._on_detail_tab_changed()

    def _set_new_subtask_deadline(self, val: str) -> None:
        if hasattr(self, "entry_new_subtask_deadline") and self.entry_new_subtask_deadline.winfo_exists():
            self.entry_new_subtask_deadline.delete(0, "end")
            if val:
                self.entry_new_subtask_deadline.insert(0, val)

    def _pick_new_subtask_deadline(self) -> None:
        cur = self.entry_new_subtask_deadline.get().strip() if hasattr(self, "entry_new_subtask_deadline") else ""
        DatePickerDialog(parent=self, initial_date_str=cur, on_select=self._set_new_subtask_deadline)

    def _pick_existing_subtask_deadline(self, subtask_id: int, current_ru: str) -> None:
        def _on_picked(new_val: str) -> None:
            try:
                tid = self.db.update_subtask_deadline(subtask_id, new_val)
                if tid is not None:
                    self._render_subtasks(tid, keep_scroll=True)
                    self._refresh_all(keep_selection_id=tid, keep_scroll=True)
                    self._set_status(
                        f"Промежуточный срок этапа обновлён: {new_val or 'снят'} (задача #{tid})."
                    )
            except ValueError as exc:
                messagebox.showwarning("Некорректная дата", str(exc))
        DatePickerDialog(parent=self, initial_date_str=current_ru, on_select=_on_picked)

    def _open_directories_dialog(self, initial_type: str = "category") -> None:
        DirectoriesDialog(self, initial_type=initial_type)

    def _open_quick_add_directory(self, dir_type: str) -> None:
        def _on_added(new_val: str) -> None:
            if dir_type == "category":
                self.var_category.set(new_val)
            elif dir_type == "status":
                self.var_status.set(new_val)
            elif dir_type == "priority":
                self.var_priority.set(new_val)
            self._refresh_card_collapsed_summary()

        QuickAddDirectoryItemDialog(self, dir_type=dir_type, on_created=_on_added)

    def _open_counterparty_picker(self) -> None:
        def _on_picked(val: str) -> None:
            self._set_card_field_text("entity", val)
            self._refresh_card_collapsed_summary()

        CounterpartyPickerDialog(self, on_select=_on_picked)

    def _quick_save_current_counterparty(self) -> None:
        cur_val = self._get_card_field_text("entity").strip()
        if not cur_val:
            QuickAddDirectoryItemDialog(
                self,
                dir_type="counterparty",
                on_created=lambda v: (self._set_card_field_text("entity", v), self._refresh_card_collapsed_summary()),
            )
            return
        try:
            self.db.add_directory_item("counterparty", cur_val, color_key="teal")
            self._reload_directories_ui()
            self._set_status(f"Контрагент / объект «{cur_val}» сохранён в справочник.")
        except ValueError:
            QuickAddDirectoryItemDialog(
                self,
                dir_type="counterparty",
                initial_name="",
                on_created=lambda v: (self._set_card_field_text("entity", v), self._refresh_card_collapsed_summary()),
            )

    def _reload_directories_ui(self, sync_opened_task: bool = True) -> None:
        """Обновляет все выпадающие списки, цветовые карты бейджей, реестр и (при sync_opened_task) открытую карточку."""
        self._dir_color_maps = {
            dt: self.db.get_directory_color_map(dt) for dt in ("category", "status", "priority", "counterparty")
        }
        cats = self.db.get_directory_names("category")
        stats = self.db.get_directory_names("status")
        prios = self.db.get_directory_names("priority")

        for opt_w, var_w, items in (
            (self.opt_filter_cat, self.var_filter_cat, cats),
            (self.opt_filter_status, self.var_filter_status, stats),
            (self.opt_filter_prio, self.var_filter_prio, prios),
        ):
            vals = ["Все", *items]
            opt_w.configure(values=vals)
            if var_w.get() not in vals:
                var_w.set("Все")

        for opt_w, items in (
            (self.opt_category, cats),
            (self.opt_status, stats),
            (self.opt_priority, prios),
        ):
            opt_w.configure(values=items)

        synced_from_db = False
        if sync_opened_task and self.current_task_id is not None and not self.is_creating_new:
            live_task = self.db.get_task_by_id(self.current_task_id)
            if live_task is not None:
                self.var_category.set(
                    live_task["category"] if live_task["category"] in cats else (cats[0] if cats else CATEGORIES[0])
                )
                self.var_status.set(
                    live_task["status"] if live_task["status"] in stats else (stats[0] if stats else STATUSES[0])
                )
                self.var_priority.set(
                    live_task["priority"] if live_task["priority"] in prios else (prios[0] if prios else PRIORITIES[1])
                )
                self._set_card_field_text("entity", live_task.get("entity_ref", ""))
                self._sync_detail_panel_palette(task=live_task)
                synced_from_db = True

        if not synced_from_db:
            for var_w, items in (
                (self.var_category, cats),
                (self.var_status, stats),
                (self.var_priority, prios),
            ):
                if var_w.get() not in items and items:
                    var_w.set(items[0])

        self._refresh_card_collapsed_summary()
        self._refresh_all(keep_selection_id=self.current_task_id, keep_scroll=True)

    def _open_database_settings(self) -> None:
        dlg = getattr(self, "_active_sync_dialog", None)
        if dlg is not None and dlg.winfo_exists() and dlg._sync_in_progress:
            dlg._ensure_visible_for_messagebox()
            return
        DatabaseSettingsDialog(self)

    def _reload_ui_after_db_change(self, status_message: str) -> None:
        """Перезагружает тему, фильтры, дашборд, реестр и карточку после смены или восстановления БД."""
        stored_app_theme = self.db.get_setting("app_theme", "").strip().lower()
        stored_legacy = self.db.get_setting("appearance_mode", "").strip().lower()
        if stored_app_theme or stored_legacy in ("dark", "light"):
            target_key = resolve_theme_key(stored_app_theme or stored_legacy)
            target_spec = get_theme_spec(target_key)
            self.active_theme_key = target_key
            self.appearance_mode = target_spec["base_mode"]
            ctk.set_appearance_mode(self.appearance_mode)
            self._refresh_theme_button()
        else:
            try:
                self.db.set_setting("app_theme", self.active_theme_key)
                self.db.set_setting("appearance_mode", self.appearance_mode)
            except Exception:
                pass

        stored_anim = self.db.get_setting("festive_animations_enabled", "").strip().lower()
        if stored_anim in ("0", "1", "true", "false"):
            self.festive_animations_enabled = stored_anim in ("1", "true")
        stored_dens = self.db.get_setting("festive_particle_density", "").strip()
        if stored_dens:
            self.festive_particle_density = clamp_festive_density(stored_dens, default=100)
        stored_auto_sug = self.db.get_setting("festive_auto_suggest_enabled", "").strip().lower()
        if stored_auto_sug in ("0", "1", "true", "false"):
            self.festive_auto_suggest_enabled = stored_auto_sug in ("1", "true")

        self.current_task_id = None
        self.focus_mode = False
        self._pre_focus_state = None
        self._clear_search_silently()
        self.var_filter_cat.set("Все")
        self.var_filter_status.set("Все")
        self.var_filter_prio.set("Все")
        self._reload_directories_ui()
        self.task_view_mode = "Активные"
        self.seg_view_mode.set("Активные")
        self._apply_created_months_preset(1, refresh=False)
        self.active_dashboard_filter = "all"
        stored_reg = self.db.get_setting("registry_view_mode", "").strip().lower()
        if stored_reg in ("cards", "table"):
            self.registry_view_mode = stored_reg
        self.var_registry_view.set("Таблица" if self.registry_view_mode == "table" else "Карточки")
        self._apply_registry_view_visibility()

        stored_coll = self.db.get_setting("card_meta_collapsed", "").strip().lower()
        if stored_coll in ("0", "1", "true", "false"):
            self.card_meta_collapsed = stored_coll in ("1", "true")
            self._apply_card_meta_visibility()

        self.sort_column = "updated_at"
        self.sort_reverse = True

        self._apply_theme_styles()
        self._refresh_all()

        # Если после смены/восстановления БД за 1 мес задач нет, но в базе есть более ранние — показываем все
        if not self.displayed_tasks and self.db.get_dashboard_stats().get("total", 0) > 0:
            self._apply_created_months_preset(None, refresh=True)

        if self.displayed_tasks:
            first_id = self.displayed_tasks[0]["id"]
            self._select_tree_row_by_id(first_id)
            self._load_task_into_detail(first_id)
        else:
            self._start_new_task()

        self._set_status(status_message)

    def _switch_database(self, new_db_path: str, persist: bool = True) -> None:
        """Безопасно переключает активную рабочую базу данных без перезапуска приложения."""
        try:
            self.db.checkpoint()
        except Exception:
            pass

        new_db = DatabaseManager(db_path=new_db_path)
        self.db = new_db
        if persist:
            save_configured_db_path(new_db.db_path)

        self._reload_ui_after_db_change("Рабочая база данных изменена")

    def _restore_database_from_backup(self, zip_path: str) -> dict[str, Any]:
        """Восстанавливает активную БД и папку attachments из .zip бэкапа и перезагружает UI."""
        result = self.db.restore_from_backup(zip_path, create_safety_backup=True)
        self._reload_ui_after_db_change(
            f"Данные восстановлены из бэкапа ({os.path.basename(zip_path)})"
        )
        return result

    def _import_database_from_folder(self, source_dir: str) -> dict[str, Any]:
        """Загружает актуальные БД и вложения с внешнего носителя/другой папки и перезагружает UI."""
        result = self.db.import_data_from_folder(source_dir, create_safety_backup=True)
        self._reload_ui_after_db_change(
            f"Актуальные данные перенесены из: {source_dir}"
        )
        return result

    def _open_user_guide(self) -> None:
        """Открывает приложенный к сборке файл документации и истории версий."""
        candidates = [
            os.path.join(get_base_dir(), GUIDE_FILENAME),
            os.path.join(self.db.base_dir, GUIDE_FILENAME),
        ]
        for path in candidates:
            if os.path.isfile(path):
                open_path_in_os(path)
                return
        messagebox.showinfo(
            f"О программе — Юридический планер v{APP_VERSION}",
            f"Юридический планер (Задачник юрисконсульта)\n"
            f"Версия: {APP_VERSION}\n\n"
            f"© Разработчик: {DEVELOPER_COPYRIGHT}\n\n"
            f"Файл подробной документации «{GUIDE_FILENAME}» можно положить рядом с программой "
            f"для быстрого открытия по клику на эту подпись.",
        )

    def _set_status(self, message: str) -> None:
        self.lbl_status_bar.configure(
            text=f"●  {message}   •   База: {self.db.db_path}"
        )


# =============================================================================
# Точка входа
# =============================================================================

def main() -> None:
    app = LegalPlannerApp()
    if not app.require_pin_unlock_if_enabled():
        return
    app.mainloop()


if __name__ == "__main__":
    main()
