from __future__ import annotations 
from typing import Optional, List, TYPE_CHECKING
import re
import bcrypt
from services.balance import Balance
from sqlmodel import SQLModel, Field, Session, Relationship
from pydantic import ConfigDict 

if TYPE_CHECKING:
    from services.transaction import Transaction
    from models.prediction import PredictionHistory, MLPrediction

class User(SQLModel, table=True):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(
        unique = True,
        index = True,
        min_length = 5,
        max_length = 255
        
    )
    password_hash: str 

    transactions: List["Transaction"] = Relationship(back_populates="user")
    predictions: List["MLPrediction"] = Relationship(back_populates="user")

    def __init__(self, *args, session: Session = None, **kwargs):
        super().__init__(*args, **kwargs)
        if session is not None:
            self._session = session
            self.balance = Balance(user_id=self.id, session=session)
            self.prediction_history = PredictionHistory(user_id=self.id, session=session)
        else:
            # Для ORM при загрузке из БД (без сессии)
            self._session = None
            self.balance = None
            self.prediction_history = None

    def set_password(self, password: str):
        self._validate_password(password)
        self.password_hash = self._hash_password(password)

    def _validate_email(self):
        pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        if not pattern.match(self.email):
            raise ValueError("Некорректный формат почты")

    def _validate_password(self, password: str):
        if len(password) < 8:
            raise ValueError("Пароль должен содержать минимум 8 символов")
    
    def _hash_password(self, password: str) -> str:
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def check_password(self, password: str) -> bool:
        return bcrypt.checkpw(
            password.encode('utf-8'),
            self.password_hash.encode('utf-8')  
        )
    
    @property
    def user_email(self):
        return self.email    
    
    @property
    def user_id(self):
        return self.id

class Admin:
    def __init__(self, user: User, session: Session):
        self.user = user 
        self._session = session

    def view_user_transactions(self, user_id: int) -> List[Transaction]:
        """Просмотр транзакций любого пользователя"""
        from sqlmodel import select
        transactions = self._session.exec(
            select(Transaction).where(Transaction.user_id == user_id)
        ).all()
        if not transactions:
            print(f"Транзакции для пользователя {user_id} не найдены.")
        return transactions

    def view_user_predictions(self, user_id: int) -> List[MLPrediction]:
        """Просмотр истории предсказаний пользователя"""
        from sqlmodel import select
        predictions = self._session.exec(
            select(MLPrediction).where(MLPrediction.user_id == user_id)
        ).all()
        if not predictions:
            print(f"Предсказания для пользователя {user_id} не найдены.")
        return predictions
