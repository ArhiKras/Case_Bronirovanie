"""
Backend для системы бронирования ресторана.
Управление созданием таблиц и бизнес-логикой.
"""
from postgres_driver import PostgresDriver
from psycopg2 import Error as PsycopgError

# Импортируем модули моделей (не классы!)
import models.users as users_model
import models.tables as tables_model
import models.booking as booking_model


def safe_print(*args, **kwargs):
    """Безопасный вывод, который не вызывает ошибок при закрытом stdout"""
    try:
        print(*args, **kwargs)
    except (ValueError, OSError, AttributeError):
        # Игнорируем ошибки вывода (закрытый stdout, проблемы с кодировкой)
        pass


def create_tables():
    """
    Создает все необходимые таблицы для системы бронирования.
    Порядок важен из-за внешних ключей!
    """
    db = None
    try:
        # Подключаемся к базе данных
        db = PostgresDriver()
        db.connect()
        print("✓ Подключение к базе данных установлено\n")
        
        # Создаем таблицы в правильном порядке
        # 1. Users - не зависит от других
        # 2. Tables - не зависит от других  
        # 3. Bookings - зависит от users и tables
        
        results = db.create_tables_from_models(
            users_model,
            tables_model,
            booking_model
        )
        
        print("\n" + "="*50)
        print("Результаты создания таблиц:")
        print("="*50)
        
        all_success = True
        for table_name, success in results.items():
            status = "✓ Успешно" if success else "✗ Ошибка"
            print(f"  {table_name}: {status}")
            if not success:
                all_success = False
        
        if all_success:
            print("\n✓ Все таблицы успешно созданы!")
        else:
            print("\n⚠ Некоторые таблицы не удалось создать")
        
        return all_success
        
    except PsycopgError as e:
        print(f"\n❌ Ошибка PostgreSQL: {e}")
        return False
    
    except Exception as e:
        print(f"\n❌ Общая ошибка: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Обязательно закрываем соединение
        if db:
            db.disconnect()
            print("\n✓ Соединение с базой данных закрыто")


def check_tables_exist():
    """
    Проверяет, существуют ли все необходимые таблицы.
    
    Returns:
        bool: True если все таблицы существуют
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        required_tables = ['users', 'tables', 'bookings']
        all_exist = True
        
        print("Проверка существования таблиц:")
        for table in required_tables:
            exists = db.table_exists(table)
            status = "✓ Существует" if exists else "✗ Не существует"
            print(f"  {table}: {status}")
            if not exists:
                all_exist = False
        
        return all_exist
        
    except Exception as e:
        print(f"Ошибка при проверке таблиц: {e}")
        return False
    
    finally:
        if db:
            db.disconnect()


def get_database_info():
    """
    Выводит информацию о структуре базы данных.
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        print("="*50)
        print("Информация о базе данных")
        print("="*50 + "\n")
        
        # Получаем список всех таблиц
        tables_list = db.get_tables()
        
        print(f"Всего таблиц: {len(tables_list)}\n")
        
        for table in tables_list:
            print(f"Таблица: {table}")
            table_info = db.get_table_info(table)
            
            print(f"  Столбцов: {len(table_info)}")
            print("  Структура:")
            
            for column in table_info:
                col_name = column.get('column_name', 'N/A')
                data_type = column.get('data_type', 'N/A')
                is_nullable = column.get('is_nullable', 'N/A')
                print(f"    - {col_name}: {data_type} (NULL: {is_nullable})")
            
            print()
        
    except Exception as e:
        print(f"Ошибка при получении информации: {e}")
    
    finally:
        if db:
            db.disconnect()


def drop_all_tables():
    """
    ВНИМАНИЕ! Удаляет все таблицы системы бронирования.
    Используйте с осторожностью!
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        print("⚠ ВНИМАНИЕ! Удаление всех таблиц...\n")
        
        # Удаляем в обратном порядке из-за внешних ключей
        tables_to_drop = ['bookings', 'tables', 'users']
        
        for table in tables_to_drop:
            try:
                # Используем параметризованный запрос через sql.Identifier
                from psycopg2 import sql
                query = sql.SQL("DROP TABLE IF EXISTS {} CASCADE").format(
                    sql.Identifier(table)
                )
                # Выполняем через курсор с транзакцией
                with db.get_cursor(dict_cursor=False) as cursor:
                    cursor.execute(query)
                print(f"✓ Таблица {table} удалена")
            except Exception as e:
                safe_print(f"✗ Ошибка при удалении {table}: {e}")
        
        print("\n✓ Все таблицы удалены")
        
    except Exception as e:
        print(f"Ошибка при удалении таблиц: {e}")
    
    finally:
        if db:
            db.disconnect()


# ==================== CRUD ОПЕРАЦИИ ДЛЯ USERS ====================

def create_user(email: str, password: str, first_name: str, last_name: str,
                phone: str = None, role: str = "user", status: str = "pending"):
    """
    Создает нового пользователя.
    
    Args:
        email: Email пользователя
        password: Пароль (будет хэширован)
        first_name: Имя
        last_name: Фамилия
        phone: Телефон (опционально)
        role: Роль (admin, manager, user)
        status: Статус (active, inactive, blocked, pending)
    
    Returns:
        dict: Созданный пользователь или None при ошибке
    """
    from models.users import User
    
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        # Создаем объект User для валидации
        user = User(
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role=role,
            status=status
        )
        
        # Подготавливаем данные для вставки
        data = {
            'email': user.email,
            'password': user.password,  # Уже хэширован
            'first_name': user.first_name,
            'last_name': user.last_name,
            'phone': user.phone,
            'role': user.role,
            'status': user.status
        }
        
        # Вставляем в БД
        result = db.insert('users', data, returning='*')
        safe_print(f"✓ Пользователь создан: {result['email']}")
        
        return result
        
    except Exception as e:
        safe_print(f"✗ Ошибка создания пользователя: {e}")
        return None
    
    finally:
        if db:
            db.disconnect()


def get_user(user_id: int = None, email: str = None):
    """
    Получает пользователя по ID или email.
    
    Args:
        user_id: ID пользователя
        email: Email пользователя
    
    Returns:
        dict: Данные пользователя или None
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        if user_id:
            result = db.select_by_id('users', user_id, id_column='user_id')
        elif email:
            result = db.select_one('users', where={'email': email})
        else:
            raise ValueError("Укажите user_id или email")
        
        return result
        
    except Exception as e:
        safe_print(f"✗ Ошибка получения пользователя: {e}")
        return None
    
    finally:
        if db:
            db.disconnect()


def list_users(status: str = None, role: str = None, limit: int = 100):
    """
    Получает список пользователей с фильтрацией.
    
    Args:
        status: Фильтр по статусу (active, inactive, blocked, pending)
        role: Фильтр по роли (admin, manager, user)
        limit: Максимальное количество результатов
    
    Returns:
        list: Список пользователей
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        where = {}
        if status:
            where['status'] = status
        if role:
            where['role'] = role
        
        results = db.select('users', where=where if where else None, 
                           order_by='created_at', limit=limit)
        
        return results
        
    except Exception as e:
        safe_print(f"✗ Ошибка получения списка пользователей: {e}")
        return []
    
    finally:
        if db:
            db.disconnect()


def update_user(user_id: int, **kwargs):
    """
    Обновляет данные пользователя.
    
    Args:
        user_id: ID пользователя
        **kwargs: Поля для обновления (email, first_name, last_name, phone, role, status)
    
    Returns:
        dict: Обновленный пользователь или None
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        # Разрешенные поля для обновления
        allowed_fields = ['email', 'first_name', 'last_name', 'phone', 'role', 'status']
        data = {k: v for k, v in kwargs.items() if k in allowed_fields and v is not None}
        
        if not data:
            raise ValueError("Нет данных для обновления")
        
        result = db.update_by_id('users', user_id, data, 
                                id_column='user_id', returning='*')
        
        if result:
            safe_print(f"✓ Пользователь {user_id} обновлен")
        
        return result
        
    except Exception as e:
        safe_print(f"✗ Ошибка обновления пользователя: {e}")
        return None
    
    finally:
        if db:
            db.disconnect()


def delete_user(user_id: int):
    """
    Удаляет пользователя (также удалит все его бронирования из-за CASCADE).
    
    Args:
        user_id: ID пользователя
    
    Returns:
        bool: True если успешно удален
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        result = db.delete_by_id('users', user_id, 
                                id_column='user_id', returning='user_id')
        
        if result:
            safe_print(f"✓ Пользователь {user_id} удален")
            return True
        
        return False
        
    except Exception as e:
        safe_print(f"✗ Ошибка удаления пользователя: {e}")
        return False
    
    finally:
        if db:
            db.disconnect()


def authenticate_user(email: str, password: str):
    """
    Аутентифицирует пользователя по email и паролю.
    
    Args:
        email: Email пользователя
        password: Пароль
    
    Returns:
        dict: Данные пользователя (без пароля) или None
    """
    from models.users import User
    
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        # Получаем пользователя с паролем
        result = db.select_one('users', where={'email': email})
        
        if not result:
            safe_print("✗ Пользователь не найден")
            return None
        
        # Создаем объект User и проверяем пароль
        user = User.from_dict(result)
        
        if not user.verify_password(password):
            safe_print("✗ Неверный пароль")
            return None
        
        if user.status != "active":
            safe_print(f"✗ Аккаунт не активен (статус: {user.status})")
            return None
        
        # Обновляем last_login
        db.update_by_id('users', user.user_id, 
                       {'last_login': 'NOW()'}, 
                       id_column='user_id')
        
        # Возвращаем данные без пароля
        user_data = user.to_dict(include_password=False)
        safe_print(f"✓ Аутентификация успешна: {user.email}")
        
        return user_data
        
    except Exception as e:
        safe_print(f"✗ Ошибка аутентификации: {e}")
        return None
    
    finally:
        if db:
            db.disconnect()


# ==================== CRUD ОПЕРАЦИИ ДЛЯ TABLES ====================

def create_table_entry(table_number: str, capacity: int, 
                      location: str = "main_hall",
                      shape: str = "rectangular",
                      status: str = "available",
                      description: str = None,
                      min_capacity: int = 1,
                      price_multiplier: float = 1.0,
                      is_smoking: bool = False,
                      has_highchair: bool = False):
    """
    Создает новый стол в ресторане.
    
    Args:
        table_number: Номер стола (уникальный)
        capacity: Вместимость (1-50)
        location: Расположение
        shape: Форма стола
        status: Статус
        description: Описание
        min_capacity: Минимальная вместимость
        price_multiplier: Множитель цены
        is_smoking: Разрешено ли курение
        has_highchair: Наличие детского стульчика
    
    Returns:
        dict: Созданный стол или None
    """
    from models.tables import Table
    
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        # Создаем объект Table для валидации
        table = Table(
            table_number=table_number,
            capacity=capacity,
            location=location,
            shape=shape,
            status=status,
            description=description,
            min_capacity=min_capacity,
            price_multiplier=price_multiplier,
            is_smoking=is_smoking,
            has_highchair=has_highchair
        )
        
        # Подготавливаем данные
        data = {
            'table_number': table.table_number,
            'capacity': table.capacity,
            'location': table.location,
            'shape': table.shape,
            'status': table.status,
            'description': table.description,
            'min_capacity': table.min_capacity,
            'price_multiplier': table.price_multiplier,
            'is_smoking': table.is_smoking,
            'has_highchair': table.has_highchair
        }
        
        result = db.insert('tables', data, returning='*')
        safe_print(f"✓ Стол создан: {result['table_number']}")
        
        return result
        
    except Exception as e:
        safe_print(f"✗ Ошибка создания стола: {e}")
        return None
    
    finally:
        if db:
            db.disconnect()


def get_table_entry(table_id: int = None, table_number: str = None):
    """
    Получает стол по ID или номеру.
    
    Args:
        table_id: ID стола
        table_number: Номер стола
    
    Returns:
        dict: Данные стола или None
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        if table_id:
            result = db.select_by_id('tables', table_id, id_column='table_id')
        elif table_number:
            result = db.select_one('tables', where={'table_number': table_number})
        else:
            raise ValueError("Укажите table_id или table_number")
        
        return result
        
    except Exception as e:
        safe_print(f"✗ Ошибка получения стола: {e}")
        return None
    
    finally:
        if db:
            db.disconnect()


def list_tables_entries(status: str = None, location: str = None, 
                       min_capacity: int = None, limit: int = 100):
    """
    Получает список столов с фильтрацией.
    
    Args:
        status: Фильтр по статусу
        location: Фильтр по расположению
        min_capacity: Минимальная вместимость
        limit: Максимальное количество результатов
    
    Returns:
        list: Список столов
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        where = {}
        if status:
            where['status'] = status
        if location:
            where['location'] = location
        
        results = db.select('tables', where=where if where else None, 
                           order_by='table_number', limit=limit)
        
        # Дополнительная фильтрация по вместимости
        if min_capacity:
            results = [r for r in results if r.get('capacity', 0) >= min_capacity]
        
        return results
        
    except Exception as e:
        safe_print(f"✗ Ошибка получения списка столов: {e}")
        return []
    
    finally:
        if db:
            db.disconnect()


def update_table_entry(table_id: int, **kwargs):
    """
    Обновляет данные стола.
    
    Args:
        table_id: ID стола
        **kwargs: Поля для обновления
    
    Returns:
        dict: Обновленный стол или None
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        allowed_fields = ['table_number', 'capacity', 'location', 'shape', 
                         'status', 'description', 'min_capacity', 
                         'price_multiplier', 'is_smoking', 'has_highchair']
        
        data = {k: v for k, v in kwargs.items() if k in allowed_fields and v is not None}
        
        if not data:
            raise ValueError("Нет данных для обновления")
        
        result = db.update_by_id('tables', table_id, data, 
                                id_column='table_id', returning='*')
        
        if result:
            safe_print(f"✓ Стол {table_id} обновлен")
        
        return result
        
    except Exception as e:
        safe_print(f"✗ Ошибка обновления стола: {e}")
        return None
    
    finally:
        if db:
            db.disconnect()


def delete_table_entry(table_id: int):
    """
    Удаляет стол (будет ошибка, если есть активные бронирования из-за RESTRICT).
    
    Args:
        table_id: ID стола
    
    Returns:
        bool: True если успешно удален
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        result = db.delete_by_id('tables', table_id, 
                                id_column='table_id', returning='table_id')
        
        if result:
            safe_print(f"✓ Стол {table_id} удален")
            return True
        
        return False
        
    except Exception as e:
        safe_print(f"✗ Ошибка удаления стола: {e}")
        safe_print("  Возможно, есть активные бронирования для этого стола")
        return False
    
    finally:
        if db:
            db.disconnect()


def get_available_tables(guests_count: int, location: str = None):
    """
    Получает список доступных столов для указанного количества гостей.
    
    Args:
        guests_count: Количество гостей
        location: Фильтр по расположению (опционально)
    
    Returns:
        list: Список доступных столов
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        where = {'status': 'available'}
        if location:
            where['location'] = location
        
        results = db.select('tables', where=where, order_by='capacity')
        
        # Фильтруем по вместимости
        suitable_tables = [
            r for r in results 
            if r.get('min_capacity', 1) <= guests_count <= r.get('capacity', 0)
        ]
        
        return suitable_tables
        
    except Exception as e:
        safe_print(f"✗ Ошибка получения доступных столов: {e}")
        return []
    
    finally:
        if db:
            db.disconnect()


# ==================== CRUD ОПЕРАЦИИ ДЛЯ BOOKINGS ====================

def check_table_availability(table_id: int, booking_date, duration_minutes: int, 
                             exclude_booking_id: int = None):
    """
    Проверяет доступность стола на указанное время.
    Запрещает пересекающиеся бронирования.
    
    Args:
        table_id: ID стола
        booking_date: Дата и время начала бронирования (datetime)
        duration_minutes: Продолжительность в минутах
        exclude_booking_id: ID бронирования, которое нужно исключить из проверки (для обновления)
    
    Returns:
        tuple: (is_available: bool, conflicting_bookings: list)
    
    Example:
        is_available, conflicts = check_table_availability(1, datetime.now(), 120)
        if not is_available:
            print(f"Стол занят! Конфликтующие бронирования: {conflicts}")
    """
    from datetime import datetime, timedelta
    
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        # Преобразуем строку в datetime если нужно
        if isinstance(booking_date, str):
            booking_date = datetime.fromisoformat(booking_date)
        
        # Вычисляем время окончания нового бронирования
        end_time = booking_date + timedelta(minutes=duration_minutes)
        
        # Запрос для поиска пересекающихся бронирований
        # Бронирования пересекаются, если:
        # (новое_начало < существующий_конец) И (новый_конец > существующее_начало)
        query = """
            SELECT 
                booking_id,
                booking_date,
                duration_minutes,
                booking_date + (duration_minutes || ' minutes')::interval as end_time,
                status,
                guests_count
            FROM bookings
            WHERE table_id = %s
            AND status NOT IN ('cancelled', 'completed', 'no_show')
            AND (
                -- Проверка пересечения временных интервалов
                (booking_date < %s AND (booking_date + (duration_minutes || ' minutes')::interval) > %s)
                OR
                (booking_date < %s AND booking_date >= %s)
            )
        """
        
        params = [table_id, end_time, booking_date, end_time, booking_date]
        
        # Если нужно исключить определенное бронирование (при обновлении)
        if exclude_booking_id:
            query += " AND booking_id != %s"
            params.append(exclude_booking_id)
        
        query += " ORDER BY booking_date"
        
        conflicts = db.execute(query, tuple(params))
        
        if conflicts:
            # Есть конфликтующие бронирования
            safe_print(f"✗ Стол {table_id} занят на указанное время")
            safe_print(f"  Найдено {len(conflicts)} пересекающихся бронирований:")
            for c in conflicts:
                safe_print(f"  - Бронь #{c['booking_id']}: {c['booking_date']} - {c['end_time']}, статус: {c['status']}")
            return False, conflicts
        else:
            # Стол свободен
            safe_print(f"✓ Стол {table_id} доступен на {booking_date} ({duration_minutes} мин)")
            return True, []
        
    except Exception as e:
        safe_print(f"✗ Ошибка проверки доступности стола: {e}")
        return False, []
    
    finally:
        if db:
            db.disconnect()


def create_booking(user_id: int, table_id: int, booking_date,
                  guests_count: int, duration_minutes: int = 120,
                  status: str = "pending", source: str = "website",
                  customer_name: str = None, customer_phone: str = None,
                  customer_email: str = None, special_requests: str = None,
                  deposit_amount: float = 0.0):
    """
    Создает новое бронирование.
    
    Args:
        user_id: ID пользователя
        table_id: ID стола
        booking_date: Дата и время бронирования (datetime)
        guests_count: Количество гостей
        duration_minutes: Продолжительность (минуты)
        status: Статус бронирования
        source: Источник бронирования
        customer_name: Имя гостя
        customer_phone: Телефон гостя
        customer_email: Email гостя
        special_requests: Особые пожелания
        deposit_amount: Сумма депозита
    
    Returns:
        dict: Созданное бронирование или None
    """
    from models.booking import Booking
    from datetime import datetime
    
    db = None
    try:
        # Преобразуем строку в datetime если нужно
        if isinstance(booking_date, str):
            booking_date = datetime.fromisoformat(booking_date)
        
        # ПРОВЕРКА ДОСТУПНОСТИ СТОЛА
        is_available, conflicts = check_table_availability(
            table_id=table_id,
            booking_date=booking_date,
            duration_minutes=duration_minutes
        )
        
        if not is_available:
            error_msg = f"Стол {table_id} недоступен на указанное время. "
            error_msg += f"Найдено {len(conflicts)} пересекающихся бронирований."
            
            # Добавляем детали конфликтующих бронирований
            if conflicts:
                error_msg += "\n\nКонфликтующие бронирования:"
                for i, conflict in enumerate(conflicts[:5], 1):  # Показываем до 5 конфликтов
                    conflict_date = conflict.get('booking_date', '')
                    end_time = conflict.get('end_time', '')
                    conflict_status = conflict.get('status', '')
                    booking_id = conflict.get('booking_id', '')
                    
                    # Форматируем даты для читаемости
                    try:
                        if isinstance(conflict_date, str):
                            from datetime import datetime
                            conflict_date = datetime.fromisoformat(conflict_date.replace('Z', '+00:00'))
                        if conflict_date:
                            conflict_date_str = conflict_date.strftime('%d.%m.%Y %H:%M') if hasattr(conflict_date, 'strftime') else str(conflict_date)
                        else:
                            conflict_date_str = 'не указано'
                    except:
                        conflict_date_str = str(conflict_date) if conflict_date else 'не указано'
                    
                    try:
                        if isinstance(end_time, str):
                            from datetime import datetime
                            end_time = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
                        if end_time:
                            end_time_str = end_time.strftime('%H:%M') if hasattr(end_time, 'strftime') else str(end_time)
                        else:
                            end_time_str = 'не указано'
                    except:
                        end_time_str = str(end_time) if end_time else 'не указано'
                    
                    error_msg += f"\n{i}. Бронь #{booking_id}: {conflict_date_str} - {end_time_str} (статус: {conflict_status})"
                if len(conflicts) > 5:
                    error_msg += f"\n... и еще {len(conflicts) - 5} бронирований"
            
            safe_print(f"✗ {error_msg}")
            raise ValueError(error_msg)
        
        db = PostgresDriver()
        db.connect()
        
        # Создаем объект Booking для валидации
        booking = Booking(
            user_id=user_id,
            table_id=table_id,
            booking_date=booking_date,
            guests_count=guests_count,
            duration_minutes=duration_minutes,
            status=status,
            source=source,
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_email=customer_email,
            special_requests=special_requests,
            deposit_amount=deposit_amount
        )
        
        # Подготавливаем данные
        data = {
            'user_id': booking.user_id,
            'table_id': booking.table_id,
            'booking_date': booking.booking_date,
            'guests_count': booking.guests_count,
            'duration_minutes': booking.duration_minutes,
            'status': booking.status,
            'source': booking.source,
            'customer_name': booking.customer_name,
            'customer_phone': booking.customer_phone,
            'customer_email': booking.customer_email,
            'special_requests': booking.special_requests,
            'deposit_amount': booking.deposit_amount,
            'deposit_paid': booking.deposit_paid
        }
        
        result = db.insert('bookings', data, returning='*')
        safe_print(f"✓ Бронирование создано: #{result['booking_id']}")
        
        return result
        
    except ValueError as e:
        # Пробрасываем ValueError (ошибки валидации и доступности) дальше
        raise
    except Exception as e:
        safe_print(f"✗ Ошибка создания бронирования: {e}")
        return None
    
    finally:
        if db:
            db.disconnect()


def get_booking(booking_id: int):
    """
    Получает бронирование по ID.
    
    Args:
        booking_id: ID бронирования
    
    Returns:
        dict: Данные бронирования или None
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        result = db.select_by_id('bookings', booking_id, id_column='booking_id')
        
        return result
        
    except Exception as e:
        safe_print(f"✗ Ошибка получения бронирования: {e}")
        return None
    
    finally:
        if db:
            db.disconnect()


def list_bookings(user_id: int = None, table_id: int = None, 
                 status: str = None, limit: int = 100):
    """
    Получает список бронирований с фильтрацией.
    
    Args:
        user_id: Фильтр по пользователю
        table_id: Фильтр по столу
        status: Фильтр по статусу
        limit: Максимальное количество результатов
    
    Returns:
        list: Список бронирований
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        where = {}
        if user_id:
            where['user_id'] = user_id
        if table_id:
            where['table_id'] = table_id
        if status:
            where['status'] = status
        
        results = db.select('bookings', where=where if where else None, 
                           order_by='booking_date', limit=limit)
        
        return results
        
    except Exception as e:
        safe_print(f"✗ Ошибка получения списка бронирований: {e}")
        return []
    
    finally:
        if db:
            db.disconnect()


def update_booking(booking_id: int, **kwargs):
    """
    Обновляет данные бронирования.
    
    Args:
        booking_id: ID бронирования
        **kwargs: Поля для обновления
    
    Returns:
        dict: Обновленное бронирование или None
    """
    from datetime import datetime
    
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        allowed_fields = ['booking_date', 'guests_count', 'duration_minutes', 
                         'status', 'customer_name', 'customer_phone', 
                         'customer_email', 'special_requests', 'deposit_amount',
                         'deposit_paid', 'confirmation_code', 'cancellation_reason']
        
        data = {k: v for k, v in kwargs.items() if k in allowed_fields and v is not None}
        
        if not data:
            raise ValueError("Нет данных для обновления")
        
        # Если обновляется дата или продолжительность, проверяем доступность
        if 'booking_date' in data or 'duration_minutes' in data:
            # Получаем текущее бронирование
            current_booking = db.select_by_id('bookings', booking_id, id_column='booking_id')
            
            if current_booking:
                # Используем новые значения или старые
                check_date = data.get('booking_date', current_booking['booking_date'])
                check_duration = data.get('duration_minutes', current_booking['duration_minutes'])
                check_table_id = current_booking['table_id']
                
                # Преобразуем строку в datetime если нужно
                if isinstance(check_date, str):
                    check_date = datetime.fromisoformat(check_date)
                
                # Проверяем доступность (исключая текущее бронирование)
                is_available, conflicts = check_table_availability(
                    table_id=check_table_id,
                    booking_date=check_date,
                    duration_minutes=check_duration,
                    exclude_booking_id=booking_id
                )
                
                if not is_available:
                    error_msg = f"Стол {check_table_id} недоступен на указанное время. "
                    error_msg += f"Найдено {len(conflicts)} пересекающихся бронирований."
                    
                    # Добавляем детали конфликтующих бронирований
                    if conflicts:
                        error_msg += "\n\nКонфликтующие бронирования:"
                        for i, conflict in enumerate(conflicts[:5], 1):  # Показываем до 5 конфликтов
                            conflict_date = conflict.get('booking_date', '')
                            end_time = conflict.get('end_time', '')
                            conflict_status = conflict.get('status', '')
                            booking_id = conflict.get('booking_id', '')
                            
                            # Форматируем даты для читаемости
                            try:
                                if isinstance(conflict_date, str):
                                    conflict_date = datetime.fromisoformat(conflict_date.replace('Z', '+00:00'))
                                if conflict_date:
                                    conflict_date_str = conflict_date.strftime('%d.%m.%Y %H:%M') if hasattr(conflict_date, 'strftime') else str(conflict_date)
                                else:
                                    conflict_date_str = 'не указано'
                            except:
                                conflict_date_str = str(conflict_date) if conflict_date else 'не указано'
                            
                            try:
                                if isinstance(end_time, str):
                                    end_time = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
                                if end_time:
                                    end_time_str = end_time.strftime('%H:%M') if hasattr(end_time, 'strftime') else str(end_time)
                                else:
                                    end_time_str = 'не указано'
                            except:
                                end_time_str = str(end_time) if end_time else 'не указано'
                            
                            error_msg += f"\n{i}. Бронь #{booking_id}: {conflict_date_str} - {end_time_str} (статус: {conflict_status})"
                        if len(conflicts) > 5:
                            error_msg += f"\n... и еще {len(conflicts) - 5} бронирований"
                    
                    safe_print(f"✗ {error_msg}")
                    raise ValueError(error_msg)
        
        result = db.update_by_id('bookings', booking_id, data, 
                                id_column='booking_id', returning='*')
        
        if result:
            safe_print(f"✓ Бронирование {booking_id} обновлено")
        
        return result
        
    except Exception as e:
        safe_print(f"✗ Ошибка обновления бронирования: {e}")
        return None
    
    finally:
        if db:
            db.disconnect()


def delete_booking(booking_id: int):
    """
    Удаляет бронирование.
    
    Args:
        booking_id: ID бронирования
    
    Returns:
        bool: True если успешно удалено
    """
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        result = db.delete_by_id('bookings', booking_id, 
                                id_column='booking_id', returning='booking_id')
        
        if result:
            safe_print(f"✓ Бронирование {booking_id} удалено")
            return True
        
        return False
        
    except Exception as e:
        safe_print(f"✗ Ошибка удаления бронирования: {e}")
        return False
    
    finally:
        if db:
            db.disconnect()


def cancel_booking(booking_id: int, reason: str = None):
    """
    Отменяет бронирование (изменяет статус на 'cancelled').
    
    Args:
        booking_id: ID бронирования
        reason: Причина отмены
    
    Returns:
        dict: Обновленное бронирование или None
    """
    from datetime import datetime
    
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        data = {
            'status': 'cancelled',
            'cancelled_at': datetime.now(),
            'cancellation_reason': reason
        }
        
        result = db.update_by_id('bookings', booking_id, data, 
                                id_column='booking_id', returning='*')
        
        if result:
            safe_print(f"✓ Бронирование {booking_id} отменено")
        
        return result
        
    except Exception as e:
        safe_print(f"✗ Ошибка отмены бронирования: {e}")
        return None
    
    finally:
        if db:
            db.disconnect()


def confirm_booking(booking_id: int, confirmation_code: str = None):
    """
    Подтверждает бронирование.
    
    Args:
        booking_id: ID бронирования
        confirmation_code: Код подтверждения
    
    Returns:
        dict: Обновленное бронирование или None
    """
    from datetime import datetime
    import random
    import string
    
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        # Генерируем код подтверждения если не указан
        if not confirmation_code:
            confirmation_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        
        data = {
            'status': 'confirmed',
            'confirmed_at': datetime.now(),
            'confirmation_code': confirmation_code
        }
        
        result = db.update_by_id('bookings', booking_id, data, 
                                id_column='booking_id', returning='*')
        
        if result:
            safe_print(f"✓ Бронирование {booking_id} подтверждено. Код: {confirmation_code}")
        
        return result
        
    except Exception as e:
        safe_print(f"✗ Ошибка подтверждения бронирования: {e}")
        return None
    
    finally:
        if db:
            db.disconnect()


def get_table_schedule(table_id: int, date_from=None, date_to=None):
    """
    Получает расписание бронирований для конкретного стола.
    
    Args:
        table_id: ID стола
        date_from: Дата начала периода (datetime, по умолчанию - сейчас)
        date_to: Дата окончания периода (datetime, по умолчанию - +7 дней)
    
    Returns:
        list: Список бронирований стола с временными интервалами
    """
    from datetime import datetime, timedelta
    
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        if not date_from:
            date_from = datetime.now()
        if not date_to:
            date_to = date_from + timedelta(days=7)
        
        query = """
            SELECT 
                booking_id,
                user_id,
                table_id,
                booking_date,
                duration_minutes,
                booking_date + (duration_minutes || ' minutes')::interval as end_time,
                guests_count,
                status,
                customer_name,
                confirmation_code
            FROM bookings
            WHERE table_id = %s
            AND status NOT IN ('cancelled', 'no_show')
            AND booking_date >= %s
            AND booking_date <= %s
            ORDER BY booking_date
        """
        
        results = db.execute(query, (table_id, date_from, date_to))
        
        return results if results else []
        
    except Exception as e:
        safe_print(f"✗ Ошибка получения расписания стола: {e}")
        return []
    
    finally:
        if db:
            db.disconnect()


def get_upcoming_bookings(days: int = 7):
    """
    Получает предстоящие бронирования на указанное количество дней.
    
    Args:
        days: Количество дней вперед
    
    Returns:
        list: Список предстоящих бронирований
    """
    from datetime import datetime, timedelta
    
    db = None
    try:
        db = PostgresDriver()
        db.connect()
        
        now = datetime.now()
        future = now + timedelta(days=days)
        
        query = """
            SELECT * FROM bookings 
            WHERE booking_date >= %s 
            AND booking_date <= %s 
            AND status IN ('pending', 'confirmed')
            ORDER BY booking_date
        """
        
        results = db.execute(query, (now, future))
        
        return results if results else []
        
    except Exception as e:
        safe_print(f"✗ Ошибка получения предстоящих бронирований: {e}")
        return []
    
    finally:
        if db:
            db.disconnect()


if __name__ == "__main__":
    import sys
    
    # Проверяем аргументы командной строки
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "init":
            # Инициализация: создание таблиц
            create_tables()
            print("\n" + "="*50)
            check_tables_exist()
            print("\n" + "="*50)
            get_database_info()
            
        elif command == "info":
            # Информация о базе данных
            get_database_info()
            
        elif command == "drop":
            # Удаление всех таблиц
            confirm = input("Вы уверены? Введите 'yes' для подтверждения: ")
            if confirm.lower() == 'yes':
                drop_all_tables()
            else:
                print("Отменено")
        
        else:
            print(f"Неизвестная команда: {command}")
            print("\nДоступные команды:")
            print("  python backend.py init  - Создать таблицы")
            print("  python backend.py info  - Информация о БД")
            print("  python backend.py drop  - Удалить все таблицы")
    
    else:
        # Если команда не указана - показываем справку
        print("="*60)
        print("  BACKEND - Система Бронирования Ресторана")
        print("="*60)
        print("\nИспользование:")
        print("  python backend.py <команда>")
        print("\nДоступные команды:")
        print("  init  - Создать таблицы базы данных")
        print("  info  - Показать информацию о структуре БД")
        print("  drop  - Удалить все таблицы (требуется подтверждение)")
        print("\nПримеры:")
        print("  python backend.py init")
        print("  python backend.py info")
        print("\nДля использования CRUD функций импортируйте их:")
        print("  from backend import create_user, create_booking, ...")
        print("  from backend import check_table_availability")
        print("\nДля GUI запустите:")
        print("  python gui.py")
        print("="*60)