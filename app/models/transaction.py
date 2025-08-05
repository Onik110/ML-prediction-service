from enum import Enum
from datetime import datetime
from sqlmodel import SQLModel, Field, Relationship
from typing import Optional

class TransactionType(Enum):
    TOP_UP = "Пополнение"
    SUBTRACT = "Списание"

class Transaction(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    amount: int
    transaction_type: TransactionType
    timestamp: datetime = Field(default_factory=datetime.now)

    user: Optional["User"] = Relationship(back_populates="transactions")