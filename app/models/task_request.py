from pydantic import BaseModel

class TaskRequest(BaseModel):
    user_id: int
    model_name: str = "llama3:latest"
    input_data: str