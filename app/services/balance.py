from services.transaction import Transaction, TransactionType
from sqlmodel import Session
from typing import List

class Balance:
    def __init__(self, user_id: int, session: Session):
        self.user_id = user_id
        self.session = session
    
    def top_up(self, transaction_id: int, amount: int) -> Transaction:
        """Пополнение баланса — создаёт транзакцию в БД"""
        if amount <= 0:
            raise ValueError("Сумма пополнения должна быть положительной")

        transaction = Transaction(
            id=transaction_id,
            user_id=self.user_id,
            amount=amount,
            transaction_type=TransactionType.TOP_UP
        )
        self.session.add(transaction)
        self.session.commit()
        self.session.refresh(transaction)
        print(f"Баланс успешно пополнен на {amount}.")
        return transaction

    def subtract(self, transaction_id: int, user_id: int, amount: int) -> Transaction:
        if amount <= 0:
            raise ValueError("Сумма списания должна быть положительной")
        
        current_balance = self.amount 
        if current_balance < amount:
            raise ValueError("Недостаточно средств на балансе")
        
        transaction = Transaction(
            id=transaction_id,
            user_id=user_id,
            amount=amount,
            transaction_type=TransactionType.SUBTRACT
        )
        self.session.add(transaction)
        self.session.commit()
        self.session.refresh(transaction)
        print(f"Со счета списано {amount}.")
        return transaction

    @property
    def amount(self):
        from sqlmodel import select

        # Сумма пополнений
        income = self.session.exec(
            select(Transaction.amount).where(
                Transaction.user_id == self.user_id,
                Transaction.transaction_type == TransactionType.TOP_UP
            )
        ).all()

        # Сумма списаний
        expenses = self.session.exec(
            select(Transaction.amount).where(
                Transaction.user_id == self.user_id,
                Transaction.transaction_type.in_([
                    TransactionType.SUBTRACT,
                    TransactionType.ML_OPERATION
                ])
            )
        ).all()

        return sum(income, 0) - sum(expenses, 0)

    def get_transaction_history(self) -> List[Transaction]:
        from sqlmodel import select

        return self.session.exec(
            select(Transaction)
            .where(Transaction.user_id == self.user_id)
            .order_by(Transaction.timestamp.desc())
        ).all()
