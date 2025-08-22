from fastapi import APIRouter, HTTPException, status, Depends
from database.database import get_session
from services.balance_service import BalanceService
from services.user_service import UserService
from models.user import User
from models.top_up_balance import TopUpRequest
from auth.authenticate import get_current_user
import logging

logger = logging.getLogger(__name__)

balance_route = APIRouter()

# просмотр баланса 
@balance_route.get("/{user_id}")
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


@balance_route.post('/top_up')
async def top_up_balance(
    request: TopUpRequest,
    current_user: User = Depends(get_current_user),  
    session=Depends(get_session)
):
    amount = request.amount

    if amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Сумма должна быть больше 0"
        )

    try:
        balance_service = BalanceService(session)
        balance_service.top_up(current_user, amount)
        return {"message": f"Баланс успешно пополнен на {amount}"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    
@balance_route.get("/me")
async def view_own_balance(
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    balance_service = BalanceService(session)
    balance = balance_service.get_balance(current_user)
    return {"user_id": current_user.id, "balance": balance}