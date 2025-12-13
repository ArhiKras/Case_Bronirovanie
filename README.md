# Система Бронирования Ресторана

Система управления бронированием столов в ресторане на Python + PostgreSQL.

## 📋 Структура проекта

```
VPc07_Case_Bronirovanie/
├── models/                      # Модели данных
│   ├── __init__.py             # Экспорт всех моделей
│   ├── users.py                # Модель пользователей
│   ├── tables.py               # Модель столов ресторана
│   └── booking.py              # Модель бронирований
├── postgres_driver.py          # Драйвер для работы с PostgreSQL
├── backend.py                  # Backend с CRUD и проверкой доступности
├── gui.py                      # Графический интерфейс (Tkinter)
├── requirements.txt            # Зависимости проекта
├── DRIVER_README.md            # Документация по драйверу
├── README.md                   # Основная документация
└── env_example                 # Пример файла конфигурации
```

## 🗄️ Структура базы данных

### Таблица `users` (11 полей)
- `user_id` - ID пользователя (PK)
- `email` - Email (уникальный)
- `password` - Хэш пароля (SHA-256)
- `first_name`, `last_name` - Имя и фамилия
- `phone` - Номер телефона
- `role` - Роль: admin, manager, user
- `status` - Статус: active, inactive, blocked, pending
- `created_at`, `updated_at`, `last_login` - Временные метки

### Таблица `tables` (13 полей)
- `table_id` - ID стола (PK)
- `table_number` - Номер стола (уникальный)
- `capacity` - Вместимость (1-50 мест)
- `location` - Расположение: main_hall, terrace, vip_room, bar_area, window, private_room
- `shape` - Форма: round, square, rectangular, oval
- `status` - Статус: available, reserved, occupied, maintenance, disabled
- `description` - Описание
- `min_capacity` - Минимальная вместимость
- `price_multiplier` - Множитель цены (для VIP)
- `is_smoking` - Разрешено ли курение
- `has_highchair` - Наличие детского стульчика
- `created_at`, `updated_at` - Временные метки

### Таблица `bookings` (20 полей)
- `booking_id` - ID бронирования (PK)
- `user_id` - ID пользователя (FK → users.user_id)
- `table_id` - ID стола (FK → tables.table_id)
- `booking_date` - Дата и время бронирования
- `guests_count` - Количество гостей (1-50)
- `duration_minutes` - Продолжительность (30-480 мин)
- `status` - Статус: pending, confirmed, arrived, seated, completed, cancelled, no_show
- `source` - Источник: website, phone, mobile_app, walk_in, social_media, partner
- `customer_name`, `customer_phone`, `customer_email` - Контакты гостя
- `special_requests` - Особые пожелания
- `deposit_amount`, `deposit_paid` - Депозит
- `confirmation_code` - Код подтверждения
- `created_at`, `updated_at`, `confirmed_at`, `cancelled_at` - Временные метки
- `cancellation_reason` - Причина отмены

## 🚀 Установка и запуск

### 1. Создание виртуального окружения
```bash
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows PowerShell
```

### 2. Установка зависимостей
```bash
pip install -r requirements.txt
```

### 3. Настройка базы данных
Создайте файл `.env` на основе `env_example`:
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=name
DB_USER=user
DB_PASSWORD=password
```

### 4. Создание таблиц
```bash
python backend.py
```

## 📝 Использование

### Команды CLI

```bash
# Создать таблицы
python backend.py init

# Информация о БД
python backend.py info

# Удалить все таблицы (требуется подтверждение)
python backend.py drop
```

Это создаст все три таблицы с индексами, триггерами и внешними ключами.

### 5. Запуск GUI (опционально)
```bash
python gui.py
```

Откроется графический интерфейс для управления пользователями, столами и бронированиями.

## 🖥️ Графический интерфейс (GUI)

Система включает полнофункциональный GUI на Tkinter с 3 вкладками:

### 👤 Пользователи
- Создание, редактирование, удаление пользователей
- Фильтрация по статусу
- Просмотр списка всех пользователей

### 🪑 Столы
- Управление столами ресторана
- Настройка расположения, вместимости, формы
- Фильтрация по статусу (доступен, занят, и т.д.)

### 📅 Бронирования
- Создание новых бронирований с **автоматической проверкой доступности**
- Подтверждение и отмена бронирований
- Поиск доступных столов
- Просмотр предстоящих бронирований
- Фильтрация по статусу

**Важно:** GUI автоматически использует функцию `check_table_availability()`, поэтому пересекающиеся бронирования будут автоматически отклонены с информативным сообщением об ошибке.

## 🔧 Работа с кодом

### Создание таблиц программно

```python
from postgres_driver import PostgresDriver
import models.users as users_model
import models.tables as tables_model
import models.booking as booking_model

# Инициализация драйвера
db = PostgresDriver()
db.connect()

# Создание всех таблиц
db.create_tables_from_models(
    users_model,
    tables_model,
    booking_model
)

db.disconnect()
```

### CRUD операции

```python
from backend import *
from datetime import datetime, timedelta

# === ПОЛЬЗОВАТЕЛИ ===

# Создание
user = create_user(
    email="user@example.com",
    password="securepass",
    first_name="Иван",
    last_name="Иванов",
    phone="+79001234567",
    role="user",
    status="active"
)

# Чтение
user = get_user(user_id=1)
users = list_users(status="active")

# Обновление
update_user(user_id=1, phone="+79009999999")

# Удаление
delete_user(user_id=1)

# Аутентификация
auth = authenticate_user("user@example.com", "securepass")


# === СТОЛЫ ===

# Создание
table = create_table_entry(
    table_number="A1",
    capacity=4,
    location="main_hall",
    shape="round"
)

# Чтение
table = get_table_entry(table_id=1)
tables = list_tables_entries(status="available")

# Обновление
update_table_entry(table_id=1, status="reserved")

# Удаление
delete_table_entry(table_id=1)

# Поиск доступных столов
available = get_available_tables(guests_count=4)


# === БРОНИРОВАНИЯ ===

# Создание
booking = create_booking(
    user_id=1,
    table_id=1,
    booking_date=datetime.now() + timedelta(days=1, hours=19),
    guests_count=4,
    special_requests="У окна"
)

# Чтение
booking = get_booking(booking_id=1)
bookings = list_bookings(user_id=1)

# Обновление
update_booking(booking_id=1, guests_count=5)

# Удаление
delete_booking(booking_id=1)

# Подтверждение
confirm_booking(booking_id=1)

# Отмена
cancel_booking(booking_id=1, reason="Изменились планы")

# Предстоящие
upcoming = get_upcoming_bookings(days=7)

# Проверка доступности стола (NEW!)
is_available, conflicts = check_table_availability(
    table_id=1,
    booking_date=datetime.now() + timedelta(days=1, hours=19),
    duration_minutes=120
)

# Расписание стола (NEW!)
schedule = get_table_schedule(
    table_id=1,
    date_from=datetime.now(),
    date_to=datetime.now() + timedelta(days=7)
)
```

### Работа с моделями

```python
from models import User, Table, Booking

# Создание пользователя
user = User(
    email="user@example.com",
    password="secure_password",
    first_name="Иван",
    last_name="Иванов",
    phone="+79001234567",
    role="user",
    status="active"
)

# Создание стола
table = Table(
    table_number="A1",
    capacity=4,
    location="main_hall",
    shape="round",
    status="available"
)

# Создание бронирования
from datetime import datetime, timedelta

booking = Booking(
    user_id=1,
    table_id=1,
    booking_date=datetime.now() + timedelta(days=1),
    guests_count=4,
    duration_minutes=120,
    status="pending",
    source="website"
)
```

## 🔒 Безопасность

### Параметризованные запросы
Все SQL запросы используют параметризацию для защиты от SQL-инъекций:

```python
# ✅ Правильно - параметризованный запрос
db.execute("SELECT * FROM users WHERE email = %s", (email,))

# ❌ Неправильно - уязвимо к SQL-инъекциям
db.execute(f"SELECT * FROM users WHERE email = '{email}'")
```

Драйвер `PostgresDriver` автоматически использует параметризованные запросы через `psycopg2.sql`:
- `sql.Identifier()` - для имен таблиц и столбцов
- `sql.Placeholder()` - для значений параметров
- Все значения передаются отдельно от запроса

### Транзакции
Все операции выполняются в транзакциях через `with conn:`:

```python
# Автоматическое управление транзакциями
with self.connection:
    cursor = self.connection.cursor()
    cursor.execute(query, params)
    # commit выполняется автоматически при успешном выходе
    # rollback выполняется автоматически при ошибке
```

Преимущества:
- **Атомарность** - операции либо выполняются полностью, либо откатываются
- **Консистентность** - данные всегда в согласованном состоянии
- **Изоляция** - параллельные транзакции не мешают друг другу

## 🔧 API драйвера PostgresDriver

### Методы создания таблиц
- `create_table_from_sql(sql_string, table_name)` - Создание таблицы из SQL
- `create_table_from_model(model_module)` - Создание таблицы из модуля модели
- `create_tables_from_models(*model_modules)` - Создание нескольких таблиц

### CRUD операции
- `insert(table, data, returning)` - Вставка записи (с транзакцией)
- `select(table, columns, where, order_by, limit)` - Выборка записей
- `update(table, data, where, returning)` - Обновление записей (с транзакцией)
- `delete(table, where, returning)` - Удаление записей (с транзакцией)

### Дополнительные методы
- `table_exists(table)` - Проверка существования таблицы
- `get_tables()` - Получение списка таблиц
- `get_table_info(table)` - Информация о структуре таблицы
- `count(table, where)` - Подсчет записей
- `get_cursor()` - Context manager для получения курсора с транзакцией

## ✅ Реализованные функции

1. ✅ Импорты моделей в `models/__init__.py`
2. ✅ Создание универсального метода `create_table_from_model()`
3. ✅ Поддержка внешних ключей при создании таблиц
4. ✅ Обработка ошибок и исключений
5. ✅ Исправление кодировки для Windows (UTF-8)
6. ✅ Автоматическое закрытие соединений
7. ✅ Параметризованные запросы для защиты от SQL-инъекций
8. ✅ Автоматическое управление транзакциями через `with conn:`
9. ✅ Защита от пересекающихся бронирований
10. ✅ Графический интерфейс для управления системой

## 📦 Зависимости

- `psycopg2-binary` - Драйвер PostgreSQL
- `python-dotenv` - Управление переменными окружения

## 🎯 Особенности

- **Валидация данных** - Проверка email, телефонов, дат
- **Хэширование паролей** - SHA-256 с префиксом
- **Внешние ключи** - Связь между таблицами
- **Триггеры** - Автоматическое обновление `updated_at`
- **Индексы** - Оптимизация запросов
- **Параметризованные запросы** - Все SQL запросы используют параметризацию (%s) для защиты от SQL-инъекций
- **Транзакции** - Автоматическое управление транзакциями через `with conn:` для безопасной работы с данными
- **Защита от пересечений бронирований** - Автоматическая проверка доступности столов
- **Расписание столов** - Визуализация занятости на период

## 🛡️ Защита от пересекающихся бронирований

Система автоматически проверяет доступность столов и **запрещает создание пересекающихся бронирований**.

### Как это работает

```python
# Попытка создать бронирование на занятое время
try:
    booking = create_booking(
        user_id=1,
        table_id=5,
        booking_date=datetime(2025, 11, 26, 19, 0),  # Занято!
        guests_count=4
    )
except ValueError as e:
    print(f"Ошибка: {e}")
    # "Стол 5 недоступен на указанное время. Найдено 1 пересекающихся бронирований."
```

### Ручная проверка доступности

```python
from backend import check_table_availability

is_available, conflicts = check_table_availability(
    table_id=5,
    booking_date=datetime(2025, 11, 26, 19, 0),
    duration_minutes=120
)

if not is_available:
    print(f"Стол занят! Конфликтов: {len(conflicts)}")
    for c in conflicts:
        print(f"Бронь #{c['booking_id']}: {c['booking_date']} - {c['end_time']}")
```

### Расписание стола

```python
from backend import get_table_schedule

schedule = get_table_schedule(table_id=5, date_from=..., date_to=...)
for booking in schedule:
    print(f"{booking['booking_date']} - {booking['end_time']}: {booking['guests_count']} гостей")
```

## 📄 Лицензия

MIT License - свободно используйте в учебных и коммерческих целях.

