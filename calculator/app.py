#!/usr/bin/env python3
"""Графический калькулятор страховой премии ОСАГО. Версия 1.0.

Запуск из каталога calculator: python3 app.py
Запуск из корня репозитория: python3 calculator/app.py
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import tkinter as tk
from zoneinfo import ZoneInfo

from osago_calc import (
    MAX_DRIVERS,
    PERIODS,
    TB_MAX,
    TB_MIN,
    TB_TAXI_MAX,
    TB_TAXI_MIN,
    TERRITORIES,
    VERSION,
    CalcError,
    Driver,
    PremiumResult,
    calculate,
    format_coef,
    format_rub,
    parse_decimal,
    parse_int,
    to_horsepower,
)

FONT = "Arimo"
BG = "#F4F6F8"
HEADER = "#1F4E79"
INK = "#1A1A1A"
MUTED = "#5C6770"
WHITE = "#FFFFFF"
BUTTON_SOFT = "#E4E9EF"
RESULT_BG = "#E7F2EA"
RESULT_FG = "#146C43"
ERROR_FG = "#9B2335"

KBM_LABELS = {
    "M": "класс М (3,92)",
    "0": "класс 0 (2,94)",
    "1": "класс 1 (2,25)",
    "2": "класс 2 (1,76)",
    "3": "класс 3 (1,17)",
    "4": "класс 4 (1)",
    "5": "класс 5 (0,91)",
    "6": "класс 6 (0,83)",
    "7": "класс 7 (0,78)",
    "8": "класс 8 (0,74)",
    "9": "класс 9 (0,68)",
    "10": "класс 10 (0,63)",
    "11": "класс 11 (0,57)",
    "12": "класс 12 (0,52)",
    "13": "класс 13 (0,46)",
}

HELP_TEXT = (
    "Калькулятор считает предварительную страховую премию годового полиса ОСАГО "
    "для легкового автомобиля категории B или BE, собственник — физическое лицо.\n\n"
    "ТБ — базовая ставка страховой компании внутри коридора Банка России: "
    "1 399–8 665 руб., для такси 1 267–18 119 руб.\n"
    "Территория задаёт КТ по приложению 2 к Указанию № 7204-У.\n"
    "Мощность можно ввести в лошадиных силах или в киловаттах "
    "(1 л. с. = 735,499 Вт).\n"
    "Ограниченный список: КБМ и КВС берутся наибольшие среди водителей, КО = 1.\n"
    "Без ограничения: КБМ = 1,17, КО = 3,16, КВС не применяется.\n"
    "Период использования от 3 до 12 месяцев задаёт КС.\n"
    "Итог округляется до копеек, половина вверх."
)


def class_from_label(label: str) -> str:
    for key, text in KBM_LABELS.items():
        if text == label:
            return key
    raise CalcError("Неизвестный класс КБМ.")


class OsagoApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"Калькулятор страховки автомобиля — версия {VERSION}")
        self.configure(bg=BG)
        self.geometry("820x900")
        self.minsize(760, 820)
        self.dialogs = True
        self.last_message = ""
        self.last_result: PremiumResult | None = None
        self._ready = False
        self._drivers: list[dict] = []

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=INK, font=(FONT, 11))
        style.configure("TCheckbutton", background=BG, foreground=INK, font=(FONT, 11))
        style.configure("TRadiobutton", background=BG, foreground=INK, font=(FONT, 11))
        style.configure("TButton", font=(FONT, 11), padding=6)
        style.configure("Calc.TButton", background=HEADER, foreground=WHITE, font=(FONT, 11, "bold"))
        style.map("Calc.TButton", background=[("active", "#163A5C")])
        style.configure("Soft.TButton", background=BUTTON_SOFT, foreground=INK, font=(FONT, 11))
        style.configure("TCombobox", padding=4)

        outer = ttk.Frame(self, padding=16)
        outer.pack(fill="both", expand=True)

        header = tk.Frame(outer, bg=HEADER)
        header.pack(fill="x")
        tk.Label(
            header,
            text="Калькулятор страховки автомобиля",
            bg=HEADER,
            fg=WHITE,
            font=(FONT, 18, "bold"),
            anchor="w",
            padx=14,
            pady=10,
        ).pack(fill="x")
        tk.Label(
            header,
            text="Легковой автомобиль категории B/BE, собственник — физическое лицо, годовой полис",
            bg=HEADER,
            fg="#D6E2F0",
            font=(FONT, 10),
            anchor="w",
            padx=14,
            pady=0,
        ).pack(fill="x", pady=(0, 10))

        form = ttk.Frame(outer)
        form.pack(fill="x", pady=(14, 0))
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="Базовая ставка ТБ, руб.").grid(row=0, column=0, sticky="w", pady=4)
        self.tb_var = tk.StringVar(value="5000")
        self.tb_entry = ttk.Entry(form, textvariable=self.tb_var, width=18, font=(FONT, 12))
        self.tb_entry.grid(row=0, column=1, sticky="w", padx=(12, 0))

        self.tb_scale = ttk.Scale(form, from_=float(TB_MIN), to=float(TB_MAX), command=self._on_tb_scale)
        self.tb_scale.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, 6))
        self.tb_scale.set(5000)

        self.taxi_var = tk.BooleanVar(value=False)
        self.taxi_check = ttk.Checkbutton(
            form,
            text="Автомобиль используется как такси",
            variable=self.taxi_var,
            command=self._on_taxi,
        )
        self.taxi_check.grid(row=2, column=0, columnspan=3, sticky="w", pady=4)

        ttk.Label(form, text="Территория (КТ)").grid(row=3, column=0, sticky="w", pady=4)
        self.territory_var = tk.StringVar()
        self.territory_box = ttk.Combobox(
            form,
            textvariable=self.territory_var,
            state="readonly",
            width=42,
            values=[f"{name} — {format_coef(coef)}" for name, coef in TERRITORIES.items()],
            font=(FONT, 11),
        )
        self.territory_box.grid(row=3, column=1, columnspan=2, sticky="ew", padx=(12, 0))
        self.territory_box.current(0)

        ttk.Label(form, text="Мощность двигателя").grid(row=4, column=0, sticky="w", pady=4)
        self.power_var = tk.StringVar(value="100")
        self.power_entry = ttk.Entry(form, textvariable=self.power_var, width=18, font=(FONT, 12))
        self.power_entry.grid(row=4, column=1, sticky="w", padx=(12, 0))
        self.unit_var = tk.StringVar(value="hp")
        units = ttk.Frame(form)
        units.grid(row=4, column=2, sticky="w", padx=(12, 0))
        self.hp_radio = ttk.Radiobutton(units, text="л. с.", value="hp", variable=self.unit_var)
        self.kw_radio = ttk.Radiobutton(units, text="кВт", value="kw", variable=self.unit_var)
        self.hp_radio.pack(side="left")
        self.kw_radio.pack(side="left", padx=(8, 0))

        self.power_scale = ttk.Scale(form, from_=1, to=400, command=self._on_power_scale)
        self.power_scale.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(0, 6))
        self.power_scale.set(100)

        ttk.Label(form, text="Список водителей (КО)").grid(row=6, column=0, sticky="w", pady=(8, 4))
        mode = ttk.Frame(form)
        mode.grid(row=6, column=1, columnspan=2, sticky="w", padx=(12, 0))
        self.limit_mode = tk.StringVar(value="limited")
        self.limited_radio = ttk.Radiobutton(
            mode, text="ограниченный", value="limited", variable=self.limit_mode, command=self._on_limit_mode
        )
        self.unlimited_radio = ttk.Radiobutton(
            mode, text="без ограничений", value="unlimited", variable=self.limit_mode, command=self._on_limit_mode
        )
        self.limited_radio.pack(side="left")
        self.unlimited_radio.pack(side="left", padx=(12, 0))

        self.drivers_frame = ttk.Frame(form)
        self.drivers_frame.grid(row=7, column=0, columnspan=3, sticky="ew", pady=4)
        self._add_driver(age="35", experience="10", kbm_label=KBM_LABELS["4"])

        self.add_button = ttk.Button(form, text="Добавить водителя", style="Soft.TButton", command=self.add_driver)
        self.add_button.grid(row=8, column=0, sticky="w", pady=4)

        ttk.Label(form, text="Период использования").grid(row=9, column=0, sticky="w", pady=4)
        self.period_var = tk.StringVar()
        self.period_box = ttk.Combobox(
            form,
            textvariable=self.period_var,
            state="readonly",
            width=42,
            values=[f"{months} мес. — КС {format_coef(coef)}" for months, coef in PERIODS],
            font=(FONT, 11),
        )
        self.period_box.grid(row=9, column=1, columnspan=2, sticky="ew", padx=(12, 0))
        self.period_box.current(len(PERIODS) - 1)

        self.breakdown_var = tk.BooleanVar(value=True)
        self.breakdown_check = ttk.Checkbutton(
            form,
            text="Показать расшифровку коэффициентов",
            variable=self.breakdown_var,
            command=self._toggle_breakdown,
        )
        self.breakdown_check.grid(row=10, column=0, columnspan=3, sticky="w", pady=6)

        buttons = ttk.Frame(form)
        buttons.grid(row=11, column=0, columnspan=3, sticky="w", pady=(4, 8))
        self.calc_button = ttk.Button(buttons, text="Рассчитать", style="Calc.TButton", command=self.calculate_clicked)
        self.clear_button = ttk.Button(buttons, text="Очистить", style="Soft.TButton", command=self.clear_clicked)
        self.help_button = ttk.Button(buttons, text="Справка", style="Soft.TButton", command=self.help_clicked)
        self.save_button = ttk.Button(buttons, text="Сохранить", style="Soft.TButton", command=self.save_clicked)
        for index, button in enumerate((self.calc_button, self.clear_button, self.help_button, self.save_button)):
            button.grid(row=0, column=index, padx=(0 if index == 0 else 8, 0))

        result = tk.Frame(form, bg=RESULT_BG, highlightbackground="#B7D7C5", highlightthickness=1)
        result.grid(row=12, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        tk.Label(result, text="Результаты", bg=RESULT_BG, fg=INK, font=(FONT, 12, "bold"), anchor="w").pack(
            fill="x", padx=12, pady=(8, 0)
        )
        self.premium_var = tk.StringVar(value="Страховая премия: —")
        self.premium_label = tk.Label(
            result,
            textvariable=self.premium_var,
            bg=RESULT_BG,
            fg=RESULT_FG,
            font=(FONT, 20, "bold"),
            anchor="w",
        )
        self.premium_label.pack(fill="x", padx=12, pady=(4, 0))
        self.breakdown_label = tk.Label(
            result,
            text="",
            bg=RESULT_BG,
            fg=INK,
            font=(FONT, 11),
            justify="left",
            anchor="w",
        )
        self.breakdown_label.pack(fill="x", padx=12, pady=(4, 10))

        self.status_var = tk.StringVar(value="")
        self.status_label = tk.Label(outer, textvariable=self.status_var, bg=BG, fg=ERROR_FG, font=(FONT, 11), anchor="w", justify="left")
        self.status_label.pack(fill="x", pady=(8, 0))
        self._ready = True

    def _on_tb_scale(self, value: str) -> None:
        if not self._ready:
            return
        self.tb_var.set(str(int(float(value))))

    def _on_power_scale(self, value: str) -> None:
        if not self._ready:
            return
        self.power_var.set(str(int(float(value))))

    def _on_taxi(self) -> None:
        if self.taxi_var.get():
            self.tb_scale.configure(from_=float(TB_TAXI_MIN), to=float(TB_TAXI_MAX))
        else:
            self.tb_scale.configure(from_=float(TB_MIN), to=float(TB_MAX))

    def _on_limit_mode(self) -> None:
        limited = self.limit_mode.get() == "limited"
        state = "normal" if limited else "disabled"
        self.add_button.configure(state=state)
        for row in self._drivers:
            for widget in row["widgets"]:
                widget.configure(state=state if not isinstance(widget, ttk.Combobox) else ("readonly" if limited else "disabled"))

    def _add_driver(self, age: str = "", experience: str = "", kbm_label: str = KBM_LABELS["4"]) -> None:
        if len(self._drivers) >= MAX_DRIVERS:
            self._notify("Водители", "Можно указать не больше 4 водителей.", error=True)
            return
        row_index = len(self._drivers) + 1
        frame = ttk.Frame(self.drivers_frame)
        frame.pack(fill="x", pady=2)
        title = ttk.Label(frame, text=f"Водитель {row_index}")
        title.pack(side="left")
        ttk.Label(frame, text="возраст").pack(side="left", padx=(10, 4))
        age_var = tk.StringVar(value=age)
        age_entry = ttk.Entry(frame, textvariable=age_var, width=6, font=(FONT, 12))
        age_entry.pack(side="left")
        ttk.Label(frame, text="стаж, лет").pack(side="left", padx=(10, 4))
        exp_var = tk.StringVar(value=experience)
        exp_entry = ttk.Entry(frame, textvariable=exp_var, width=6, font=(FONT, 12))
        exp_entry.pack(side="left")
        ttk.Label(frame, text="КБМ").pack(side="left", padx=(10, 4))
        kbm_var = tk.StringVar(value=kbm_label)
        kbm_box = ttk.Combobox(
            frame,
            textvariable=kbm_var,
            values=list(KBM_LABELS.values()),
            state="readonly",
            width=14,
            font=(FONT, 11),
        )
        kbm_box.pack(side="left")
        remove = ttk.Button(frame, text="Удалить", style="Soft.TButton", command=lambda f=frame: self._remove_driver(f))
        remove.pack(side="left", padx=(10, 0))
        self._drivers.append(
            {
                "frame": frame,
                "age": age_var,
                "experience": exp_var,
                "kbm": kbm_var,
                "widgets": (age_entry, exp_entry, kbm_box, remove),
            }
        )

    def add_driver(self) -> None:
        self._add_driver()

    def _remove_driver(self, frame: ttk.Frame) -> None:
        self._drivers = [row for row in self._drivers if row["frame"] is not frame]
        frame.destroy()
        for index, row in enumerate(self._drivers, start=1):
            label = row["frame"].winfo_children()[0]
            label.configure(text=f"Водитель {index}")

    def _toggle_breakdown(self) -> None:
        if self.last_result is None:
            return
        self._show_result(self.last_result)

    def _notify(self, title: str, text: str, *, error: bool) -> None:
        self.last_message = text
        self.status_var.set(text)
        self.status_label.configure(fg=ERROR_FG if error else RESULT_FG)
        if not self.dialogs:
            return
        if error:
            messagebox.showerror(title, text, parent=self)
        else:
            messagebox.showinfo(title, text, parent=self)

    def collect_drivers(self) -> list[Driver]:
        drivers: list[Driver] = []
        for index, row in enumerate(self._drivers, start=1):
            age = parse_int(row["age"].get(), f"У водителя {index} укажите возраст целым числом от 18 до 100.")
            experience = parse_int(row["experience"].get(), f"У водителя {index}: Стаж указывается целым числом от 0 до 80 лет.")
            drivers.append(Driver(age, experience, class_from_label(row["kbm"].get())))
        return drivers

    def selected_territory(self) -> str:
        raw = self.territory_var.get().split(" — ")[0].strip()
        return raw

    def selected_months(self) -> int:
        parts = self.period_var.get().split()
        if not parts or not parts[0].isdigit():
            raise CalcError("Период использования для годового полиса — от 3 до 12 месяцев.")
        return int(parts[0])

    def calculate_clicked(self) -> None:
        try:
            tb = parse_decimal(
                self.tb_var.get(),
                "Введите базовую ставку ТБ.",
                "Базовая ставка должна быть числом.",
            )
            power = parse_decimal(
                self.power_var.get(),
                "Введите мощность двигателя.",
                "Мощность должна быть числом больше 0.",
            )
            horsepower = to_horsepower(power, self.unit_var.get())
            limited = self.limit_mode.get() == "limited"
            drivers = self.collect_drivers() if limited else []
            result = calculate(
                tb,
                self.selected_territory(),
                horsepower,
                limited=limited,
                drivers=drivers,
                months=self.selected_months(),
                taxi=bool(self.taxi_var.get()),
            )
        except CalcError as exc:
            self.last_result = None
            self.premium_var.set("Страховая премия: —")
            self.breakdown_label.configure(text="")
            self._notify("Проверьте данные", str(exc), error=True)
            return
        except Exception as exc:  # неожиданный сбой не должен закрывать окно
            self.last_result = None
            self.premium_var.set("Страховая премия: —")
            self.breakdown_label.configure(text="")
            self._notify("Проверьте данные", f"Расчёт не выполнен: {exc}", error=True)
            return
        self._show_result(result)
        self._notify("Расчёт выполнен", f"Страховая премия {format_rub(result.premium)} руб.", error=False)

    def _show_result(self, result: PremiumResult) -> None:
        self.last_result = result
        self.premium_var.set(f"Страховая премия: {format_rub(result.premium)} руб.")
        if not self.breakdown_var.get():
            self.breakdown_label.configure(text="")
            return
        horsepower_text = f"{result.horsepower:.4f}".rstrip("0").rstrip(".").replace(".", ",")
        lines = [
            result.product_text(),
            f"ТБ {format_rub(result.tb)} руб.; КТ {format_coef(result.kt)} ({result.territory}); "
            f"КБМ {format_coef(result.kbm)}; КВС {format_coef(result.kvs)}; "
            f"КО {format_coef(result.ko)}; КМ {format_coef(result.km)}; КС {format_coef(result.ks)}.",
            f"Мощность для КМ: {horsepower_text} л. с.",
        ]
        lines.extend(result.notes)
        self.breakdown_label.configure(text="\n".join(lines))

    def clear_clicked(self) -> None:
        self.tb_var.set("")
        self.power_var.set("")
        self.taxi_var.set(False)
        self._on_taxi()
        self.unit_var.set("hp")
        self.limit_mode.set("limited")
        self.territory_box.current(0)
        self.period_box.current(len(PERIODS) - 1)
        self.breakdown_var.set(True)
        for row in list(self._drivers):
            row["frame"].destroy()
        self._drivers.clear()
        self._add_driver()
        self._on_limit_mode()
        self.last_result = None
        self.premium_var.set("Страховая премия: —")
        self.breakdown_label.configure(text="")
        self.status_var.set("")
        self.last_message = ""

    def help_clicked(self) -> None:
        self._notify("Справка", HELP_TEXT, error=False)

    def report_text(self) -> str:
        if self.last_result is None:
            raise CalcError("Сначала выполните расчёт.")
        result = self.last_result
        moment = datetime.now(ZoneInfo("Europe/Moscow")).strftime("%d.%m.%Y %H:%M")
        lines = [
            f"Калькулятор страховки автомобиля, версия {VERSION}",
            f"Дата расчёта (Europe/Moscow): {moment}",
            result.product_text(),
            f"Территория: {result.territory}",
            f"Такси: {'да' if result.taxi else 'нет'}",
            f"Список водителей: {'ограниченный' if result.limited else 'без ограничений'}",
            f"Период: {result.months} мес.",
            *result.notes,
        ]
        return "\n".join(lines) + "\n"

    def write_result(self, path: str | Path) -> None:
        Path(path).write_text(self.report_text(), encoding="utf-8")

    def save_clicked(self) -> None:
        try:
            text = self.report_text()
        except CalcError as exc:
            self._notify("Сохранение", str(exc), error=True)
            return
        if not self.dialogs:
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".txt",
            filetypes=(("Текст", "*.txt"), ("Все файлы", "*.*")),
            title="Сохранить расчёт",
        )
        if not path:
            return
        Path(path).write_text(text, encoding="utf-8")
        self._notify("Сохранение", "Расчёт сохранён.", error=False)


def main() -> None:
    app = OsagoApp()
    app.mainloop()


if __name__ == "__main__":
    sys.exit(main())
