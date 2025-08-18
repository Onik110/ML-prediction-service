import pika
import json
import os


RABBITMQ_HOST = os.getenv("RABBITMQ_HOST")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS")

# Параметры подключения
connection_params = pika.ConnectionParameters(
    host=RABBITMQ_HOST,  # Замените на адрес вашего RabbitMQ сервера
    port=RABBITMQ_PORT,          # Порт по умолчанию для RabbitMQ
    virtual_host='/',   # Виртуальный хост (обычно '/')
    credentials=pika.PlainCredentials(
        username=RABBITMQ_USER,  # Имя пользователя по умолчанию
        password=RABBITMQ_PASS  # Пароль по умолчанию
    ),
    heartbeat=30,
    blocked_connection_timeout=2
)

def send_task(task_data: dict):
    connection = pika.BlockingConnection(connection_params)
    channel = connection.channel()

    queue_name = 'ml_task_queue'
    channel.queue_declare(queue=queue_name, durable=True)

    message = json.dumps(task_data)

    channel.basic_publish(
        exchange='',
        routing_key=queue_name,
        body=message
        #properties=pika.BasicProperties(delivery_mode=2)  # persistent
    )
    connection.close()