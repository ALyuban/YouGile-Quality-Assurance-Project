"""Конфигурация: только переменные окружения."""
import os
from dotenv import load_dotenv

load_dotenv()

BASE_URL: str = os.getenv("YOUGILE_BASE_URL", "")
WEB_URL: str = os.getenv("YOUGILE_WEB_URL", "")
LOGIN: str = os.getenv("YOUGILE_LOGIN", "")
PASSWORD: str = os.getenv("YOUGILE_PASSWORD", "")
COMPANY_NAME: str = os.getenv("YOUGILE_COMPANY_NAME", "")