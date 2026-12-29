"""Page Object: страница доски YouGile."""
from typing import List, Optional

from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException

import allure

_JS_EDITABLE = """
var el = document.activeElement;
if (!el) { return null; }
var tag = el.tagName;
if (tag === 'INPUT' || tag === 'TEXTAREA' || el.isContentEditable) { return el; }
return null;
"""


class BoardPage:
    """Страница доски YouGile."""

    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver
        self.wait = WebDriverWait(driver, 30)
        self.add_column_button = (
            By.XPATH, "//div[@role='button'][contains(., 'Создать колонку')]"
        )
        self.column_title = (
            By.XPATH, "//span[contains(@class, 'line-clamp-3')]"
        )
        self.board_tab = (
            By.XPATH, "//div[@data-testid='board-tab'][@title='Диплом доска']"
        )
        self.project_item = (
            By.XPATH,
            "//div[@data-testid='project-item']"
            "[.//div[contains(text(), 'Диплом Тест Проект')]]",
        )
        self._before_ids: set = set()

    def _snapshot_editables(self) -> None:
        """Запомнить редактируемые элементы до клика."""
        self._before_ids = {
            e.id
            for e in self.driver.find_elements(
                By.CSS_SELECTOR, "input, textarea, [contenteditable='true']"
            )
        }

    def _find_editor(self) -> Optional[WebElement]:
        """Редактор в фокусе или новый редактируемый элемент."""
        el = self.driver.execute_script(_JS_EDITABLE)
        if el is not None:
            return el
        for e in self.driver.find_elements(
            By.CSS_SELECTOR, "input, textarea, [contenteditable='true']"
        ):
            if e.is_displayed() and e.id not in self._before_ids:
                return e
        return None

    @allure.step("Открыть проект и доску 'Диплом доска'")
    def open_board(self) -> None:
        """Клик на проект, затем на вкладку доски."""
        project = self.wait.until(
            EC.element_to_be_clickable(self.project_item)
        )
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", project
        )
        project.click()
        tab = self.wait.until(EC.element_to_be_clickable(self.board_tab))
        tab.click()
        self.wait.until(
            EC.presence_of_element_located(self.add_column_button)
        )

    @allure.step("Нажать 'Создать колонку'")
    def click_add_column(self) -> None:
        """Открыть редактор названия колонки."""
        self._snapshot_editables()
        btn = self.wait.until(
            EC.presence_of_element_located(self.add_column_button)
        )
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", btn
        )
        try:
            btn.click()
        except Exception:
            self.driver.execute_script("arguments[0].click();", btn)
        self.wait.until(lambda d: self._find_editor() is not None)

    @allure.step("Ввести название '{name}' и подтвердить Enter")
    def type_column_name(self, name: str) -> None:
        """Ввести название и дождаться появления колонки."""
        field = self._find_editor()
        if field is None:
            raise Exception("Редактор названия колонки не найден")
        try:
            field.send_keys(Keys.CONTROL, "a")
            field.send_keys(name)
            field.send_keys(Keys.RETURN)
        except Exception:
            self.driver.execute_script(
                "arguments[0].textContent = arguments[1];"
                "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                field,
                name,
            )
            self.driver.execute_script(
                "arguments[0].dispatchEvent(new KeyboardEvent('keydown',"
                "{key:'Enter',code:'Enter',keyCode:13,bubbles:true,"
                "cancelable:true}));",
                field,
            )
        self.wait.until(lambda d: name in self.get_column_titles())

    @allure.step("Создать колонку '{name}'")
    def create_column(self, name: str) -> None:
        """Создать колонку на доске."""
        self.click_add_column()
        self.type_column_name(name)

    @allure.step("Переименовать колонку '{old}' -> '{new}'")
    def rename_column(self, old: str, new: str) -> None:
        """Клик по заголовку, редактирование, подтверждение."""
        title = self.wait.until(
            EC.element_to_be_clickable(
                (
                    By.XPATH,
                    f"//span[contains(@class,'line-clamp-3')]"
                    f"[normalize-space()='{old}']",
                )
            )
        )
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", title
        )
        self._snapshot_editables()
        title.click()
        try:
            WebDriverWait(self.driver, 5).until(
                lambda d: d.execute_script(_JS_EDITABLE) is not None
            )
        except TimeoutException:
            ActionChains(self.driver).double_click(title).perform()
            self.wait.until(
                lambda d: d.execute_script(_JS_EDITABLE) is not None
            )
        self.type_column_name(new)

    @allure.step("Получить список колонок")
    def get_column_titles(self) -> List[str]:
        """Вернуть названия колонок на доске."""
        return [
            el.text.strip()
            for el in self.driver.find_elements(*self.column_title)
        ]

    @allure.step("Проверить наличие колонки '{name}'")
    def has_column(self, name: str) -> bool:
        """Проверить, что колонка отображается."""
        return name in self.get_column_titles()
    