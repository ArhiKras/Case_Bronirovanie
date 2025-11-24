# PostgresDriver - Драйвер для работы с PostgreSQL

Модуль-драйвер для удобной работы с PostgreSQL базой данных. Предоставляет простой интерфейс для выполнения CRUD операций и работы с базой данных.

## Установка

Убедитесь, что установлены необходимые зависимости:

```bash
pip install -r requirements.txt
```

## Быстрый старт

### 1. Настройка подключения

Создайте файл `.env` в корне проекта:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=your_database
DB_USER=your_username
DB_PASSWORD=your_password
```

Пример смотрите в файле `env_example`.

### 2. Базовое использование

```python
from postgres_driver import PostgresDriver

# Способ 1: Context manager (рекомендуется)
with PostgresDriver() as driver:
    users = driver.select('users')
    print(users)

# Способ 2: Ручное управление соединением
driver = PostgresDriver()
driver.connect()
users = driver.select('users')
driver.disconnect()
```

## CRUD Операции

### CREATE (INSERT)

#### Вставка одной записи

```python
with PostgresDriver() as driver:
    # Вставка с возвратом ID
    result = driver.insert(
        'users',
        {'name': 'Иван', 'age': 30, 'email': 'ivan@example.com'},
        returning='id'
    )
    print(f"Создан пользователь с ID: {result['id']}")
    
    # Вставка с возвратом всех данных
    result = driver.insert(
        'users',
        {'name': 'Мария', 'age': 25},
        returning='*'
    )
    print(result)
```

#### Вставка нескольких записей

```python
with PostgresDriver() as driver:
    count = driver.insert_many('users', [
        {'name': 'Петр', 'age': 28},
        {'name': 'Анна', 'age': 32},
        {'name': 'Сергей', 'age': 35}
    ])
    print(f"Вставлено записей: {count}")
```

### READ (SELECT)

#### Выбор всех записей

```python
with PostgresDriver() as driver:
    # Все записи
    users = driver.select('users')
    
    # Только определенные столбцы
    users = driver.select('users', columns=['name', 'age'])
    
    # С сортировкой
    users = driver.select('users', order_by='name')
    
    # С пагинацией
    users = driver.select('users', limit=10, offset=20)
```

#### Выбор с условиями

```python
with PostgresDriver() as driver:
    # По одному условию
    users = driver.select('users', where={'age': 30})
    
    # По нескольким условиям (AND)
    users = driver.select('users', where={'age': 30, 'city': 'Москва'})
    
    # С сортировкой и лимитом
    users = driver.select(
        'users',
        where={'age': 30},
        order_by='name',
        limit=5
    )
```

#### Выбор одной записи

```python
with PostgresDriver() as driver:
    # По условию
    user = driver.select_one('users', where={'email': 'ivan@example.com'})
    
    # По ID
    user = driver.select_by_id('users', 1)
    
    # По custom ID колонке
    user = driver.select_by_id('users', 'user123', id_column='user_id')
```

#### Подсчет записей

```python
with PostgresDriver() as driver:
    # Всего записей
    total = driver.count('users')
    
    # С условием
    adults = driver.count('users', where={'age': 18})
```

### UPDATE

#### Обновление записей

```python
with PostgresDriver() as driver:
    # Обновление по условию
    updated = driver.update(
        'users',
        {'age': 31, 'city': 'Москва'},
        where={'name': 'Иван'},
        returning='*'
    )
    print(f"Обновлено записей: {len(updated)}")
    
    # Обновление по ID
    user = driver.update_by_id(
        'users',
        1,
        {'email': 'new_email@example.com'},
        returning='*'
    )
    print(user)
```

### DELETE

#### Удаление записей

```python
with PostgresDriver() as driver:
    # Удаление по условию
    deleted = driver.delete(
        'users',
        where={'age': 25},
        returning='name'
    )
    print(f"Удалено: {[u['name'] for u in deleted]}")
    
    # Удаление по ID
    user = driver.delete_by_id('users', 1, returning='*')
    print(f"Удален пользователь: {user}")
```

## Дополнительные методы

### Выполнение произвольных SQL запросов

```python
with PostgresDriver() as driver:
    # SELECT запрос
    results = driver.execute("""
        SELECT name, age 
        FROM users 
        WHERE age > %s AND city = %s
        ORDER BY age DESC
    """, (25, 'Москва'))
    
    # INSERT/UPDATE/DELETE без возврата данных
    driver.execute("""
        UPDATE users 
        SET last_login = NOW() 
        WHERE id = %s
    """, (1,), fetch=False)
    
    # Множественное выполнение
    count = driver.execute_many(
        "INSERT INTO users (name, age) VALUES (%s, %s)",
        [('Пользователь1', 20), ('Пользователь2', 25)]
    )
```

### Работа с метаданными

```python
with PostgresDriver() as driver:
    # Список всех таблиц
    tables = driver.get_tables()
    print(f"Таблицы: {tables}")
    
    # Проверка существования таблицы
    exists = driver.table_exists('users')
    print(f"Таблица существует: {exists}")
    
    # Информация о структуре таблицы
    info = driver.get_table_info('users')
    for column in info:
        print(f"{column['column_name']}: {column['data_type']}")
```

### Проверка соединения

```python
driver = PostgresDriver()
driver.connect()

if driver.is_connected():
    print("Соединение активно")
    
driver.disconnect()
```

## Продвинутое использование

### Context Manager для курсора

```python
driver = PostgresDriver()
driver.connect()

# Транзакция автоматически коммитится
with driver.get_cursor() as cursor:
    cursor.execute("INSERT INTO users (name) VALUES (%s)", ('Тест',))
    cursor.execute("SELECT * FROM users WHERE name = %s", ('Тест',))
    result = cursor.fetchall()

driver.disconnect()
```

### Обработка ошибок

```python
from postgres_driver import PostgresDriver
from psycopg2 import Error

try:
    with PostgresDriver() as driver:
        user = driver.insert('users', {'name': 'Иван', 'age': 30})
except Error as e:
    print(f"Ошибка базы данных: {e}")
except Exception as e:
    print(f"Общая ошибка: {e}")
```

### Кастомная конфигурация

```python
# Использование другой конфигурации
custom_config = {
    "host": "192.168.1.100",
    "port": "5432",
    "database": "other_db",
    "user": "other_user",
    "password": "other_pass"
}

with PostgresDriver(config=custom_config) as driver:
    users = driver.select('users')
```

## API Справка

### Методы класса PostgresDriver

#### Управление соединением
- `connect()` - Установить соединение
- `disconnect()` - Закрыть соединение
- `is_connected()` - Проверить статус соединения

#### CREATE (INSERT)
- `insert(table, data, returning=None)` - Вставить одну запись
- `insert_many(table, data)` - Вставить несколько записей

#### READ (SELECT)
- `select(table, columns=None, where=None, order_by=None, limit=None, offset=None)` - Выбрать записи
- `select_one(table, where, columns=None)` - Выбрать одну запись
- `select_by_id(table, id_value, id_column='id')` - Выбрать по ID

#### UPDATE
- `update(table, data, where, returning=None)` - Обновить записи
- `update_by_id(table, id_value, data, id_column='id', returning=None)` - Обновить по ID

#### DELETE
- `delete(table, where, returning=None)` - Удалить записи
- `delete_by_id(table, id_value, id_column='id', returning=None)` - Удалить по ID

#### Дополнительные
- `execute(query, params=None, fetch=True)` - Выполнить произвольный SQL
- `execute_many(query, params_list)` - Множественное выполнение
- `count(table, where=None)` - Подсчитать записи
- `table_exists(table)` - Проверить существование таблицы
- `get_tables()` - Получить список таблиц
- `get_table_info(table)` - Получить структуру таблицы

## Примеры

Полные примеры использования смотрите в файле `test.py`.

Запустите демонстрацию:

```bash
python test.py
```

## Особенности

- ✅ Автоматическое управление соединениями через context manager
- ✅ Безопасные параметризованные запросы (защита от SQL-инъекций)
- ✅ Результаты в виде словарей (RealDictCursor)
- ✅ Автоматический commit/rollback транзакций
- ✅ Типизация для лучшей поддержки IDE
- ✅ Подробная документация и примеры

## Безопасность

Драйвер использует параметризованные запросы для защиты от SQL-инъекций. Никогда не формируйте SQL запросы через конкатенацию строк!

✅ **Правильно:**
```python
driver.select('users', where={'name': user_input})
driver.execute("SELECT * FROM users WHERE name = %s", (user_input,))
```

❌ **Неправильно:**
```python
driver.execute(f"SELECT * FROM users WHERE name = '{user_input}'")
```

## Лицензия

Свободное использование для учебных и коммерческих проектов.

