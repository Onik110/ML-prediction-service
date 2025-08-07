from sqlmodel import Session, select
from models.transaction import Transaction, TransactionType

class TransactionService:
    def __init__(self, session: Session):
        self.session = session
        
    def add_transaction(self, user_id: int, amount: int, transaction_type: TransactionType) -> Transaction:

        transaction = Transaction(
            user_id=user_id,
            amount=amount,
            transaction_type=transaction_type
        )
        self.session.add(transaction)
        self.session.commit()
        self.session.refresh(transaction)
        return transaction

    def get_transaction_history(self, user_id: int) -> list[Transaction]:
        return self.session.exec(
            select(Transaction)
            .where(Transaction.user_id == user_id)
            .order_by(Transaction.timestamp.desc())
        ).all()
