"""Страница входа YouGile."""

import allure
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import config


class LoginPage:
    """Действия на форме входа."""

    login_link = (By.LINK_TEXT, "Войти")
    email_field = (By.CSS_SELECTOR, "input[type='email']")
    password_field = (By.CSS_SELECTOR, "input[type='password']")
    login_button = (By.CSS_SELECTOR, "div[role='button']")

    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver
        self.wait = WebDriverWait(
            driver,
            config.TIMEOUT,
            ignored_exceptions=(StaleElementReferenceException,),
        )

    @allure.step("Открыть форму входа")
    def open(self) -> None:
        """Перейти по настроенному URL и дождаться формы входа."""
        self.driver.get(config.WEB_URL)
        entry = self.wait.until(
            EC.any_of(
                EC.visibility_of_element_located(self.email_field),
                EC.element_to_be_clickable(self.login_link),
            )
        )
        if entry.tag_name == "a":
            entry.click()
        self.wait.until(EC.element_to_be_clickable(self.email_field))
        self.wait.until(EC.element_to_be_clickable(self.password_field))

    @allure.step("Заполнить и отправить форму входа")
    def submit_credentials(self) -> None:
        """Ввести данные из настроек и отправить форму."""
        email = self.wait.until(EC.element_to_be_clickable(self.email_field))
        email.clear()
        email.send_keys(config.LOGIN)
        password = self.wait.until(
            EC.element_to_be_clickable(self.password_field)
        )
        password.clear()
        password.send_keys(config.PASSWORD)
        self.wait.until(self._find_submit_button).click()

    def _find_submit_button(self, driver: WebDriver) -> WebElement | bool:
        candidates = [
            button
            for button in driver.find_elements(*self.login_button)
            if button.is_displayed()
            and button.is_enabled()
            and button.get_attribute("aria-disabled") != "true"
        ]
        for button in candidates:
            if button.text.strip() == "Войти":
                return button
        return candidates[0] if len(candidates) == 1 else False
