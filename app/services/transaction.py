from datetime import datetime
from enum import Enum
from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING



if TYPE_CHECKING:
    from user.user import User

class TransactionType(Enum):
    TOP_UP = "Пополнение"
    SUBTRACT = "Списание"
    ML_OPERATION = "ML-запрос" 

class Transaction(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    amount: int
    transaction_type: TransactionType
    timestamp: datetime = Field(default_factory=datetime.now)
    
    user: Optional["User"] = Relationship(back_populates="transactions")

    def __str__(self):
        return f"Транзакция #{self.id}: {self.transaction_type.value} {self.amount} ({self.timestamp})"
