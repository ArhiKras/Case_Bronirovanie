"""
Модель стола для системы бронирования ресторана.
Включает валидацию данных и управление статусами столов.
"""

from datetime import datetime
from typing import Optional, Dict, Any, List

# Строковые константы для статусов, расположений и форм столов
TABLE_STATUSES = [
    "available",      # Свободен
    "reserved",       # Зарезервирован
    "occupied",       # Занят
    "maintenance",    # На обслуживании
    "disabled"        # Отключен
]

TABLE_LOCATIONS = [
    "main_hall",      # Основной зал
    "terrace",        # Терраса
    "vip_room",       # VIP зона
    "bar_area",       # Барная зона
    "window",         # У окна
    "private_room"    # Отдельная комната
]

TABLE_SHAPES = [
    "round",          # Круглый
    "square",         # Квадратный
    "rectangular",    # Прямоугольный
    "oval"            # Овальный
]


class Table:
    """
    Модель стола для системы бронирования ресторана.

    Представляет конкретный стол в ресторане с полным набором характеристик
    для управления бронированием.
    """

    def __init__(self,
                 table_number: str,
                 capacity: int,
                 location: str = "main_hall",
                 shape: str = "rectangular",
                 status: str = "available",
                 table_id: Optional[int] = None,
                 description: Optional[str] = None,
                 min_capacity: Optional[int] = None,
                 price_multiplier: float = 1.0,
                 is_smoking: bool = False,
                 has_highchair: bool = False,
                 created_at: Optional[datetime] = None,
                 updated_at: Optional[datetime] = None):
        """
        Инициализация стола.

        Args:
            table_number: Номер стола (уникальный)
            capacity: Максимальное количество мест
            location: Расположение стола в ресторане (строка)
            shape: Форма стола (строка)
            status: Статус стола (строка)
            table_id: ID стола (устанавливается БД)
            description: Дополнительное описание стола
            min_capacity: Минимальное количество гостей (для больших столов)
            price_multiplier: Множитель цены (для VIP столов)
            is_smoking: Разрешено ли курение
            has_highchair: Наличие детского стульчика
            created_at: Дата создания
            updated_at: Дата обновления
        """
        self.table_id = table_id
        self.table_number = self._validate_table_number(table_number)
        self.capacity = self._validate_capacity(capacity)
        self.location = self._validate_location(location)
        self.shape = self._validate_shape(shape)
        self.status = self._validate_status(status)
        self.description = description
        self.min_capacity = min_capacity or 1
        self.price_multiplier = self._validate_price_multiplier(price_multiplier)
        self.is_smoking = is_smoking
        self.has_highchair = has_highchair
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()

    @staticmethod
    def _validate_table_number(table_number: str) -> str:
        if not table_number or not table_number.strip():
            raise ValueError("Номер стола не может быть пустым")
        cleaned = table_number.strip()
        if len(cleaned) > 20:
            raise ValueError("Номер стола не может быть длиннее 20 символов")
        return cleaned

    @staticmethod
    def _validate_capacity(capacity: int) -> int:
        if not isinstance(capacity, int) or capacity < 1:
            raise ValueError("Вместимость должна быть положительным целым числом")
        if capacity > 50:
            raise ValueError("Вместимость не может превышать 50 мест")
        return capacity

    @staticmethod
    def _validate_price_multiplier(multiplier: float) -> float:
        if multiplier < 0.1 or multiplier > 10.0:
            raise ValueError("Множитель цены должен быть в диапазоне от 0.1 до 10.0")
        return multiplier

    @staticmethod
    def _validate_status(status: str) -> str:
        if status not in TABLE_STATUSES:
            raise ValueError(f"Некорректный статус стола: {status}")
        return status

    @staticmethod
    def _validate_location(location: str) -> str:
        if location not in TABLE_LOCATIONS:
            raise ValueError(f"Некорректное расположение стола: {location}")
        return location

    @staticmethod
    def _validate_shape(shape: str) -> str:
        if shape not in TABLE_SHAPES:
            raise ValueError(f"Некорректная форма стола: {shape}")
        return shape

    def is_available(self) -> bool:
        """Проверяет, свободен ли стол."""
        return self.status == "available"

    def is_reserved(self) -> bool:
        """Проверяет, зарезервирован ли стол."""
        return self.status == "reserved"

    def is_occupied(self) -> bool:
        """Проверяет, занят ли стол."""
        return self.status == "occupied"

    def can_accommodate(self, guests_count: int) -> bool:
        """
        Проверяет, может ли стол вместить указанное количество гостей.
        Args:
            guests_count: Количество гостей
        Returns:
            True если стол может вместить гостей
        """
        return self.min_capacity <= guests_count <= self.capacity

    def set_available(self) -> None:
        """Помечает стол как свободный."""
        self.status = "available"
        self.updated_at = datetime.now()

    def set_reserved(self) -> None:
        """Помечает стол как зарезервированный."""
        if self.status == "disabled":
            raise ValueError("Невозможно зарезервировать отключенный стол")
        if self.status == "maintenance":
            raise ValueError("Невозможно зарезервировать стол на обслуживании")
        self.status = "reserved"
        self.updated_at = datetime.now()

    def set_occupied(self) -> None:
        """Помечает стол как занятый."""
        if self.status == "disabled":
            raise ValueError("Невозможно занять отключенный стол")
        if self.status == "maintenance":
            raise ValueError("Невозможно занять стол на обслуживании")
        self.status = "occupied"
        self.updated_at = datetime.now()

    def set_maintenance(self) -> None:
        """Помечает стол как находящийся на обслуживании."""
        self.status = "maintenance"
        self.updated_at = datetime.now()

    def disable(self) -> None:
        """Отключает стол (делает недоступным для бронирования)."""
        self.status = "disabled"
        self.updated_at = datetime.now()

    def enable(self) -> None:
        """Включает стол (делает доступным для бронирования)."""
        self.status = "available"
        self.updated_at = datetime.now()

    def is_vip(self) -> bool:
        """Проверяет, является ли стол VIP."""
        return self.location in ["vip_room", "private_room"]

    def is_outdoor(self) -> bool:
        """Проверяет, находится ли стол на улице."""
        return self.location == "terrace"

    def update_capacity(self, new_capacity: int) -> None:
        """
        Обновляет вместимость стола.
        Args:
            new_capacity: Новая вместимость
        """
        self.capacity = self._validate_capacity(new_capacity)
        self.updated_at = datetime.now()

    def update_location(self, new_location: str) -> None:
        """
        Обновляет расположение стола.
        Args:
            new_location: Новое расположение (строкa)
        """
        self.location = self._validate_location(new_location)
        self.updated_at = datetime.now()

    def get_display_name(self) -> str:
        """Возвращает отображаемое название стола."""
        location_name = self.location.replace('_', ' ').title()
        return f"Стол {self.table_number} ({location_name})"

    def get_info(self) -> str:
        """Возвращает полную информацию о столе."""
        info = f"Стол {self.table_number}: {self.capacity} мест, {self.location}"
        if self.description:
            info += f" - {self.description}"
        return info

    def to_dict(self) -> Dict[str, Any]:
        """
        Преобразует объект стола в словарь.
        Returns:
            Словарь с данными стола
        """
        return {
            'table_id': self.table_id,
            'table_number': self.table_number,
            'capacity': self.capacity,
            'location': self.location,
            'shape': self.shape,
            'status': self.status,
            'description': self.description,
            'min_capacity': self.min_capacity,
            'price_multiplier': self.price_multiplier,
            'is_smoking': self.is_smoking,
            'has_highchair': self.has_highchair,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Table':
        """
        Создает объект стола из словаря.
        Args:
            data: Словарь с данными стола
        Returns:
            Объект Table
        """
        return cls(
            table_id=data.get('table_id'),
            table_number=data['table_number'],
            capacity=data['capacity'],
            location=data.get('location', "main_hall"),
            shape=data.get('shape', "rectangular"),
            status=data.get('status', "available"),
            description=data.get('description'),
            min_capacity=data.get('min_capacity'),
            price_multiplier=data.get('price_multiplier', 1.0),
            is_smoking=data.get('is_smoking', False),
            has_highchair=data.get('has_highchair', False),
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at')
        )

    def __repr__(self) -> str:
        """Строковое представление стола."""
        return f"<Table(id={self.table_id}, number='{self.table_number}', capacity={self.capacity}, status={self.status})>"

    def __str__(self) -> str:
        """Человекочитаемое представление стола."""
        return f"Стол {self.table_number} [{self.capacity} мест] - {self.status}"


# SQL для создания таблицы tables
SQL_CREATE_TABLES_TABLE = """
CREATE TABLE IF NOT EXISTS tables (
    table_id SERIAL PRIMARY KEY,
    table_number VARCHAR(20) UNIQUE NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity > 0 AND capacity <= 50),
    location VARCHAR(20) NOT NULL DEFAULT 'main_hall',
    shape VARCHAR(20) NOT NULL DEFAULT 'rectangular',
    status VARCHAR(20) NOT NULL DEFAULT 'available',
    description TEXT,
    min_capacity INTEGER DEFAULT 1,
    price_multiplier DECIMAL(4,2) DEFAULT 1.0 CHECK (price_multiplier >= 0.1 AND price_multiplier <= 10.0),
    is_smoking BOOLEAN DEFAULT FALSE,
    has_highchair BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Индексы для оптимизации поиска
CREATE INDEX IF NOT EXISTS idx_tables_status ON tables(status);
CREATE INDEX IF NOT EXISTS idx_tables_location ON tables(location);
CREATE INDEX IF NOT EXISTS idx_tables_capacity ON tables(capacity);
CREATE INDEX IF NOT EXISTS idx_tables_number ON tables(table_number);

-- Триггер для автоматического обновления updated_at
CREATE OR REPLACE FUNCTION update_tables_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS update_tables_updated_at_trigger ON tables;
CREATE TRIGGER update_tables_updated_at_trigger
    BEFORE UPDATE ON tables
    FOR EACH ROW
    EXECUTE FUNCTION update_tables_updated_at();

-- Добавление комментариев к таблице и столбцам
COMMENT ON TABLE tables IS 'Столы ресторана для системы бронирования';
COMMENT ON COLUMN tables.table_number IS 'Уникальный номер стола';
COMMENT ON COLUMN tables.capacity IS 'Максимальное количество мест за столом';
COMMENT ON COLUMN tables.location IS 'Расположение стола в ресторане';
COMMENT ON COLUMN tables.status IS 'Текущий статус стола';
COMMENT ON COLUMN tables.price_multiplier IS 'Множитель цены для особых столов';
"""

