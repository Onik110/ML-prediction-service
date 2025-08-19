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
RABBITMQ_VIRTUAL_HOST = os.getenv("RABBITMQ_VIRTUAL_PORT", "/")

connection_params = pika.ConnectionParameters(
    host=RABBITMQ_HOST,
    port=RABBITMQ_PORT,
    virtual_host=RABBITMQ_VIRTUAL_HOST,
    credentials=pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS),
    heartbeat=30,
    blocked_connection_timeout=60
)

def callback(ch, method, properties, body):
    try:
        task_data = json.loads(body.decode('utf-8'))
        task_id = task_data["task_id"]
        user_id = task_data["user_id"]
        model_name = task_data["model_name"]
        input_data = task_data["input_data"]

        logger.info(f"Processing task {task_id} from user {user_id}")

        # Получаем сессию через get_session из database/database.py

        with SessionLocal() as session:
            # Находим задачу
            task = session.get(MLTask, task_id)
            if not task:
                logger.error(f"Task {task_id} not found in DB")
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                return
            

            # Проверка статуса
            if task.status != TaskStatus.PENDING:
                logger.warning(f"Task {task_id} already processed or failed")
                ch.basic_ack(delivery_tag=method.delivery_tag)
                return
            

            # Обновляем статус на PROCESSING
            task.status = TaskStatus.PROCESSING
            task.updated_at = datetime.now()
            session.add(task)
            session.commit()

            # Валидация входных данных
            if not input_data or len(input_data.strip()) == 0:
                logger.error(f"Invalid input data for task {task_id}")
                task.status = TaskStatus.FAILED
                task.completed_at = datetime.now()
                session.add(task)
                session.commit()
                logger.info(f"Task {task_id} committed: status={task.status}, result_id={task.result_id}")
                ch.basic_ack(delivery_tag=method.delivery_tag)
                logger.info(f"Task {task_id} status: {task.status.value}")
                return

            # Получаем пользователя и баланс
            user_service = UserService(session)
            balance_service = BalanceService(session)
            user = user_service.get_by_id(user_id)
            if not user:
                logger.error(f"User {user_id} not found")
                task.status = TaskStatus.FAILED
                task.completed_at = datetime.now()
                session.add(task)
                session.commit()
                ch.basic_ack(delivery_tag=method.delivery_tag)
                logger.info(f"Task {task_id} status: {task.status.value}")
                return

            # Списываем баланс
            try:
                balance_service.subtract(user=user, amount=10)
            except Exception as e:
                logger.error(f"Failed to deduct balance: {e}")
                task.status = TaskStatus.FAILED
                task.completed_at = datetime.now()
                session.add(task)
                session.commit()
                logger.info(f"Task {task_id} committed: status={task.status}, result_id={task.result_id}")
                ch.basic_ack(delivery_tag=method.delivery_tag)
                logger.info(f"Task {task_id} status: {task.status.value}")
                return

            # Вызов Ollama
            ollama_url = "http://ollama:11434/api/generate"
            payload = {
                "model": "llama3:latest",
                "prompt": input_data,
                "stream": False
            }

            try:
                response = requests.post(ollama_url, json=payload, timeout=60)
                if response.status_code != 200:
                    raise Exception(f"Ollama error: {response.status_code} - {response.text}")

                result_json = response.json()
                prediction_result = result_json.get("response", "").strip()

            except Exception as e:
                logger.error(f"Ollama request failed: {e}")
                balance_service.top_up(user=user, amount=10)  # возврат баланса
                task.status = TaskStatus.FAILED
                task.completed_at = datetime.now()
                session.add(task)
                session.commit()
                logger.info(f"Task {task_id} committed: status={task.status}, result_id={task.result_id}")
                ch.basic_ack(delivery_tag=method.delivery_tag)
                logger.info(f"Task {task_id} status: {task.status.value}")
                return

            # Сохраняем результат
            try:
                prediction_service = PredictionService(session)
                prediction = prediction_service.add_prediction(
                    MLPrediction(
                        user_id=user_id,
                        model_name=model_name,
                        prediction_result=prediction_result
                    )
                )
 
                # Обновляем задачу
                task.status = TaskStatus.DONE
                task.completed_at = datetime.now()
                task.result_id = prediction.id
                session.add(task)
                session.commit()
                
                logger.info(f"Task {task_id} completed successfully: {prediction_result[:50]}...")

            except Exception as e:
                logger.error(f"Failed to save prediction: {e}")
                balance_service.top_up(user=user, amount=10)
                task.status = TaskStatus.FAILED
                task.completed_at = datetime.now()
                session.add(task)
                session.commit()
                logger.info(f"Task {task_id} committed: status={task.status}, result_id={task.result_id}")
                ch.basic_ack(delivery_tag=method.delivery_tag)
                logger.info(f"Task {task_id} status: {task.status.value}")
                return

        # Успешное завершение
        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        logger.error(f"Error processing message: {e}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)  # Пересылаем в очередь


# Запуск воркера
if __name__ == "__main__":
    try:
        connection = pika.BlockingConnection(connection_params)
        channel = connection.channel()

        queue_name = 'ml_task' 
        channel.queue_declare(queue=queue_name, durable=True)

        channel.basic_consume(
            queue=queue_name,
            on_message_callback=callback,
            auto_ack=False  # Ручная обработка
        )

        logger.info("ML Worker started. Waiting for messages...")
        channel.start_consuming()

    except Exception as e:
        logger.critical(f"Failed to start worker: {e}")
        exit(1)