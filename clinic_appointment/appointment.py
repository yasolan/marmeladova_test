"""Правила записи на приём. Окно к ним не привязано."""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

NAME_EMPTY = "Укажите ФИО пациента."
NAME_LONG = "ФИО пациента не длиннее 60 символов."
NAME_CHARS = "В ФИО пациента нельзя использовать цифры и спецсимволы."
BIRTH_FORMAT = "Дата рождения в формате ДД.ММ.ГГГГ."
BIRTH_TYPE = "Дата рождения в формате даты."
BIRTH_FUTURE = "Дата рождения не позже сегодня."
AGE_RANGE = "Возраст пациента от 0 до 120 лет."
POLICY_MSG = "Номер полиса ОМС — 16 цифр и не начинается с 0000."
SPEC_MSG = "Специализация: Терапевт, Хирург, Невролог, Кардиолог, Окулист или ЛОР."
WHEN_FORMAT = "Дата и время приёма в формате ДД.ММ.ГГГГ ЧЧ:ММ."
WHEN_TYPE = "Дата и время приёма в формате даты."
WHEN_EARLY = "Дата приёма не раньше завтра."
WHEN_LATE = "Дата приёма не позже чем через 14 дней."
WHEN_SLOT = "Время приёма с 09:00 до 17:30, шаг 30 минут."
TICKET_MSG = "Номер талона в формате XX-NNNNN, кабинет от 01 до 30."
TICKET_USED = "Талон уже записан на приём."
SLOT_USED = "Это время приёма уже занято."

SPECIALIZATIONS = ("Терапевт", "Хирург", "Невролог", "Кардиолог", "Окулист", "ЛОР")

_BIRTH_TEXT = re.compile(r"\d{2}\.\d{2}\.\d{4}")
_WHEN_TEXT = re.compile(r"\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}")
_POLICY_TEXT = re.compile(r"\d{16}")
_TICKET_TEXT = re.compile(r"(?:0[1-9]|[12]\d|30)-\d{5}")


class AppointmentError(Exception):
    """Поле не прошло проверку, запись не создаётся."""


@dataclass(frozen=True)
class Appointment:
    full_name: str
    birth_date: date
    age: int
    policy: str
    specialization: str
    when: datetime
    ticket: str


def normalize_name(value):
    if not isinstance(value, str):
        raise AppointmentError(NAME_EMPTY)
    name = value.strip()
    if not name:
        raise AppointmentError(NAME_EMPTY)
    if len(name) > 60:
        raise AppointmentError(NAME_LONG)
    if any(not (char.isalpha() or char == " ") for char in name):
        raise AppointmentError(NAME_CHARS)
    return name


def parse_birth_date(text):
    if not isinstance(text, str) or _BIRTH_TEXT.fullmatch(text) is None:
        raise AppointmentError(BIRTH_FORMAT)
    try:
        return datetime.strptime(text, "%d.%m.%Y").date()
    except ValueError as error:
        raise AppointmentError(BIRTH_FORMAT) from error


def completed_years(birth_date, today):
    years = today.year - birth_date.year
    if (today.month, today.day) < (birth_date.month, birth_date.day):
        years -= 1
    return years


def check_birth_date(birth_date, today):
    if isinstance(birth_date, datetime) or not isinstance(birth_date, date):
        raise AppointmentError(BIRTH_TYPE)
    if birth_date > today:
        raise AppointmentError(BIRTH_FUTURE)
    age = completed_years(birth_date, today)
    if age > 120:
        raise AppointmentError(AGE_RANGE)
    return age


def parse_policy(text):
    if (
        not isinstance(text, str)
        or _POLICY_TEXT.fullmatch(text) is None
        or text.startswith("0000")
    ):
        raise AppointmentError(POLICY_MSG)
    return text


def check_specialization(value):
    if value not in SPECIALIZATIONS:
        raise AppointmentError(SPEC_MSG)
    return value


def parse_when(text):
    if not isinstance(text, str) or _WHEN_TEXT.fullmatch(text) is None:
        raise AppointmentError(WHEN_FORMAT)
    try:
        return datetime.strptime(text, "%d.%m.%Y %H:%M")
    except ValueError as error:
        raise AppointmentError(WHEN_FORMAT) from error


def check_when(moment, today):
    if not isinstance(moment, datetime):
        raise AppointmentError(WHEN_TYPE)
    day = moment.date()
    if day < today + timedelta(days=1):
        raise AppointmentError(WHEN_EARLY)
    if day > today + timedelta(days=14):
        raise AppointmentError(WHEN_LATE)
    minutes = moment.hour * 60 + moment.minute
    on_grid = moment.second == 0 and moment.microsecond == 0 and moment.minute in (0, 30)
    if not on_grid or minutes < 9 * 60 or minutes > 17 * 60 + 30:
        raise AppointmentError(WHEN_SLOT)
    return moment


def parse_ticket(text):
    if not isinstance(text, str) or _TICKET_TEXT.fullmatch(text) is None:
        raise AppointmentError(TICKET_MSG)
    return text


def format_appointment(appointment):
    moment = appointment.when.strftime("%d.%m.%Y %H:%M")
    return (
        f"Запись оформлена. Талон {appointment.ticket}. "
        f"{appointment.specialization}, {moment}."
    )


class ClinicSchedule:
    def __init__(self, today):
        self.today = today
        self._appointments = []

    @property
    def appointments(self):
        return tuple(self._appointments)

    def book(self, full_name, birth_date, policy, specialization, when, ticket):
        name = normalize_name(full_name)
        age = check_birth_date(birth_date, self.today)
        number = parse_policy(policy)
        spec = check_specialization(specialization)
        moment = check_when(when, self.today)
        number_ticket = parse_ticket(ticket)
        if any(item.ticket == number_ticket for item in self._appointments):
            raise AppointmentError(TICKET_USED)
        if any(
            item.specialization == spec and item.when == moment
            for item in self._appointments
        ):
            raise AppointmentError(SLOT_USED)
        appointment = Appointment(
            full_name=name,
            birth_date=birth_date,
            age=age,
            policy=number,
            specialization=spec,
            when=moment,
            ticket=number_ticket,
        )
        self._appointments.append(appointment)
        return appointment
