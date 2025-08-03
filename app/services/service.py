from sqlmodel import Session, select
from services.transaction import Transaction
from models.prediction import MLPrediction, PredictionHistory
from services.balance import Balance
from typing import TYPE_CHECKING



if TYPE_CHECKING:
    from user.user import User

from user.user import User

class SystemManager:
    def __init__(self, session: Session):
        self.session = session

    def _generate_id(self, model):
        """Генерация ID на основе последнего значения в БД"""
        last_id = self.session.exec(select(model.id).order_by(model.id.desc())).first()
        return (last_id or 0) + 1

    def _generate_transaction_id(self) -> int:
        return self._generate_id(Transaction)

    def _generate_prediction_id(self) -> int:
        return self._generate_id(MLPrediction)

    def authorize_user(self, email: str, password: str) -> User:
        # from user.user import User

        user = self.session.exec(select(User).where(User.email == email)).first()
        if not user or not user.check_password(password):
            raise ValueError("Ошибка! Проверьте введенный логин и пароль")
        user._session = self.session
        user.balance = Balance(user_id=user.id, session=self.session)
        user.prediction_history = PredictionHistory(user_id=user.id, session=self.session)
        return user

    def registration_user(self, email: str, password: str) -> User:
        # from user.user import User

        existing = self.session.exec(select(User).where(User.email == email)).first()
        if existing:
            raise ValueError("Пользователь с таким email уже существует")

        user_id = self._generate_id(User)
        user = User(id=user_id, email=email)
        user.set_password(password)

        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)

        user._session = self.session
        user.balance = Balance(user_id=user.id, session=self.session)
        user.prediction_history = PredictionHistory(user_id=user.id, session=self.session)

        return user

    def find_user_by_id(self, user_id: int) -> User:
        # from user.user import User

        user = self.session.get(User, user_id)
        if not user:
            raise ValueError(f"Пользователь с id={user_id} не найден")

        user._session = self.session
        user.balance = Balance(user_id=user.id, session=self.session)
        user.prediction_history = PredictionHistory(user_id=user.id, session=self.session)

        return user

    def top_up_balance(self, user_id: int, amount: int) -> Transaction:
        user = self.find_user_by_id(user_id)
        transaction_id = self._generate_transaction_id()
        return user.balance.top_up(transaction_id, amount)

    def reduce_balance(self, user_id: int, amount: int) -> Transaction:
        user = self.find_user_by_id(user_id)
        transaction_id = self._generate_transaction_id()
        return user.balance.subtract(transaction_id, amount)