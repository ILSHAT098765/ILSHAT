import tkinter as tk
from tkinter import ttk, messagebox
import requests
import json
import os
from datetime import datetime
from typing import Optional, Dict, List

class CurrencyConverter:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Currency Converter")
        self.root.geometry("600x500")
        self.root.resizable(False, False)
        
        # API конфигурация
        self.api_url = "https://api.exchangerate-api.com/v4/latest/"
        self.history_file = "conversion_history.json"
        
        # Загрузка истории
        self.history: List[Dict] = self.load_history()
        
        # Список популярных валют
        self.currencies = [
            "USD", "EUR", "RUB", "GBP", "JPY", 
            "CNY", "KZT", "BYN", "CHF", "CAD"
        ]
        
        self.setup_ui()
        self.update_rate_label()
    
    def setup_ui(self):
        # Заголовок
        title = tk.Label(
            self.root, 
            text="Конвертер валют", 
            font=("Arial", 16, "bold")
        )
        title.pack(pady=10)
        
        # Фрейм для ввода
        input_frame = tk.Frame(self.root)
        input_frame.pack(pady=10, padx=20, fill=tk.X)
        
        # Валюта "Из"
        tk.Label(input_frame, text="Из:", font=("Arial", 10)).grid(
            row=0, column=0, padx=5, pady=5, sticky="w"
        )
        self.from_currency = ttk.Combobox(
            input_frame, 
            values=self.currencies, 
            state="readonly", 
            width=10
        )
        self.from_currency.set("USD")
        self.from_currency.grid(row=0, column=1, padx=5, pady=5)
        
        # Валюта "В"
        tk.Label(input_frame, text="В:", font=("Arial", 10)).grid(
            row=0, column=2, padx=5, pady=5, sticky="w"
        )
        self.to_currency = ttk.Combobox(
            input_frame, 
            values=self.currencies, 
            state="readonly", 
            width=10
        )
        self.to_currency.set("RUB")
        self.to_currency.grid(row=0, column=3, padx=5, pady=5)
        
        # Поле ввода суммы
        tk.Label(input_frame, text="Сумма:", font=("Arial", 10)).grid(
            row=1, column=0, padx=5, pady=5, sticky="w"
        )
        self.amount_var = tk.StringVar()
        self.amount_entry = tk.Entry(
            input_frame, 
            textvariable=self.amount_var, 
            width=20
        )
        self.amount_entry.grid(row=1, column=1, columnspan=3, padx=5, pady=5, sticky="we")
        
        # Кнопка конвертации
        self.convert_btn = tk.Button(
            self.root,
            text="Конвертировать",
            command=self.convert,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10, "bold"),
            width=20
        )
        self.convert_btn.pack(pady=10)
        
        # Результат
        self.result_label = tk.Label(
            self.root,
            text="",
            font=("Arial", 12, "bold"),
            fg="#2196F3"
        )
        self.result_label.pack(pady=5)
        
        # Текущий курс
        self.rate_label = tk.Label(
            self.root,
            text="",
            font=("Arial", 9),
            fg="gray"
        )
        self.rate_label.pack(pady=5)
        
        # История операций
        history_frame = tk.Frame(self.root)
        history_frame.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)
        
        tk.Label(
            history_frame, 
            text="История конвертаций:", 
            font=("Arial", 10, "bold")
        ).pack(anchor="w")
        
        # Таблица истории
        columns = ("Дата", "Из", "В", "Сумма", "Результат", "Курс")
        self.history_tree = ttk.Treeview(
            history_frame, 
            columns=columns, 
            show="headings", 
            height=8
        )
        
        for col in columns:
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=90, anchor="center")
        
        scrollbar = ttk.Scrollbar(
            history_frame, 
            orient="vertical", 
            command=self.history_tree.yview
        )
        self.history_tree.configure(yscrollcommand=scrollbar.set)
        
        self.history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Кнопка очистки истории
        tk.Button(
            self.root,
            text="Очистить историю",
            command=self.clear_history,
            fg="red"
        ).pack(pady=5)
        
        # Загрузка существующей истории в таблицу
        self.refresh_history_table()
    
    def validate_amount(self, amount_str: str) -> Optional[float]:
        """Проверка корректности ввода суммы"""
        if not amount_str.strip():
            messagebox.showerror("Ошибка", "Введите сумму для конвертации")
            return None
        
        try:
            amount = float(amount_str.replace(',', '.'))
            if amount <= 0:
                messagebox.showerror(
                    "Ошибка", 
                    "Сумма должна быть положительным числом!"
                )
                return None
            return amount
        except ValueError:
            messagebox.showerror(
                "Ошибка", 
                "Сумма должна быть числом (например: 100 или 100.50)"
            )
            return None
    
    def get_exchange_rate(self, from_curr: str, to_curr: str) -> Optional[float]:
        """Получение курса валют через API"""
        try:
            response = requests.get(
                f"{self.api_url}{from_curr}",
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            if to_curr not in data["rates"]:
                messagebox.showerror(
                    "Ошибка", 
                    f"Валюта {to_curr} не найдена в API"
                )
                return None
            
            return data["rates"][to_curr]
            
        except requests.exceptions.RequestException as e:
            messagebox.showerror(
                "Ошибка сети",
                f"Не удалось получить курсы валют:\n{str(e)}\n\n"
                "Проверьте подключение к интернету."
            )
            return None
        except (KeyError, json.JSONDecodeError) as e:
            messagebox.showerror(
                "Ошибка API",
                f"Некорректный ответ от сервера:\n{str(e)}"
            )
            return None
    
    def convert(self):
        """Основная функция конвертации"""
        # Валидация
        amount = self.validate_amount(self.amount_var.get())
        if amount is None:
            return
        
        from_curr = self.from_currency.get()
        to_curr = self.to_currency.get()
        
        if from_curr == to_curr:
            messagebox.showwarning(
                "Предупреждение", 
                "Валюты 'Из' и 'В' совпадают!"
            )
            return
        
        # Получение курса
        rate = self.get_exchange_rate(from_curr, to_curr)
        if rate is None:
            return
        
        # Расчет
        result = amount * rate
        
        # Отображение результата
        self.result_label.config(
            text=f"{amount:,.2f} {from_curr} = {result:,.2f} {to_curr}"
        )
        self.rate_label.config(
            text=f"Текущий курс: 1 {from_curr} = {rate:,.4f} {to_curr}"
        )
        
        # Сохранение в историю
        self.add_to_history(from_curr, to_curr, amount, result, rate)
    
    def add_to_history(self, from_curr: str, to_curr: str, 
                      amount: float, result: float, rate: float):
        """Добавление записи в историю"""
        record = {
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "from": from_curr,
            "to": to_curr,
            "amount": round(amount, 2),
            "result": round(result, 2),
            "rate": round(rate, 4)
        }
        
        self.history.insert(0, record)  # Новые записи сверху
        self.save_history()
        self.refresh_history_table()
    
    def save_history(self):
        """Сохранение истории в JSON файл"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except IOError as e:
            messagebox.showwarning(
                "Предупреждение",
                f"Не удалось сохранить историю:\n{str(e)}"
            )
    
    def load_history(self) -> List[Dict]:
        """Загрузка истории из JSON файла"""
        if not os.path.exists(self.history_file):
            return []
        
        try:
            with open(self.history_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []
    
    def refresh_history_table(self):
        """Обновление таблицы истории"""
        # Очистка таблицы
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        
        # Заполнение данными
        for record in self.history[:50]:  # Последние 50 записей
            self.history_tree.insert("", "end", values=(
                record.get("date", ""),
                record.get("from", ""),
                record.get("to", ""),
                f"{record.get('amount', 0):,.2f}",
                f"{record.get('result', 0):,.2f}",
                f"{record.get('rate', 0):,.4f}"
            ))
    
    def clear_history(self):
        """Очистка истории"""
        if messagebox.askyesno("Подтверждение", "Очистить всю историю?"):
            self.history = []
            self.save_history()
            self.refresh_history_table()
    
    def update_rate_label(self):
        """Обновление метки с текущим курсом при смене валют"""
        self.from_currency.bind("<<ComboboxSelected>>", 
                               lambda e: self.rate_label.config(text=""))
        self.to_currency.bind("<<ComboboxSelected>>", 
                             lambda e: self.rate_label.config(text=""))


def main():
    root = tk.Tk()
    app = CurrencyConverter(root)
    root.mainloop()


if __name__ == "__main__":
    main()