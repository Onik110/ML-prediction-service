from sqlmodel import Session, select
from models.user import User

class AdminService:
    def __init__(self, session: Session):
        self.session = session

    def view_user_transactions(self, user_id: int):
        from services.transaction_service import TransactionService
        user = self.session.get(User, user_id)
        if not user:
            raise ValueError("Пользователь не найден")
        return TransactionService(self.session).get_transaction_history(user)

    def view_user_predictions(self, user_id: int):
        from services.prediction_service import PredictionService
        return PredictionService(self.session).get_history(user_id)

    def view_user_tasks(self, user_id: int):
        from services.ml_task_service import MLTask
        return self.session.exec(
            select(MLTask).where(MLTask.user_id == user_id)
        ).all()
