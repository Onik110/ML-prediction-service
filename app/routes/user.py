from fastapi import APIRouter, HTTPException, status, Depends
from database.database import get_session
from models.user_log_aut import UserCreateLogin
from services.balance_service import BalanceService
from services.user_service import UserService
from services.ml_task_service import MLTaskService
from services.prediction_service import PredictionService
from models.user import User
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

user_route = APIRouter()

@user_route.post(
    '/signup',
    response_model=Dict[str, str],
    status_code=status.HTTP_201_CREATED,
    summary="User Registration",
    description='Registration a new user with email and password'
)
async def signup(data: UserCreateLogin, session=Depends(get_session)) -> Dict[str, str]:
    try:
        user_service = UserService(session)
        user_service.create_user(data.email, data.password)
        logger.info(f"New user registered: {data.email}")
        return {"message": "User successfully registered"}

    except ValueError as e:
        error_msg = str(e)
        if "already exists" in error_msg:
            logger.warning(f"Signup attempt with existing email: {data.email}")
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User with this email already exists"
            )
        else:
            logger.warning(f"Validation error: {error_msg}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid input: {error_msg}"
            )
    
    except Exception as e:
        logger.error(f"Error during signup: {str(e)}") 
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating user: {str(e)}"
        )
    
    
    except Exception as e:
        logger.error(f"Error during signup: {str(e)}") 
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating user: {str(e)}"
        )
    

@user_route.post(
    '/signin',
    response_model=Dict[str, str],
    status_code=status.HTTP_200_OK,
    summary="User autentification",
    description='Autorization user with email and password'
)
async def signin(data: UserCreateLogin, session=Depends(get_session)) -> Dict[str, str]:
    user_service = UserService(session)
    user = user_service.get_by_email(data.email)
    if user is None:
        logger.info(f"Login attempt with non-existent email: {data.email}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="User doesn`t exist"
        )
    
    user_service.password = user.password  

    if not user_service.check_password(data.password):
        logger.info(f"Failed password for user with email: {data.email}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Wrong password"
        )
    
    return {'messange': 'User signed in successfully'} 


@user_route.get(
    "/all_users",
    response_model=List[User],
    status_code=status.HTTP_200_OK,
    summary="Get all users",
    description="Returns a list of all registered users"
)
def get_all_users(session=Depends(get_session)):
    user_service = UserService(session)
    try:
        users = user_service.get_all_users()
        logger.info(f"Retrieved {len(users)} users")
        return users
    except Exception as e:
        logger.error(f"Error fetching users: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve users"
        )


# просмотр баланса 
@user_route.get('/view_balance')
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
@user_route.post('/top_up_balance')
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
    return { f"Balance user with ID {email} succesful top up {amount}"}


# отправка данных для предсказания
@user_route.post('/prediction')
async def prediction(user_id: int, model_name: str, input_data: str, session=Depends(get_session)):
    prediction = MLTaskService(session)
    try:
        prediction.run_query(user_id, model_name, input_data)
        return {'Your question sent successfully!'}
    except Exception as e:
        logger.error(f"Error prediction task: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to prediction"
        )


# просмотр истории предсказаний
@user_route.get('/view_predictions')
async def prediction(user_id: int, session=Depends(get_session)):
    prediction = PredictionService(session)
    try:
        return prediction.get_history(user_id)
    except Exception as e:
        logger.error(f"Error prediction task: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to prediction"
        )
    

