from dataclasses import dataclass, field
from datetime import datetime
from typing import List
from enum import Enum
import re
import bcrypt


class TransactionType(Enum):
    TOP_UP = "Пополнение"
    SUBTRACT = "Списание"
    ML_OPERATION = "ML-запрос" 

@dataclass
class Transaction:
    id: int
    user_id: int
    amount: int 
    transaction_type: TransactionType
    timestamp: datetime = field(default_factory=datetime.now)

    def __str__(self):
        return f"Транзакция #{self.id}: {self.transaction_type.value} {self.amount} ({self.timestamp})"

@dataclass
class MLPrediction:
    id: int
    user_id: int
    model_name: str
    prediction_result: str = ""  
    timestamp: datetime = field(default_factory=datetime.now)

    def __str__(self):
        return f"Предсказание #{self.id}: {self.model_name} → {self.prediction_result} (пользователь c id={self.user_id})"

@dataclass
class Balance:
    _amount: int = 0
    _transactions: List[Transaction] = field(default_factory=list)

    def top_up(self, transaction_id: int, user_id: int, amount: int):
        if amount <= 0:
            raise ValueError("Сумма пополнения должна быть положительной")
        self._amount += amount
        transaction = Transaction(
            id=transaction_id,
            user_id=user_id,
            amount=amount,
            transaction_type=TransactionType.TOP_UP
        )
        self._transactions.append(transaction)
        print(f"Баланс успешно пополнен на {amount}.")
        return transaction

    def subtract(self, transaction_id: int, user_id: int, amount: int):
        if amount <= 0:
            raise ValueError("Сумма списания должна быть положительной")
        if self._amount < amount:
            raise ValueError("Недостаточно средств на балансе")
        self._amount -= amount
        transaction = Transaction(
            id=transaction_id,
            user_id=user_id,
            amount=amount,
            transaction_type=TransactionType.SUBTRACT
        )
        self._transactions.append(transaction)
        print(f"Со счета списано {amount}.")
        return transaction

    @property
    def amount(self):
        return self._amount

    def get_transaction_history(self) -> List[Transaction]:
        return self._transactions.copy()

@dataclass
class PredictionHistory:
    _predictions: List[MLPrediction] = field(default_factory=list)

    def add_prediction(self, prediction: MLPrediction):
        self._predictions.append(prediction)

    def get_prediction_history(self) -> List[MLPrediction]:
        return self._predictions.copy()

@dataclass
class User:
    id: int
    email: str
    _password_hash: bytes = field(init=False)
    balance: Balance = field(default_factory=Balance)
    prediction_history: PredictionHistory = field(default_factory=PredictionHistory)

    def set_password(self, password: str):
        self._validate_password(password)
        self._password_hash = self._hash_password(password)

    def _validate_email(self):
        pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        if not pattern.match(self.email):
            raise ValueError("Некорректный формат почты")

    def _validate_password(self, password: str):
        if len(password) < 8:
            raise ValueError("Пароль должен содержать минимум 8 символов")
    
    def _hash_password(self, password: str) -> bytes:
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

    def check_password(self, password: str) -> bool:
        return bcrypt.checkpw(password.encode('utf-8'), self._password_hash)

    @property
    def user_email(self):
        return self.email    
    
    @property
    def user_id(self):
        return self.id

@dataclass
class Admin(User):
    system_manager: "SystemManager" = field(default=None)

    def view_user_transactions(self, user_id: int) -> List[Transaction]:
        user = self.system_manager.find_user_by_id(user_id)
        return user.balance.get_transaction_history()

    def view_user_predictions(self, user_id: int) -> List[MLPrediction]:
        user = self.system_manager.find_user_by_id(user_id)
        return user.prediction_history.get_prediction_history()

@dataclass
class SystemManager:
    def __init__(self):
        self._users: List[User] = []
        self._transaction_counter: int = 0
        self._prediction_counter: int = 0

    def _generate_transaction_id(self) -> int:
        self._transaction_counter += 1
        return self._transaction_counter

    def _generate_prediction_id(self) -> int:
        self._prediction_counter += 1
        return self._prediction_counter

    def authorize_user(self, email: str, password: str):
        for user in self._users:
            if user.user_email == email and user.check_password(password):
                return user
        raise ValueError("Ошибка! Проверьте введенный логин и пароль")

    def registration_user(self, email: str, password: str):
        if any(user.user_email == email for user in self._users):
            raise ValueError("Пользователь с таким email уже существует")
        user_id = len(self._users) + 1
        new_user = User(user_id, email)
        new_user.set_password(password)
        self._users.append(new_user)
        return new_user

    def find_user_by_id(self, user_id: int) -> User:
        for user in self._users:
            if user.user_id == user_id:
                return user
        raise ValueError(f"Пользователь с id={user_id} не найден")

    def top_up_balance(self, user_id: int, amount: int):
        user = self.find_user_by_id(user_id)
        transaction_id = self._generate_transaction_id()
        return user.balance.top_up(transaction_id, user_id, amount)

    def reduce_balance(self, user_id: int, amount: int):
        user = self.find_user_by_id(user_id)
        transaction_id = self._generate_transaction_id()
        return user.balance.subtract(transaction_id, user_id, amount)

@dataclass
class MLModel:
    model_name: str
    system_manager: SystemManager


    def validate_data(self):
        pass

    def run_operation(self, user_id: int):
        print(f"Выполняется ML-task для пользователя c id={user_id}")
        
        self.validate_data()
        
        prediction = self.predict_model(user_id)
        
        self.system_manager.reduce_balance(user_id, 5)
        
        print("Операция ML-task выполнена")

        return prediction

    def predict_model(self, user_id: int) -> MLPrediction:
        prediction_id = self.system_manager._generate_prediction_id()
        
        prediction = MLPrediction(
            id=prediction_id,
            user_id=user_id,
            model_name=self.model_name,
            prediction_result='<actual_prediction>'
        )
        
        user = self.system_manager.find_user_by_id(user_id)
        user.prediction_history.add_prediction(prediction)
        
        return prediction

if __name__ == '__main__':
    service = SystemManager()

    user = service.registration_user("test@yandex.ru", "test_password_123")
    print(f"Зарегистрированный пользователь: {user.user_email} c id={user.user_id}")

    service.top_up_balance(user.user_id, 50)
    print(f"Баланс после пополнения: {user.balance.amount}")
    
    ml_model = MLModel("Ответ модели:", service)
    prediction = ml_model.run_operation(user.user_id)
    print(f"Баланс после ML операции: {user.balance.amount}")

    admin_user = service.registration_user("admin@crt.ru", "12345678")
    admin = Admin(admin_user.id, admin_user.email, admin_user.balance, admin_user.prediction_history)
    admin.set_password("12345678")
    admin.system_manager = service
    service._users[-1] = admin
    print(f"Зарегистрированный администратор: {admin.user_email} c id={admin.user_id}")
    
    print(f"Проверка правильного пароля: {user.check_password('test_password_123')}")
    print(f"Хэш пароль: {user._password_hash}")
    
    service.top_up_balance(user.user_id, 100)
    print(f"Баланс после пополнения администратором: {user.balance.amount}")

    print("\n--- История транзакций пользователя ---")
    transactions = admin.view_user_transactions(user.user_id)
    for transaction in transactions:
        print(transaction)

    print("\n--- История предсказаний пользователя ---")
    predictions = admin.view_user_predictions(user.user_id)
    for prediction in predictions:
        print(prediction)