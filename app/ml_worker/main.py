import pika
import json
import logging
import requests
import os
from datetime import datetime
from models.ml_task import MLTask, TaskStatus
from models.prediction import MLPrediction
from services.prediction_service import PredictionService
from services.user_service import UserService
from services.balance_service import BalanceService
from database.database import SessionLocal

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Параметры RabbitMQ
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS")
RABBITMQ_VIRTUAL_HOST = os.getenv("RABBITMQ_VIRTUAL_HOST", "/")

connection_params = pika.ConnectionParameters(
    host=RABBITMQ_HOST,
    port=RABBITMQ_PORT,
    virtual_host=RABBITMQ_VIRTUAL_HOST,
    credentials=pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS),
    heartbeat=30,
    blocked_connection_timeout=60
)


def update_task_status(session, task, status, result_id=None):

    task.status = status
    task.updated_at = datetime.now()
    if status == TaskStatus.DONE:
        task.completed_at = task.updated_at
    if result_id:
        task.result_id = result_id
    session.add(task)
    session.commit()
    logger.info(f"Task {task.id} → status={status.value}, result_id={result_id}")


def fail_task(session, task, balance_service=None, user=None, reason="Unknown error", ch=None, method=None):

    logger.error(f"Task {task.id} failed: {reason}")
    
    # Возврат баланса, если указаны user и balance_service
    if balance_service and user:
        try:
            balance_service.top_up(user=user, amount=10)
            logger.info(f"Balance returned for user {user.id}")
        except Exception as e:
            logger.warning(f"Failed to return balance: {e}")

    update_task_status(session, task, TaskStatus.FAILED)

    # Подтверждаем сообщение, чтобы убрать из очереди
    if ch and method:
        ch.basic_ack(delivery_tag=method.delivery_tag)


def callback(ch, method, properties, body):
    session = SessionLocal()
    try:
        task_data = json.loads(body.decode('utf-8'))
        task_id = task_data["task_id"]
        user_id = task_data["user_id"]
        model_name = task_data["model_name"]
        input_data = task_data["input_data"]

        logger.info(f"Processing task {task_id} from user {user_id}")

        task = session.get(MLTask, task_id)
        if not task:
            logger.error(f"Task {task_id} not found")
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
            return

        if task.status != TaskStatus.PENDING:
            logger.warning(f"Task {task_id} already processed ({task.status})")
            ch.basic_ack(delivery_tag=method.delivery_tag)
            return

        update_task_status(session, task, TaskStatus.PROCESSING)


        # Валидация входных данных
        if not input_data or not input_data.strip():
            fail_task(
                session=session,
                task=task,
                reason="Empty input data",
                ch=ch, method=method
            )
            return

        # Получаем пользователя
        user = UserService(session).get_by_id(user_id)
        if not user:
            fail_task(
                session=session,
                task=task,
                reason=f"User {user_id} not found",
                ch=ch, method=method
            )
            return

        balance_service = BalanceService(session)

        # Списываем баланс
        try:
            balance_service.subtract(user=user, amount=10)
        except Exception as e:
            fail_task(
                session=session,
                task=task,
                balance_service=balance_service,
                user=user,
                reason=f"Balance deduction failed: {e}",
                ch=ch, method=method
            )
            return

        # Запрос к Ollama
        try:
            response = requests.post(
                "http://ollama:11434/api/generate",
                json={
                    "model": "llama3:latest",
                    "prompt": input_data,
                    "stream": False
                },
                timeout=60
            )
            if response.status_code != 200:
                raise Exception(f"Ollama error {response.status_code}: {response.text}")
            prediction_result = response.json().get("response", "").strip()
        except Exception as e:
            fail_task(
                session=session,
                task=task,
                balance_service=balance_service,
                user=user,
                reason=f"Ollama request failed: {e}",
                ch=ch, method=method
            )
            return

        # Сохраняем результат
        try:
            prediction = PredictionService(session).add_prediction(
                MLPrediction(
                    user_id=user_id,
                    model_name=model_name,
                    prediction_result=prediction_result
                )
            )
            update_task_status(session, task, TaskStatus.DONE, result_id=prediction.id)
            logger.info(f"Task {task_id} completed: {prediction_result[:50]}...")
        except Exception as e:
            fail_task(
                session=session,
                task=task,
                balance_service=balance_service,
                user=user,
                reason=f"Failed to save prediction: {e}",
                ch=ch, method=method
            )
            return

        # Успешно завершено — подтверждаем
        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        logger.error(f"Unexpected error in worker: {e}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
    finally:
        session.close()


if __name__ == "__main__":
    try:
        connection = pika.BlockingConnection(connection_params)
        channel = connection.channel()
        channel.queue_declare(queue='ml_task', durable=True)
        channel.basic_consume(queue='ml_task', on_message_callback=callback, auto_ack=False)
        logger.info("ML Worker started. Waiting for messages...")
        channel.start_consuming()
    except Exception as e:
        logger.critical(f"Worker failed to start: {e}")
        exit(1)