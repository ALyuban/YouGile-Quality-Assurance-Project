"""Страница проекта и доски YouGile."""

import allure
from selenium.common.exceptions import (
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import config


def _xpath_literal(text: str) -> str:
    """Записать произвольное название как строковый литерал XPath."""
    if "'" not in text:
        return f"'{text}'"
    if '"' not in text:
        return f'"{text}"'
    parts = [f"'{part}'" for part in text.split("'")]
    separator = ', "\'", '
    return f"concat({separator.join(parts)})"


class BoardPage:
    """Навигация по проекту и работа с колонками."""

    add_column_button = (
        By.XPATH,
        "//div[@role='button'][contains(., 'Создать колонку')]",
    )
    column_title = (
        By.XPATH,
        "//span[contains(@class, 'line-clamp-3')]",
    )
    editors = (By.CSS_SELECTOR, "input, textarea, [contenteditable='true']")

    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver
        self.wait = WebDriverWait(
            driver,
            config.TIMEOUT,
            ignored_exceptions=(StaleElementReferenceException,),
        )
        project_name = _xpath_literal(config.PROJECT_NAME)
        self.project_item = (
            By.XPATH,
            "//div[@data-testid='project-item']"
            f"[.//div[normalize-space()={project_name}]]",
        )
        self.board_tab = (
            By.XPATH,
            "//div[@data-testid='board-tab']"
            f"[@title={_xpath_literal(config.BOARD_NAME)}]",
        )

    @allure.step("Дождаться появления проекта в рабочей области")
    def wait_for_project(self) -> WebElement:
        """Дождаться проекта после авторизации."""
        return self.wait.until(
            EC.visibility_of_element_located(self.project_item)
        )

    @allure.step("Открыть проект и доску")
    def open_board(self) -> None:
        """Перейти из списка проектов на заданную доску."""
        project = self.wait.until(
            EC.element_to_be_clickable(self.project_item)
        )
        self._scroll_to(project)
        project.click()
        tab = self.wait.until(EC.element_to_be_clickable(self.board_tab))
        tab.click()
        self.wait.until(self._show_add_button)

    def _show_add_button(self, driver: WebDriver) -> WebElement | bool:
        """На длинной доске действие находится справа за краем окна."""
        for button in driver.find_elements(*self.add_column_button):
            self._scroll_to(button)
            if button.is_displayed() and button.is_enabled():
                return button
        return False

    def is_board_open(self) -> bool:
        """Проверить видимость действия создания колонки на доске."""
        visible = EC.visibility_of_element_located(self.add_column_button)
        return bool(visible(self.driver))

    @allure.step("Создать колонку")
    def create_column(self, name: str) -> None:
        """Открыть редактор, заполнить название и дождаться новой колонки."""
        button = self.wait.until(self._show_add_button)
        previous_ids, previous_focus = self._editor_snapshot()
        button.click()
        editor = self.wait.until(
            lambda driver: self._find_new_editor(previous_ids, previous_focus)
        )
        self._submit_name(editor, name)
        self.wait.until(lambda driver: self.has_column(name))

    @allure.step("Переименовать колонку")
    def rename_column(self, old: str, new: str) -> None:
        """Изменить название указанной колонки."""
        by, xpath = self.column_title
        locator = (by, f"{xpath}[normalize-space()={_xpath_literal(old)}]")
        title = self.wait.until(EC.element_to_be_clickable(locator))
        self._scroll_to(title)
        previous_ids, previous_focus = self._editor_snapshot()
        title.click()
        try:
            editor = WebDriverWait(
                self.driver,
                min(config.TIMEOUT, 5),
                ignored_exceptions=(StaleElementReferenceException,),
            ).until(
                lambda driver: self._find_new_editor(
                    previous_ids, previous_focus
                )
            )
        except TimeoutException:
            title = self.wait.until(EC.element_to_be_clickable(locator))
            ActionChains(self.driver).double_click(title).perform()
            editor = self.wait.until(
                lambda driver: self._find_new_editor(
                    previous_ids, previous_focus
                )
            )
        self._submit_name(editor, new)
        self.wait.until(
            lambda driver: self.has_column(new) and not self.has_column(old)
        )

    def get_column_titles(self) -> list[str]:
        """Вернуть видимые непустые названия колонок."""
        titles = []
        for element in self.driver.find_elements(*self.column_title):
            if element.is_displayed():
                title = element.text.strip()
                if title:
                    titles.append(title)
        return titles

    def has_column(self, name: str) -> bool:
        """Проверить видимость колонки с точным названием."""
        by, xpath = self.column_title
        exact = f"{xpath}[normalize-space()={_xpath_literal(name)}]"
        for label in self.driver.find_elements(by, exact):
            self._scroll_to(label)
            if label.is_displayed() and label.text.strip() == name:
                return True
        return False

    def _scroll_to(self, element: WebElement) -> None:
        self.driver.execute_script(
            "arguments[0].scrollIntoView("
            "{block: 'center', inline: 'center'});",
            element,
        )

    def _available_editors(self) -> list[WebElement]:
        return [
            element
            for element in self.driver.find_elements(*self.editors)
            if element.is_displayed() and element.is_enabled()
        ]

    def _editor_snapshot(self) -> tuple[set[str], str]:
        return (
            {element.id for element in self._available_editors()},
            self.driver.switch_to.active_element.id,
        )

    def _find_new_editor(
        self, previous_ids: set[str], previous_focus: str
    ) -> WebElement | bool:
        active = self.driver.switch_to.active_element
        if active.id != previous_focus and (
            active.tag_name in {"input", "textarea"}
            or active.get_attribute("contenteditable") == "true"
        ):
            # После открытия редактора доска может сбросить прокрутку.
            self._scroll_to(active)
            if active.is_displayed() and active.is_enabled():
                return active
        for editor in self._available_editors():
            if editor.id not in previous_ids:
                return editor
        return False

    @staticmethod
    def _submit_name(editor: WebElement, name: str) -> None:
        editor.send_keys(Keys.CONTROL, "a", Keys.NULL, name, Keys.RETURN)
