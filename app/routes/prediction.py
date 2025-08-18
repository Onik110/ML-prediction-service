from fastapi import APIRouter, HTTPException, status, Depends
from database.database import get_session
from services.ml_task_service import MLTaskService
from services.prediction_service import PredictionService
import logging

logger = logging.getLogger(__name__)

prediction_route = APIRouter()

# просмотр истории предсказаний
@prediction_route.get("/all")
async def view_predictions(user_id: int, session=Depends(get_session)):
    prediction = PredictionService(session)
    try:
        return prediction.get_history(user_id)
    except Exception as e:
        logger.error(f"Error prediction task: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to prediction"
        )

# просмотр ответа на текущий запрос
@prediction_route.get("/current")
async def get_prediction_result(task_id: int, session=Depends(get_session)):
    try:
        ml_task_service = MLTaskService(session)
        return ml_task_service.run_task(task_id=task_id)
    except Exception as e:
        logger.error(f"Error creating prediction: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send task"
        )
