"""UI-автотесты YouGile"""
import time

import allure
import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from board_page import BoardPage
from login_page import LoginPage

pytestmark = pytest.mark.ui

SUFFIX = str(int(time.time()))[-6:]
COLUMN_NAME = f"AT Колонка {SUFFIX}"
RENAMED_NAME = f"AT Переименована {SUFFIX}"


def _login(driver: WebDriver) -> None:
    """Войти в YouGile и проверить авторизацию."""
    page = LoginPage(driver)
    with allure.step("Открыть страницу входа"):
        page.open()
    with allure.step("Ввести email и пароль"):
        page.enter_email()
        page.enter_password()
    with allure.step("Нажать Войти"):
        page.click_login()
    with allure.step("Проверить авторизацию"):
        assert page.is_logged_in()


@allure.feature("UI YouGile")
@allure.story("Авторизация")
@allure.title("Успешный вход")
def test_login(driver: WebDriver) -> None:
    """Войти и проверить переход в рабочую область (URL + элемент интерфейса)."""
    page = LoginPage(driver)
    with allure.step("Открыть страницу входа"):
        page.open()
    with allure.step("Ввести email"):
        page.enter_email()
    with allure.step("Ввести пароль"):
        page.enter_password()
    with allure.step("Нажать Войти"):
        page.click_login()
    with allure.step("Проверить авторизацию: URL + элемент рабочей области"):
        assert page.is_logged_in()
        board = BoardPage(driver)
        board.open_board()
        assert board.driver.find_elements(*board.add_column_button), (
            "После входа не найден элемент рабочей области "
            "(кнопка добавления колонки на доске)"
        )


@allure.feature("UI YouGile")
@allure.story("Навигация")
@allure.title("Открытие проекта и доски")
def test_open_board(driver: WebDriver) -> None:
    """Открыть проект и доску, проверить элементы доски."""
    _login(driver)
    board = BoardPage(driver)
    with allure.step("Открыть проект и доску"):
        board.open_board()
    with allure.step("Проверить, что доска открыта"):
        assert board.driver.find_elements(*board.add_column_button)


@allure.feature("UI YouGile")
@allure.story("Колонки")
@allure.title("Просмотр списка колонок")
def test_view_columns(driver: WebDriver) -> None:
    """Открыть доску и проверить отображение колонок."""
    _login(driver)
    board = BoardPage(driver)
    with allure.step("Открыть доску"):
        board.open_board()
    with allure.step("Проверить наличие колонок"):
        assert len(board.get_column_titles()) > 0


@allure.feature("UI YouGile")
@allure.story("Колонки")
@allure.title("Создание колонки")
def test_create_column(driver: WebDriver) -> None:
    """Создать колонку и проверить её на доске."""
    _login(driver)
    board = BoardPage(driver)
    with allure.step("Открыть доску"):
        board.open_board()
    with allure.step("Создать колонку"):
        board.create_column(COLUMN_NAME)
    with allure.step("Проверить наличие колонки"):
        assert board.has_column(COLUMN_NAME)


@allure.feature("UI YouGile")
@allure.story("Колонки")
@allure.title("Переименование колонки")
def test_rename_column(driver: WebDriver) -> None:
    """Создать колонку и переименовать её."""
    _login(driver)
    board = BoardPage(driver)
    with allure.step("Открыть доску"):
        board.open_board()
    with allure.step("Создать колонку"):
        board.create_column(COLUMN_NAME)
    with allure.step("Проверить создание"):
        assert board.has_column(COLUMN_NAME)
    with allure.step("Переименовать колонку"):
        board.rename_column(COLUMN_NAME, RENAMED_NAME)
    with allure.step("Проверить новое название"):
        assert board.has_column(RENAMED_NAME)