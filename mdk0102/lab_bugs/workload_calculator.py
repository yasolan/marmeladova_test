# -*- coding: utf-8 -*-
"""Графическое приложение «Калькулятор учёта выплат по нагрузке работника».

Рассчитывает начисления сотруднику произвольной компании по отработанным часам:
основная ставка, переработки, ночные часы, премия, районный коэффициент,
НДФЛ и итоговая сумма к выплате. Ведёт таблицу начислений по работникам.
"""

import tkinter as tk
from tkinter import ttk, messagebox


def format_money(value):
    s = f"{value:,.2f}".replace(",", " ").replace(".", ",")
    return s + " руб."


# Параметры расчёта
STANDARD_MONTH_HOURS = 160   # норма часов в месяц
NIGHT_SURCHARGE = 0.20       # надбавка за ночные часы (20%)
OVERTIME_FACTOR_FIRST = 1.5  # первые 2 часа переработки
OVERTIME_FACTOR_REST = 2.0   # остальные часы переработки
OVERTIME_GRACE_HOURS = 2     # количество часов с первым коэффициентом
INCOME_TAX = 0.13            # НДФЛ 13%
REGIONAL_COEFFICIENT = 0.15  # районный коэффициент (15%), применяется по галочке


class WorkloadCalculatorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Калькулятор учёта выплат по нагрузке работника")
        self.geometry("820x600")
        self.resizable(False, False)

        self._build_input_frame()
        self._build_result_frame()

    # ---------- интерфейс ----------

    def _build_input_frame(self):
        input_frame = ttk.LabelFrame(self, text="Данные работника и нагрузка", padding=10)
        input_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(input_frame, text="ФИО работника:").grid(row=0, column=0, sticky="w", pady=3)
        self.name_entry = ttk.Entry(input_frame, width=24)
        self.name_entry.grid(row=0, column=1, padx=(5, 25), pady=3)
        self.name_entry.insert(0, "Иванов И. И.")

        ttk.Label(input_frame, text="Часовая ставка, руб.:").grid(row=1, column=0, sticky="w", pady=3)
        self.rate_entry = ttk.Entry(input_frame, width=24)
        self.rate_entry.grid(row=1, column=1, padx=(5, 25), pady=3)
        self.rate_entry.insert(0, "500")

        ttk.Label(input_frame, text="Отработано часов всего:").grid(row=2, column=0, sticky="w", pady=3)
        self.hours_entry = ttk.Entry(input_frame, width=24)
        self.hours_entry.grid(row=2, column=1, padx=(5, 25), pady=3)
        self.hours_entry.insert(0, "170")

        ttk.Label(input_frame, text="из них ночные часы:").grid(row=3, column=0, sticky="w", pady=3)
        self.night_entry = ttk.Entry(input_frame, width=24)
        self.night_entry.grid(row=3, column=1, padx=(5, 25), pady=3)
        self.night_entry.insert(0, "10")

        ttk.Label(input_frame, text="Премия, руб.:").grid(row=0, column=2, sticky="w", pady=3)
        self.bonus_entry = ttk.Entry(input_frame, width=20)
        self.bonus_entry.grid(row=0, column=3, padx=(5, 5), pady=3)
        self.bonus_entry.insert(0, "5000")

        ttk.Label(input_frame, text="Норма часов в месяц:").grid(row=1, column=2, sticky="w", pady=3)
        self.norm_entry = ttk.Entry(input_frame, width=20)
        self.norm_entry.grid(row=1, column=3, padx=(5, 5), pady=3)
        self.norm_entry.insert(0, str(STANDARD_MONTH_HOURS))

        self.region_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            input_frame, text=f"Районный коэффициент {REGIONAL_COEFFICIENT:.0%}",
            variable=self.region_var,
        ).grid(row=2, column=2, columnspan=2, sticky="w", pady=3)

        self.tax_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            input_frame, text=f"Удерживать НДФЛ {INCOME_TAX:.0%}", variable=self.tax_var,
        ).grid(row=3, column=2, columnspan=2, sticky="w", pady=3)

        calc_button = ttk.Button(input_frame, text="Рассчитать", command=self.calculate)
        calc_button.grid(row=4, column=0, columnspan=4, pady=(10, 0))

    def _build_result_frame(self):
        result_frame = ttk.LabelFrame(self, text="Расчёт начислений", padding=10)
        result_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.result_text = tk.StringVar(value="Введите данные и нажмите «Рассчитать».")
        ttk.Label(result_frame, textvariable=self.result_text, font=("Segoe UI", 10)).pack(
            anchor="w", pady=(0, 8)
        )

        add_button = ttk.Button(result_frame, text="Добавить в ведомость", command=self.add_to_ledger)
        add_button.pack(anchor="w", pady=(0, 8))

        columns = ("name", "hours", "overtime", "gross", "tax", "net")
        headers = ("ФИО", "Часы (из них ночные)", "Переработка, ч",
                   "Начислено (гросс)", "НДФЛ", "К выплате")
        widths = (180, 140, 110, 130, 100, 120)
        self.ledger = ttk.Treeview(result_frame, columns=columns, show="headings", height=10)
        for col, header, width in zip(columns, headers, widths):
            self.ledger.heading(col, text=header)
            self.ledger.column(col, width=width, anchor="center")
        scrollbar = ttk.Scrollbar(result_frame, orient="vertical", command=self.ledger.yview)
        self.ledger.configure(yscrollcommand=scrollbar.set)
        self.ledger.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        totals_frame = ttk.Frame(result_frame)
        totals_frame.pack(fill="x", pady=(8, 0))
        self.totals_text = tk.StringVar(value="Ведомость пуста.")
        ttk.Label(totals_frame, textvariable=self.totals_text, font=("Segoe UI", 10, "bold")).pack(
            anchor="w"
        )

        clear_button = ttk.Button(totals_frame, text="Очистить ведомость", command=self.clear_ledger)
        clear_button.pack(anchor="e")

    # ---------- расчёты ----------

    def _read_inputs(self):
        try:
            rate = float(self.rate_entry.get().replace(",", ".").replace(" ", ""))
            hours = float(self.hours_entry.get().replace(",", ".").replace(" ", ""))
            night = float(self.night_entry.get().replace(",", ".").replace(" ", ""))
            bonus = float(self.bonus_entry.get().replace(",", ".").replace(" ", ""))
            norm = float(self.norm_entry.get().replace(",", ".").replace(" ", ""))
        except ValueError:
            messagebox.showerror("Ошибка", "Все числовые поля должны содержать числа.")
            return None

        name = self.name_entry.get().strip()
        if not name:
            messagebox.showerror("Ошибка", "Укажите ФИО работника.")
            return None
        if rate <= 0:
            messagebox.showerror("Ошибка", "Часовая ставка должна быть больше нуля.")
            return None
        if hours < 0 or night < 0 or bonus < 0 or norm <= 0:
            messagebox.showerror("Ошибка", "Проверьте значения: часы и премия — не меньше нуля, "
                                           "норма и ставка — больше нуля.")
            return None
        if night > hours:
            messagebox.showerror("Ошибка", "Ночные часы не могут превышать общее число отработанных часов.")
            return None
        if night > min(hours, norm):
            messagebox.showerror(
                "Ошибка",
                "Ночные часы не могут превышать обычную часть (минимум из отработанных часов и нормы).",
            )
            return None

        return name, rate, hours, night, bonus, norm

    def compute_payroll(self, name, rate, hours, night, bonus, norm):
        """Возвращает словарь с детализацией начислений по одному работнику."""
        base_hours = min(hours, norm)
        overtime = max(hours - norm, 0.0)

        # основная часть: обычные часы без ночных, ночные часы с надбавкой
        day_hours = max(base_hours - night, 0.0)
        base_pay = (day_hours + night * (1 + NIGHT_SURCHARGE)) * rate

        # переработка: первые 2 часа x1.5, остальные x2
        overtime_pay = 0.0
        if overtime > 0:
            first = min(overtime, OVERTIME_GRACE_HOURS)
            rest = max(overtime - OVERTIME_GRACE_HOURS, 0.0)
            overtime_pay = (first * OVERTIME_FACTOR_FIRST + rest * OVERTIME_FACTOR_REST) * rate

        gross = base_pay + overtime_pay + bonus
        if self.region_var.get():
            gross *= 1 + REGIONAL_COEFFICIENT

        tax = gross * INCOME_TAX if self.tax_var.get() else 0.0
        net = gross - tax

        return {
            "name": name,
            "hours": hours,
            "night": night,
            "overtime": overtime,
            "base_pay": base_pay,
            "overtime_pay": overtime_pay,
            "bonus": bonus,
            "gross": gross,
            "tax": tax,
            "net": net,
        }

    def calculate(self):
        data = self._read_inputs()
        if data is None:
            return
        result = self.compute_payroll(*data)
        self.current_result = result

        text = (
            f"Работник: {result['name']}\n"
            f"Отработано: {result['hours']:g} ч (ночные: {result['night']:g} ч), "
            f"переработка: {result['overtime']:g} ч\n"
            f"Оплата по ставке (с учётом ночных): {format_money(result['base_pay'])}\n"
            f"Оплата переработки: {format_money(result['overtime_pay'])}\n"
            f"Премия: {format_money(result['bonus'])}\n"
            f"Начислено (гросс): {format_money(result['gross'])}\n"
            f"НДФЛ: {format_money(result['tax'])}\n"
            f"ИТОГО к выплате: {format_money(result['net'])}"
        )
        self.result_text.set(text)

    # ---------- ведомость ----------

    def add_to_ledger(self):
        if not hasattr(self, "current_result") or self.current_result is None:
            messagebox.showinfo("Нет расчёта", "Сначала выполните расчёт.")
            return
        r = self.current_result
        self.ledger.insert("", "end", values=(
            r["name"],
            f"{r['hours']:g} ({r['night']:g})",
            f"{r['overtime']:g}",
            f"{r['gross']:,.2f}".replace(",", " "),
            f"{r['tax']:,.2f}".replace(",", " "),
            f"{r['net']:,.2f}".replace(",", " "),
        ))
        self.update_totals()

    def update_totals(self):
        rows = self.ledger.get_children()
        if not rows:
            self.totals_text.set("Ведомость пуста.")
            return
        total_gross = total_tax = total_net = 0.0
        for item in rows:
            values = self.ledger.item(item, "values")
            total_gross += float(str(values[3]).replace(" ", "").replace(",", "."))
            total_tax += float(str(values[4]).replace(" ", "").replace(",", "."))
            total_net += float(str(values[5]).replace(" ", "").replace(",", "."))
        self.totals_text.set(
            f"Работников: {len(rows)}   |   "
            f"Начислено: {format_money(total_gross)}   |   "
            f"НДФЛ: {format_money(total_tax)}   |   "
            f"К выплате: {format_money(total_net)}"
        )

    def clear_ledger(self):
        for item in self.ledger.get_children():
            self.ledger.delete(item)
        self.update_totals()


if __name__ == "__main__":
    app = WorkloadCalculatorApp()
    app.mainloop()
