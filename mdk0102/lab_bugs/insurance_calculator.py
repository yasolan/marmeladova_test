# -*- coding: utf-8 -*-
"""Графическое приложение «Калькулятор стоимости страховки».

Поддерживает три типа страхования: автомобиль, недвижимость, жизнь.
Стоимость рассчитывается как базовый тариф, умноженный на коэффициенты,
зависящие от параметров объекта страхования.
"""

import tkinter as tk
from tkinter import ttk, messagebox


def format_money(value):
    s = f"{value:,.2f}".replace(",", " ").replace(".", ",")
    return s + " руб."


class InsuranceCalculatorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Калькулятор стоимости страховки")
        self.geometry("640x520")
        self.resizable(False, False)

        self._build_widgets()
        self.on_type_change()  # показать параметры для типа по умолчанию

    # ---------- интерфейс ----------

    def _build_widgets(self):
        type_frame = ttk.LabelFrame(self, text="Тип страхования", padding=10)
        type_frame.pack(fill="x", padx=10, pady=10)

        self.insurance_type_var = tk.StringVar(value="Автомобиль")
        for value in ("Автомобиль", "Недвижимость", "Жизнь"):
            ttk.Radiobutton(
                type_frame, text=value, value=value,
                variable=self.insurance_type_var, command=self.on_type_change,
            ).pack(side="left", padx=15)

        self.params_frame = ttk.LabelFrame(self, text="Параметры объекта страхования", padding=10)
        self.params_frame.pack(fill="x", padx=10, pady=(0, 10))

        result_frame = ttk.LabelFrame(self, text="Результат", padding=10)
        result_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        calc_button = ttk.Button(result_frame, text="Рассчитать стоимость", command=self.calculate)
        calc_button.pack(anchor="w", pady=(0, 10))

        self.result_text = tk.StringVar(value="Заполните параметры и нажмите «Рассчитать стоимость».")
        ttk.Label(result_frame, textvariable=self.result_text, font=("Segoe UI", 10)).pack(anchor="w")

    def _clear_params_frame(self):
        for widget in self.params_frame.winfo_children():
            widget.destroy()

    def _add_row(self, row, label, widget):
        ttk.Label(self.params_frame, text=label).grid(row=row, column=0, sticky="w", pady=4)
        widget.grid(row=row, column=1, padx=10, pady=4, sticky="w")

    def on_type_change(self):
        """Перестраивает панель параметров под выбранный тип страхования."""
        self._clear_params_frame()
        insurance_type = self.insurance_type_var.get()

        if insurance_type == "Автомобиль":
            self.sum_entry = self._make_entry("2000000")
            self._add_row(0, "Страховая сумма, руб.:", self.sum_entry)

            self.age_entry = self._make_entry("30")
            self._add_row(1, "Возраст водителя, лет:", self.age_entry)

            self.experience_entry = self._make_entry("5")
            self._add_row(2, "Стаж вождения, лет:", self.experience_entry)

            self.power_entry = self._make_entry("150")
            self._add_row(3, "Мощность двигателя, л.с.:", self.power_entry)

            self.region_var = tk.StringVar(value="Город (большой)")
            self._add_row(4, "Регион эксплуатации:",
                          ttk.Combobox(self.params_frame, textvariable=self.region_var, width=25,
                                       state="readonly",
                                       values=("Город (большой)", "Город (малый)", "Сельская местность")))

            self.accidents_var = tk.BooleanVar(value=False)
            self._add_row(5, "Были ли ДТП за последний год:",
                          ttk.Checkbutton(self.params_frame, variable=self.accidents_var))

            self.franchise_entry = self._make_entry("0")
            self._add_row(6, "Франшиза, руб.:", self.franchise_entry)

        elif insurance_type == "Недвижимость":
            self.sum_entry = self._make_entry("10000000")
            self._add_row(0, "Страховая сумма, руб.:", self.sum_entry)

            self.area_entry = self._make_entry("60")
            self._add_row(1, "Площадь, кв. м:", self.area_entry)

            self.year_entry = self._make_entry("2010")
            self._add_row(2, "Год постройки:", self.year_entry)

            self.kind_var = tk.StringVar(value="Квартира")
            self._add_row(3, "Тип объекта:",
                          ttk.Combobox(self.params_frame, textvariable=self.kind_var, width=25,
                                       state="readonly", values=("Квартира", "Частный дом", "Дача")))

            self.security_var = tk.BooleanVar(value=False)
            self._add_row(4, "Охранная сигнализация:",
                          ttk.Checkbutton(self.params_frame, variable=self.security_var))

            self.risks_var = tk.StringVar(value="Полный пакет")
            self._add_row(5, "Набор рисков:",
                          ttk.Combobox(self.params_frame, textvariable=self.risks_var, width=25,
                                       state="readonly",
                                       values=("Только пожар и залив", "Пожар, залив, кража", "Полный пакет")))

        else:  # Жизнь
            self.sum_entry = self._make_entry("3000000")
            self._add_row(0, "Страховая сумма, руб.:", self.sum_entry)

            self.age_entry = self._make_entry("35")
            self._add_row(1, "Возраст, лет:", self.age_entry)

            self.term_entry = self._make_entry("10")
            self._add_row(2, "Срок страхования, лет:", self.term_entry)

            self.gender_var = tk.StringVar(value="Мужской")
            self._add_row(3, "Пол:",
                          ttk.Combobox(self.params_frame, textvariable=self.gender_var, width=25,
                                       state="readonly", values=("Мужской", "Женский")))

            self.health_var = tk.StringVar(value="Хорошее")
            self._add_row(4, "Состояние здоровья:",
                          ttk.Combobox(self.params_frame, textvariable=self.health_var, width=25,
                                       state="readonly", values=("Отличное", "Хорошее", "Есть хронические заболевания")))

            self.smoking_var = tk.BooleanVar(value=False)
            self._add_row(5, "Курение:",
                          ttk.Checkbutton(self.params_frame, variable=self.smoking_var))

        self.params_frame.columnconfigure(1, weight=1)

    def _make_entry(self, default):
        entry = ttk.Entry(self.params_frame, width=18)
        entry.insert(0, default)
        return entry

    def _get_float(self, entry, name, minimum=None, positive=False):
        try:
            value = float(entry.get().replace(",", ".").replace(" ", ""))
        except ValueError:
            raise ValueError(f"Поле «{name}» должно содержать число.")
        if positive and value <= 0:
            raise ValueError(f"Значение поля «{name}» должно быть больше нуля.")
        if minimum is not None and value < minimum:
            raise ValueError(f"Значение поля «{name}» должно быть не меньше {minimum}.")
        return value

    # ---------- расчёты ----------

    def _calculate_car(self):
        """Базовый тариф 2,5% от страховой суммы с поправочными коэффициентами."""
        insurance_sum = self._get_float(self.sum_entry, "Страховая сумма", positive=True)
        age = self._get_float(self.age_entry, "Возраст водителя", minimum=16)
        experience = self._get_float(self.experience_entry, "Стаж вождения", minimum=0)
        power = self._get_float(self.power_entry, "Мощность двигателя", minimum=0)
        franchise = self._get_float(self.franchise_entry, "Франшиза", minimum=0)

        base = insurance_sum * 0.025

        # возрастной коэффициент
        if age < 22:
            age_k = 1.6
        elif age < 30:
            age_k = 1.3
        elif age < 50:
            age_k = 1.0
        else:
            age_k = 1.1

        # коэффициент стажа
        if experience < 2:
            exp_k = 1.5
        elif experience < 5:
            exp_k = 1.2
        else:
            exp_k = 1.0

        # коэффициент мощности
        if power < 70:
            power_k = 0.9
        elif power <= 120:
            power_k = 1.0
        elif power <= 180:
            power_k = 1.2
        else:
            power_k = 1.4

        region_k = {"Город (большой)": 1.3, "Город (малый)": 1.1, "Сельская местность": 0.9}[
            self.region_var.get()
        ]
        accidents_k = 1.5 if self.accidents_var.get() else 1.0

        premium = base * age_k * exp_k * power_k * region_k * accidents_k

        # франшиза уменьшает премию пропорционально её доле в страховой сумме
        if insurance_sum > 0 and franchise > 0:
            premium *= max(0.5, 1.0 - franchise / insurance_sum)

        details = [
            f"Базовый тариф (2,5% от суммы): {format_money(base)}",
            f"Коэффициент возраста ({int(age)} лет): x{age_k}",
            f"Коэффициент стажа ({int(experience)} лет): x{exp_k}",
            f"Коэффициент мощности ({int(power)} л.с.): x{power_k}",
            f"Коэффициент региона ({self.region_var.get().lower()}): x{region_k}",
            f"Коэффициент ДТП за год: x{accidents_k}",
        ]
        return premium, details

    def _calculate_property(self):
        """Базовый тариф 0,4% от страховой суммы с поправочными коэффициентами."""
        insurance_sum = self._get_float(self.sum_entry, "Страховая сумма", positive=True)
        area = self._get_float(self.area_entry, "Площадь", minimum=1)
        year = self._get_float(self.year_entry, "Год постройки", minimum=1800)

        current_year = 2026
        building_age = current_year - year
        if building_age < 0:
            raise ValueError("Год постройки не может быть в будущем.")

        base = insurance_sum * 0.004

        kind_k = {"Квартира": 1.0, "Частный дом": 1.4, "Дача": 1.6}[self.kind_var.get()]
        security_k = 0.85 if self.security_var.get() else 1.0
        risks_k = {"Только пожар и залив": 0.7, "Пожар, залив, кража": 0.9, "Полный пакет": 1.0}[
            self.risks_var.get()
        ]

        # износ здания: чем старше, тем дороже страховка
        if building_age <= 5:
            age_k = 1.0
        elif building_age <= 20:
            age_k = 1.1
        elif building_age <= 40:
            age_k = 1.25
        else:
            age_k = 1.5

        premium = base * kind_k * security_k * risks_k * age_k

        details = [
            f"Базовый тариф (0,4% от суммы): {format_money(base)}",
            f"Тип объекта ({self.kind_var.get().lower()}): x{kind_k}",
            f"Площадь: {area:g} кв. м",
            f"Возраст здания ({int(building_age)} лет): x{age_k}",
            f"Охранная сигнализация: x{security_k}",
            f"Набор рисков ({self.risks_var.get().lower()}): x{risks_k}",
        ]
        return premium, details

    def _calculate_life(self):
        """Базовая ставка 0,8% от страховой суммы за год действия договора."""
        insurance_sum = self._get_float(self.sum_entry, "Страховая сумма", positive=True)
        age = self._get_float(self.age_entry, "Возраст", minimum=16)
        term = self._get_float(self.term_entry, "Срок страхования", minimum=1)

        base = insurance_sum * 0.008

        # возрастная тарификация
        if age < 25:
            age_k = 0.8
        elif age < 40:
            age_k = 1.0
        elif age < 55:
            age_k = 1.4
        elif age < 65:
            age_k = 2.0
        else:
            age_k = 3.0

        gender_k = 1.0 if self.gender_var.get() == "Мужской" else 0.9
        health_k = {"Отличное": 0.85, "Хорошее": 1.0, "Есть хронические заболевания": 1.5}[
            self.health_var.get()
        ]
        smoking_k = 1.3 if self.smoking_var.get() else 1.0

        # скидка за длительный срок страхования
        if term >= 10:
            term_k = 0.9
        elif term >= 5:
            term_k = 0.95
        else:
            term_k = 1.0

        premium_per_year = base * age_k * gender_k * health_k * smoking_k
        premium = premium_per_year * term * term_k

        details = [
            f"Базовая ставка (0,8% от суммы в год): {format_money(base)}",
            f"Коэффициент возраста ({int(age)} лет): x{age_k}",
            f"Коэффициент пола ({self.gender_var.get().lower()}): x{gender_k}",
            f"Состояние здоровья ({self.health_var.get().lower()}): x{health_k}",
            f"Курение: x{smoking_k}",
            f"Срок ({int(term)} лет): x{term_k} (скидка за срок)",
            f"Премия за один год: {format_money(premium_per_year)}",
        ]
        return premium, details

    def calculate(self):
        calculators = {
            "Автомобиль": self._calculate_car,
            "Недвижимость": self._calculate_property,
            "Жизнь": self._calculate_life,
        }
        try:
            premium, details = calculators[self.insurance_type_var.get()]()
        except ValueError as exc:
            messagebox.showerror("Ошибка", str(exc))
            return

        text = "\n".join(details)
        text += "\n\n" + "-" * 40
        text += f"\nИТОГО стоимость полиса: {format_money(premium)}"
        self.result_text.set(text)


if __name__ == "__main__":
    app = InsuranceCalculatorApp()
    app.mainloop()
