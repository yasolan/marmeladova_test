# -*- coding: utf-8 -*-
"""Графическое приложение «Калькулятор кредитования».

Позволяет рассчитать аннуитетные и дифференцированные платежи по кредиту,
общую сумму выплат и переплату, а также посмотреть график платежей.
"""

import tkinter as tk
from tkinter import ttk, messagebox


def format_money(value):
    """Форматирует денежную сумму: разделяет тысячи пробелом, 2 знака после запятой."""
    s = f"{value:,.2f}".replace(",", " ").replace(".", ",")
    return s + " руб."


class CreditCalculatorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Калькулятор кредитования")
        self.geometry("760x560")
        self.resizable(False, False)

        self._build_input_frame()
        self._build_result_frame()

    # ---------- интерфейс ----------

    def _build_input_frame(self):
        input_frame = ttk.LabelFrame(self, text="Параметры кредита", padding=10)
        input_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(input_frame, text="Сумма кредита, руб.:").grid(row=0, column=0, sticky="w", pady=4)
        self.amount_entry = ttk.Entry(input_frame, width=18)
        self.amount_entry.grid(row=0, column=1, padx=(5, 20), pady=4)
        self.amount_entry.insert(0, "1000000")

        ttk.Label(input_frame, text="Годовая ставка, %:").grid(row=1, column=0, sticky="w", pady=4)
        self.rate_entry = ttk.Entry(input_frame, width=18)
        self.rate_entry.grid(row=1, column=1, padx=(5, 20), pady=4)
        self.rate_entry.insert(0, "12")

        ttk.Label(input_frame, text="Срок кредита:").grid(row=2, column=0, sticky="w", pady=4)
        self.term_entry = ttk.Entry(input_frame, width=18)
        self.term_entry.grid(row=2, column=1, padx=(5, 20), pady=4)
        self.term_entry.insert(0, "12")

        self.term_unit_var = tk.StringVar(value="месяцев")
        term_unit_box = ttk.Combobox(
            input_frame, textvariable=self.term_unit_var, width=15,
            values=("месяцев", "лет"), state="readonly",
        )
        term_unit_box.grid(row=2, column=2, sticky="w", pady=4)

        ttk.Label(input_frame, text="Тип платежей:").grid(row=3, column=0, sticky="w", pady=4)
        self.payment_type_var = tk.StringVar(value="Аннуитетный")
        payment_type_box = ttk.Combobox(
            input_frame, textvariable=self.payment_type_var, width=15,
            values=("Аннуитетный", "Дифференцированный"), state="readonly",
        )
        payment_type_box.grid(row=3, column=1, padx=(5, 20), pady=4, sticky="w")

        calc_button = ttk.Button(input_frame, text="Рассчитать", command=self.calculate)
        calc_button.grid(row=4, column=0, columnspan=3, pady=(10, 0))

        for col in (1, 2):
            input_frame.columnconfigure(col, weight=1)

    def _build_result_frame(self):
        result_frame = ttk.LabelFrame(self, text="Результаты расчёта", padding=10)
        result_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.result_text = tk.StringVar()
        ttk.Label(result_frame, textvariable=self.result_text, font=("Segoe UI", 10)).pack(
            anchor="w", pady=(0, 8)
        )

        columns = ("num", "payment", "interest", "debt", "balance")
        headers = ("№", "Платёж", "Проценты", "Погашение долга", "Остаток долга")
        widths = (50, 110, 110, 130, 130)
        self.schedule = ttk.Treeview(result_frame, columns=columns, show="headings", height=12)
        for col, header, width in zip(columns, headers, widths):
            self.schedule.heading(col, text=header)
            self.schedule.column(col, width=width, anchor="center")
        scrollbar = ttk.Scrollbar(result_frame, orient="vertical", command=self.schedule.yview)
        self.schedule.configure(yscrollcommand=scrollbar.set)
        self.schedule.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    # ---------- расчёты ----------

    def _read_inputs(self):
        """Считывает и проверяет входные данные. Возвращает (сумма, мес. ставка, срок в месяцах)."""
        try:
            amount = float(self.amount_entry.get().replace(",", ".").replace(" ", ""))
            rate = float(self.rate_entry.get().replace(",", ".").replace(" ", ""))
            term = int(self.term_entry.get())
        except ValueError:
            messagebox.showerror("Ошибка", "Введите корректные числовые значения.")
            return None

        if amount <= 0:
            messagebox.showerror("Ошибка", "Сумма кредита должна быть больше нуля.")
            return None
        if rate < 0:
            messagebox.showerror("Ошибка", "Ставка не может быть отрицательной.")
            return None
        if term <= 0:
            messagebox.showerror("Ошибка", "Срок кредита должен быть больше нуля.")
            return None
        if self.term_unit_var.get() == "лет":
            term *= 12

        monthly_rate = rate / 100 / 12
        return amount, monthly_rate, term

    def _annuity_payment(self, amount, monthly_rate, term):
        """Ежемесячный аннуитетный платёж."""
        if monthly_rate == 0:
            return amount / term
        k = monthly_rate * (1 + monthly_rate) ** term
        return amount * k / ((1 + monthly_rate) ** term - 1)

    def _build_schedule(self, amount, monthly_rate, term, payment_type):
        """Формирует график платежей и итоговые суммы."""
        rows = []
        total_interest = 0.0
        balance = amount

        if payment_type == "Аннуитетный":
            payment = self._annuity_payment(amount, monthly_rate, term)
            for month in range(1, term + 1):
                interest = balance * monthly_rate
                debt = payment - interest
                if month == term:  # последний платёж закрывает кредит точно
                    debt = balance
                    payment_month = balance + interest
                else:
                    payment_month = payment
                balance -= debt
                total_interest += interest
                rows.append((month, payment_month, interest, debt, max(balance, 0.0)))
            total_paid = amount + total_interest
        else:  # Дифференцированный
            debt_part = amount / term
            for month in range(1, term + 1):
                interest = balance * monthly_rate
                payment_month = debt_part + interest
                balance -= debt_part
                total_interest += interest
                rows.append((month, payment_month, interest, debt_part, max(balance, 0.0)))
            total_paid = amount + total_interest

        return rows, total_interest, total_paid

    def calculate(self):
        data = self._read_inputs()
        if data is None:
            return
        amount, monthly_rate, term = data

        rows, total_interest, total_paid = self._build_schedule(
            amount, monthly_rate, term, self.payment_type_var.get()
        )

        # обновляем сводку
        first_payment = rows[0][1]
        last_payment = rows[-1][1]
        summary = (
            f"Сумма кредита: {format_money(amount)}\n"
            f"Срок: {term} мес.\n"
            f"Тип платежей: {self.payment_type_var.get()}\n"
            f"Первый платёж: {format_money(first_payment)}   "
            f"Последний платёж: {format_money(last_payment)}\n"
            f"Переплата (проценты): {format_money(total_interest)}\n"
            f"Общая сумма выплат: {format_money(total_paid)}"
        )
        self.result_text.set(summary)

        # обновляем график платежей
        for item in self.schedule.get_children():
            self.schedule.delete(item)
        for row in rows:
            num, payment, interest, debt, balance = row
            self.schedule.insert("", "end", values=(
                num,
                f"{payment:,.2f}".replace(",", " "),
                f"{interest:,.2f}".replace(",", " "),
                f"{debt:,.2f}".replace(",", " "),
                f"{balance:,.2f}".replace(",", " "),
            ))


if __name__ == "__main__":
    app = CreditCalculatorApp()
    app.mainloop()
