from datetime import datetime
from typing import List, Optional, TYPE_CHECKING
from sqlmodel import Session, Field, Relationship, SQLModel


if TYPE_CHECKING:
    from user.user import User

class MLPrediction(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    model_name: str
    prediction_result: str = ""
    timestamp: datetime = Field(default_factory=datetime.now)

    user: Optional["User"] = Relationship(back_populates="predictions")

    def __str__(self):
        return f"Предсказание #{self.id}: {self.model_name} → {self.prediction_result} (пользователь c id={self.user_id})"


class PredictionHistory:
    def __init__(self, user_id: int, session: Session):
        self.user_id = user_id
        self.session = session

    def add_prediction(self, prediction: MLPrediction):
        self.session.add(prediction)
        self.session.commit()
    
    def get_prediction_history(self) -> List[MLPrediction]:
        from sqlmodel import select
        return self.session.exec(
            select(MLPrediction)
            .where(MLPrediction.user_id == self.user_id)
            .order_by(MLPrediction.timestamp.desc())
        ).all()
