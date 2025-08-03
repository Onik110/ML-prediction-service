from database.config import get_settings
from database.database import init_db, get_database_engine
from sqlmodel import Session

from services.service import SystemManager
from models.model import MLModel
from user.user import Admin


if __name__ == '__main__':

    settings = get_settings()
    print(settings.DB_HOST)
    print(settings.DB_NAME)
    print(settings.DB_USER)

    init_db(drop_all=True)
    print("Init DB has been success")

    
    engine = get_database_engine()
    
    with Session(engine) as session:
        print("Начало сессии")

        service = SystemManager(session=session)


        user = service.registration_user(email="test@yandex.ru", password="test_password_123")
        print(f"Пользователь зарегистрирован: {user.user_email} (ID: {user.user_id})")
                

        service.top_up_balance(user.user_id, 50)
        print(f"Баланс после пополнения: {user.balance.amount}")
        
        ml_model = MLModel("Ответ модели:", service)
        prediction = ml_model.run_operation(user.user_id)
        print(f"Баланс после ML операции: {user.balance.amount}")

        admin_user = service.registration_user(email="admin@crt.ru", password="12345678")
        admin = Admin(user=admin_user, session=session)  
        print(f"Администратор создан: {admin.user_email} (ID: {admin.user_id})")

      
        service.top_up_balance(user.user_id, 100)
        print(f"Баланс после пополнения администратором: {user.balance.amount}")

        print("\n--- История транзакций пользователя ---")
        transactions = admin.view_user_transactions(user.user_id)
        if transactions:
            for t in transactions:
                print(t)
        else:
            print("Нет транзакций.")

        print("\n--- История предсказаний пользователя ---")
        predictions = admin.view_user_predictions(user.user_id)
        if predictions:
            for p in predictions:
                print(p)
        else:
            print("Нет предсказаний.")

