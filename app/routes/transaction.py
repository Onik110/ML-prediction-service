from fastapi import APIRouter, HTTPException, status, Depends
from database.database import get_session
from services.transaction_service import TransactionService
import logging

logger = logging.getLogger(__name__)


transaction_route = APIRouter()

# просмотр истории предсказаний
@transaction_route.get("/{user_id}")
async def view_transactions(user_id: int, session=Depends(get_session)):
    transaction = TransactionService(session)
    try:
        return transaction.get_transaction_history(user_id)
    except Exception as e:
        logger.error(f"Error transaction task: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to transaction"
        )