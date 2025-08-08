from fastapi import APIRouter, HTTPException, status, Depends
from database.database import get_session
from services.ml_task_service import MLTaskService
from services.prediction_service import PredictionService
import logging

logger = logging.getLogger(__name__)

prediction_route = APIRouter()

# просмотр истории предсказаний
@prediction_route.get("")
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

# отправка данных для предсказания
@prediction_route.post("")
async def create_prediction(user_id: int, model_name: str, input_data: str, session=Depends(get_session)):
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


