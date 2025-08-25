import requests
import time
import uuid

BASE_URL = "http://localhost:8080/api"

def test_signup_existing_user():
    email = f"existing_{uuid.uuid4().hex[:8]}@example.com"
    password = "strongpassword123"

    # Регистрация 
    first = requests.post(f"{BASE_URL}/users/signup", json={"email": email, "password": password})
    assert first.status_code == 201

    # Повторная регистрация 
    second = requests.post(f"{BASE_URL}/users/signup", json={"email": email, "password": password})
    assert second.status_code == 400


def test_get_user_info(auth_token, test_user):
    """GET /users/me — проверка авторизации"""
    headers = {"Authorization": f"Bearer {auth_token}"}
    resp = requests.get(f"{BASE_URL}/users/me", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == test_user["email"]


def test_top_up_balance(auth_token):
    """Тест: пополнение баланса и проверка точной суммы по user_id"""
    headers = {"Authorization": f"Bearer {auth_token}"}

    user_resp = requests.get(f"{BASE_URL}/users/me", headers=headers)
    assert user_resp.status_code == 200
    user_id = user_resp.json()["id"]

    balance_before_resp = requests.get(
        f"{BASE_URL}/balance/{user_id}",
        headers=headers
    )
    assert balance_before_resp.status_code == 200
    balance_before = balance_before_resp.json()["balance"]

    top_up_resp = requests.post(
        f"{BASE_URL}/balance/top_up",
        json={"amount": 100},
        headers=headers
    )
    assert top_up_resp.status_code == 200

    balance_after_resp = requests.get(
        f"{BASE_URL}/balance/{user_id}",
        headers=headers
    )
    assert balance_after_resp.status_code == 200
    balance_after = balance_after_resp.json()["balance"]

    assert balance_after == balance_before + 100, \
        f"Ожидалось {balance_before + 100}, получено {balance_after}"

def test_send_ml_task(auth_token):
    """Отправка ML-задачи — списание 10 кредитов"""
    headers = {"Authorization": f"Bearer {auth_token}"}
    user_resp = requests.get(f"{BASE_URL}/users/me", headers=headers)
    user_id = user_resp.json()["id"]

    task_resp = requests.post(
        f"{BASE_URL}/ml/send_task",
        json={
            "user_id": user_id,
            "input_data": "Сколько будет 2+2?",
            "model_name": "llama3:latest"
        },
        headers=headers
    )
    assert task_resp.status_code == 201
    task_id = task_resp.json()["task_id"]
    assert task_id > 0


def test_check_balance_after_task(auth_token):
    """После ML-запроса баланс уменьшается ровно на 10"""
    headers = {"Authorization": f"Bearer {auth_token}"}
    user_resp = requests.get(f"{BASE_URL}/users/me", headers=headers)
    assert user_resp.status_code == 200
    user_id = user_resp.json()["id"]

    time.sleep(3)

    balance_resp = requests.get(f"{BASE_URL}/balance/{user_id}", headers=headers)
    assert balance_resp.status_code == 200
    balance = balance_resp.json()["balance"]

    expected_balance = 100 - 10  
    assert balance == expected_balance, \
        f"Ожидался баланс {expected_balance}, но получен {balance}"


def test_get_predictions_history(auth_token):
    """Проверка истории запросов"""
    headers = {"Authorization": f"Bearer {auth_token}"}
    user_resp = requests.get(f"{BASE_URL}/users/me", headers=headers)
    user_id = user_resp.json()["id"]

    history_resp = requests.get(f"{BASE_URL}/predictions/all/{user_id}", headers=headers)
    assert history_resp.status_code == 200
    history = history_resp.json()
    assert len(history) >= 1
    assert "input_data" in history[0]
    assert "prediction_result" in history[0]