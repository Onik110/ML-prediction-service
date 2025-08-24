# ML Prediction Service

**ML Prediction Service** — это веб-приложение, позволяющее пользователям задавать вопросы ИИ-моделям через удобный интерфейс. Данный сервер использует модель `llama3:latest`, но поддерживается и установка других моделей. 

---

## Функционал

- ✅ Регистрация и вход
- ✅ Пополнение/списание баланса
- ✅ Отправка текстовых запросов к ИИ
- ✅ Автоматическое списание 10 р за запрос
- ✅ История запросов и ответов
- ✅ Поддержка нескольких ML-воркеров
- ✅ Полностью асинхронная обработка через RabbitMQ
- ✅ Визуальный интерфейс на Streamlit

---

## Стек технологий

| Компонент | Технология |
|---------|-----------|
| Backend | FastAPI (Python) |
| Frontend | Streamlit |
| БД | PostgreSQL |
| Очереди | RabbitMQ |
| ML-модели | Ollama (Llama 3, Mistral и др.) |
| Контейнеризация | Docker + Docker Compose |
| Тестирование | pytest, requests |
| Аутентификация | JWT (OAuth2PasswordRequestForm) |

---

## Как запустить проект

### 1. Установить зависимости

```bash
# Убедитесь, что установлен Docker и Docker Compose
docker --version
docker compose version
```

### 2. Создай app/.env файл

```bash
# Переменные для подключения к БД 
DB_HOST=db_host
DB_USER=db_user_name
DB_PASS=db_password
DB_PORT=db_port
DB_NAME=db_name

# Переменные для подключения к RabbitMQ 
RABBITMQ_USER=rabbitmq_user_name
RABBITMQ_PASS=rabbitmq_password
RABBITMQ_HOST=rabbitmq_host
RABBITMQ_PORT=5672
RABBITMQ_VIRTUAL_HOST=/

# Для JWT
SECRET_KEY=your_secret_jwt_key

# Для API
APP_NAME=server_name
APP_DESCRIPTION=app_description
API_VERSION=api_version
```

### 3. Запустите весь проект

```bash
cd app
docker compose up --build
```

### 4. После запуска получите доступ:

#### 1. API: http://localhost:8080/api/docs (Swagger)
#### 2. Streamlit: http://localhost:8501
#### 3. RabbitMQ UI: http://localhost:15672 (логин: rabbitmq_user_name / пароль: rabbitmq_password)
#### 4. Ollama: http://localhost:11434



## 5. Тестирование

### Запусти интеграционные тесты

```bash
docker exec -it event-planner-app bash
pytest tests/ 
```


