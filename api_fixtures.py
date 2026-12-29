"""Подготовка и очистка данных отдельного API-теста."""

import re
from contextlib import ExitStack
from typing import Iterator, Optional
from uuid import uuid4

import allure
import pytest
from requests import Response

from api_clients.yougile_api import Resource, YouGileAPI


@pytest.fixture(scope="session")
def api() -> Iterator[YouGileAPI]:
    """Авторизоваться один раз и закрыть сессию даже при ошибке."""
    client = YouGileAPI()
    try:
        client.authenticate()
        yield client
    finally:
        client.close()


class ApiObjects:
    """Регистрировать очистку сразу после успешного POST этого теста."""

    def __init__(self, client: YouGileAPI, cleanup: ExitStack) -> None:
        self._client = client
        self._cleanup = cleanup
        self._own_projects: set[str] = set()

    def create(
        self,
        resource: Resource,
        title: str,
        parent_id: Optional[str] = None,
    ) -> Response:
        """Учесть также неожиданное создание в негативном сценарии."""
        response = self._client.create(resource, title, parent_id)
        if response.status_code in (200, 201):
            obj_id = response.json().get("id")
            if not isinstance(obj_id, str) or not re.fullmatch(
                r"[a-zA-Z0-9_-]+", obj_id
            ):
                pytest.fail(f"POST {resource} не вернул корректный id")
            if resource == "projects":
                self._own_projects.add(obj_id)
            # YouGile не разрешает удалить последнюю доску проекта.
            # Доску в своём временном проекте убираем вместе с проектом.
            if resource != "boards" or parent_id not in self._own_projects:
                self._cleanup.callback(self._remove, resource, obj_id)
        return response

    def create_parent(
        self, resource: Resource, parent_id: Optional[str] = None
    ) -> str:
        """Подготовить уникальный объект для дочернего ресурса."""
        with allure.step(f"Подготовить объект {resource}"):
            title = f"AT {resource} {uuid4().hex}"
            response = self.create(resource, title, parent_id)
            assert response.status_code == 201, (
                f"POST {resource} вернул HTTP {response.status_code}"
            )
            obj_id: str = response.json()["id"]
            return obj_id

    def _remove(self, resource: Resource, obj_id: str) -> None:
        with allure.step(f"Удалить созданный объект {resource}"):
            response = self._client.delete_resource(resource, obj_id)
            assert response.status_code == 200, (
                f"Очистка {resource} вернула HTTP {response.status_code}"
            )
            assert response.json().get("id") == obj_id


@pytest.fixture()
def api_objects(api: YouGileAPI) -> Iterator[ApiObjects]:
    """Очистить все созданные объекты от дочерних к родительским."""
    with ExitStack() as cleanup:
        yield ApiObjects(api, cleanup)


@pytest.fixture()
def project_id(api_objects: ApiObjects) -> str:
    """Создать проект для текущего теста."""
    return api_objects.create_parent("projects")


@pytest.fixture()
def board_id(api_objects: ApiObjects, project_id: str) -> str:
    """Создать доску в тестовом проекте."""
    return api_objects.create_parent("boards", project_id)


@pytest.fixture()
def column_id(api_objects: ApiObjects, board_id: str) -> str:
    """Создать колонку на тестовой доске."""
    return api_objects.create_parent("columns", board_id)
