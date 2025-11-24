"""
Модель пользователя для системы бронирования.
Включает валидацию данных, хэширование паролей и интеграцию с базой данных.
"""

import hashlib
import re
from datetime import datetime
from typing import Optional, Dict, Any, List

USER_STATUSES = ["active", "inactive", "blocked", "pending"]
USER_ROLES = ["admin", "manager", "user"]

class User:
    """
    Модель пользователя для системы бронирования.

    Представляет пользователя системы с полным набором данных для аутентификации,
    авторизации и управления доступом. Статус и роль — просто строки.
    """

    def __init__(self,
                 email: str,
                 password: str,
                 first_name: str,
                 last_name: str,
                 phone: Optional[str] = None,
                 role: str = "user",
                 status: str = "pending",
                 user_id: Optional[int] = None,
                 created_at: Optional[datetime] = None,
                 updated_at: Optional[datetime] = None,
                 last_login: Optional[datetime] = None):
        """
        Инициализация пользователя.

        Args:
            email: Email пользователя (уникальный)
            password: Пароль пользователя (открытый или хэш)
            first_name: Имя пользователя
            last_name: Фамилия пользователя
            phone: Телефон пользователя (опционально)
            role: Роль пользователя в системе
            status: Статус пользователя
            user_id: ID пользователя (устанавливается БД)
            created_at: Дата создания
            updated_at: Дата обновления
            last_login: Дата последнего входа
        """
        self.user_id = user_id
        self.email = self._validate_email(email)
        self.password = password if password.startswith('sha256:') else self.hash_password(password)
        self.first_name = first_name
        self.last_name = last_name
        self.phone = self._validate_phone(phone) if phone else None
        self.role = self._validate_role(role)
        self.status = self._validate_status(status)
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
        self.last_login = last_login

    @staticmethod
    def _validate_email(email: str) -> str:
        """
        Валидация email адреса.
        """
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            raise ValueError(f"Невалидный email: {email}")
        return email.lower()

    @staticmethod
    def _validate_phone(phone: str) -> str:
        """
        Валидация номера телефона.
        """
        cleaned = re.sub(r'[^\d+]', '', phone)
        if not re.match(r'^\+?\d{10,15}$', cleaned):
            raise ValueError(f"Невалидный номер телефона: {phone}")
        return cleaned

    @staticmethod
    def _validate_role(role: str) -> str:
        """Проверка корректности роли."""
        if role not in USER_ROLES:
            raise ValueError(f"Некорректная роль пользователя: {role}")
        return role

    @staticmethod
    def _validate_status(status: str) -> str:
        """Проверка корректности статуса."""
        if status not in USER_STATUSES:
            raise ValueError(f"Некорректный статус пользователя: {status}")
        return status

    @staticmethod
    def hash_password(password: str) -> str:
        """
        Хэширует пароль с использованием SHA-256.
        """
        if len(password) < 6:
            raise ValueError("Пароль должен содержать минимум 6 символов")
        password_hash = hashlib.sha256(password.encode('utf-8')).hexdigest()
        return f"sha256:{password_hash}"

    def verify_password(self, password: str) -> bool:
        """
        Проверяет соответствие пароля хэшу.
        """
        return self.password == self.hash_password(password)

    def change_password(self, new_password: str) -> None:
        """
        Изменяет пароль пользователя.
        """
        self.password = self.hash_password(new_password)
        self.updated_at = datetime.now()

    def update_last_login(self) -> None:
        """Обновляет время последнего входа."""
        self.last_login = datetime.now()

    def activate(self) -> None:
        """Активирует пользователя."""
        self.status = "active"
        self.updated_at = datetime.now()

    def deactivate(self) -> None:
        """Деактивирует пользователя."""
        self.status = "inactive"
        self.updated_at = datetime.now()

    def block(self) -> None:
        """Блокирует пользователя."""
        self.status = "blocked"
        self.updated_at = datetime.now()

    def is_active(self) -> bool:
        """Проверяет, активен ли пользователь."""
        return self.status == "active"

    def is_admin(self) -> bool:
        """Проверяет, является ли пользователь администратором."""
        return self.role == "admin"

    def is_manager(self) -> bool:
        """Проверяет, является ли пользователь менеджером."""
        return self.role == "manager"

    def get_full_name(self) -> str:
        """Возвращает полное имя пользователя."""
        return f"{self.first_name} {self.last_name}"

    def to_dict(self, include_password: bool = False) -> Dict[str, Any]:
        """
        Преобразует объект пользователя в словарь.
        """
        data = {
            'user_id': self.user_id,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'phone': self.phone,
            'role': self.role,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }
        if include_password:
            data['password'] = self.password
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'User':
        """
        Создает объект пользователя из словаря.
        """
        # Для времени допускается isoformat строка или datetime
        def parse_dt(val):
            if isinstance(val, str):
                try:
                    return datetime.fromisoformat(val)
                except Exception:
                    return None
            return val

        return cls(
            user_id=data.get('user_id'),
            email=data['email'],
            password=data['password'],
            first_name=data['first_name'],
            last_name=data['last_name'],
            phone=data.get('phone'),
            role=data.get('role', "user"),
            status=data.get('status', "pending"),
            created_at=parse_dt(data.get('created_at')),
            updated_at=parse_dt(data.get('updated_at')),
            last_login=parse_dt(data.get('last_login'))
        )

    def __repr__(self) -> str:
        """Строковое представление пользователя."""
        return f"<User(id={self.user_id}, email='{self.email}', role={self.role})>"

    def __str__(self) -> str:
        """Человекочитаемое представление пользователя."""
        return f"{self.get_full_name()} ({self.email})"


# SQL для создания таблицы users
SQL_CREATE_USERS_TABLE = """
CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    phone VARCHAR(20),
    role VARCHAR(20) NOT NULL DEFAULT 'user',
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP
);

-- Индексы для оптимизации поиска
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
CREATE INDEX IF NOT EXISTS idx_users_status ON users(status);

-- Триггер для автоматического обновления updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS update_users_updated_at ON users;
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
"""
