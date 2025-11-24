"""
Графический интерфейс для системы бронирования ресторана
"""
import sys
import io

# Исправление кодировки для Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from datetime import datetime, timedelta
from backend import *


class RestaurantBookingGUI:
    """Главное окно приложения"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Система Бронирования")
        self.root.geometry("1200x700")
        
        # Создаем notebook (вкладки)
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Создаем вкладки
        self.create_users_tab()
        self.create_tables_tab()
        self.create_bookings_tab()
        self.create_auth_tab()
        
        # Переменная для хранения текущего пользователя
        self.current_user = None
        
    def create_users_tab(self):
        """Вкладка управления пользователями"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="👤 Пользователи")
        
        # Разделяем на левую и правую части
        left_frame = ttk.Frame(frame)
        left_frame.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        
        right_frame = ttk.Frame(frame)
        right_frame.pack(side='right', fill='both', expand=True, padx=5, pady=5)
        
        # === ЛЕВАЯ ЧАСТЬ: Форма создания ===
        ttk.Label(left_frame, text="Создание пользователя", font=('Arial', 12, 'bold')).pack(pady=5)
        
        form_frame = ttk.LabelFrame(left_frame, text="Данные пользователя", padding=10)
        form_frame.pack(fill='x', padx=5, pady=5)
        
        # Поля формы
        ttk.Label(form_frame, text="Email:").grid(row=0, column=0, sticky='w', pady=2)
        self.user_email = ttk.Entry(form_frame, width=30)
        self.user_email.grid(row=0, column=1, pady=2)
        
        ttk.Label(form_frame, text="Пароль:").grid(row=1, column=0, sticky='w', pady=2)
        self.user_password = ttk.Entry(form_frame, width=30, show='*')
        self.user_password.grid(row=1, column=1, pady=2)
        
        ttk.Label(form_frame, text="Имя:").grid(row=2, column=0, sticky='w', pady=2)
        self.user_first_name = ttk.Entry(form_frame, width=30)
        self.user_first_name.grid(row=2, column=1, pady=2)
        
        ttk.Label(form_frame, text="Фамилия:").grid(row=3, column=0, sticky='w', pady=2)
        self.user_last_name = ttk.Entry(form_frame, width=30)
        self.user_last_name.grid(row=3, column=1, pady=2)
        
        ttk.Label(form_frame, text="Телефон:").grid(row=4, column=0, sticky='w', pady=2)
        self.user_phone = ttk.Entry(form_frame, width=30)
        self.user_phone.grid(row=4, column=1, pady=2)
        
        ttk.Label(form_frame, text="Роль:").grid(row=5, column=0, sticky='w', pady=2)
        self.user_role = ttk.Combobox(form_frame, width=28, values=['user', 'manager', 'admin'])
        self.user_role.set('user')
        self.user_role.grid(row=5, column=1, pady=2)
        
        ttk.Label(form_frame, text="Статус:").grid(row=6, column=0, sticky='w', pady=2)
        self.user_status = ttk.Combobox(form_frame, width=28, values=['active', 'inactive', 'pending', 'blocked'])
        self.user_status.set('active')
        self.user_status.grid(row=6, column=1, pady=2)
        
        # Кнопки действий
        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill='x', padx=5, pady=10)
        
        ttk.Button(btn_frame, text="Создать пользователя", command=self.create_user_action).pack(fill='x', pady=2)
        ttk.Button(btn_frame, text="Обновить выбранного", command=self.update_user_action).pack(fill='x', pady=2)
        ttk.Button(btn_frame, text="Удалить выбранного", command=self.delete_user_action).pack(fill='x', pady=2)
        ttk.Button(btn_frame, text="Очистить форму", command=self.clear_user_form).pack(fill='x', pady=2)
        
        # === ПРАВАЯ ЧАСТЬ: Список пользователей ===
        ttk.Label(right_frame, text="Список пользователей", font=('Arial', 12, 'bold')).pack(pady=5)
        
        # Фильтры
        filter_frame = ttk.Frame(right_frame)
        filter_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(filter_frame, text="Фильтр по статусу:").pack(side='left', padx=5)
        self.user_filter_status = ttk.Combobox(filter_frame, width=15, values=['Все', 'active', 'inactive', 'pending', 'blocked'])
        self.user_filter_status.set('Все')
        self.user_filter_status.pack(side='left', padx=5)
        
        ttk.Button(filter_frame, text="Обновить список", command=self.refresh_users_list).pack(side='left', padx=5)
        
        # Таблица пользователей
        columns = ('ID', 'Email', 'Имя', 'Фамилия', 'Телефон', 'Роль', 'Статус')
        self.users_tree = ttk.Treeview(right_frame, columns=columns, show='headings', height=20)
        
        for col in columns:
            self.users_tree.heading(col, text=col)
            self.users_tree.column(col, width=100)
        
        self.users_tree.pack(fill='both', expand=True, padx=5, pady=5)
        self.users_tree.bind('<ButtonRelease-1>', self.on_user_select)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(right_frame, orient='vertical', command=self.users_tree.yview)
        self.users_tree.configure(yscrollcommand=scrollbar.set)
        
        # Загружаем список
        self.refresh_users_list()
    
    def create_tables_tab(self):
        """Вкладка управления столами"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="🪑 Столы")
        
        # Левая и правая части
        left_frame = ttk.Frame(frame)
        left_frame.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        
        right_frame = ttk.Frame(frame)
        right_frame.pack(side='right', fill='both', expand=True, padx=5, pady=5)
        
        # === ЛЕВАЯ ЧАСТЬ: Форма ===
        ttk.Label(left_frame, text="Управление столами", font=('Arial', 12, 'bold')).pack(pady=5)
        
        form_frame = ttk.LabelFrame(left_frame, text="Данные стола", padding=10)
        form_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(form_frame, text="Номер стола:").grid(row=0, column=0, sticky='w', pady=2)
        self.table_number = ttk.Entry(form_frame, width=30)
        self.table_number.grid(row=0, column=1, pady=2)
        
        ttk.Label(form_frame, text="Вместимость:").grid(row=1, column=0, sticky='w', pady=2)
        self.table_capacity = ttk.Spinbox(form_frame, from_=1, to=50, width=28)
        self.table_capacity.set(4)
        self.table_capacity.grid(row=1, column=1, pady=2)
        
        ttk.Label(form_frame, text="Расположение:").grid(row=2, column=0, sticky='w', pady=2)
        self.table_location = ttk.Combobox(form_frame, width=28, 
                                          values=['main_hall', 'terrace', 'vip_room', 'bar_area', 'window', 'private_room'])
        self.table_location.set('main_hall')
        self.table_location.grid(row=2, column=1, pady=2)
        
        ttk.Label(form_frame, text="Форма:").grid(row=3, column=0, sticky='w', pady=2)
        self.table_shape = ttk.Combobox(form_frame, width=28, values=['round', 'square', 'rectangular', 'oval'])
        self.table_shape.set('rectangular')
        self.table_shape.grid(row=3, column=1, pady=2)
        
        ttk.Label(form_frame, text="Статус:").grid(row=4, column=0, sticky='w', pady=2)
        self.table_status = ttk.Combobox(form_frame, width=28, 
                                        values=['available', 'reserved', 'occupied', 'maintenance', 'disabled'])
        self.table_status.set('available')
        self.table_status.grid(row=4, column=1, pady=2)
        
        ttk.Label(form_frame, text="Описание:").grid(row=5, column=0, sticky='w', pady=2)
        self.table_description = ttk.Entry(form_frame, width=30)
        self.table_description.grid(row=5, column=1, pady=2)
        
        ttk.Label(form_frame, text="Множитель цены:").grid(row=6, column=0, sticky='w', pady=2)
        self.table_price_multiplier = ttk.Spinbox(form_frame, from_=0.1, to=10.0, increment=0.1, width=28)
        self.table_price_multiplier.set(1.0)
        self.table_price_multiplier.grid(row=6, column=1, pady=2)
        
        self.table_is_smoking = tk.BooleanVar()
        ttk.Checkbutton(form_frame, text="Разрешено курение", variable=self.table_is_smoking).grid(row=7, columnspan=2, pady=2)
        
        self.table_has_highchair = tk.BooleanVar()
        ttk.Checkbutton(form_frame, text="Есть детский стульчик", variable=self.table_has_highchair).grid(row=8, columnspan=2, pady=2)
        
        # Кнопки
        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill='x', padx=5, pady=10)
        
        ttk.Button(btn_frame, text="Создать стол", command=self.create_table_action).pack(fill='x', pady=2)
        ttk.Button(btn_frame, text="Обновить выбранный", command=self.update_table_action).pack(fill='x', pady=2)
        ttk.Button(btn_frame, text="Удалить выбранный", command=self.delete_table_action).pack(fill='x', pady=2)
        ttk.Button(btn_frame, text="Очистить форму", command=self.clear_table_form).pack(fill='x', pady=2)
        
        # === ПРАВАЯ ЧАСТЬ: Список столов ===
        ttk.Label(right_frame, text="Список столов", font=('Arial', 12, 'bold')).pack(pady=5)
        
        # Фильтры
        filter_frame = ttk.Frame(right_frame)
        filter_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(filter_frame, text="Фильтр:").pack(side='left', padx=5)
        self.table_filter_status = ttk.Combobox(filter_frame, width=15, 
                                               values=['Все', 'available', 'reserved', 'occupied', 'maintenance', 'disabled'])
        self.table_filter_status.set('Все')
        self.table_filter_status.pack(side='left', padx=5)
        
        ttk.Button(filter_frame, text="Обновить список", command=self.refresh_tables_list).pack(side='left', padx=5)
        
        # Таблица
        columns = ('ID', 'Номер', 'Вместимость', 'Расположение', 'Форма', 'Статус')
        self.tables_tree = ttk.Treeview(right_frame, columns=columns, show='headings', height=20)
        
        for col in columns:
            self.tables_tree.heading(col, text=col)
            self.tables_tree.column(col, width=100)
        
        self.tables_tree.pack(fill='both', expand=True, padx=5, pady=5)
        self.tables_tree.bind('<ButtonRelease-1>', self.on_table_select)
        
        self.refresh_tables_list()
    
    def create_bookings_tab(self):
        """Вкладка управления бронированиями"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="📅 Бронирования")
        
        left_frame = ttk.Frame(frame)
        left_frame.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        
        right_frame = ttk.Frame(frame)
        right_frame.pack(side='right', fill='both', expand=True, padx=5, pady=5)
        
        # === ЛЕВАЯ ЧАСТЬ: Форма ===
        ttk.Label(left_frame, text="Создание бронирования", font=('Arial', 12, 'bold')).pack(pady=5)
        
        form_frame = ttk.LabelFrame(left_frame, text="Данные бронирования", padding=10)
        form_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(form_frame, text="ID пользователя:").grid(row=0, column=0, sticky='w', pady=2)
        self.booking_user_id = ttk.Entry(form_frame, width=30)
        self.booking_user_id.grid(row=0, column=1, pady=2)
        
        ttk.Label(form_frame, text="ID стола:").grid(row=1, column=0, sticky='w', pady=2)
        self.booking_table_id = ttk.Entry(form_frame, width=30)
        self.booking_table_id.grid(row=1, column=1, pady=2)
        
        ttk.Label(form_frame, text="Дата (дней вперед):").grid(row=2, column=0, sticky='w', pady=2)
        self.booking_days_ahead = ttk.Spinbox(form_frame, from_=0, to=180, width=28)
        self.booking_days_ahead.set(1)
        self.booking_days_ahead.grid(row=2, column=1, pady=2)
        
        ttk.Label(form_frame, text="Время (час):").grid(row=3, column=0, sticky='w', pady=2)
        self.booking_hour = ttk.Spinbox(form_frame, from_=0, to=23, width=28)
        self.booking_hour.set(19)
        self.booking_hour.grid(row=3, column=1, pady=2)
        
        ttk.Label(form_frame, text="Количество гостей:").grid(row=4, column=0, sticky='w', pady=2)
        self.booking_guests = ttk.Spinbox(form_frame, from_=1, to=50, width=28)
        self.booking_guests.set(4)
        self.booking_guests.grid(row=4, column=1, pady=2)
        
        ttk.Label(form_frame, text="Продолжительность (мин):").grid(row=5, column=0, sticky='w', pady=2)
        self.booking_duration = ttk.Spinbox(form_frame, from_=30, to=480, increment=30, width=28)
        self.booking_duration.set(120)
        self.booking_duration.grid(row=5, column=1, pady=2)
        
        ttk.Label(form_frame, text="Особые пожелания:").grid(row=6, column=0, sticky='w', pady=2)
        self.booking_special = ttk.Entry(form_frame, width=30)
        self.booking_special.grid(row=6, column=1, pady=2)
        
        ttk.Label(form_frame, text="Депозит:").grid(row=7, column=0, sticky='w', pady=2)
        self.booking_deposit = ttk.Entry(form_frame, width=30)
        self.booking_deposit.insert(0, "0")
        self.booking_deposit.grid(row=7, column=1, pady=2)
        
        # Кнопки
        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill='x', padx=5, pady=10)
        
        ttk.Button(btn_frame, text="Создать бронирование", command=self.create_booking_action).pack(fill='x', pady=2)
        ttk.Button(btn_frame, text="Подтвердить выбранное", command=self.confirm_booking_action).pack(fill='x', pady=2)
        ttk.Button(btn_frame, text="Отменить выбранное", command=self.cancel_booking_action).pack(fill='x', pady=2)
        ttk.Button(btn_frame, text="Удалить выбранное", command=self.delete_booking_action).pack(fill='x', pady=2)
        ttk.Button(btn_frame, text="Очистить форму", command=self.clear_booking_form).pack(fill='x', pady=2)
        
        # Поиск доступных столов
        search_frame = ttk.LabelFrame(left_frame, text="Поиск доступных столов", padding=10)
        search_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(search_frame, text="Гостей:").pack(side='left', padx=5)
        self.search_guests = ttk.Spinbox(search_frame, from_=1, to=50, width=10)
        self.search_guests.set(4)
        self.search_guests.pack(side='left', padx=5)
        
        ttk.Button(search_frame, text="Найти столы", command=self.search_available_tables).pack(side='left', padx=5)
        
        # === ПРАВАЯ ЧАСТЬ: Список бронирований ===
        ttk.Label(right_frame, text="Список бронирований", font=('Arial', 12, 'bold')).pack(pady=5)
        
        # Фильтры
        filter_frame = ttk.Frame(right_frame)
        filter_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(filter_frame, text="Фильтр:").pack(side='left', padx=5)
        self.booking_filter_status = ttk.Combobox(filter_frame, width=15,
                                                 values=['Все', 'pending', 'confirmed', 'arrived', 'seated', 'completed', 'cancelled'])
        self.booking_filter_status.set('Все')
        self.booking_filter_status.pack(side='left', padx=5)
        
        ttk.Button(filter_frame, text="Обновить список", command=self.refresh_bookings_list).pack(side='left', padx=5)
        ttk.Button(filter_frame, text="Предстоящие", command=self.show_upcoming_bookings).pack(side='left', padx=5)
        
        # Таблица
        columns = ('ID', 'User ID', 'Table ID', 'Дата', 'Гостей', 'Статус', 'Код')
        self.bookings_tree = ttk.Treeview(right_frame, columns=columns, show='headings', height=20)
        
        for col in columns:
            self.bookings_tree.heading(col, text=col)
            self.bookings_tree.column(col, width=100)
        
        self.bookings_tree.pack(fill='both', expand=True, padx=5, pady=5)
        self.bookings_tree.bind('<ButtonRelease-1>', self.on_booking_select)
        
        self.refresh_bookings_list()
    
    def create_auth_tab(self):
        """Вкладка аутентификации"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="🔐 Вход")
        
        # Центрируем форму
        center_frame = ttk.Frame(frame)
        center_frame.place(relx=0.5, rely=0.5, anchor='center')
        
        ttk.Label(center_frame, text="Аутентификация", font=('Arial', 16, 'bold')).pack(pady=20)
        
        # Форма входа
        login_frame = ttk.LabelFrame(center_frame, text="Вход в систему", padding=20)
        login_frame.pack(padx=20, pady=20)
        
        ttk.Label(login_frame, text="Email:").grid(row=0, column=0, sticky='w', pady=5)
        self.auth_email = ttk.Entry(login_frame, width=30)
        self.auth_email.grid(row=0, column=1, pady=5)
        
        ttk.Label(login_frame, text="Пароль:").grid(row=1, column=0, sticky='w', pady=5)
        self.auth_password = ttk.Entry(login_frame, width=30, show='*')
        self.auth_password.grid(row=1, column=1, pady=5)
        
        ttk.Button(login_frame, text="Войти", command=self.login_action).grid(row=2, columnspan=2, pady=10)
        
        # Информация о текущем пользователе
        self.auth_info = ttk.Label(center_frame, text="Не авторизован", font=('Arial', 12))
        self.auth_info.pack(pady=10)
        
        ttk.Button(center_frame, text="Выйти", command=self.logout_action).pack(pady=5)
    
    # ================ ДЕЙСТВИЯ ДЛЯ ПОЛЬЗОВАТЕЛЕЙ ================
    
    def create_user_action(self):
        try:
            user = create_user(
                email=self.user_email.get(),
                password=self.user_password.get(),
                first_name=self.user_first_name.get(),
                last_name=self.user_last_name.get(),
                phone=self.user_phone.get() or None,
                role=self.user_role.get(),
                status=self.user_status.get()
            )
            if user:
                messagebox.showinfo("Успех", f"Пользователь {user['email']} создан!")
                self.refresh_users_list()
                self.clear_user_form()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
    
    def update_user_action(self):
        selected = self.users_tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите пользователя")
            return
        
        user_id = self.users_tree.item(selected[0])['values'][0]
        
        try:
            updated = update_user(
                user_id=user_id,
                email=self.user_email.get() or None,
                first_name=self.user_first_name.get() or None,
                last_name=self.user_last_name.get() or None,
                phone=self.user_phone.get() or None,
                role=self.user_role.get() or None,
                status=self.user_status.get() or None
            )
            if updated:
                messagebox.showinfo("Успех", "Пользователь обновлен!")
                self.refresh_users_list()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
    
    def delete_user_action(self):
        selected = self.users_tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите пользователя")
            return
        
        user_id = self.users_tree.item(selected[0])['values'][0]
        
        if messagebox.askyesno("Подтверждение", "Удалить пользователя? Это удалит все его бронирования!"):
            if delete_user(user_id):
                messagebox.showinfo("Успех", "Пользователь удален!")
                self.refresh_users_list()
                self.clear_user_form()
    
    def refresh_users_list(self):
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)
        
        filter_status = self.user_filter_status.get()
        status = None if filter_status == 'Все' else filter_status
        
        users = list_users(status=status)
        for user in users:
            self.users_tree.insert('', 'end', values=(
                user['user_id'],
                user['email'],
                user['first_name'],
                user['last_name'],
                user.get('phone', ''),
                user['role'],
                user['status']
            ))
    
    def on_user_select(self, event):
        selected = self.users_tree.selection()
        if selected:
            values = self.users_tree.item(selected[0])['values']
            user_id = values[0]
            user = get_user(user_id=user_id)
            
            if user:
                self.user_email.delete(0, 'end')
                self.user_email.insert(0, user['email'])
                
                self.user_first_name.delete(0, 'end')
                self.user_first_name.insert(0, user['first_name'])
                
                self.user_last_name.delete(0, 'end')
                self.user_last_name.insert(0, user['last_name'])
                
                self.user_phone.delete(0, 'end')
                self.user_phone.insert(0, user.get('phone', ''))
                
                self.user_role.set(user['role'])
                self.user_status.set(user['status'])
    
    def clear_user_form(self):
        self.user_email.delete(0, 'end')
        self.user_password.delete(0, 'end')
        self.user_first_name.delete(0, 'end')
        self.user_last_name.delete(0, 'end')
        self.user_phone.delete(0, 'end')
        self.user_role.set('user')
        self.user_status.set('active')
    
    # ================ ДЕЙСТВИЯ ДЛЯ СТОЛОВ ================
    
    def create_table_action(self):
        try:
            table = create_table_entry(
                table_number=self.table_number.get(),
                capacity=int(self.table_capacity.get()),
                location=self.table_location.get(),
                shape=self.table_shape.get(),
                status=self.table_status.get(),
                description=self.table_description.get() or None,
                price_multiplier=float(self.table_price_multiplier.get()),
                is_smoking=self.table_is_smoking.get(),
                has_highchair=self.table_has_highchair.get()
            )
            if table:
                messagebox.showinfo("Успех", f"Стол {table['table_number']} создан!")
                self.refresh_tables_list()
                self.clear_table_form()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
    
    def update_table_action(self):
        selected = self.tables_tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите стол")
            return
        
        table_id = self.tables_tree.item(selected[0])['values'][0]
        
        try:
            updated = update_table_entry(
                table_id=table_id,
                table_number=self.table_number.get() or None,
                capacity=int(self.table_capacity.get()),
                location=self.table_location.get() or None,
                shape=self.table_shape.get() or None,
                status=self.table_status.get() or None,
                description=self.table_description.get() or None,
                price_multiplier=float(self.table_price_multiplier.get()),
                is_smoking=self.table_is_smoking.get(),
                has_highchair=self.table_has_highchair.get()
            )
            if updated:
                messagebox.showinfo("Успех", "Стол обновлен!")
                self.refresh_tables_list()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
    
    def delete_table_action(self):
        selected = self.tables_tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите стол")
            return
        
        table_id = self.tables_tree.item(selected[0])['values'][0]
        
        if messagebox.askyesno("Подтверждение", "Удалить стол?"):
            if delete_table_entry(table_id):
                messagebox.showinfo("Успех", "Стол удален!")
                self.refresh_tables_list()
                self.clear_table_form()
    
    def refresh_tables_list(self):
        for item in self.tables_tree.get_children():
            self.tables_tree.delete(item)
        
        filter_status = self.table_filter_status.get()
        status = None if filter_status == 'Все' else filter_status
        
        tables = list_tables_entries(status=status)
        for table in tables:
            self.tables_tree.insert('', 'end', values=(
                table['table_id'],
                table['table_number'],
                table['capacity'],
                table['location'],
                table['shape'],
                table['status']
            ))
    
    def on_table_select(self, event):
        selected = self.tables_tree.selection()
        if selected:
            values = self.tables_tree.item(selected[0])['values']
            table_id = values[0]
            table = get_table_entry(table_id=table_id)
            
            if table:
                self.table_number.delete(0, 'end')
                self.table_number.insert(0, table['table_number'])
                
                self.table_capacity.delete(0, 'end')
                self.table_capacity.insert(0, table['capacity'])
                
                self.table_location.set(table['location'])
                self.table_shape.set(table['shape'])
                self.table_status.set(table['status'])
                
                self.table_description.delete(0, 'end')
                self.table_description.insert(0, table.get('description', ''))
                
                self.table_price_multiplier.delete(0, 'end')
                self.table_price_multiplier.insert(0, table.get('price_multiplier', 1.0))
                
                self.table_is_smoking.set(table.get('is_smoking', False))
                self.table_has_highchair.set(table.get('has_highchair', False))
    
    def clear_table_form(self):
        self.table_number.delete(0, 'end')
        self.table_capacity.delete(0, 'end')
        self.table_capacity.insert(0, '4')
        self.table_location.set('main_hall')
        self.table_shape.set('rectangular')
        self.table_status.set('available')
        self.table_description.delete(0, 'end')
        self.table_price_multiplier.delete(0, 'end')
        self.table_price_multiplier.insert(0, '1.0')
        self.table_is_smoking.set(False)
        self.table_has_highchair.set(False)
    
    # ================ ДЕЙСТВИЯ ДЛЯ БРОНИРОВАНИЙ ================
    
    def create_booking_action(self):
        try:
            days = int(self.booking_days_ahead.get())
            hour = int(self.booking_hour.get())
            booking_date = datetime.now() + timedelta(days=days, hours=hour)
            
            booking = create_booking(
                user_id=int(self.booking_user_id.get()),
                table_id=int(self.booking_table_id.get()),
                booking_date=booking_date,
                guests_count=int(self.booking_guests.get()),
                duration_minutes=int(self.booking_duration.get()),
                special_requests=self.booking_special.get() or None,
                deposit_amount=float(self.booking_deposit.get())
            )
            if booking:
                messagebox.showinfo("Успех", f"Бронирование #{booking['booking_id']} создано!")
                self.refresh_bookings_list()
                self.clear_booking_form()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
    
    def confirm_booking_action(self):
        selected = self.bookings_tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите бронирование")
            return
        
        booking_id = self.bookings_tree.item(selected[0])['values'][0]
        
        confirmed = confirm_booking(booking_id)
        if confirmed:
            messagebox.showinfo("Успех", f"Бронирование подтверждено! Код: {confirmed['confirmation_code']}")
            self.refresh_bookings_list()
    
    def cancel_booking_action(self):
        selected = self.bookings_tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите бронирование")
            return
        
        booking_id = self.bookings_tree.item(selected[0])['values'][0]
        
        if messagebox.askyesno("Подтверждение", "Отменить бронирование?"):
            cancelled = cancel_booking(booking_id, "Отменено через GUI")
            if cancelled:
                messagebox.showinfo("Успех", "Бронирование отменено!")
                self.refresh_bookings_list()
    
    def delete_booking_action(self):
        selected = self.bookings_tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите бронирование")
            return
        
        booking_id = self.bookings_tree.item(selected[0])['values'][0]
        
        if messagebox.askyesno("Подтверждение", "Удалить бронирование?"):
            if delete_booking(booking_id):
                messagebox.showinfo("Успех", "Бронирование удалено!")
                self.refresh_bookings_list()
    
    def refresh_bookings_list(self):
        for item in self.bookings_tree.get_children():
            self.bookings_tree.delete(item)
        
        filter_status = self.booking_filter_status.get()
        status = None if filter_status == 'Все' else filter_status
        
        bookings = list_bookings(status=status)
        for booking in bookings:
            self.bookings_tree.insert('', 'end', values=(
                booking['booking_id'],
                booking['user_id'],
                booking['table_id'],
                str(booking['booking_date'])[:16],
                booking['guests_count'],
                booking['status'],
                booking.get('confirmation_code', '')
            ))
    
    def on_booking_select(self, event):
        selected = self.bookings_tree.selection()
        if selected:
            values = self.bookings_tree.item(selected[0])['values']
            self.booking_user_id.delete(0, 'end')
            self.booking_user_id.insert(0, values[1])
            
            self.booking_table_id.delete(0, 'end')
            self.booking_table_id.insert(0, values[2])
            
            booking_id = values[0]
            booking = get_booking(booking_id)
            if booking:
                self.booking_guests.delete(0, 'end')
                self.booking_guests.insert(0, booking['guests_count'])
                
                self.booking_duration.delete(0, 'end')
                self.booking_duration.insert(0, booking['duration_minutes'])
    
    def clear_booking_form(self):
        self.booking_user_id.delete(0, 'end')
        self.booking_table_id.delete(0, 'end')
        self.booking_days_ahead.delete(0, 'end')
        self.booking_days_ahead.insert(0, '1')
        self.booking_hour.delete(0, 'end')
        self.booking_hour.insert(0, '19')
        self.booking_guests.delete(0, 'end')
        self.booking_guests.insert(0, '4')
        self.booking_duration.delete(0, 'end')
        self.booking_duration.insert(0, '120')
        self.booking_special.delete(0, 'end')
        self.booking_deposit.delete(0, 'end')
        self.booking_deposit.insert(0, '0')
    
    def show_upcoming_bookings(self):
        upcoming = get_upcoming_bookings(7)
        
        msg = f"Предстоящие бронирования (7 дней): {len(upcoming)}\n\n"
        for b in upcoming[:10]:  # Показываем первые 10
            msg += f"#{b['booking_id']}: {str(b['booking_date'])[:16]}, {b['guests_count']} гостей, {b['status']}\n"
        
        messagebox.showinfo("Предстоящие бронирования", msg)
    
    def search_available_tables(self):
        try:
            guests = int(self.search_guests.get())
            tables = get_available_tables(guests)
            
            if tables:
                msg = f"Найдено {len(tables)} доступных столов для {guests} гостей:\n\n"
                for t in tables:
                    msg += f"Стол {t['table_number']}: {t['capacity']} мест, {t['location']}\n"
                messagebox.showinfo("Доступные столы", msg)
            else:
                messagebox.showinfo("Поиск", "Нет доступных столов")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
    
    # ================ ДЕЙСТВИЯ АУТЕНТИФИКАЦИИ ================
    
    def login_action(self):
        email = self.auth_email.get()
        password = self.auth_password.get()
        
        user = authenticate_user(email, password)
        if user:
            self.current_user = user
            self.auth_info.config(text=f"Вошел: {user['first_name']} {user['last_name']} ({user['role']})")
            messagebox.showinfo("Успех", f"Добро пожаловать, {user['first_name']}!")
            self.auth_password.delete(0, 'end')
        else:
            messagebox.showerror("Ошибка", "Неверные данные для входа")
    
    def logout_action(self):
        self.current_user = None
        self.auth_info.config(text="Не авторизован")
        self.auth_email.delete(0, 'end')
        self.auth_password.delete(0, 'end')
        messagebox.showinfo("Выход", "Вы вышли из системы")


def main():
    root = tk.Tk()
    app = RestaurantBookingGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()

