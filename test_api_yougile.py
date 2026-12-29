"""Проверки создания и чтения объектов YouGile через REST API v2."""

from typing import Optional
from uuid import uuid4

import allure
import pytest

from api_clients.yougile_api import PARENT_FIELDS, Resource, YouGileAPI
from api_fixtures import ApiObjects

pytestmark = pytest.mark.api


def _check_creation(
    api: YouGileAPI,
    api_objects: ApiObjects,
    resource: Resource,
    label: str,
    parent_id: Optional[str] = None,
) -> None:
    title = f"AT {label} {uuid4().hex}"
    with allure.step(f"Создать объект {resource} с уникальным названием"):
        response = api_objects.create(resource, title, parent_id)
    with allure.step("Проверить статус 201 и идентификатор"):
        assert response.status_code == 201
        obj_id = response.json().get("id")
        assert isinstance(obj_id, str) and obj_id.strip()
    with allure.step("Получить сохранённый объект по id"):
        saved = api.get(resource, obj_id)
        assert saved.status_code == 200
    with allure.step("Проверить id, название и принадлежность объекта"):
        body = saved.json()
        assert body["id"] == obj_id
        assert body["title"] == title
        assert body.get("deleted", False) is False
        if parent_id is not None:
            assert body[PARENT_FIELDS[resource]] == parent_id


@allure.feature("Проекты")
@allure.story("Создание проекта")
@allure.title("Создание проекта через API")
def test_create_project(api: YouGileAPI, api_objects: ApiObjects) -> None:
    """Проверить сохранение названия нового проекта."""
    _check_creation(api, api_objects, "projects", "Проект")


@allure.feature("Проекты")
@allure.story("Доски")
@allure.title("Создание доски через API")
def test_create_board(
    api: YouGileAPI, api_objects: ApiObjects, project_id: str
) -> None:
    """Проверить создание доски в заданном проекте."""
    _check_creation(api, api_objects, "boards", "Доска", project_id)


@allure.feature("Колонки")
@allure.story("Создание колонки")
@allure.title("Создание колонки на доске")
def test_create_column(
    api: YouGileAPI, api_objects: ApiObjects, board_id: str
) -> None:
    """Проверить создание колонки на заданной доске."""
    _check_creation(api, api_objects, "columns", "Колонка", board_id)


@allure.feature("Задачи")
@allure.story("Создание задачи")
@allure.title("Создание задачи через API")
def test_create_task(
    api: YouGileAPI, api_objects: ApiObjects, column_id: str
) -> None:
    """Проверить создание задачи в заданной колонке."""
    _check_creation(api, api_objects, "tasks", "Задача", column_id)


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
@allure.title("Создание {resource} с пустым title возвращает 400")
def test_create_empty_title_negative(
    api_objects: ApiObjects,
    request: pytest.FixtureRequest,
    resource: Resource,
    parent_fixture: Optional[str],
) -> None:
    """Отклонить пустое название при корректных остальных полях."""
    parent_id: Optional[str] = (
        request.getfixturevalue(parent_fixture) if parent_fixture else None
    )
    with allure.step(f"Отправить POST {resource} с пустым title"):
        response = api_objects.create(resource, "", parent_id)
    with allure.step("Проверить статус 400 и описание ошибки без id"):
        assert response.status_code == 400
        body = response.json()
        assert not body.get("id")
        assert body.get("message") or body.get("error")
