from fastapi import APIRouter, HTTPException, status, Depends
from database.database import get_session
from services.balance_service import BalanceService
from services.user_service import UserService
import logging

logger = logging.getLogger(__name__)

balance_route = APIRouter()

# просмотр баланса 
@balance_route.get("")
async def view_balance(user_id: int, session=Depends(get_session)):
    user_service = UserService(session)
    balance_service = BalanceService(session)

    user = user_service.get_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found"
        )

    balance = balance_service.get_balance(user)
    return {"user_id": user_id, "balance": balance}


# пополнение баланса
@balance_route.post('/top-up')
async def top_up_balance(email: str, amount: int, session=Depends(get_session)):
    user_service = UserService(session)
    balance_service = BalanceService(session)

    user = user_service.get_by_email(email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with email {email} not found"
        )
    try:
        balance_service.top_up(user, amount)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The amount must be an integer greater than 0"
        )
    return {"message": f"Balance for user {email} successfully topped up by {amount}"}

