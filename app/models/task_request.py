from pydantic import BaseModel, Field

class TaskRequest(BaseModel):
    input_data: str = Field(
        ..., 
        min_length=1, 
        max_length=1000,
        description="Текст для обработки"
    )
    model_name: str = Field(
        "llama3:latest", 
        description="Имя модели"
    )