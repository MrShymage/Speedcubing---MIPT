"""Минимальный клиент публичного API World Cube Association."""
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

API_URL = "https://www.worldcubeassociation.org/api/v0"
WCA_ID_PATTERN = re.compile(r"^\d{4}[A-Z]{4}\d{2}$")


class WCAAPIError(Exception):
    """Ошибка запроса или ответа WCA API."""


def fetch_person(wca_id):
    """Возвращает основные данные участника из WCA API."""
    wca_id = wca_id.strip().upper()
    if not WCA_ID_PATTERN.fullmatch(wca_id):
        raise WCAAPIError("Введите корректный WCA ID, например 2014ZEMD01.")

    headers = {"Accept": "application/json"}
    token = os.getenv("WCA_API_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(
        f"{API_URL}/persons/{quote(wca_id, safe='')}", headers=headers)
    try:
        with urlopen(request, timeout=5) as response:
            person = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        if error.code == 404:
            raise WCAAPIError("Участник с таким WCA ID не найден.") from error
        if error.code in (401, 403):
            raise WCAAPIError(
                "WCA API отклонил запрос. Проверьте WCA_API_TOKEN.") from error
        raise WCAAPIError("WCA API временно недоступен.") from error
    except (URLError, TimeoutError, OSError):
        raise WCAAPIError("Не удалось подключиться к WCA API.") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise WCAAPIError("WCA API вернул некорректный ответ.") from None

    if not isinstance(person, dict) or person.get("id") != wca_id:
        raise WCAAPIError("WCA API вернул некорректные данные участника.")
    return {
        "id": wca_id,
        "name": str(person.get("name") or ""),
        "country_iso2": str(person.get("country_iso2") or ""),
        "gender": str(person.get("gender") or ""),
        "url": f"https://www.worldcubeassociation.org/persons/{wca_id}",
    }
