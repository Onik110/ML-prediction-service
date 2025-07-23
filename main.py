from dataclasses import dataclass, field
from datetime import datetime
from typing import List
from enum import Enum
import re


class TransactionType(Enum):
    TOP_UP = "Пополнение"
    SUBSTRACT = "Списание"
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
            transaction_type=TransactionType.SUBSTRACT
        )
        self._transactions.append(transaction)
        print(f"Со счета списано {amount}.")

    def view(self):
        return self._amount

@dataclass
class User:
    id: int
    email: str
    _password: str
    balance: Balance = field(default_factory=Balance)

    def __post_init__(self):
        self._validate_email()
        self._validate_password()

    def _validate_email(self):
        pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        if not pattern.match(self.email):
            raise ValueError("Некорректный формат почты")

    def _validate_password(self):
        if len(self._password) < 8:
            raise ValueError("Пароль должен содержать минимум 8 символов")

    def check_balance(self):
        return self.balance.view()
    
    def top_up_balance(self, transaction_id: int, amount: int):
        self.balance.top_up(transaction_id, self.id, amount)
    
    def user_email(self):
        return self.email    

    def user_password(self):
        return self._password  
    
    def user_id(self):
        return self.id


@dataclass
class Admin(User):
    system_manager: "SystemManager" = field(default=None) 

    def add_balance(self, transaction_id: int, user_id: int, amount: int):
        user = self.system_manager.find_user_by_id(user_id)
        user.balance.top_up(transaction_id, user_id, amount)
        print(f"Администратор пополнил баланс пользователя id={user_id} на сумму {amount}.")

    def view_user_transactions(self, user_id: int) -> List[Transaction]:
        user = self.system_manager.find_user_by_id(user_id)
        return user.balance._transactions.copy()


@dataclass
class SystemManager:
    def __init__(self):
        self._users: List[User] = []
        self._transaction_counter: int = 0

    def _generate_transaction_id(self) -> int:
        """Генерация уникального ID для транзакции"""
        self._transaction_counter += 1
        return self._transaction_counter


    def authorize_user(self, email: str, password: str):
        for user in self._users:
            if user.user_email() == email and user.user_password() == password:
                return user
        raise ValueError("Ошибка! Проверьте введенный логин и пароль")

    def registration_user(self, email: str, password: str):
        if any(user.user_email() == email for user in self._users):
            raise ValueError("Пользователь с таким email уже существует")
        user_id = len(self._users) + 1
        new_user = User(user_id, email, password)
        self._users.append(new_user)
        return new_user

    def find_user_by_id(self, user_id: int) -> User:
        for user in self._users:
            if user.user_id() == user_id:
                return user
        raise ValueError(f"Пользователь с id={user_id} не найден")

    def reduce_balance(self, user_id: int, amount: int):
        user = self.find_user_by_id(user_id)
        transaction_id = self._generate_transaction_id()
        user.balance.subtract(transaction_id, user_id, amount)
        print(f"С баланса пользователя c id={user_id} списано {amount}.")

    

@dataclass
class MLmodel:
    model_name: str

    def __init__(self, system_manager: SystemManager):
        self.system_manager = system_manager

    def run_operation(self, user_id: int):
        print(f"Выполняется ML-task для пользователя c id={user_id}")
        self.system_manager.reduce_balance(user_id, 5)  
        print("Операция ML-task выполнена")

    def validate_data(self):
        pass

    def predict_model(self):
        pass

if __name__ == '__main__':
    service = SystemManager()
    
    user = service.registration_user("test@yandex.ru", "test_password_123")
    print(f"Зарегистрированный пользователь: {user.user_email()} c id={user.user_id()}")

    transaction_id = service._generate_transaction_id()
    user.top_up_balance(transaction_id, 50)
    print(f"Баланс после пополнения: {user.check_balance()}")
    
    
    ml_model = MLmodel(service)
    ml_model.run_operation(user.user_id())
    
    print(f"Баланс после ML операции: {user.check_balance()}")

    admin = Admin(id = len(service._users) + 1, email="admin@crt.ru", _password="12345678")
    admin.system_manager = service  
    service._users.append(admin)  
    print(f"Зарегистрированный администратор: {admin.user_email()} c id={admin.user_id()}")
    
    transaction_id = service._generate_transaction_id()
    admin.add_balance(transaction_id, user.user_id(), 100) 
    print(f"Баланс после пополнения администратором: {user.check_balance()}")


    print("\n--- История транзакций пользователя ---")
    transactions = admin.view_user_transactions(user.user_id())
    for transaction in transactions:
        print(transaction)