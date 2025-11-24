"""
Модуль-драйвер для работы с PostgreSQL базой данных
Предоставляет удобный интерфейс для выполнения CRUD операций
"""

import os
import psycopg2
from psycopg2 import Error, sql
from psycopg2.extras import RealDictCursor
from typing import List, Dict, Any, Optional, Tuple
from contextlib import contextmanager
from dotenv import load_dotenv

# Загружаем переменные окружения из .env файла
load_dotenv()


class PostgresDriver:
    """
    Драйвер для работы с PostgreSQL базой данных
    Предоставляет методы для выполнения CRUD операций
    """
    
    def __init__(self, config: Dict[str, str] = None):
        """
        Инициализация драйвера
        
        Args:
            config: Словарь с параметрами подключения. 
                   Если не указан, используются переменные окружения из .env файла
        """
        if config:
            self.config = config
        else:
            # Загружаем конфигурацию из переменных окружения
            self.config = {
                'host': os.getenv('DB_HOST', 'localhost'),
                'port': os.getenv('DB_PORT', '5432'),
                'database': os.getenv('DB_NAME', 'postgres'),
                'user': os.getenv('DB_USER', 'postgres'),
                'password': os.getenv('DB_PASSWORD', '')
            }
        
        self.connection = None
        self.cursor = None
    
    def connect(self) -> bool:
        """
        Устанавливает соединение с базой данных
        
        Returns:
            True если подключение успешно, False в случае ошибки
        """
        try:
            self.connection = psycopg2.connect(**self.config)
            self.cursor = self.connection.cursor(cursor_factory=RealDictCursor)
            return True
        except (Exception, Error) as error:
            print(f"Ошибка подключения к PostgreSQL: {error}")
            return False
    
    def disconnect(self):
        """
        Закрывает соединение с базой данных
        """
        if self.cursor:
            self.cursor.close()
            self.cursor = None
        if self.connection:
            self.connection.close()
            self.connection = None
    
    def is_connected(self) -> bool:
        """
        Проверяет, установлено ли соединение
        
        Returns:
            True если соединение активно, False в противном случае
        """
        return self.connection is not None and not self.connection.closed
    
    @contextmanager
    def get_cursor(self, dict_cursor: bool = True):
        """
        Context manager для получения курсора с транзакцией
        
        Args:
            dict_cursor: Если True, возвращает RealDictCursor (результаты как словари)
        
        Yields:
            Курсор для выполнения запросов
            
        Note:
            Использует транзакцию на уровне connection. При успешном выполнении
            автоматически делает commit, при ошибке - rollback.
        """
        if not self.is_connected():
            self.connect()
        
        # Используем транзакцию на уровне connection
        # psycopg2 автоматически делает commit при успешном выходе и rollback при ошибке
        with self.connection:
            if dict_cursor:
                cursor = self.connection.cursor(cursor_factory=RealDictCursor)
            else:
                cursor = self.connection.cursor()
            
            try:
                yield cursor
            finally:
                cursor.close()
    
    # ==================== CREATE (INSERT) ====================
    
    def insert(self, table: str, data: Dict[str, Any], returning: str = None) -> Optional[Dict]:
        """
        Вставляет одну запись в таблицу
        
        Args:
            table: Имя таблицы
            data: Словарь с данными для вставки {column: value}
            returning: Столбец для возврата (например, 'id' или '*')
        
        Returns:
            Словарь с возвращенными данными или None
        
        Example:
            driver.insert('users', {'name': 'John', 'age': 30}, returning='id')
        """
        try:
            columns = list(data.keys())
            values = list(data.values())
            
            query = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                sql.Identifier(table),
                sql.SQL(', ').join(map(sql.Identifier, columns)),
                sql.SQL(', ').join(sql.Placeholder() * len(values))
            )
            
            if returning:
                query = sql.SQL("{} RETURNING {}").format(
                    query,
                    sql.SQL(returning) if returning == '*' else sql.Identifier(returning)
                )
            
            with self.get_cursor() as cursor:
                cursor.execute(query, values)
                if returning:
                    return dict(cursor.fetchone())
                return None
                
        except (Exception, Error) as error:
            print(f"Ошибка INSERT: {error}")
            raise
    
    def insert_many(self, table: str, data: List[Dict[str, Any]]) -> int:
        """
        Вставляет несколько записей в таблицу
        
        Args:
            table: Имя таблицы
            data: Список словарей с данными для вставки
        
        Returns:
            Количество вставленных записей
        
        Example:
            driver.insert_many('users', [
                {'name': 'John', 'age': 30},
                {'name': 'Jane', 'age': 25}
            ])
        """
        if not data:
            return 0
        
        try:
            columns = list(data[0].keys())
            
            query = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                sql.Identifier(table),
                sql.SQL(', ').join(map(sql.Identifier, columns)),
                sql.SQL(', ').join(sql.Placeholder() * len(columns))
            )
            
            with self.get_cursor() as cursor:
                values_list = [list(row.values()) for row in data]
                cursor.executemany(query, values_list)
                return cursor.rowcount
                
        except (Exception, Error) as error:
            print(f"Ошибка INSERT MANY: {error}")
            raise
    
    # ==================== READ (SELECT) ====================
    
    def select(self, table: str, columns: List[str] = None, 
               where: Dict[str, Any] = None, order_by: str = None,
               limit: int = None, offset: int = None) -> List[Dict]:
        """
        Выбирает записи из таблицы
        
        Args:
            table: Имя таблицы
            columns: Список столбцов для выборки (None = все столбцы)
            where: Условия фильтрации {column: value}
            order_by: Столбец для сортировки
            limit: Максимальное количество записей
            offset: Смещение для пагинации
        
        Returns:
            Список словарей с результатами
        
        Example:
            driver.select('users', columns=['name', 'age'], 
                         where={'age': 30}, order_by='name', limit=10)
        """
        try:
            # Формируем SELECT часть
            if columns:
                select_columns = sql.SQL(', ').join(map(sql.Identifier, columns))
            else:
                select_columns = sql.SQL('*')
            
            query = sql.SQL("SELECT {} FROM {}").format(
                select_columns,
                sql.Identifier(table)
            )
            
            values = []
            
            # Добавляем WHERE условия
            if where:
                where_conditions = []
                for column, value in where.items():
                    where_conditions.append(
                        sql.SQL("{} = {}").format(
                            sql.Identifier(column),
                            sql.Placeholder()
                        )
                    )
                    values.append(value)
                
                query = sql.SQL("{} WHERE {}").format(
                    query,
                    sql.SQL(' AND ').join(where_conditions)
                )
            
            # Добавляем ORDER BY
            if order_by:
                query = sql.SQL("{} ORDER BY {}").format(
                    query,
                    sql.Identifier(order_by)
                )
            
            # Добавляем LIMIT
            if limit:
                query = sql.SQL("{} LIMIT {}").format(query, sql.Literal(limit))
            
            # Добавляем OFFSET
            if offset:
                query = sql.SQL("{} OFFSET {}").format(query, sql.Literal(offset))
            
            with self.get_cursor() as cursor:
                cursor.execute(query, values)
                return [dict(row) for row in cursor.fetchall()]
                
        except (Exception, Error) as error:
            print(f"Ошибка SELECT: {error}")
            raise
    
    def select_one(self, table: str, where: Dict[str, Any], 
                   columns: List[str] = None) -> Optional[Dict]:
        """
        Выбирает одну запись из таблицы
        
        Args:
            table: Имя таблицы
            where: Условия фильтрации {column: value}
            columns: Список столбцов для выборки
        
        Returns:
            Словарь с результатом или None
        
        Example:
            driver.select_one('users', where={'id': 1})
        """
        results = self.select(table, columns=columns, where=where, limit=1)
        return results[0] if results else None
    
    def select_by_id(self, table: str, id_value: Any, 
                     id_column: str = 'id') -> Optional[Dict]:
        """
        Выбирает запись по ID
        
        Args:
            table: Имя таблицы
            id_value: Значение ID
            id_column: Имя столбца с ID (по умолчанию 'id')
        
        Returns:
            Словарь с результатом или None
        
        Example:
            driver.select_by_id('users', 1)
        """
        return self.select_one(table, where={id_column: id_value})
    
    # ==================== UPDATE ====================
    
    def update(self, table: str, data: Dict[str, Any], 
               where: Dict[str, Any], returning: str = None) -> Optional[List[Dict]]:
        """
        Обновляет записи в таблице
        
        Args:
            table: Имя таблицы
            data: Словарь с данными для обновления {column: new_value}
            where: Условия фильтрации {column: value}
            returning: Столбцы для возврата (например, 'id' или '*')
        
        Returns:
            Список обновленных записей (если указан returning) или None
        
        Example:
            driver.update('users', {'age': 31}, where={'id': 1}, returning='*')
        """
        try:
            # Формируем SET часть
            set_clauses = []
            set_values = []
            for column, value in data.items():
                set_clauses.append(
                    sql.SQL("{} = {}").format(
                        sql.Identifier(column),
                        sql.Placeholder()
                    )
                )
                set_values.append(value)
            
            query = sql.SQL("UPDATE {} SET {}").format(
                sql.Identifier(table),
                sql.SQL(', ').join(set_clauses)
            )
            
            # Добавляем WHERE условия
            where_conditions = []
            where_values = []
            for column, value in where.items():
                where_conditions.append(
                    sql.SQL("{} = {}").format(
                        sql.Identifier(column),
                        sql.Placeholder()
                    )
                )
                where_values.append(value)
            
            query = sql.SQL("{} WHERE {}").format(
                query,
                sql.SQL(' AND ').join(where_conditions)
            )
            
            # Добавляем RETURNING
            if returning:
                query = sql.SQL("{} RETURNING {}").format(
                    query,
                    sql.SQL(returning) if returning == '*' else sql.Identifier(returning)
                )
            
            all_values = set_values + where_values
            
            with self.get_cursor() as cursor:
                cursor.execute(query, all_values)
                if returning:
                    return [dict(row) for row in cursor.fetchall()]
                return None
                
        except (Exception, Error) as error:
            print(f"Ошибка UPDATE: {error}")
            raise
    
    def update_by_id(self, table: str, id_value: Any, data: Dict[str, Any],
                     id_column: str = 'id', returning: str = None) -> Optional[Dict]:
        """
        Обновляет запись по ID
        
        Args:
            table: Имя таблицы
            id_value: Значение ID
            data: Словарь с данными для обновления
            id_column: Имя столбца с ID
            returning: Столбцы для возврата
        
        Returns:
            Обновленная запись или None
        
        Example:
            driver.update_by_id('users', 1, {'age': 31}, returning='*')
        """
        result = self.update(table, data, where={id_column: id_value}, returning=returning)
        return result[0] if result else None
    
    # ==================== DELETE ====================
    
    def delete(self, table: str, where: Dict[str, Any], 
               returning: str = None) -> Optional[List[Dict]]:
        """
        Удаляет записи из таблицы
        
        Args:
            table: Имя таблицы
            where: Условия фильтрации {column: value}
            returning: Столбцы для возврата
        
        Returns:
            Список удаленных записей (если указан returning) или None
        
        Example:
            driver.delete('users', where={'age': 30}, returning='*')
        """
        try:
            query = sql.SQL("DELETE FROM {}").format(sql.Identifier(table))
            
            # Добавляем WHERE условия
            where_conditions = []
            values = []
            for column, value in where.items():
                where_conditions.append(
                    sql.SQL("{} = {}").format(
                        sql.Identifier(column),
                        sql.Placeholder()
                    )
                )
                values.append(value)
            
            query = sql.SQL("{} WHERE {}").format(
                query,
                sql.SQL(' AND ').join(where_conditions)
            )
            
            # Добавляем RETURNING
            if returning:
                query = sql.SQL("{} RETURNING {}").format(
                    query,
                    sql.SQL(returning) if returning == '*' else sql.Identifier(returning)
                )
            
            with self.get_cursor() as cursor:
                cursor.execute(query, values)
                if returning:
                    return [dict(row) for row in cursor.fetchall()]
                return None
                
        except (Exception, Error) as error:
            print(f"Ошибка DELETE: {error}")
            raise
    
    def delete_by_id(self, table: str, id_value: Any,
                     id_column: str = 'id', returning: str = None) -> Optional[Dict]:
        """
        Удаляет запись по ID
        
        Args:
            table: Имя таблицы
            id_value: Значение ID
            id_column: Имя столбца с ID
            returning: Столбцы для возврата
        
        Returns:
            Удаленная запись или None
        
        Example:
            driver.delete_by_id('users', 1, returning='*')
        """
        result = self.delete(table, where={id_column: id_value}, returning=returning)
        return result[0] if result else None
    
    # ==================== ДОПОЛНИТЕЛЬНЫЕ МЕТОДЫ ====================
    
    def execute(self, query: str, params: Tuple = None, 
                fetch: bool = True) -> Optional[List[Dict]]:
        """
        Выполняет произвольный SQL запрос
        
        Args:
            query: SQL запрос
            params: Параметры для запроса (кортеж)
            fetch: Получать ли результаты (для SELECT)
        
        Returns:
            Список результатов (если fetch=True) или None
        
        Example:
            driver.execute("SELECT * FROM users WHERE age > %s", (25,))
        """
        try:
            with self.get_cursor() as cursor:
                cursor.execute(query, params)
                if fetch:
                    return [dict(row) for row in cursor.fetchall()]
                return None
                
        except (Exception, Error) as error:
            print(f"Ошибка выполнения запроса: {error}")
            raise
    
    def execute_many(self, query: str, params_list: List[Tuple]) -> int:
        """
        Выполняет один запрос с множеством параметров
        
        Args:
            query: SQL запрос
            params_list: Список кортежей с параметрами
        
        Returns:
            Количество обработанных записей
        
        Example:
            driver.execute_many(
                "INSERT INTO users (name, age) VALUES (%s, %s)",
                [('John', 30), ('Jane', 25)]
            )
        """
        try:
            with self.get_cursor() as cursor:
                cursor.executemany(query, params_list)
                return cursor.rowcount
                
        except (Exception, Error) as error:
            print(f"Ошибка выполнения множественного запроса: {error}")
            raise
    
    def table_exists(self, table: str) -> bool:
        """
        Проверяет существование таблицы
        
        Args:
            table: Имя таблицы
        
        Returns:
            True если таблица существует, False в противном случае
        """
        query = """
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = %s
            );
        """
        result = self.execute(query, (table,))
        return result[0]['exists'] if result else False
    
    def get_tables(self) -> List[str]:
        """
        Получает список всех таблиц в базе данных
        
        Returns:
            Список имен таблиц
        """
        query = """
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """
        result = self.execute(query)
        return [row['table_name'] for row in result] if result else []
    
    def get_table_info(self, table: str) -> List[Dict]:
        """
        Получает информацию о столбцах таблицы
        
        Args:
            table: Имя таблицы
        
        Returns:
            Список словарей с информацией о столбцах
        """
        query = """
            SELECT 
                column_name,
                data_type,
                character_maximum_length,
                is_nullable,
                column_default
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s
            ORDER BY ordinal_position;
        """
        return self.execute(query, (table,))
    
    def count(self, table: str, where: Dict[str, Any] = None) -> int:
        """
        Подсчитывает количество записей в таблице
        
        Args:
            table: Имя таблицы
            where: Условия фильтрации (опционально)
        
        Returns:
            Количество записей
        
        Example:
            driver.count('users', where={'age': 30})
        """
        query = sql.SQL("SELECT COUNT(*) as count FROM {}").format(
            sql.Identifier(table)
        )
        
        values = []
        if where:
            where_conditions = []
            for column, value in where.items():
                where_conditions.append(
                    sql.SQL("{} = {}").format(
                        sql.Identifier(column),
                        sql.Placeholder()
                    )
                )
                values.append(value)
            
            query = sql.SQL("{} WHERE {}").format(
                query,
                sql.SQL(' AND ').join(where_conditions)
            )
        
        with self.get_cursor() as cursor:
            cursor.execute(query, values)
            result = cursor.fetchone()
            return result['count'] if result else 0
    
    # ==================== СОЗДАНИЕ ТАБЛИЦ ИЗ МОДЕЛЕЙ ====================
    
    def create_table_from_sql(self, sql_string: str, table_name: Optional[str] = None) -> bool:
        """
        Создает таблицу на основе SQL-запроса из модели.
        
        Args:
            sql_string: SQL-запрос для создания таблицы
            table_name: Имя таблицы (для логирования)
        
        Returns:
            True если таблица успешно создана, False в случае ошибки
        
        Example:
            from models.users import SQL_CREATE_USERS_TABLE
            driver.create_table_from_sql(SQL_CREATE_USERS_TABLE, 'users')
        """
        try:
            with self.get_cursor(dict_cursor=False) as cursor:
                cursor.execute(sql_string)
            
            if table_name:
                print(f"✓ Таблица '{table_name}' успешно создана/обновлена")
            else:
                print("✓ Таблица успешно создана")
            
            return True
            
        except (Exception, Error) as error:
            error_table = table_name if table_name else 'неизвестная'
            print(f"❌ Ошибка создания таблицы '{error_table}': {error}")
            raise
    
    def create_table_from_model(self, model_module, sql_const_name: str = None) -> bool:
        """
        Создает таблицу на основе модели Python.
        Автоматически находит SQL-константу в модуле.
        
        Args:
            model_module: Импортированный модуль модели (например, models.users)
            sql_const_name: Имя SQL-константы (если None, ищет автоматически)
        
        Returns:
            True если таблица успешно создана
        
        Example:
            import models.users as users_model
            driver.create_table_from_model(users_model)
            
            # Или с явным указанием константы:
            driver.create_table_from_model(users_model, 'SQL_CREATE_USERS_TABLE')
        """
        # Если имя константы не указано, ищем автоматически
        if sql_const_name is None:
            # Ищем переменные вида SQL_CREATE_*_TABLE
            for attr_name in dir(model_module):
                if attr_name.startswith('SQL_CREATE_') and attr_name.endswith('_TABLE'):
                    sql_const_name = attr_name
                    break
        
        if sql_const_name is None:
            raise ValueError("SQL-константа не найдена в модуле. Укажите sql_const_name явно.")
        
        # Получаем SQL-запрос из модуля
        if not hasattr(model_module, sql_const_name):
            raise ValueError(f"Константа '{sql_const_name}' не найдена в модуле")
        
        sql_string = getattr(model_module, sql_const_name)
        
        # Извлекаем имя таблицы из SQL (для логирования)
        table_name = self._extract_table_name_from_sql(sql_string)
        
        return self.create_table_from_sql(sql_string, table_name)
    
    def create_tables_from_models(self, *model_modules) -> Dict[str, bool]:
        """
        Создает несколько таблиц из нескольких моделей.
        Соблюдает порядок создания (важно для внешних ключей).
        
        Args:
            *model_modules: Импортированные модули моделей
        
        Returns:
            Словарь {table_name: success}
        
        Example:
            import models.users as users_model
            import models.tables as tables_model
            import models.booking as booking_model
            
            driver.create_tables_from_models(
                users_model,
                tables_model,
                booking_model
            )
        """
        results = {}
        
        for model_module in model_modules:
            try:
                # Извлекаем имя модуля
                module_name = model_module.__name__.split('.')[-1]
                
                # Создаем таблицу
                success = self.create_table_from_model(model_module)
                
                # Извлекаем имя таблицы из SQL
                sql_const_name = None
                for attr_name in dir(model_module):
                    if attr_name.startswith('SQL_CREATE_') and attr_name.endswith('_TABLE'):
                        sql_const_name = attr_name
                        break
                
                if sql_const_name:
                    sql_string = getattr(model_module, sql_const_name)
                    table_name = self._extract_table_name_from_sql(sql_string)
                else:
                    table_name = module_name
                
                results[table_name] = success
                
            except Exception as e:
                module_name = model_module.__name__.split('.')[-1]
                print(f"❌ Ошибка при создании таблицы из модуля '{module_name}': {e}")
                results[module_name] = False
        
        return results
    
    @staticmethod
    def _extract_table_name_from_sql(sql_string: str) -> Optional[str]:
        """
        Извлекает имя таблицы из SQL-запроса CREATE TABLE.
        
        Args:
            sql_string: SQL-запрос
        
        Returns:
            Имя таблицы или None
        """
        import re
        
        # Ищем паттерн "CREATE TABLE IF NOT EXISTS table_name" или "CREATE TABLE table_name"
        pattern = r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)'
        match = re.search(pattern, sql_string, re.IGNORECASE)
        
        if match:
            return match.group(1)
        
        return None
    
    def __enter__(self):
        """Context manager: вход"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager: выход"""
        self.disconnect()
    
    def __del__(self):
        """Деструктор: закрываем соединение при удалении объекта"""
        self.disconnect()