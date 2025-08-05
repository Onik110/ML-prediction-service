from sqlmodel import Session, select
from .transaction_service import TransactionService
from models.transaction import TransactionType, Transaction
from models.user import User

class BalanceService:
    def __init__(self, session: Session):
        self.session = session
        self.transaction_service = TransactionService(session) 

    def top_up(self, user: User, amount: int) -> Transaction:
        if amount <= 0:
            raise ValueError("Сумма пополнения должна быть положительной")

        transaction = self.transaction_service.add_transaction(
            user_id=user.id, 
            amount=amount, 
            transaction_type=TransactionType.TOP_UP
        )

        return transaction

    def subtract(self, user: User, amount: int) -> Transaction:
        current = self.get_balance(user)
        if current < amount:
            raise ValueError("Недостаточно средств")

        transaction = self.transaction_service.add_transaction(
            user_id=user.id, 
            amount=amount, 
            transaction_type=TransactionType.SUBTRACT
        )

        return transaction

    def get_balance(self, user: User) -> int:
        income = self.session.exec(
            select(Transaction.amount).where(
                Transaction.user_id == user.id,
                Transaction.transaction_type == TransactionType.TOP_UP
            )
        ).all()

        expenses = self.session.exec(
            select(Transaction.amount).where(
                Transaction.user_id == user.id,
                Transaction.transaction_type == TransactionType.SUBTRACT
            )
        ).all()

        return sum(income, 0) - sum(expenses, 0)

    