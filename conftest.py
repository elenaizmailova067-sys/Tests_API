# conftest.py
import os
import time
import pytest
import requests
from uuid import uuid4

# Базовый URL API Яндекс.Диска для работы с ресурсами
BASE_URL = "https://cloud-api.yandex.net/v1/disk/resources"

@pytest.fixture
def headers():
    """
    Фикстура для заголовков авторизации.
    Берет токен из переменной окружения YANDEX_DISK_TOKEN.
    """
    token = os.getenv("YANDEX_DISK_TOKEN")
    if not token:
        pytest.fail("Критическая ошибка: Не задана переменная окружения YANDEX_DISK_TOKEN")
    return {"Authorization": f"OAuth {token}"}

@pytest.fixture
def unique_folder_name():
    """
    Генерирует уникальное имя папки для каждого теста,
    чтобы тесты не конфликтовали друг с другом.
    """
    return f"test_folder_{uuid4().hex[:8]}"

@pytest.fixture
def cleanup_folder(headers):
    """
    Фикстура для очистки Диска после завершения теста.
    Она запоминает созданные папки и удаляет их в конце.
    """
    created_folders = []

    def _register(path):
        created_folders.append(path)

    yield _register

    # Этот код выполнится ПОСЛЕ завершения теста
    for path in reversed(created_folders):
        # Удаляем папку навсегда (permanently=True), чтобы не засорять корзину
        requests.delete(BASE_URL, headers=headers, params={"path": path, "permanently": True})
        time.sleep(0.5) # Небольшая пауза, чтобы API успело обработать удаление

def folder_exists(headers, path, retries=5, delay=1):
    """
    Проверяет, существует ли папка, запрашивая список файлов в корне.
    Использует несколько попыток из-за задержки синхронизации API Яндекса.
    """
    folder_name = path.strip("/")  # Убираем слеши, чтобы получить чистое имя

    for attempt in range(retries):
        # Запрашиваем список файлов в корне Диска
        response = requests.get(BASE_URL, headers=headers, params={"path": "/", "limit": 1000})

        if response.status_code == 200:
            # Извлекаем список элементов из ответа
            items = response.json().get("_embedded", {}).get("items", [])

            # Ищем нашу папку по имени
            for item in items:
                if item.get("name") == folder_name:
                    return True

        time.sleep(delay)  # Ждем 1 секунду перед следующей попыткой

    return False