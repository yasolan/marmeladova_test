#!/usr/bin/env python3
"""Простое окно калькулятора страховки автомобиля. Версия 1.1.

Запуск: python3 calculator/app.py
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from osago_calc import FIELDS, VERSION, CalcError, calculate, format_rub

LABELS = {
    "tb": "Базовая ставка ТБ, руб.",
    "kt": "Коэффициент КТ",
    "kbm": "Коэффициент КБМ",
    "kvs": "Коэффициент КВС",
    "ko": "Коэффициент КО",
    "km": "Коэффициент КМ",
    "ks": "Коэффициент КС",
}


class OsagoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"Калькулятор страховки автомобиля — версия {VERSION}")
        self.configure(bg="#F7F8FA")
        self.resizable(False, False)
        self.entries = {}
        self._build()

    def _build(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#F7F8FA")
        style.configure("TLabel", background="#F7F8FA", font=("Arimo", 11))
        style.configure("Title.TLabel", font=("Arimo", 14, "bold"))
        style.configure("Result.TLabel", font=("Arimo", 13, "bold"), foreground="#146C43")
        style.configure("Muted.TLabel", foreground="#333333")
        style.configure("Error.TLabel", foreground="#9B2335")
        style.configure("TButton", font=("Arimo", 11), padding=(12, 4))

        root = ttk.Frame(self, padding=16)
        root.grid(row=0, column=0, sticky="nsew")
        root.columnconfigure(1, minsize=180)

        ttk.Label(root, text="Калькулятор страховки автомобиля", style="Title.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 12)
        )

        for row, (key, _title, *_rest) in enumerate(FIELDS, start=1):
            ttk.Label(root, text=LABELS[key]).grid(row=row, column=0, sticky="w", padx=(0, 16), pady=4)
            entry = ttk.Entry(root, width=18)
            entry.grid(row=row, column=1, sticky="ew", pady=4)
            self.entries[key] = entry

        buttons = ttk.Frame(root)
        buttons.grid(row=8, column=0, columnspan=2, sticky="w", pady=(12, 8))
        ttk.Button(buttons, text="Рассчитать", command=self.calculate_clicked).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(buttons, text="Очистить", command=self.clear_clicked).grid(row=0, column=1)

        ttk.Label(root, text="Результаты", style="Title.TLabel").grid(
            row=9, column=0, columnspan=2, sticky="w", pady=(8, 4)
        )
        self.premium_label = ttk.Label(root, text="Страховая премия: —", style="Result.TLabel")
        self.premium_label.grid(row=10, column=0, columnspan=2, sticky="w")
        self.product_label = ttk.Label(root, text="", style="Muted.TLabel")
        self.product_label.grid(row=11, column=0, columnspan=2, sticky="w", pady=(2, 0))
        self.status_label = ttk.Label(root, text="", style="Error.TLabel")
        self.status_label.grid(row=12, column=0, columnspan=2, sticky="w", pady=(6, 0))

    def values(self):
        return {key: self.entries[key].get() for key, *_rest in FIELDS}

    def calculate_clicked(self):
        self.status_label.configure(text="")
        try:
            result = calculate(**self.values())
        except CalcError as error:
            self.premium_label.configure(text="Страховая премия: —")
            self.product_label.configure(text="")
            self.status_label.configure(text=str(error))
            return
        self.premium_label.configure(text=f"Страховая премия: {format_rub(result.premium)} руб.")
        self.product_label.configure(text=result.product_text)

    def clear_clicked(self):
        for entry in self.entries.values():
            entry.delete(0, "end")
        self.premium_label.configure(text="Страховая премия: —")
        self.product_label.configure(text="")
        self.status_label.configure(text="")


def main():
    app = OsagoApp()
    app.mainloop()


if __name__ == "__main__":
    main()
