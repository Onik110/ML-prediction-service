from services.service import SystemManager
from models.prediction import MLPrediction


class MLModel:
    model_name: str
    system_manager: SystemManager


    def validate_data(self):
        pass

    def run_operation(self, user_id: int):
        print(f"Выполняется ML-task для пользователя c id={user_id}")
        
        self.validate_data()
        
        prediction = self.predict_model(user_id)
        
        self.system_manager.reduce_balance(user_id, 5)
        
        print("Операция ML-task выполнена")

        return prediction

    def predict_model(self, user_id: int) -> MLPrediction:
        prediction_id = self.system_manager._generate_prediction_id()
        
        prediction = MLPrediction(
            id=prediction_id,
            user_id=user_id,
            model_name=self.model_name,
            prediction_result='<actual_prediction>'
        )
        
        user = self.system_manager.find_user_by_id(user_id)
        user.prediction_history.add_prediction(prediction)
        
        return prediction

