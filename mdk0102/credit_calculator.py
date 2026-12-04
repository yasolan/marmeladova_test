#!/usr/bin/env python3
"""Калькулятор кредитования (МДК 01.01 / 01.02). GUI: Tkinter."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox


MIN_SUM, MAX_SUM = 1, 10_000_000
MIN_TERM, MAX_TERM = 1, 360
MIN_RATE, MAX_RATE = 0.01, 100.0


def annuity_payment(amount: float, months: int, annual_rate: float) -> tuple[float, float, float]:
    r = annual_rate / 12 / 100
    if r == 0:
        payment = amount / months
    else:
        payment = amount * (r * (1 + r) ** months) / ((1 + r) ** months - 1)
    total = payment * months
    return round(payment, 2), round(total, 2), round(total - amount, 2)


def differentiated_payment(amount: float, months: int, annual_rate: float) -> tuple[float, float, float, float]:
    r = annual_rate / 12 / 100
    principal = amount / months
    first = principal + amount * r
    last = principal + principal * r
    total = amount + r * amount * (months + 1) / 2
    return round(first, 2), round(last, 2), round(total, 2), round(total - amount, 2)


class CreditCalculatorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Калькулятор кредитования")
        self.configure(bg="#FFFFFF")
        self.resizable(False, False)

        pad = {"padx": 10, "pady": 6}
        tk.Label(self, text="Калькулятор кредитования", font=("Segoe UI", 14, "bold"), bg="#FFFFFF").grid(
            row=0, column=0, columnspan=2, sticky="w", **pad
        )

        tk.Label(self, text="Сумма кредита, руб.:", bg="#FFFFFF", font=("Segoe UI", 11)).grid(row=1, column=0, sticky="w", **pad)
        self.amount_var = tk.StringVar()
        tk.Entry(self, textvariable=self.amount_var, width=28, font=("Segoe UI", 11)).grid(row=1, column=1, **pad)

        tk.Label(self, text="Срок, мес.:", bg="#FFFFFF", font=("Segoe UI", 11)).grid(row=2, column=0, sticky="w", **pad)
        self.term_var = tk.StringVar()
        tk.Entry(self, textvariable=self.term_var, width=28, font=("Segoe UI", 11)).grid(row=2, column=1, **pad)

        tk.Label(self, text="Ставка, % годовых:", bg="#FFFFFF", font=("Segoe UI", 11)).grid(row=3, column=0, sticky="w", **pad)
        self.rate_var = tk.StringVar()
        tk.Entry(self, textvariable=self.rate_var, width=28, font=("Segoe UI", 11)).grid(row=3, column=1, **pad)

        tk.Label(self, text="Тип платежа:", bg="#FFFFFF", font=("Segoe UI", 11)).grid(row=4, column=0, sticky="w", **pad)
        self.mode_var = tk.StringVar(value="annuity")
        modes = tk.Frame(self, bg="#FFFFFF")
        modes.grid(row=4, column=1, sticky="w", **pad)
        tk.Radiobutton(modes, text="Аннуитетный", variable=self.mode_var, value="annuity", bg="#FFFFFF").pack(side="left")
        tk.Radiobutton(modes, text="Дифференцированный", variable=self.mode_var, value="diff", bg="#FFFFFF").pack(side="left")

        buttons = tk.Frame(self, bg="#FFFFFF")
        buttons.grid(row=5, column=0, columnspan=2, **pad)
        tk.Button(buttons, text="Рассчитать", command=self.calculate, bg="#000000", fg="white", width=12).pack(side="left", padx=4)
        tk.Button(buttons, text="Очистить", command=self.clear, width=12).pack(side="left", padx=4)
        tk.Button(buttons, text="Справка", command=self.help, width=12).pack(side="left", padx=4)

        self.result_payment = tk.StringVar(value="—")
        self.result_total = tk.StringVar(value="—")
        self.result_overpay = tk.StringVar(value="—")

        tk.Label(self, text="Результаты:", font=("Segoe UI", 12, "bold"), bg="#FFFFFF").grid(row=6, column=0, columnspan=2, sticky="w", **pad)
        tk.Label(self, text="Ежемесячный платёж:", bg="#FFFFFF").grid(row=7, column=0, sticky="w", **pad)
        tk.Label(self, textvariable=self.result_payment, bg="#FFFFFF", font=("Segoe UI", 11, "bold")).grid(row=7, column=1, sticky="w", **pad)
        tk.Label(self, text="Общая сумма выплат:", bg="#FFFFFF").grid(row=8, column=0, sticky="w", **pad)
        tk.Label(self, textvariable=self.result_total, bg="#FFFFFF", font=("Segoe UI", 11, "bold")).grid(row=8, column=1, sticky="w", **pad)
        tk.Label(self, text="Переплата:", bg="#FFFFFF").grid(row=9, column=0, sticky="w", **pad)
        tk.Label(self, textvariable=self.result_overpay, bg="#FFFFFF", font=("Segoe UI", 11, "bold")).grid(row=9, column=1, sticky="w", **pad)

    def parse_inputs(self) -> tuple[float, int, float] | None:
        raw_amount = self.amount_var.get().strip().replace(",", ".")
        raw_term = self.term_var.get().strip().replace(",", ".")
        raw_rate = self.rate_var.get().strip().replace(",", ".")

        if not raw_amount or not raw_term or not raw_rate:
            messagebox.showerror("Ошибка", "Заполните все поля")
            return None
        try:
            amount = float(raw_amount)
        except ValueError:
            messagebox.showerror("Ошибка", "Сумма должна быть числом")
            return None
        try:
            term_f = float(raw_term)
            if term_f != int(term_f):
                raise ValueError
            term = int(term_f)
        except ValueError:
            messagebox.showerror("Ошибка", "Срок должен быть целым числом")
            return None
        try:
            rate = float(raw_rate)
        except ValueError:
            messagebox.showerror("Ошибка", "Ставка должна быть числом")
            return None

        if not (MIN_SUM <= amount <= MAX_SUM):
            messagebox.showerror("Ошибка", f"Сумма должна быть от {MIN_SUM} до {MAX_SUM:,}".replace(",", " "))
            return None
        if not (MIN_TERM <= term <= MAX_TERM):
            messagebox.showerror("Ошибка", f"Срок должен быть от {MIN_TERM} до {MAX_TERM}")
            return None
        if not (MIN_RATE <= rate <= MAX_RATE):
            messagebox.showerror("Ошибка", f"Ставка должна быть от {MIN_RATE} до {MAX_RATE}")
            return None
        return amount, term, rate

    def calculate(self) -> None:
        parsed = self.parse_inputs()
        if parsed is None:
            return
        amount, term, rate = parsed
        if self.mode_var.get() == "annuity":
            payment, total, overpay = annuity_payment(amount, term, rate)
            self.result_payment.set(f"{payment:.2f} руб.")
        else:
            first, last, total, overpay = differentiated_payment(amount, term, rate)
            self.result_payment.set(f"первый {first:.2f} / последний {last:.2f} руб.")
        self.result_total.set(f"{total:.2f} руб.")
        self.result_overpay.set(f"{overpay:.2f} руб.")

    def clear(self) -> None:
        self.amount_var.set("")
        self.term_var.set("")
        self.rate_var.set("")
        self.mode_var.set("annuity")
        self.result_payment.set("—")
        self.result_total.set("—")
        self.result_overpay.set("—")

    def help(self) -> None:
        messagebox.showinfo(
            "Справка",
            "Аннуитетный платёж:\n"
            "A = S * [r*(1+r)^n] / [(1+r)^n - 1], r = i/(12*100)\n\n"
            "Дифференцированный:\n"
            "P_k = S/n + (S - S/n*(k-1))*r\n\n"
            f"Диапазоны: сумма {MIN_SUM}…{MAX_SUM}, срок {MIN_TERM}…{MAX_TERM}, ставка {MIN_RATE}…{MAX_RATE}.",
        )


if __name__ == "__main__":
    CreditCalculatorApp().mainloop()
