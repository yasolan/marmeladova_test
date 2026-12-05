#!/usr/bin/env python3
"""Расчёт страховой премии ОСАГО для легкового автомобиля категории B/BE.

Собственник — физическое лицо, транспортное средство зарегистрировано в
Российской Федерации, договор годовой (не краткосрочный и не «транзит»
к месту регистрации).

Формула — строка 1 пункта 14 приложения 4 к Указанию Банка России
от 09.10.2025 № 7204-У (с изменениями):

    П = ТБ × КТ × КБМ × КВС × КО × КМ × КС

Коэффициенты — приложение 2 к тому же указанию. Для полиса без ограничения
списка водителей КБМ равен коэффициенту 3-го класса (1,17), КО = 3,16,
а КВС не применяется и в произведении принимается равным 1
(приложение 4, пункты 8, 10 и 11).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP

VERSION = "1.0"

TB_MIN = Decimal("1399")
TB_MAX = Decimal("8665")
TB_TAXI_MIN = Decimal("1267")
TB_TAXI_MAX = Decimal("18119")
MAX_HP = Decimal("2000")
WATT_PER_HP = Decimal("735.499")

KO_LIMITED = Decimal("1")
KO_UNLIMITED = Decimal("3.16")
KBM_UNLIMITED = Decimal("1.17")
KVS_UNLIMITED = Decimal("1")
MAX_DRIVERS = 4

# КТ для легковых ТС (графа приложения 2, не относящаяся к строке 7
# приложения 1). Выборка городов, значения которых указание № 7349-У
# от 04.05.2026 не меняло.
TERRITORIES: dict[str, Decimal] = {
    "Москва": Decimal("1.8"),
    "Санкт-Петербург": Decimal("1.64"),
    "Казань": Decimal("1.7"),
    "Екатеринбург": Decimal("1.64"),
    "Нижний Новгород": Decimal("1.56"),
    "Красноярск": Decimal("1.56"),
    "Уфа": Decimal("1.56"),
    "Ростов-на-Дону": Decimal("1.56"),
    "Самара": Decimal("1.48"),
    "Воронеж": Decimal("1.35"),
    "Владивосток": Decimal("1.36"),
    "Калининград": Decimal("1.08"),
    "Севастополь": Decimal("0.82"),
}

KBM_BY_CLASS: dict[str, Decimal] = {
    "M": Decimal("3.92"),
    "0": Decimal("2.94"),
    "1": Decimal("2.25"),
    "2": Decimal("1.76"),
    "3": Decimal("1.17"),
    "4": Decimal("1"),
    "5": Decimal("0.91"),
    "6": Decimal("0.83"),
    "7": Decimal("0.78"),
    "8": Decimal("0.74"),
    "9": Decimal("0.68"),
    "10": Decimal("0.63"),
    "11": Decimal("0.57"),
    "12": Decimal("0.52"),
    "13": Decimal("0.46"),
}

# Период использования, месяцы → КС. Пункты 6 приложения 2.
PERIODS: tuple[tuple[int, Decimal], ...] = (
    (3, Decimal("0.5")),
    (4, Decimal("0.6")),
    (5, Decimal("0.65")),
    (6, Decimal("0.7")),
    (7, Decimal("0.8")),
    (8, Decimal("0.9")),
    (9, Decimal("0.95")),
    (10, Decimal("1")),
    (11, Decimal("1")),
    (12, Decimal("1")),
)

def _row(*values: str | None) -> tuple[Decimal | None, ...]:
    return tuple(None if item is None else Decimal(item) for item in values)


# Строки КВС, пункт 5.1 приложения 2. None — в указании значения нет.
# Порядок стажа: <1, [1,2), [2,3), [3,5), [5,7), [7,10), [10,15), ≥15.
_N = None
KVS_ROWS: tuple[tuple[int, int, tuple[Decimal | None, ...]], ...] = (
    (18, 21, _row("2.27", "1.92", "1.84", "1.65", "1.62", _N, _N, _N)),
    (22, 24, _row("1.88", "1.72", "1.71", "1.13", "1.10", "1.09", _N, _N)),
    (25, 29, _row("1.72", "1.60", "1.54", "1.09", "1.08", "1.07", "1.02", _N)),
    (30, 34, _row("1.56", "1.50", "1.48", "1.05", "1.04", "1.01", "0.97", "0.95")),
    (35, 39, _row("1.54", "1.47", "1.46", "1.00", "0.97", "0.95", "0.94", "0.93")),
    (40, 49, _row("1.50", "1.44", "1.43", "0.96", "0.95", "0.94", "0.93", "0.91")),
    (50, 59, _row("1.46", "1.40", "1.39", "0.93", "0.92", "0.91", "0.90", "0.86")),
    (60, 100, _row("1.43", "1.36", "1.35", "0.91", "0.90", "0.89", "0.88", "0.83")),
)


class CalcError(Exception):
    """Ошибка входных данных. Программа не должна завершаться аварийно."""


@dataclass
class Driver:
    age: int
    experience: int
    kbm_class: str


@dataclass
class PremiumResult:
    premium: Decimal
    tb: Decimal
    kt: Decimal
    kbm: Decimal
    kvs: Decimal
    ko: Decimal
    km: Decimal
    ks: Decimal
    horsepower: Decimal
    territory: str
    limited: bool
    taxi: bool
    months: int
    notes: list[str] = field(default_factory=list)

    def product_text(self) -> str:
        parts = [
            format_rub(self.tb),
            format_coef(self.kt),
            format_coef(self.kbm),
            format_coef(self.kvs),
            format_coef(self.ko),
            format_coef(self.km),
            format_coef(self.ks),
        ]
        return f"{format_rub(self.premium)} = {' × '.join(parts)}"


def format_rub(value: Decimal) -> str:
    quantized = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    sign = "-" if quantized < 0 else ""
    whole, frac = f"{abs(quantized):.2f}".split(".")
    groups: list[str] = []
    while whole:
        groups.append(whole[-3:])
        whole = whole[:-3]
    return sign + " ".join(reversed(groups)) + "," + frac


def format_coef(value: Decimal) -> str:
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def parse_decimal(raw: str, empty_message: str, nan_message: str) -> Decimal:
    text = (raw or "").strip().replace("\u00a0", "").replace(" ", "").replace(",", ".")
    if text == "":
        raise CalcError(empty_message)
    if text.count(".") > 1 or any(ch not in "0123456789.-" for ch in text):
        raise CalcError(nan_message)
    try:
        value = Decimal(text)
    except Exception as exc:
        raise CalcError(nan_message) from exc
    if not value.is_finite():
        raise CalcError(nan_message)
    exponent = value.as_tuple().exponent
    if isinstance(exponent, int) and exponent < -2:
        raise CalcError("Не больше двух знаков после запятой.")
    return value


def parse_int(raw: str, message: str) -> int:
    text = (raw or "").strip()
    if text == "" or any(ch not in "0123456789" for ch in text):
        raise CalcError(message)
    return int(text)


def territory_coefficient(name: str) -> Decimal:
    if name not in TERRITORIES:
        raise CalcError("Выберите территорию преимущественного использования.")
    return TERRITORIES[name]


def power_coefficient(hp: Decimal) -> Decimal:
    """КМ, пункт 3.1 приложения 2. Верхняя граница каждого диапазона включена."""
    if hp <= 0:
        raise CalcError("Мощность должна быть числом больше 0.")
    if hp > MAX_HP:
        raise CalcError("Мощность слишком большая: допускается не более 2 000 л. с.")
    if hp <= 50:
        return Decimal("0.6")
    if hp <= 70:
        return Decimal("1")
    if hp <= 100:
        return Decimal("1.1")
    if hp <= 120:
        return Decimal("1.2")
    if hp <= 150:
        return Decimal("1.4")
    return Decimal("1.6")


def usage_coefficient(months: int) -> Decimal:
    for length, coefficient in PERIODS:
        if months == length:
            return coefficient
    raise CalcError("Период использования для годового полиса — от 3 до 12 месяцев.")


def experience_band(years: int) -> int:
    if years < 0 or years > 80:
        raise CalcError("Стаж указывается целым числом от 0 до 80 лет.")
    if years < 1:
        return 0
    if years < 2:
        return 1
    if years < 3:
        return 2
    if years < 5:
        return 3
    if years < 7:
        return 4
    if years < 10:
        return 5
    if years < 15:
        return 6
    return 7


def kvs_coefficient(age: int, experience: int) -> Decimal:
    band = experience_band(experience)
    for low, high, row in KVS_ROWS:
        if low <= age <= high:
            value = row[band]
            if value is None:
                raise CalcError(
                    f"Для водителя возрастом {age} лет и стажем {experience} лет "
                    "коэффициент КВС в таблице Указания Банка России № 7204-У не установлен."
                )
            return value
    raise CalcError("Возраст водителя указывается целым числом от 18 до 100 лет.")


def kbm_coefficient(kbm_class: str) -> Decimal:
    key = (kbm_class or "").strip().upper().replace("М", "M")
    if key not in KBM_BY_CLASS:
        raise CalcError("Неизвестный класс КБМ.")
    return KBM_BY_CLASS[key]


def kilowatts_to_hp(kilowatts: Decimal) -> Decimal:
    """1 л. с. = 735,499 Вт (примечание к пункту 3 приложения 2).

    Делитель — константа стандарта, а не введённое пользователем число.
    Ноль и отрицательная мощность отсекаются до деления.
    """
    if kilowatts <= 0:
        raise CalcError("Мощность должна быть числом больше 0.")
    return kilowatts * Decimal("1000") / WATT_PER_HP


def to_horsepower(value: Decimal, unit: str) -> Decimal:
    if unit == "kw":
        return kilowatts_to_hp(value)
    if unit == "hp":
        return value
    raise CalcError("Выберите единицу мощности: л. с. или кВт.")


def validate_base_rate(tb: Decimal, taxi: bool) -> None:
    low, high = (TB_TAXI_MIN, TB_TAXI_MAX) if taxi else (TB_MIN, TB_MAX)
    if tb < low or tb > high:
        if taxi:
            raise CalcError(
                "Базовая ставка для такси должна быть от 1 267 до 18 119 руб."
            )
        raise CalcError(
            "Базовая ставка для легкового автомобиля физического лица "
            "должна быть от 1 399 до 8 665 руб."
        )


def calculate(
    tb: Decimal,
    territory: str,
    horsepower: Decimal,
    *,
    limited: bool,
    drivers: list[Driver],
    months: int,
    taxi: bool = False,
) -> PremiumResult:
    validate_base_rate(tb, taxi)
    kt = territory_coefficient(territory)
    km = power_coefficient(horsepower)
    ks = usage_coefficient(months)
    notes: list[str] = []

    if limited:
        if len(drivers) == 0:
            raise CalcError("Добавьте хотя бы одного водителя.")
        if len(drivers) > MAX_DRIVERS:
            raise CalcError("Можно указать не больше 4 водителей.")
        kbm = Decimal("0")
        kvs = Decimal("0")
        for index, driver in enumerate(drivers, start=1):
            if not 18 <= driver.age <= 100:
                raise CalcError(
                    f"У водителя {index} укажите возраст целым числом от 18 до 100."
                )
            try:
                driver_kvs = kvs_coefficient(driver.age, driver.experience)
            except CalcError as exc:
                if "не установлен" in str(exc) or "Стаж" in str(exc):
                    raise CalcError(f"У водителя {index}: {exc}") from exc
                raise
            driver_kbm = kbm_coefficient(driver.kbm_class)
            if index == 1 or driver_kbm > kbm:
                kbm = driver_kbm
            if index == 1 or driver_kvs > kvs:
                kvs = driver_kvs
        ko = KO_LIMITED
        notes.append("КБМ и КВС — наибольшие среди допущенных водителей.")
    else:
        kbm = KBM_UNLIMITED
        kvs = KVS_UNLIMITED
        ko = KO_UNLIMITED
        notes.append(
            "Список водителей не ограничен: КБМ = 1,17 (3-й класс), "
            "КО = 3,16, КВС не применяется и принят равным 1."
        )

    raw = tb * kt * kbm * kvs * ko * km * ks
    premium = raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return PremiumResult(
        premium=premium,
        tb=tb,
        kt=kt,
        kbm=kbm,
        kvs=kvs,
        ko=ko,
        km=km,
        ks=ks,
        horsepower=horsepower,
        territory=territory,
        limited=limited,
        taxi=taxi,
        months=months,
        notes=notes,
    )
