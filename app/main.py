from sqlmodel import Session
from database.config import get_settings
from database.database import init_db, get_database_engine
from services.user_service import UserService
from services.balance_service import BalanceService, TransactionType
from services.prediction_service import PredictionService
from services.ml_task_service import MLTaskService
from services.admin_service import AdminService
from services.transaction_service import TransactionService


def create_demo_data():
    
    engine = get_database_engine()
    
    with Session(engine) as session:

        user_service = UserService(session)
        balance_service = BalanceService(session)
        prediction_service = PredictionService(session)
        ml_task_service = MLTaskService(session)
        admin_service = AdminService(session)
        transaction_service = TransactionService(session)

        print("Создаем демо-пользователя")
        user = user_service.create_user("test@yandex.ru", "password123")
        print(f"Создан пользователь: {user.email} (ID: {user.id})")

        balance_service.top_up(user, 100)
        print(f"Баланс: {balance_service.get_balance(user)}")

        task = ml_task_service.run_query(user.id, "<название модели>", "<Текст запроса>")
        print(f"Создана ml-задача: {task.model_name}")

        admin = user_service.create_user("admin@yandex.ru", "admin123")
        print(f"Создан администратор: {admin.email}")

        print("\n--- История транзакций ---")
        for t in transaction_service.get_transaction_history(user.id):
            print(t)

        print("\n--- История предсказаний ---")
        for p in prediction_service.get_history(user.id):
            print(p)

        print("\n--- ML-запросы ---")
        for t in admin_service.view_user_tasks(user.id):
            print(t)

       
    # with Session(engine) as session:
    #     print("=== Создание демо-данных ===")

    #     # Создаём обычного пользователя
    #     print("\n1. Создаём демо-пользователя...")
    #     try:
    #         user = UserService.create_user(session, "test@yandex.ru", "password123")
    #         print(f"✅ Создан пользователь: {user.email} (ID: {user.id})")
    #     except ValueError as e:
    #         if "уже существует" in str(e):
    #             # Если пользователь уже есть — находим его
    #             user = UserService.get_by_email(session, "test@yandex.ru")
    #             print(f"ℹ️  Пользователь уже существует: {user.email} (ID: {user.id})")
    #         else:
    #             raise e

    #     # Пополняем баланс
    #     print(f"\n2. Пополняем баланс пользователя {user.email} на 100...")
    #     BalanceService.top_up(session, user, 100)
    #     balance = BalanceService.get_balance(session, user)
    #     print(f"✅ Баланс: {balance}")

    #     print(f"\n3. Выполняем ML-запрос от имени пользователя {user.email}...")
    #     try:
    #         prediction = MLTaskService.run_query(
    #             session=session,
    #             user_id=user.id,
    #             model_name="gpt-small-demo",
    #             input_data="Привет! Как дела?"
    #         )
    #         print(f"✅ Предсказание получено: '{prediction.prediction_result}'")
    #     except Exception as e:
    #         print(f"❌ Ошибка при выполнении ML-задачи: {e}")

    #     # Создаём администратора
    #     print("\n4. Создаём администратора...")
    #     try:
    #         admin = UserService.create_user(session, "admin@yandex.ru", "admin123")
    #         print(f"✅ Создан администратор: {admin.email} (ID: {admin.id})")
    #     except ValueError as e:
    #         if "уже существует" in str(e):
    #             admin = UserService.get_by_email(session, "admin@yandex.ru")
    #             print(f"ℹ️  Администратор уже существует: {admin.email} (ID: {admin.id})")
    #         else:
    #             raise e
            
    #     # История транзакций
    #     print("\n--- 📜 История транзакций ---")
    #     transactions = TransactionService.get_transaction_history(session, user.id)
    #     if transactions:
    #         for t in transactions:
    #             print(f"💸 {t.transaction_type.value}: {t.amount} | {t.timestamp}")
    #     else:
    #         print("Нет транзакций.")

    #     # История предсказаний
    #     print("\n--- 🤖 История предсказаний ---")
    #     predictions = PredictionService.get_history(session, user.id)
    #     if predictions:
    #         for p in predictions:
    #             print(f"🧠 {p.model_name} → '{p.prediction_result}' | {p.timestamp}")
    #     else:
    #         print("Нет предсказаний.")

    #     # ML-задачи
    #     print("\n--- 🧩 ML-задачи ---")
    #     tasks = AdminService.view_user_tasks(session, user.id)
    #     if tasks:
    #         for t in tasks:
    #             print(f"🔧 {t.model_name} | {t.status} | {t.created_at}")
    #     else:
    #         print("Нет ML-задач.")

if __name__ == "__main__":
    settings = get_settings()

    print(settings.DB_HOST)
    print(settings.DB_NAME)
    print(settings.DB_USER)

    init_db(drop_all=True)
    print("Init DB has been success")

    create_demo_data()