#!/usr/bin/env python3
"""Премия ОСАГО: П = ТБ × КТ × КБМ × КВС × КО × КМ × КС.

Пользователь вводит базовую ставку и коэффициенты. Диапазоны — коридор
ставки и границы коэффициентов Указания Банка России от 09.10.2025 № 7204-У
для годового полиса на легковой автомобиль категории B/BE.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

VERSION = "1.1"
KOPECK = Decimal("0.01")

# (ключ, подпись, минимум, максимум, текст диапазона)
FIELDS = (
    ("tb", "Базовая ставка ТБ", Decimal("1399"), Decimal("8665"),
     "Базовая ставка ТБ должна быть от 1 399 до 8 665 руб."),
    ("kt", "Коэффициент КТ", Decimal("0.82"), Decimal("1.80"),
     "Коэффициент КТ должен быть от 0,82 до 1,8."),
    ("kbm", "Коэффициент КБМ", Decimal("0.46"), Decimal("3.92"),
     "Коэффициент КБМ должен быть от 0,46 до 3,92."),
    ("kvs", "Коэффициент КВС", Decimal("0.83"), Decimal("2.27"),
     "Коэффициент КВС должен быть от 0,83 до 2,27."),
    ("ko", "Коэффициент КО", Decimal("1"), Decimal("3.16"),
     "Коэффициент КО должен быть от 1 до 3,16."),
    ("km", "Коэффициент КМ", Decimal("0.60"), Decimal("1.60"),
     "Коэффициент КМ должен быть от 0,6 до 1,6."),
    ("ks", "Коэффициент КС", Decimal("0.50"), Decimal("1"),
     "Коэффициент КС должен быть от 0,5 до 1."),
)


class CalcError(Exception):
    pass


class PremiumResult:
    def __init__(self, premium: Decimal, factors: tuple[Decimal, ...]):
        self.premium = premium
        self.factors = factors

    @property
    def product_text(self) -> str:
        parts = [format_rub(self.factors[0])]
        parts.extend(format_coef(value) for value in self.factors[1:])
        return format_rub(self.premium) + " = " + " × ".join(parts)


def format_rub(value: Decimal) -> str:
    text = f"{value.quantize(KOPECK):,.2f}".replace(",", " ").replace(".", ",")
    return text


def format_coef(value: Decimal) -> str:
    text = f"{value.normalize():f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", ",")


def _parse(text: str) -> Decimal:
    raw = str(text).strip().replace("\u00a0", "").replace(" ", "").replace(",", ".")
    if raw == "" or any(char not in "0123456789." for char in raw):
        raise ValueError
    if raw.count(".") > 1:
        raise ValueError
    number = Decimal(raw)
    exponent = number.as_tuple().exponent
    if isinstance(exponent, int) and exponent < -2:
        raise CalcError("Не больше двух знаков после запятой.")
    return number


def calculate(tb, kt, kbm, kvs, ko, km, ks) -> PremiumResult:
    """Прямое произведение семи введённых чисел с округлением до копеек."""
    given = {"tb": tb, "kt": kt, "kbm": kbm, "kvs": kvs, "ko": ko, "km": km, "ks": ks}
    factors = []
    for key, title, low, high, range_message in FIELDS:
        raw = given[key]
        if str(raw).strip() == "":
            name = title[0].lower() + title[1:]
            if name.startswith("базовая ставка"):
                name = "базовую ставку" + name[len("базовая ставка"):]
            raise CalcError(f"Введите {name}.")
        try:
            number = _parse(raw)
        except CalcError:
            raise
        except (ValueError, ArithmeticError):
            raise CalcError(f"{title} должна быть числом." if key == "tb" else f"{title} должен быть числом.")
        if number < low or number > high:
            raise CalcError(range_message)
        factors.append(number)
    product = Decimal(1)
    for number in factors:
        product *= number
    premium = product.quantize(KOPECK, rounding=ROUND_HALF_UP)
    return PremiumResult(premium, tuple(factors))
