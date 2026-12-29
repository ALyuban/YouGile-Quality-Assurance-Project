"""Общие настройки, проверка окружения и изолированный браузер."""

from collections.abc import Iterator

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.remote.webdriver import WebDriver

import config

pytest_plugins = ("api_fixtures",)


def pytest_collection_finish(session: pytest.Session) -> None:
    """Проверить параметры только реально выбранных сценариев."""
    if session.config.option.collectonly or not session.items:
        return
    suites = {
        mark.name
        for item in session.items
        for mark in item.iter_markers()
        if mark.name in {"api", "ui"}
    }
    if suites:
        suite = "all" if len(suites) > 1 else next(iter(suites))
        problems = config.configuration_errors(suite)
        if problems:
            raise pytest.UsageError(" ".join(problems))


@pytest.fixture
def driver() -> Iterator[WebDriver]:
    """Свой профиль на каждый тест. Драйвер подбирает Selenium Manager."""
    edge = config.BROWSER == "edge"
    options = webdriver.EdgeOptions() if edge else webdriver.ChromeOptions()
    options.add_argument("--window-size=1600,1000")
    options.add_argument("--lang=ru-RU")
    options.add_argument("--inprivate" if edge else "--incognito")
    if config.HEADLESS:
        options.add_argument("--headless=new")
    path = config.DRIVER_PATH or None
    if edge:
        browser = webdriver.Edge(service=EdgeService(path), options=options)
    else:
        browser = webdriver.Chrome(
            service=ChromeService(path), options=options
        )
    try:
        browser.set_page_load_timeout(config.TIMEOUT)
        yield browser
    finally:
        browser.quit()
