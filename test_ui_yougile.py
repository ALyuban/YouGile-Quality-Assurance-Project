"""UI-автотесты YouGile."""

from uuid import uuid4

import allure
import pytest
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

import config
from api_clients.yougile_api import YouGileAPI
from board_page import BoardPage
from login_page import LoginPage

pytestmark = pytest.mark.ui


def _column_name() -> str:
    return f"AT Колонка {uuid4().hex}"


def _wait_saved(board: BoardPage, api: YouGileAPI, title: str) -> str:
    """Дождаться синхронизации, прежде чем закрывать браузер."""
    with allure.step("Подтвердить сохранение названия на сервере"):
        return WebDriverWait(
            board.driver, min(config.TIMEOUT, 15), poll_frequency=1.5
        ).until(
            lambda _: api.find_column(title),
            message="YouGile не подтвердил сохранение колонки",
        )


def _sign_in(driver: WebDriver) -> BoardPage:
    login = LoginPage(driver)
    login.open()
    login.submit_credentials()
    return BoardPage(driver)


@pytest.fixture
def board_page(driver: WebDriver) -> BoardPage:
    """Войти в рабочую область и открыть тестовую доску."""
    board = _sign_in(driver)
    board.wait_for_project()
    board.open_board()
    return board


@allure.feature("UI YouGile")
@allure.story("Авторизация")
@allure.title("Успешный вход")
def test_login(driver: WebDriver) -> None:
    """Войти и проверить появление проекта в рабочей области."""
    board = _sign_in(driver)
    assert board.wait_for_project().is_displayed()


@allure.feature("UI YouGile")
@allure.story("Навигация")
@allure.title("Открытие проекта и доски")
def test_open_board(board_page: BoardPage) -> None:
    """Проверить видимость действия создания колонки на открытой доске."""
    assert board_page.is_board_open(), (
        "Кнопка создания колонки не отображается"
    )


@allure.feature("UI YouGile")
@allure.story("Колонки")
@allure.title("Просмотр списка колонок")
def test_view_columns(board_page: BoardPage) -> None:
    """Дождаться загрузки списка, не меняя содержимое доски."""
    titles = board_page.wait.until(
        lambda _: board_page.get_column_titles(),
        message="На тестовой доске нужна хотя бы одна колонка",
    )
    assert all(title.strip() for title in titles)


@allure.feature("UI YouGile")
@allure.story("Колонки")
@allure.title("Создание колонки")
def test_create_column(board_page: BoardPage, api: YouGileAPI) -> None:
    """Создать новую колонку и проверить её название."""
    name = _column_name()
    board_page.create_column(name)
    assert board_page.has_column(name), "Созданная колонка отсутствует"
    assert _wait_saved(board_page, api, name)


@allure.feature("UI YouGile")
@allure.story("Колонки")
@allure.title("Переименование колонки")
def test_rename_column(board_page: BoardPage, api: YouGileAPI) -> None:
    """Подготовить собственную колонку и проверить смену названия."""
    old = _column_name()
    new = f"AT Переименована {uuid4().hex}"
    board_page.create_column(old)
    before = _wait_saved(board_page, api, old)
    board_page.rename_column(old, new)
    assert board_page.has_column(new), "Новое название отсутствует"
    assert not board_page.has_column(old), "Прежнее название осталось на доске"
    assert _wait_saved(board_page, api, new) == before
