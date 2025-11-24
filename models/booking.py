"""
Модель бронирования для системы бронирования ресторана.
Связывает пользователей с забронированными столами.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

BOOKING_STATUSES = [
    "pending",       # Ожидает подтверждения
    "confirmed",     # Подтверждено
    "arrived",       # Гость прибыл
    "seated",        # Гость размещен за столом
    "completed",     # Завершено
    "cancelled",     # Отменено
    "no_show"        # Не явился
]

BOOKING_SOURCES = [
    "website",         # Через сайт
    "phone",           # По телефону
    "mobile_app",      # Мобильное приложение
    "walk_in",         # Пришел без брони
    "social_media",    # Соцсети
    "partner"          # Партнерский сервис
]


class Booking:
    """
    Модель бронирования для системы ресторана.
    
    Представляет бронирование стола пользователем с полным набором данных
    для управления резервациями.
    """
    
    def __init__(self,
                 user_id: int,
                 table_id: int,
                 booking_date: datetime,
                 guests_count: int,
                 duration_minutes: int = 120,
                 status: str = "pending",
                 source: str = "website",
                 booking_id: Optional[int] = None,
                 customer_name: Optional[str] = None,
                 customer_phone: Optional[str] = None,
                 customer_email: Optional[str] = None,
                 special_requests: Optional[str] = None,
                 deposit_amount: float = 0.0,
                 deposit_paid: bool = False,
                 confirmation_code: Optional[str] = None,
                 created_at: Optional[datetime] = None,
                 updated_at: Optional[datetime] = None,
                 confirmed_at: Optional[datetime] = None,
                 cancelled_at: Optional[datetime] = None,
                 cancellation_reason: Optional[str] = None):
        """
        Инициализация бронирования.
        
        Args:
            user_id: ID пользователя, создавшего бронирование (FK -> users.user_id)
            table_id: ID забронированного стола (FK -> tables.table_id)
            booking_date: Дата и время бронирования
            guests_count: Количество гостей
            duration_minutes: Продолжительность в минутах
            status: Статус бронирования
            source: Источник бронирования
            booking_id: ID бронирования (устанавливается БД)
            customer_name: Имя гостя (может отличаться от user)
            customer_phone: Телефон для связи
            customer_email: Email для связи
            special_requests: Особые пожелания гостя
            deposit_amount: Сумма депозита
            deposit_paid: Оплачен ли депозит
            confirmation_code: Код подтверждения
            created_at: Дата создания бронирования
            updated_at: Дата последнего обновления
            confirmed_at: Дата подтверждения
            cancelled_at: Дата отмены
            cancellation_reason: Причина отмены
        """
        self.booking_id = booking_id
        self.user_id = user_id
        self.table_id = table_id
        self.booking_date = self._validate_booking_date(booking_date)
        self.guests_count = self._validate_guests_count(guests_count)
        self.duration_minutes = self._validate_duration(duration_minutes)
        self.status = self._validate_status(status)
        self.source = self._validate_source(source)
        self.customer_name = customer_name
        self.customer_phone = customer_phone
        self.customer_email = customer_email
        self.special_requests = special_requests
        self.deposit_amount = max(0.0, deposit_amount)
        self.deposit_paid = deposit_paid
        self.confirmation_code = confirmation_code
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
        self.confirmed_at = confirmed_at
        self.cancelled_at = cancelled_at
        self.cancellation_reason = cancellation_reason

    @staticmethod
    def _validate_booking_date(booking_date: datetime) -> datetime:
        if not isinstance(booking_date, datetime):
            raise ValueError("Дата бронирования должна быть объектом datetime")
        now = datetime.now()
        if booking_date < now - timedelta(minutes=30):
            raise ValueError("Нельзя создать бронирование в прошлом")
        max_future_date = now + timedelta(days=180)
        if booking_date > max_future_date:
            raise ValueError("Нельзя создать бронирование более чем на 6 месяцев вперед")
        return booking_date

    @staticmethod
    def _validate_guests_count(guests_count: int) -> int:
        if not isinstance(guests_count, int) or guests_count < 1:
            raise ValueError("Количество гостей должно быть положительным целым числом")
        if guests_count > 50:
            raise ValueError("Количество гостей не может превышать 50 человек")
        return guests_count

    @staticmethod
    def _validate_duration(duration: int) -> int:
        if not isinstance(duration, int) or duration < 30:
            raise ValueError("Продолжительность должна быть не менее 30 минут")
        if duration > 480:
            raise ValueError("Продолжительность не может превышать 8 часов")
        return duration

    @staticmethod
    def _validate_status(status: str) -> str:
        if status not in BOOKING_STATUSES:
            raise ValueError(f"Недопустимый статус бронирования: {status}")
        return status

    @staticmethod
    def _validate_source(source: str) -> str:
        if source not in BOOKING_SOURCES:
            raise ValueError(f"Недопустимый источник бронирования: {source}")
        return source

    def get_end_time(self) -> datetime:
        return self.booking_date + timedelta(minutes=self.duration_minutes)

    def is_active(self) -> bool:
        return self.status in ["pending", "confirmed", "arrived", "seated"]

    def is_upcoming(self) -> bool:
        return self.booking_date > datetime.now() and self.is_active()

    def is_past(self) -> bool:
        return self.get_end_time() < datetime.now()

    def is_today(self) -> bool:
        today = datetime.now().date()
        return self.booking_date.date() == today

    def can_cancel(self) -> bool:
        if self.status in ["cancelled", "completed", "no_show"]:
            return False
        if datetime.now() >= self.booking_date:
            return False
        return True

    def can_modify(self) -> bool:
        if not self.is_active():
            return False
        time_before_booking = self.booking_date - datetime.now()
        if time_before_booking < timedelta(hours=2):
            return False
        return True

    def confirm(self, confirmation_code: Optional[str] = None) -> None:
        if self.status != "pending":
            raise ValueError(f"Нельзя подтвердить бронирование со статусом {self.status}")
        self.status = "confirmed"
        self.confirmed_at = datetime.now()
        if confirmation_code:
            self.confirmation_code = confirmation_code
        self.updated_at = datetime.now()

    def cancel(self, reason: Optional[str] = None) -> None:
        if not self.can_cancel():
            raise ValueError("Невозможно отменить это бронирование")
        self.status = "cancelled"
        self.cancelled_at = datetime.now()
        self.cancellation_reason = reason
        self.updated_at = datetime.now()

    def mark_arrived(self) -> None:
        if self.status != "confirmed":
            raise ValueError("Можно отметить прибытие только для подтвержденного бронирования")
        self.status = "arrived"
        self.updated_at = datetime.now()

    def mark_seated(self) -> None:
        if self.status not in ["confirmed", "arrived"]:
            raise ValueError("Недопустимый статус для размещения")
        self.status = "seated"
        self.updated_at = datetime.now()

    def complete(self) -> None:
        if self.status not in ["arrived", "seated"]:
            raise ValueError("Недопустимый статус для завершения")
        self.status = "completed"
        self.updated_at = datetime.now()

    def mark_no_show(self) -> None:
        if self.status != "confirmed":
            raise ValueError("Можно отметить неявку только для подтвержденного бронирования")
        if datetime.now() < self.booking_date + timedelta(minutes=15):
            raise ValueError("Слишком рано отмечать неявку")
        self.status = "no_show"
        self.updated_at = datetime.now()

    def update_guests_count(self, new_count: int) -> None:
        if not self.can_modify():
            raise ValueError("Невозможно изменить это бронирование")
        self.guests_count = self._validate_guests_count(new_count)
        self.updated_at = datetime.now()

    def update_booking_date(self, new_date: datetime) -> None:
        if not self.can_modify():
            raise ValueError("Невозможно изменить это бронирования")
        self.booking_date = self._validate_booking_date(new_date)
        self.updated_at = datetime.now()

    def pay_deposit(self) -> None:
        if self.deposit_paid:
            raise ValueError("Депозит уже оплачен")
        self.deposit_paid = True
        self.updated_at = datetime.now()

    def get_time_until_booking(self) -> timedelta:
        return self.booking_date - datetime.now()

    def get_formatted_date(self) -> str:
        return self.booking_date.strftime("%d.%m.%Y %H:%M")

    def get_formatted_duration(self) -> str:
        hours = self.duration_minutes // 60
        minutes = self.duration_minutes % 60
        if hours > 0 and minutes > 0:
            return f"{hours}ч {minutes}мин"
        elif hours > 0:
            return f"{hours}ч"
        else:
            return f"{minutes}мин"

    def to_dict(self, include_relations: bool = False) -> Dict[str, Any]:
        data = {
            'booking_id': self.booking_id,
            'user_id': self.user_id,
            'table_id': self.table_id,
            'booking_date': self.booking_date.isoformat() if self.booking_date else None,
            'guests_count': self.guests_count,
            'duration_minutes': self.duration_minutes,
            'status': self.status,
            'source': self.source,
            'customer_name': self.customer_name,
            'customer_phone': self.customer_phone,
            'customer_email': self.customer_email,
            'special_requests': self.special_requests,
            'deposit_amount': self.deposit_amount,
            'deposit_paid': self.deposit_paid,
            'confirmation_code': self.confirmation_code,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'confirmed_at': self.confirmed_at.isoformat() if self.confirmed_at else None,
            'cancelled_at': self.cancelled_at.isoformat() if self.cancelled_at else None,
            'cancellation_reason': self.cancellation_reason
        }
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Booking':
        # Преобразование дат из строк:
        def parse_dt(value):
            if value and not isinstance(value, datetime):
                return datetime.fromisoformat(value)
            return value

        return cls(
            booking_id=data.get('booking_id'),
            user_id=data['user_id'],
            table_id=data['table_id'],
            booking_date=parse_dt(data['booking_date']),
            guests_count=data['guests_count'],
            duration_minutes=data.get('duration_minutes', 120),
            status=data.get('status', "pending"),
            source=data.get('source', "website"),
            customer_name=data.get('customer_name'),
            customer_phone=data.get('customer_phone'),
            customer_email=data.get('customer_email'),
            special_requests=data.get('special_requests'),
            deposit_amount=data.get('deposit_amount', 0.0),
            deposit_paid=data.get('deposit_paid', False),
            confirmation_code=data.get('confirmation_code'),
            created_at=parse_dt(data.get('created_at')),
            updated_at=parse_dt(data.get('updated_at')),
            confirmed_at=parse_dt(data.get('confirmed_at')),
            cancelled_at=parse_dt(data.get('cancelled_at')),
            cancellation_reason=data.get('cancellation_reason')
        )

    def __repr__(self) -> str:
        return (f"<Booking(id={self.booking_id}, user_id={self.user_id}, "
                f"table_id={self.table_id}, date={self.get_formatted_date()}, "
                f"guests={self.guests_count}, status={self.status})>")

    def __str__(self) -> str:
        return (f"Бронирование #{self.booking_id}: {self.get_formatted_date()}, "
                f"{self.guests_count} гостей, статус: {self.status}")


# SQL для создания таблицы bookings
SQL_CREATE_BOOKINGS_TABLE = """
CREATE TABLE IF NOT EXISTS bookings (
    booking_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    table_id INTEGER NOT NULL,
    booking_date TIMESTAMP NOT NULL,
    guests_count INTEGER NOT NULL CHECK (guests_count > 0 AND guests_count <= 50),
    duration_minutes INTEGER NOT NULL DEFAULT 120 CHECK (duration_minutes >= 30 AND duration_minutes <= 480),
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    source VARCHAR(20) NOT NULL DEFAULT 'website',
    customer_name VARCHAR(100),
    customer_phone VARCHAR(20),
    customer_email VARCHAR(100),
    special_requests TEXT,
    deposit_amount DECIMAL(10,2) DEFAULT 0.0 CHECK (deposit_amount >= 0),
    deposit_paid BOOLEAN DEFAULT FALSE,
    confirmation_code VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    confirmed_at TIMESTAMP,
    cancelled_at TIMESTAMP,
    cancellation_reason TEXT,
    
    -- Внешние ключи
    CONSTRAINT fk_bookings_user
        FOREIGN KEY (user_id) 
        REFERENCES users(user_id) 
        ON DELETE CASCADE 
        ON UPDATE CASCADE,
    
    CONSTRAINT fk_bookings_table
        FOREIGN KEY (table_id) 
        REFERENCES tables(table_id) 
        ON DELETE RESTRICT 
        ON UPDATE CASCADE,
    
    -- Проверка, что дата бронирования в будущем (при создании)
    CONSTRAINT check_booking_date_future
        CHECK (booking_date >= created_at)
);

-- Индексы для оптимизации поиска
CREATE INDEX IF NOT EXISTS idx_bookings_user_id ON bookings(user_id);
CREATE INDEX IF NOT EXISTS idx_bookings_table_id ON bookings(table_id);
CREATE INDEX IF NOT EXISTS idx_bookings_status ON bookings(status);
CREATE INDEX IF NOT EXISTS idx_bookings_date ON bookings(booking_date);
CREATE INDEX IF NOT EXISTS idx_bookings_confirmation_code ON bookings(confirmation_code);
CREATE INDEX IF NOT EXISTS idx_bookings_user_date ON bookings(user_id, booking_date);
CREATE INDEX IF NOT EXISTS idx_bookings_table_date ON bookings(table_id, booking_date);

-- Составной индекс для поиска доступных времен
CREATE INDEX IF NOT EXISTS idx_bookings_table_date_status 
    ON bookings(table_id, booking_date, status);

-- Триггер для автоматического обновления updated_at
CREATE OR REPLACE FUNCTION update_bookings_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS update_bookings_updated_at_trigger ON bookings;
CREATE TRIGGER update_bookings_updated_at_trigger
    BEFORE UPDATE ON bookings
    FOR EACH ROW
    EXECUTE FUNCTION update_bookings_updated_at();

-- Триггер для автоматического заполнения данных клиента из users
CREATE OR REPLACE FUNCTION fill_customer_info_from_user()
RETURNS TRIGGER AS $$
BEGIN
    -- Если не указаны данные клиента, берем из таблицы users
    IF NEW.customer_name IS NULL OR NEW.customer_phone IS NULL OR NEW.customer_email IS NULL THEN
        SELECT 
            COALESCE(NEW.customer_name, first_name || ' ' || last_name),
            COALESCE(NEW.customer_phone, phone),
            COALESCE(NEW.customer_email, email)
        INTO 
            NEW.customer_name,
            NEW.customer_phone,
            NEW.customer_email
        FROM users
        WHERE user_id = NEW.user_id;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS fill_customer_info_trigger ON bookings;
CREATE TRIGGER fill_customer_info_trigger
    BEFORE INSERT ON bookings
    FOR EACH ROW
    EXECUTE FUNCTION fill_customer_info_from_user();

-- Добавление комментариев
COMMENT ON TABLE bookings IS 'Бронирования столов в ресторане';
COMMENT ON COLUMN bookings.user_id IS 'ID пользователя, создавшего бронирование (FK -> users)';
COMMENT ON COLUMN bookings.table_id IS 'ID забронированного стола (FK -> tables)';
COMMENT ON COLUMN bookings.booking_date IS 'Дата и время начала бронирования';
COMMENT ON COLUMN bookings.duration_minutes IS 'Продолжительность бронирования в минутах';
COMMENT ON COLUMN bookings.confirmation_code IS 'Уникальный код подтверждения бронирования';
COMMENT ON COLUMN bookings.special_requests IS 'Особые пожелания гостя (аллергии, детский стульчик и т.д.)';
"""

