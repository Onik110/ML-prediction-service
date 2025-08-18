from fastapi import APIRouter, HTTPException, Depends
from database.database import get_session
from models.task_request import TaskRequest
from services.ml_task_service import MLTaskService
import httpx
import logging

ml_route = APIRouter()
logger = logging.getLogger(__name__)


@ml_route.post("/send_task", status_code=201)
async def new_request(request: TaskRequest, session=Depends(get_session)):
    try:
        if request.user_id <= 0:
            raise HTTPException(
                status_code=400,
                detail="user_id must be greater than 0"
            )
        # Создаём задачу в БД
        ml_task_service = MLTaskService(session)
        task = ml_task_service.create_task(
            user_id=request.user_id,
            model_name=request.model_name,
            input_data=request.input_data
        )

        task_id = task.id 

        # Отправляем задачу в RabbitMQ
        try:
            from services.rm import send_task
            send_task({
                "task_id": task_id,
                "user_id": request.user_id,
                "model_name": request.model_name,
                "input_data": request.input_data
            })
        except Exception as e:
            logger.error(f"Failed to send task to RabbitMQ: {e}")

        # Вызываем другой эндпоинт
        response = await httpx.AsyncClient().get(
        f"http://event-planner-app:8080/api/predictions?task_id={task_id}",
        timeout=5
    )

        if response.status_code != 200:
            logger.warning(f"Failed to call /api/predictions: {response.text}")

        return {
            "message": f"Task {task_id} sent to ML workers",
            "task_id": task_id
        }

    except Exception as e:
        logger.error(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))