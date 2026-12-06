"""Правила бронирования номера. Форма их только вызывает."""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

PRICES = {
    "Стандарт": 3000,
    "Комфорт": 5000,
    "Люкс": 10000,
    "Семейный": 7000,
}

GUEST_LIMITS = {
    "Стандарт": 4,
    "Комфорт": 4,
    "Люкс": 6,
    "Семейный": 6,
}

DISCOUNT_FROM_NIGHTS = 7
MAX_NIGHTS = 30
MAX_CHECK_IN_DAYS = 365
MAX_NAME_LENGTH = 50

NAME_EMPTY = "Укажите ФИО."
NAME_LONG = "ФИО не длиннее 50 символов."
NAME_CHARS = "В ФИО нельзя использовать цифры и спецсимволы."
CHECK_IN_EARLY = "Дата заезда не раньше сегодня."
CHECK_IN_LATE = "Дата заезда не позже чем через 365 дней."
CHECK_IN_TYPE = "Дата заезда в формате даты."
CHECK_OUT_TYPE = "Дата выезда в формате даты."
CHECK_OUT_ORDER = "Дата выезда строго позже даты заезда."
STAY_LONG = "Срок проживания не больше 30 дней."
CATEGORY_MSG = "Категория должна быть одной из: Стандарт, Комфорт, Люкс, Семейный."
GUESTS_TYPE = "Число гостей — целое число."
DATE_TEXT = "Дата в формате ДД.ММ.ГГГГ."

_DATE_TEXT = re.compile(r"^\d{2}\.\d{2}\.\d{4}$")
_GUESTS_TEXT = re.compile(r"^[0-9]+$")


class BookingError(Exception):
    """Отказ в брони. Текст можно показать в форме."""


@dataclass(frozen=True)
class Booking:
    number: str
    full_name: str
    check_in: date
    check_out: date
    category: str
    guests: int
    nights: int
    price_per_night: int
    discount_percent: int
    total: int


class HotelBooking:
    def __init__(self, today=None, issued=None):
        self.today = today or date.today()
        self._issued = set(issued or ())
        self._items = []
        self._seq = 1

    @property
    def bookings(self):
        return tuple(self._items)

    def book(self, full_name, check_in, check_out, category, guests):
        name = normalize_name(full_name)
        check_in = require_date(check_in, CHECK_IN_TYPE)
        check_out = require_date(check_out, CHECK_OUT_TYPE)
        if check_in < self.today:
            raise BookingError(CHECK_IN_EARLY)
        if check_in > self.today + timedelta(days=MAX_CHECK_IN_DAYS):
            raise BookingError(CHECK_IN_LATE)
        nights = (check_out - check_in).days
        if nights <= 0:
            raise BookingError(CHECK_OUT_ORDER)
        if nights > MAX_NIGHTS:
            raise BookingError(STAY_LONG)
        if not isinstance(category, str) or category not in PRICES:
            raise BookingError(CATEGORY_MSG)
        if type(guests) is not int:
            raise BookingError(GUESTS_TYPE)
        limit = GUEST_LIMITS[category]
        if guests < 1 or guests > limit:
            raise BookingError(f"Для категории «{category}» число гостей от 1 до {limit}.")

        price = PRICES[category]
        if nights >= DISCOUNT_FROM_NIGHTS:
            discount_percent = 10
            total = price * nights * 90 // 100
        else:
            discount_percent = 0
            total = price * nights

        booking = Booking(
            number=self._allocate_number(),
            full_name=name,
            check_in=check_in,
            check_out=check_out,
            category=category,
            guests=guests,
            nights=nights,
            price_per_night=price,
            discount_percent=discount_percent,
            total=total,
        )
        self._items.append(booking)
        return booking

    def _allocate_number(self):
        while self._seq <= 999999:
            number = f"BR-{self._seq:06d}"
            self._seq += 1
            if number not in self._issued:
                self._issued.add(number)
                return number
        raise BookingError("Свободные номера брони закончились.")


def normalize_name(full_name):
    if not isinstance(full_name, str):
        raise BookingError(NAME_EMPTY)
    name = full_name.strip()
    if not name:
        raise BookingError(NAME_EMPTY)
    if len(name) > MAX_NAME_LENGTH:
        raise BookingError(NAME_LONG)
    if any(not (char.isalpha() or char == " ") for char in name):
        raise BookingError(NAME_CHARS)
    return name


def require_date(value, message):
    if type(value) is not date:
        raise BookingError(message)
    return value


def parse_date(text):
    if not isinstance(text, str) or _DATE_TEXT.fullmatch(text.strip()) is None:
        raise BookingError(DATE_TEXT)
    try:
        return datetime.strptime(text.strip(), "%d.%m.%Y").date()
    except ValueError:
        raise BookingError(DATE_TEXT) from None


def parse_guests(text):
    if not isinstance(text, str) or _GUESTS_TEXT.fullmatch(text.strip()) is None:
        raise BookingError(GUESTS_TYPE)
    return int(text.strip())


def format_booking(booking):
    discount = "скидка 10%" if booking.discount_percent else "скидки нет"
    return (
        f"Бронь {booking.number}. {booking.nights} сут. × "
        f"{_money(booking.price_per_night)}, {discount}. Итого {_money(booking.total)}."
    )


def _money(amount):
    return f"{amount:,}".replace(",", " ") + " ₽"
