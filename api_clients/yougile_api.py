"""HTTP-клиент YouGile REST API v2."""

from typing import Dict, Literal, Mapping, Optional

import requests

import config

Resource = Literal["projects", "boards", "columns", "tasks"]
PARENT_FIELDS: Dict[Resource, str] = {
    "boards": "projectId",
    "columns": "boardId",
    "tasks": "columnId",
}


class YouGileAPI:
    """Единая HTTP-сессия на запуск API-тестов."""

    def __init__(self) -> None:
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
        )

    def close(self) -> None:
        """Освободить соединения по завершении тестов."""
        self._session.close()

    def _request(
        self,
        method: str,
        path: str,
        payload: Optional[Mapping[str, object]] = None,
    ) -> requests.Response:
        return self._session.request(
            method,
            f"{config.BASE_URL}/{path}",
            json=payload,
            timeout=config.TIMEOUT,
            allow_redirects=False,
        )

    def authenticate(self) -> None:
        """Использовать настроенный ключ или получить ключ компании."""
        token = config.API_TOKEN or self._company_key()
        self._session.headers["Authorization"] = f"Bearer {token}"

    def _auth_post(
        self,
        path: str,
        fields: Mapping[str, str],
        expected: int = 200,
    ) -> object:
        payload = {
            "login": config.LOGIN,
            "password": config.PASSWORD,
            **fields,
        }
        response = self._request("POST", f"auth/{path}", payload)
        if response.status_code != expected:
            raise RuntimeError(
                f"Ошибка авторизации в auth/{path}, "
                f"HTTP {response.status_code}"
            )
        return response.json()

    def _company_key(self) -> str:
        if not (config.LOGIN and config.PASSWORD and config.COMPANY_NAME):
            raise ValueError(
                "Укажите API_TOKEN или LOGIN, PASSWORD и COMPANY_NAME."
            )
        data = self._auth_post("companies", {"name": config.COMPANY_NAME})
        if not isinstance(data, dict) or not isinstance(
            data.get("content"), list
        ):
            raise RuntimeError("Некорректный ответ auth/companies")
        matches = [
            company.get("id")
            for company in data["content"]
            if company.get("name") == config.COMPANY_NAME
        ]
        if len(matches) != 1 or not matches[0]:
            raise RuntimeError("Не удалось однозначно определить компанию")
        company = {"companyId": matches[0]}
        keys = self._auth_post("keys/get", company)
        if not isinstance(keys, list):
            raise RuntimeError("Некорректный ответ auth/keys/get")
        for entry in keys:
            if (
                entry.get("companyId") == matches[0]
                and entry.get("deleted") is False
            ):
                return self._read_key(entry)
        return self._read_key(self._auth_post("keys", company, expected=201))

    @staticmethod
    def _read_key(data: object) -> str:
        key = data.get("key") if isinstance(data, dict) else None
        if not isinstance(key, str) or not key.strip():
            raise RuntimeError("Ключ отсутствует в ответе YouGile")
        return key

    def create(
        self,
        resource: Resource,
        title: str,
        parent_id: Optional[str] = None,
    ) -> requests.Response:
        """Создать объект, включая запросы с заведомо пустым title."""
        payload = {"title": title}
        if resource in PARENT_FIELDS:
            if not parent_id:
                raise ValueError(f"Для {resource} нужен родительский объект")
            payload[PARENT_FIELDS[resource]] = parent_id
        return self._request("POST", resource, payload)

    def get(self, resource: Resource, obj_id: str) -> requests.Response:
        """Получить сохранённый объект по идентификатору."""
        return self._request("GET", f"{resource}/{obj_id}")

    def find_column(self, title: str) -> str | None:
        """Получить id сохранённой колонки с точным уникальным названием."""
        response = self._session.get(
            f"{config.BASE_URL}/columns",
            params={"title": title, "includeDeleted": "false"},
            timeout=config.TIMEOUT,
            allow_redirects=False,
        )
        if response.status_code != 200:
            raise RuntimeError(
                f"Чтение колонок вернуло HTTP {response.status_code}"
            )
        found = [
            item["id"]
            for item in response.json()["content"]
            if item.get("title") == title and not item.get("deleted")
        ]
        if len(found) > 1:
            raise RuntimeError("Найдено несколько одноимённых колонок")
        return found[0] if found else None

    def delete_resource(
        self, resource: Resource, obj_id: str
    ) -> requests.Response:
        """Пометить объект удалённым через метод обновления API v2."""
        return self._request("PUT", f"{resource}/{obj_id}", {"deleted": True})
