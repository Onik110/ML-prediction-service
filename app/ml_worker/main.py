import pika
import time
import logging
import dotenv
import os

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)
# Настройка логирования 

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS")


connection_params = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        virtual_host='/',
        credentials=pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS),
        heartbeat=30,
        blocked_connection_timeout=2
    )

connection = pika.BlockingConnection(connection_params)
channel = connection.channel()
queue_name = 'ml_task'
channel.queue_declare(queue=queue_name)  # Создание очереди (если не существует)


# Функция, которая будет вызвана при получении сообщения
def callback(ch, method, properties, body):
    time.sleep(3) # Имитация полезной работы
    logger.info(f"Received: '{body}'")
    ch.basic_ack(delivery_tag=method.delivery_tag) # Ручное подтверждение обработки сообщения

# Подписка на очередь и установка обработчика сообщений
channel.basic_consume(
    queue=queue_name,
    on_message_callback=callback,
    auto_ack=False  # Автоматическое подтверждение обработки сообщений
)

logger.info('Waiting for messages. To exit, press Ctrl+C')
channel.start_consuming()



# import pika
# import json
# import os
# import logging
# import requests
# from dotenv import load_dotenv
# from database.database import get_session  # ← Используем существующий engine

# load_dotenv()

# # Настройка логирования
# logging.basicConfig(
#     level=logging.DEBUG,
#     format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
# )
# logger = logging.getLogger(__name__)

# # === Конфигурация ===
# RABBITMQ_HOST = os.getenv("RABBITMQ_HOST")
# RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT"))
# RABBITMQ_USER = os.getenv("RABBITMQ_USER")
# RABBITMQ_PASS = os.getenv("RABBITMQ_PASS")
# QUEUE_NAME = os.getenv("QUEUE_NAME", "ml_tasks")


# def save_result_to_db(task_id: int, model_name: str, input_data: str, result: str, worker_id: str):
#     try:
#         with get_session() as session:
#             from models.prediction import MLPrediction
#             prediction = MLPrediction(
#                 task_id=task_id,
#                 model_name=model_name,
#                 input_data=input_data,
#                 prediction_result=result,
#                 worker_id=worker_id
#             )
#             session.add(prediction)
#             session.commit()
#             logger.info(f"Saved result from worker {worker_id} for task_id={task_id}")
#     except Exception as e:
#         logger.error(f"DB error: {e}")
#         raise


# # === Callback функция ===
# def callback(ch, method, properties, body):
#     try:
#         task_data = json.loads(body.decode('utf-8'))
#         task_id = task_data.get('task_id')
#         model_name = task_data.get('model_name')
#         input_data = task_data.get('input_data', '').strip()

#         if not task_id or not input_data:
#             logger.warning(f"[⚠️] Missing task_id or input_data in task {task_id}")
#             ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
#             return

#         logger.info(f"[✅] Worker {os.getenv('WORKER_ID', 'unknown')} processing task {task_id}: '{input_data[:50]}...'")

#         # Валидация данных
#         if len(input_data) < 5:
#             logger.warning(f"[⚠️] Task {task_id} too short: {len(input_data)} chars")
#             ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
#             return

#         # Вызов модели 
#         ollama_url = "http://ollama:11435/api/generate"
#         payload = {
#             "model": model_name or "llama3",
#             "prompt": f"Обработай следующий текст: {input_data}",
#             "stream": False
#         }

#         response = requests.post(ollama_url, json=payload, timeout=30)
#         if response.status_code == 200:
#             result = response.json().get("response", "").strip()
#         else:
#             raise Exception(f"Ollama error: {response.status_code} - {response.text}")

#         # Сохраняем результат в PostgreSQL
#         save_result_to_db(
#             task_id=task_id,
#             model_name=model_name,
#             input_data=input_data,
#             result=result,
#             worker_id=os.getenv("WORKER_ID", "unknown")
#         )

#         # Подтверждаем обработку
#         ch.basic_ack(delivery_tag=method.delivery_tag)

#         logger.info(f"[✔] Task {task_id} processed by worker {os.getenv('WORKER_ID', 'unknown')}")

#     except Exception as e:
#         logger.error(f"[❌] Failed to process task {task_id}: {e}")
#         ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)


# # === Основной запуск ===
# if __name__ == "__main__":
#     # Параметры подключения
#     credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
#     connection_params = pika.ConnectionParameters(
#         host=RABBITMQ_HOST,
#         port=RABBITMQ_PORT,
#         virtual_host='/',
#         credentials=credentials,
#         heartbeat=30,
#         blocked_connection_timeout=2
#     )

#     try:
#         connection = pika.BlockingConnection(connection_params)
#         channel = connection.channel()

#         # Объявление очереди
#         channel.queue_declare(queue=QUEUE_NAME, durable=True)

#         # Подписка
#         channel.basic_consume(
#             queue=QUEUE_NAME,
#             on_message_callback=callback,
#             auto_ack=False
#         )

#         logger.info(f"[🟢] Worker {os.getenv('WORKER_ID', 'unknown')} started. Waiting for messages...")
#         logger.info("To exit, press Ctrl+C")

#         channel.start_consuming()

#     except KeyboardInterrupt:
#         logger.info("[🛑] Worker stopped by user.")
#     except Exception as e:
#         logger.critical(f"[🚨] Fatal error: {e}")
#         raise
#     finally:
#         if 'connection' in locals() and connection.is_open:
#             connection.close()