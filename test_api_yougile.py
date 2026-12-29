"""API-автотесты YouGile"""
from typing import Optional

import allure
import pytest

from api_clients.yougile_api import YouGileAPI

pytestmark = pytest.mark.api


def _cleanup(api: YouGileAPI, resource: str, obj_id: str, label: str) -> None:
    """Очистка с фиксацией статуса ответа.

    YouGile API v2 (публичный сервис) не предоставляет рабочих
    DELETE-эндпоинтов при авторизации API-ключом: ожидаемо HTTP 404.
    Ограничение зафиксировано в README и отчёте; статус ответа
    прикрепляется в Allure.
    """
    with allure.step(f"Попытаться удалить {label} и зафиксировать статус"):
        response = api.delete_resource(resource, obj_id)
        allure.attach(
            f"DELETE /{resource}/{obj_id} -> "
            f"{response.status_code}: {response.text}",
            name="cleanup_status",
            attachment_type=allure.attachment_type.TEXT,
        )
        assert response.status_code in (200, 204, 404), (
            f"Неожиданный статус очистки {resource}: "
            f"{response.status_code}"
        )


@allure.feature("Проекты")
@allure.story("Создание проекта")
@allure.title("Создание проекта через API")
def test_create_project(api: YouGileAPI) -> None:
    """Создать проект, проверить id, очистить со фиксацией статуса."""
    with allure.step("Создать проект"):
        response = api.create_project("AT Проект API")
    with allure.step("Проверить статус 200/201"):
        assert response.status_code in (200, 201)
    body = response.json()
    try:
        with allure.step("Проверить наличие id"):
            assert body.get("id")
    finally:
        obj_id = body.get("id")
        if obj_id:
            _cleanup(api, "projects", obj_id, "проект")


@allure.feature("Проекты")
@allure.story("Доски")
@allure.title("Создание доски через API")
def test_create_board(api: YouGileAPI, project_id: str) -> None:
    """Создать доску в проекте, проверить id, очистить со фиксацией."""
    with allure.step("Создать доску"):
        response = api.create_board("AT Доска API", project_id)
    with allure.step("Проверить статус 200/201"):
        assert response.status_code in (200, 201)
    body = response.json()
    try:
        with allure.step("Проверить наличие id"):
            assert body.get("id")
    finally:
        obj_id = body.get("id")
        if obj_id:
            _cleanup(api, "boards", obj_id, "доску")


@allure.feature("Колонки")
@allure.story("Создание колонки")
@allure.title("Создание колонки на доске")
def test_create_column(api: YouGileAPI, board_id: str) -> None:
    """Создать колонку, проверить id, очистить со фиксацией статуса."""
    with allure.step("Создать колонку"):
        response = api.create_column(board_id, "AT Колонка API")
    with allure.step("Проверить статус 200/201"):
        assert response.status_code in (200, 201)
    body = response.json()
    try:
        with allure.step("Проверить наличие id"):
            assert body.get("id")
    finally:
        obj_id = body.get("id")
        if obj_id:
            _cleanup(api, "columns", obj_id, "колонку")


@allure.feature("Задачи")
@allure.story("Создание задачи")
@allure.title("Создание задачи через API")
def test_create_task(api: YouGileAPI, column_id: str) -> None:
    """Создать задачу в колонке, проверить id, очистить со фиксацией."""
    with allure.step("Создать задачу"):
        response = api.create_task(column_id, "Дипломная тестовая задача")
    with allure.step("Проверить статус 200/201"):
        assert response.status_code in (200, 201)
    body = response.json()
    try:
        with allure.step("Проверить наличие id"):
            assert body.get("id")
    finally:
        obj_id = body.get("id")
        if obj_id:
            _cleanup(api, "tasks", obj_id, "задачу")


@pytest.mark.parametrize(
    "resource, parent_fixture",
    [
        ("projects", None),
        ("columns", "board_id"),
        ("tasks", "column_id"),
    ],
    ids=["project", "column", "task"],
)
@allure.feature("Негативные проверки")
@allure.story("Пустой title")
@allure.title("Создание {resource} с пустым title -> 400")
def test_create_empty_title_negative(
    api: YouGileAPI,
    request: pytest.FixtureRequest,
    resource: str,
    parent_fixture: Optional[str],
) -> None:
    """Пустой title должен отклоняться сервером (400)."""
    parent_id: Optional[str] = (
        request.getfixturevalue(parent_fixture) if parent_fixture else None
    )
    with allure.step(f"Создать {resource} с пустым title"):
        if resource == "projects":
            response = api.create_project("")
        elif resource == "columns":
            response = api.create_column(parent_id, "")
        else:
            response = api.create_task(parent_id, "")
    with allure.step("Проверить статус 400"):
        assert response.status_code == 400