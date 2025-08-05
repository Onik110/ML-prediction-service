from sqlmodel import Session, select
import bcrypt
import re
from models.user import User

class UserService:
    def __init__(self, session: Session):
        self.session = session

    def set_password(self, password_: str):
        self._validate_password(password_)
        self.password = self._hash_password(password_)

    def _validate_password(self, password_: str):
        if len(password_) < 8:
            raise ValueError("Пароль должен содержать минимум 8 символов")
    
    def _hash_password(self, password_: str) -> str:
        return bcrypt.hashpw(password_.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def check_password(self, password_: str) -> bool:
        return bcrypt.checkpw(
            password_.encode('utf-8'),
            self.password.encode('utf-8') 
        )

    def get_by_email(self, email: str) -> User | None:
        return self.session.exec(select(User).where(User.email == email)).first()

    def get_by_id(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def create_user(self, email: str, password: str) -> User:
        if self.get_by_email(email):
            raise ValueError("Пользователь с таким email уже существует")

        user = User(
            email=email,
            password=self._hash_password(password)
        )
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)

        return user