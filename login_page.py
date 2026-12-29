"""Page Object: страница авторизации YouGile."""
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import allure
import config


class LoginPage:
    """Страница авторизации YouGile."""

    URL = config.WEB_URL

    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver
        self.wait = WebDriverWait(driver, 30)
        self.login_link = (By.LINK_TEXT, "Войти")
        self.email_field = (By.CSS_SELECTOR, "input[type='email']")
        self.password_field = (By.CSS_SELECTOR, "input[type='password']")
        self.login_button = (By.CSS_SELECTOR, "div[role='button']")

    @allure.step("Открыть страницу входа")
    def open(self) -> None:
        """Открыть лендинг и перейти к форме логина."""
        self.driver.get(self.URL)
        link = self.wait.until(EC.element_to_be_clickable(self.login_link))
        link.click()
        self.wait.until(EC.presence_of_element_located(self.email_field))

    @allure.step("Ввести email")
    def enter_email(self) -> None:
        """Заполнить поле email."""
        field = self.wait.until(
            EC.visibility_of_element_located(self.email_field)
        )
        try:
            field.click()
            field.clear()
            field.send_keys(config.LOGIN)
        except Exception:
            self.driver.execute_script(
                "arguments[0].value = arguments[1];"
                "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                field,
                config.LOGIN,
            )

    @allure.step("Ввести пароль")
    def enter_password(self) -> None:
        """Заполнить поле пароля."""
        field = self.wait.until(
            EC.visibility_of_element_located(self.password_field)
        )
        try:
            field.click()
            field.clear()
            field.send_keys(config.PASSWORD)
        except Exception:
            self.driver.execute_script(
                "arguments[0].value = arguments[1];"
                "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));",
                field,
                config.PASSWORD,
            )

    @allure.step("Нажать кнопку Войти")
    def click_login(self) -> None:
        """Отправить форму."""
        btn = self.wait.until(
            EC.visibility_of_element_located(self.login_button)
        )
        try:
            btn.click()
        except Exception:
            self.driver.execute_script("arguments[0].click();", btn)

    @allure.step("Проверить авторизацию")
    def is_logged_in(self) -> bool:
        """Проверить, что URL изменился после входа."""
        try:
            self.wait.until(EC.url_changes(self.URL))
            return True
        except Exception:
            return False
        