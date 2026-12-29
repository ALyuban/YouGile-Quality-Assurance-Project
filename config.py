"""Параметры окружения для тестирования YouGile."""

import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env.local", encoding="utf-8-sig", interpolate=False)
load_dotenv(ROOT / ".env", encoding="utf-8-sig", interpolate=False)


def _setting(key: str, default: str = "") -> str:
    return os.getenv("YOUGILE_" + key, "").strip() or default


BASE_URL = _setting("BASE_URL", "https://ru.yougile.com/api-v2").rstrip("/")
if not urlsplit(BASE_URL).path:
    BASE_URL += "/api-v2"
WEB_URL = _setting("WEB_URL", "https://ru.yougile.com/")
LOGIN = _setting("LOGIN")
PASSWORD = os.getenv("YOUGILE_PASSWORD", "")
COMPANY_NAME = _setting("COMPANY_NAME")
API_TOKEN = _setting("API_TOKEN")
PROJECT_NAME = _setting("PROJECT_NAME", "Диплом Тест Проект")
BOARD_NAME = _setting("BOARD_NAME", "Диплом доска")
TIMEOUT = int(_setting("TIMEOUT", "30"))
HEADLESS = _setting("HEADLESS", "false").lower() in {"1", "true", "yes"}
BROWSER = _setting("BROWSER", "chrome").lower()
DRIVER_PATH = _setting("DRIVER_PATH")


def configuration_errors(suite: str) -> list[str]:
    """Проверить требования набора без вывода секретов."""
    errors: list[str] = []
    ui = suite in {"all", "ui"}
    api = suite in {"all", "api"}
    if (ui or (api and not API_TOKEN)) and not (LOGIN and PASSWORD):
        errors.append("Задайте YOUGILE_LOGIN и YOUGILE_PASSWORD в .env.local.")
    if (ui or api) and not (API_TOKEN or COMPANY_NAME):
        errors.append("Задайте YOUGILE_COMPANY_NAME или YOUGILE_API_TOKEN.")
    if ui and BROWSER not in {"chrome", "edge"}:
        errors.append("YOUGILE_BROWSER должен быть chrome или edge.")
    if TIMEOUT < 1:
        errors.append("YOUGILE_TIMEOUT должен быть больше нуля.")
    for enabled, url in [(api or ui, BASE_URL), (ui, WEB_URL)]:
        if not enabled:
            continue
        parts = urlsplit(url)
        local = parts.hostname in {"localhost", "127.0.0.1", "::1"}
        if not parts.hostname or parts.username or parts.password:
            errors.append("Проверьте адрес сервиса в .env.")
        elif parts.scheme != "https" and not (
            local and parts.scheme == "http"
        ):
            errors.append("Для удалённого стенда укажите адрес HTTPS.")
    return errors
