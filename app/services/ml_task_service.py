from datetime import datetime
from sqlmodel import Session
import requests
from models.ml_task import MLTask, TaskStatus
from models.prediction import MLPrediction
from services.user_service import UserService
from services.balance_service import BalanceService
from services.prediction_service import PredictionService

class MLTaskService:
    def __init__(self, session: Session):
        self.session = session

        self.user_service = UserService(session)
        self.balance_service = BalanceService(session)
        self.prediction_service = PredictionService(session)

    def create_task(self, user_id: int, model_name: str, input_data: str) -> MLTask:
        task = MLTask(
            user_id=user_id,
            model_name=model_name,
            input_data=input_data
        )
        self.session.add(task)
        self.session.commit()
        self.session.refresh(task)
        
        return task

    def run_task(self, task_id: int) -> MLPrediction:

        task = self.session.get(MLTask, task_id)
        if not task:
            raise ValueError("Задача не найдена")

        if task.status != TaskStatus.PENDING:
            raise ValueError("Задача уже обрабатывается или завершена")

        # Получаем пользователя
        user = self.user_service.get_by_id(task.user_id)
        if not user:
            raise ValueError("Пользователь не найден")

        # Списываем баланс
        self.balance_service.subtract(
            user=user,
            amount=10
        )

        try:
            task.status = TaskStatus.PROCESSING
            self.session.add(task)
            self.session.commit()

            try:
                ollama_url = "http://ollama:11435/api/generate"
                prompt = task.input_data
                model_name = "llama3"

                payload = {
                    "model": model_name,
                    "prompt": prompt,
                    "stream": False
                }

                response = requests.post(ollama_url, json=payload, timeout=30)
                if response.status_code == 200:
                    result_json = response.json()
                    prediction_result = result_json.get("response", "").strip()
                else:
                    raise Exception(f"Ollama error: {response.status_code} - {response.text}")

                # Сохранение результата
                prediction = MLPrediction(
                    user_id=task.user_id,
                    model_name=task.model_name,
                    prediction_result=prediction_result
                )
                saved_prediction = self.prediction_service.add_prediction(prediction)

            except Exception as e:
                print(f'Ошибка при получении запроса')
                raise


            # Успешное завершение
            task.status = TaskStatus.DONE
            task.completed_at = datetime.now()
            self.session.add(task)
            self.session.commit()

            print(f"ML-задача {task_id} выполнена: {prediction_result}")
            return {
                "model_name": prediction.model_name,
                "prediction_result": prediction.prediction_result
            }

        except Exception as e:
            self.balance_service.top_up(user=user, amount=10)
            task.status = TaskStatus.FAILED
            task.completed_at = datetime.now()
            self.session.add(task)
            self.session.commit()

            print(f"ML-задача {task_id} завершена с ошибкой: {str(e)}")
            raise 
        

    # def run_query(self, user_id: int, model_name: str, input_data: str) -> MLPrediction:

    #     task = self.create_task(user_id, model_name, input_data)
    #     return self.run_task(task.id)

