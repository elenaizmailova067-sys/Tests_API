# test_yandex_disk.py
import time
import requests
from conftest import BASE_URL

def test_create_folder_success(headers, unique_folder_name, cleanup_folder):
    """
    Позитивный тест: проверяем, что папка успешно создается (код 201)
    и действительно появляется в списке файлов.
    """
    path = f"/{unique_folder_name}"

    # 1. Отправляем запрос на создание папки
    response = requests.put(BASE_URL, headers=headers, params={"path": path})

    # Проверяем код ответа (API Яндекс.Диска возвращает 201 Created)
    assert response.status_code == 201, f"Ожидался 201, получен {response.status_code}. Ответ: {response.text}"

    # Регистрируем папку для удаления после теста
    cleanup_folder(path)

    # 2. Проверяем, что папка реально существует.
    # Даем Яндексу 1-2 секунды, чтобы папка успела появиться в списке на всех серверах
    time.sleep(2)

    # Запрашиваем список всех файлов в корне
    list_response = requests.get(
        BASE_URL,
        headers=headers,
        params={"path": "/", "limit": 1000}
    )

    assert list_response.status_code == 200, f"Не удалось получить список файлов: {list_response.status_code}"

    # Извлекаем имена всех элементов в корне
    items = list_response.json().get("_embedded", {}).get("items", [])
    names = [item.get("name") for item in items]

    # Проверяем, есть ли наша папка среди них
    assert unique_folder_name in names, f"Папка {unique_folder_name} не найдена в списке файлов!"


def test_create_folder_unauthorized():
    """
    Негативный тест: проверяем, что без правильного токена
    API возвращает ошибку 401 Unauthorized.
    """
    # Используем заведомо неверный токен
    bad_headers = {"Authorization": "OAuth invalid_token_12345"}

    response = requests.put(
        BASE_URL,
        headers=bad_headers,
        params={"path": "/should_not_be_created"}
    )

    assert response.status_code == 401, f"Ожидался 401, получен {response.status_code}"


def test_create_folder_already_exists(headers, unique_folder_name, cleanup_folder):
    """
    Негативный тест: проверяем, что при попытке создать папку,
    которая уже есть, API возвращает ошибку 409 Conflict.
    """
    path = f"/{unique_folder_name}"

    # Создаем папку в первый раз (должно быть 201)
    response1 = requests.put(BASE_URL, headers=headers, params={"path": path})
    assert response1.status_code == 201
    cleanup_folder(path) # Регистрируем для удаления

    # Пытаемся создать папку с тем же именем еще раз
    response2 = requests.put(BASE_URL, headers=headers, params={"path": path})

    # Ожидаем 409 Conflict (ресурс уже существует)
    assert response2.status_code == 409, f"Ожидался 409, получен {response2.status_code}"