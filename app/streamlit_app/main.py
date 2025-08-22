import streamlit as st
import api_client
import time
from api_client import BASE_URL
import requests

# Настройка
st.set_page_config(page_title="ML Личный кабинет", layout="wide")
st.title("🧠 ML Prediction Service")

# Инициализация session_state
if 'token' not in st.session_state:
    st.session_state.token = None
if 'user_id' not in st.session_state:
    st.session_state.user_id = None
if 'username' not in st.session_state:
    st.session_state.username = None
if 'page' not in st.session_state:
    st.session_state.page = "home"


def logout():
    st.session_state.clear()
    st.rerun()


def fetch_user_info(token: str):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/users/me", headers=headers)
    return response.json() if response.status_code == 200 else None


def login_page():
    st.subheader("🔐 Вход")
    username = st.text_input("Имя пользователя")
    password = st.text_input("Пароль", type="password")

    if st.button("Войти"):
        if not username or not password:
            st.error("Заполните все поля")
        else:
            token = api_client.login(username, password)
            if token:
                st.session_state.token = token
                user_info = fetch_user_info(token)  # получаем id и email
                if user_info:
                    st.session_state.user_id = user_info["id"]
                    st.session_state.username = user_info["email"]
                    st.session_state.page = "dashboard"
                    st.rerun()
                else:
                    st.error("Не удалось загрузить данные пользователя")
            else:
                st.error("Неверный логин или пароль")

    if st.button("← Назад"):
        st.session_state.page = "home"
        st.rerun()


def register_page():
    st.subheader("📝 Создать аккаунт")

    email = st.text_input("Email", placeholder="your@email.com")
    password = st.text_input("Пароль", type="password", placeholder="минимум 8 символов")
    confirm_password = st.text_input("Подтвердите пароль", type="password")

    if st.button("Зарегистрироваться", use_container_width=True):
        if not email or not password:
            st.error("Все поля обязательны")
        elif password != confirm_password:
            st.error("Пароли не совпадают")
        else:
            with st.spinner("Регистрируем..."):
                success, msg = api_client.signup(email, password)
                if success:
                    st.success(msg)
                    time.sleep(1.5)
                    st.session_state.page = "login"
                    st.rerun()
                else:
                    st.error(msg)  

    if st.button("← Назад", use_container_width=True):
        st.session_state.page = "home"
        st.rerun()

def home_page():
    st.markdown("""
    ## Добро пожаловать в ML Prediction Service!

    ### 💬 Это место, где Вы можете задать вопросы ИИ-агенту и получить на них ответы :)
                
    Войдите или зарегистрируйтесь, чтобы начать.
    """)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔐 Войти", use_container_width=True):
            st.session_state.page = "login"
            st.rerun()
    with col2:
        if st.button("📝 Регистрация", use_container_width=True):
            st.session_state.page = "register"
            st.rerun()

def dashboard():
    st.sidebar.title(f"{st.session_state.username}")
    balance = api_client.get_balance(st.session_state.token)
    st.sidebar.metric("Баланс", f"{balance} ₽")
    if st.sidebar.button("Выйти", use_container_width=True):
        logout()

    tabs = st.tabs(["💬 Чат", "💳 Пополнить баланс"])

    with tabs[0]:
        st.subheader("💬 ML Ассистент")

        # Кнопка "Обновить чат"
        if st.button("🔄 Обновить чат", key="refresh_chat", help="Нажмите, чтобы обновить историю сообщений"):
            st.rerun()  # Полная перезагрузка страницы с сохранением session_state

        # Загружаем историю
        history = api_client.get_predictions(st.session_state.token, st.session_state.user_id)

        chat_container = st.container()

        with chat_container:
            if not history:
                st.markdown("_Пока нет сообщений. Напишите что-нибудь!_")
            else:
                for item in history:
                    with st.chat_message("user"):
                        st.write(item["input_data"])
                    with st.chat_message("assistant"):
                        st.write(item["prediction_result"])

        # Поле ввода
        user_input = st.chat_input("Напишите сообщение...")
        if user_input:
            # Проверяем баланс
            current_balance = api_client.get_balance(st.session_state.token)
            cost_per_request = 10

            if current_balance < cost_per_request:
                with st.chat_message("assistant"):
                    st.write(f"Недостаточно средств. Баланс: {current_balance} ₽, требуется: {cost_per_request} ₽.")
            else:
                with st.chat_message("user"):
                    st.write(user_input)
                with st.chat_message("assistant"):
                    with st.spinner("🧠 Генерирую ответ..."):
                        success, msg = api_client.send_ml_task(
                            token=st.session_state.token,
                            user_id=st.session_state.user_id,
                            input_data=user_input
                        )
                        if success:
                            st.rerun()
                        else:
                            st.write(msg)

    with tabs[1]:
        st.subheader("Пополнить баланс")
        amount = st.number_input("Сумма", min_value=10, value=10, step=10)
        if st.button("Пополнить"):
            if api_client.top_up_balance(st.session_state.token, amount):
                st.success(f"✅ Пополнено на {amount}!")
                st.rerun()
            else:
                st.error("Ошибка при пополнении")

if st.session_state.page == "home":
    home_page()
elif st.session_state.page == "login":
    login_page()
elif st.session_state.page == "register":
    register_page() 
elif st.session_state.page == "dashboard":
    dashboard()


