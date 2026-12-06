"""Тесты записи на приём. Сначала они, потом реализация.

Сегодня в тестах — 06.12.2026.
Возраст — полных лет на эту дату.
Время приёма: 09:00, 09:30, …, 17:30. 18:00 уже не слот.
Суммы нет: проверяются поля, границы и уникальность талона.

Классы и границы:
ФИО — пусто, буква, 60 и 61 символ, цифра, спецсимвол.
Дата рождения — сегодня (0 лет), завтра, 120 лет и 121 год.
Полис — 16 цифр, 15 и 17, префикс 0000 и 0001.
Специализация — шесть значений и слово вне списка.
Приём — сегодня, завтра, через 14 и 15 дней; 08:30, 09:00, 09:15, 17:30, 18:00.
Талон — кабинет 00, 01, 30, 31; номер из 5 цифр; повтор талона и повтор времени.
Кнопки — «Записаться» и «Отмена».
"""

import unittest
from datetime import date, datetime, timedelta

from clinic_appointment.appointment import (
    AppointmentError,
    ClinicSchedule,
    format_appointment,
    parse_birth_date,
    parse_policy,
    parse_ticket,
    parse_when,
)
from clinic_appointment.gui import AppointmentForm

TODAY = date(2026, 12, 6)
TOMORROW = TODAY + timedelta(days=1)
PLUS_14 = TODAY + timedelta(days=14)
PLUS_15 = TODAY + timedelta(days=15)

BASE = {
    "full_name": "Иванов Иван Иванович",
    "birth_date": date(1990, 3, 15),
    "policy": "1234567890123456",
    "specialization": "Терапевт",
    "when": datetime(2026, 12, 7, 10, 0),
    "ticket": "12-12345",
}


def show_when(moment):
    return moment.strftime("%d.%m.%Y %H:%M")


class AppointmentTestCase(unittest.TestCase):
    def schedule(self):
        return ClinicSchedule(today=TODAY)

    def book(self, schedule=None, **overrides):
        data = dict(BASE)
        data.update(overrides)
        target = self.schedule() if schedule is None else schedule
        return target, target.book(**data)

    def assert_saved(
        self,
        result,
        schedule,
        *,
        full_name,
        birth_date,
        age,
        policy,
        specialization,
        when,
        ticket,
    ):
        self.assertEqual(result.full_name, full_name)
        self.assertEqual(result.birth_date, birth_date)
        self.assertEqual(result.age, age)
        self.assertEqual(result.policy, policy)
        self.assertEqual(result.specialization, specialization)
        self.assertEqual(result.when, when)
        self.assertEqual(result.ticket, ticket)
        self.assertIn(result, schedule.appointments)

    def assert_rejected(self, message, schedule=None, **overrides):
        target = self.schedule() if schedule is None else schedule
        data = dict(BASE)
        data.update(overrides)
        before = target.appointments
        with self.assertRaises(AppointmentError) as caught:
            target.book(**data)
        self.assertEqual(str(caught.exception), message)
        self.assertEqual(target.appointments, before)
        return target


class AppointmentCases(AppointmentTestCase):
    def test_tc01_ordinary_therapist(self):
        """TC-01. Обычная запись, терапевт, завтра в 10:00."""
        when = datetime(2026, 12, 7, 10, 0)
        schedule, result = self.book()
        # 15.03.1990 на 06.12.2026 — 36 полных лет. День рождения уже прошёл.
        self.assert_saved(
            result,
            schedule,
            full_name="Иванов Иван Иванович",
            birth_date=date(1990, 3, 15),
            age=36,
            policy="1234567890123456",
            specialization="Терапевт",
            when=when,
            ticket="12-12345",
        )
        self.assertEqual(len(schedule.appointments), 1)

    def test_tc02_tomorrow_nine_and_room_01(self):
        """TC-02. Завтра, 09:00, кабинет 01, талон 00000."""
        when = datetime(2026, 12, 7, 9, 0)
        schedule, result = self.book(
            full_name="Петров Пётр Петрович",
            birth_date=date(2000, 1, 1),
            policy="0001123456789012",
            specialization="Хирург",
            when=when,
            ticket="01-00000",
        )
        # 01.01.2000 — 26 лет. Полис с 0001, не с 0000. Первый слот дня.
        self.assert_saved(
            result,
            schedule,
            full_name="Петров Пётр Петрович",
            birth_date=date(2000, 1, 1),
            age=26,
            policy="0001123456789012",
            specialization="Хирург",
            when=when,
            ticket="01-00000",
        )

    def test_tc03_day_14_last_slot_age_120(self):
        """TC-03. Через 14 дней, 17:30, кабинет 30, возраст 120."""
        when = datetime(2026, 12, 20, 17, 30)
        schedule, result = self.book(
            full_name="Сидорова Мария Сергеевна",
            birth_date=date(1905, 12, 7),
            policy="9999999999999999",
            specialization="Кардиолог",
            when=when,
            ticket="30-99999",
        )
        # 07.12.1905: 120 лет исполнится завтра, сегодня ещё 120. Последний слот 17:30.
        self.assert_saved(
            result,
            schedule,
            full_name="Сидорова Мария Сергеевна",
            birth_date=date(1905, 12, 7),
            age=120,
            policy="9999999999999999",
            specialization="Кардиолог",
            when=when,
            ticket="30-99999",
        )
        birthday, on_birthday = self.book(
            full_name="Сидорова Мария Сергеевна",
            birth_date=date(1906, 12, 6),
            policy="9999999999999999",
            specialization="Кардиолог",
            when=when,
            ticket="30-99998",
        )
        # 06.12.1906 — ровно 120 лет в день проверки.
        self.assertEqual(on_birthday.age, 120)
        self.assertEqual(len(birthday.appointments), 1)

    def test_tc04_age_zero(self):
        """TC-04. Возраст 0, дата рождения сегодня."""
        when = datetime(2026, 12, 8, 12, 30)
        schedule, result = self.book(
            full_name="Кузнецов Олег Игоревич",
            birth_date=TODAY,
            policy="7700000000000001",
            specialization="Невролог",
            when=when,
            ticket="05-10001",
        )
        self.assert_saved(
            result,
            schedule,
            full_name="Кузнецов Олег Игоревич",
            birth_date=TODAY,
            age=0,
            policy="7700000000000001",
            specialization="Невролог",
            when=when,
            ticket="05-10001",
        )

    def test_tc05_name_length_and_spaces(self):
        """TC-05. ФИО: 60 символов, одна буква, пробелы по краям."""
        long_name = "А" * 60
        when = datetime(2026, 12, 9, 15, 0)
        schedule, result = self.book(
            full_name=long_name,
            birth_date=date(1980, 10, 10),
            policy="5555555555555555",
            specialization="Окулист",
            when=when,
            ticket="07-00007",
        )
        # 10.10.1980 — 46 лет. Длина 60 ещё входит.
        self.assertEqual(len(result.full_name), 60)
        self.assertEqual(result.age, 46)
        self.assertEqual(result.ticket, "07-00007")
        self.assertEqual(len(schedule.appointments), 1)

        padded, padded_result = self.book(full_name="  Иванов Иван Иванович  ")
        self.assertEqual(padded_result.full_name, "Иванов Иван Иванович")
        self.assertEqual(padded_result.age, 36)

        one, one_result = self.book(full_name="Я", ticket="08-00008")
        self.assertEqual(one_result.full_name, "Я")
        self.assertEqual(len(one.appointments), 1)

    def test_tc06_six_specializations(self):
        """TC-06. Шесть допустимых специализаций, одно и то же время."""
        when = datetime(2026, 12, 10, 11, 0)
        specs = (
            ("Терапевт", "01-10001"),
            ("Хирург", "02-10002"),
            ("Невролог", "03-10003"),
            ("Кардиолог", "04-10004"),
            ("Окулист", "05-10005"),
            ("ЛОР", "06-10006"),
        )
        schedule = self.schedule()
        for specialization, ticket in specs:
            _, result = self.book(
                schedule=schedule,
                specialization=specialization,
                when=when,
                ticket=ticket,
            )
            self.assertEqual(result.specialization, specialization)
            self.assertEqual(result.ticket, ticket)
            self.assertEqual(result.when, when)
        self.assertEqual(len(schedule.appointments), 6)
        self.assertEqual(
            tuple(item.specialization for item in schedule.appointments),
            tuple(name for name, _ in specs),
        )

    def test_tc07_policy_edges(self):
        """TC-07. Полис из 16 цифр: префикс 0001 и все девятки."""
        first, low = self.book(policy="0001123456789012", ticket="11-00011")
        second, high = self.book(policy="9999999999999999", ticket="11-00012")
        self.assertEqual(low.policy, "0001123456789012")
        self.assertEqual(len(low.policy), 16)
        self.assertEqual(high.policy, "9999999999999999")
        self.assertEqual(len(high.policy), 16)
        self.assertEqual(len(first.appointments), 1)
        self.assertEqual(len(second.appointments), 1)

    def test_tc08_two_tickets_two_times(self):
        """TC-08. Два талона на разное время одной специализации."""
        schedule = self.schedule()
        _, first = self.book(schedule=schedule)
        _, second = self.book(
            schedule=schedule,
            full_name="Орлова Елена Викторовна",
            when=datetime(2026, 12, 7, 10, 30),
            ticket="12-12346",
        )
        self.assertEqual(first.ticket, "12-12345")
        self.assertEqual(second.ticket, "12-12346")
        self.assertNotEqual(first.when, second.when)
        self.assertEqual(
            tuple(item.ticket for item in schedule.appointments),
            ("12-12345", "12-12346"),
        )

    def test_tc11_invalid_names(self):
        """TC-11. Негатив: цифра, спецсимвол, пустое ФИО, 61 символ."""
        cases = (
            ("Иванов Иван 2", "В ФИО пациента нельзя использовать цифры и спецсимволы."),
            ("Иванов Иван!", "В ФИО пациента нельзя использовать цифры и спецсимволы."),
            ("Анна-Мария", "В ФИО пациента нельзя использовать цифры и спецсимволы."),
            ("Иванов И.И.", "В ФИО пациента нельзя использовать цифры и спецсимволы."),
            ("", "Укажите ФИО пациента."),
            ("   ", "Укажите ФИО пациента."),
            ("А" * 61, "ФИО пациента не длиннее 60 символов."),
            (123, "Укажите ФИО пациента."),
        )
        for full_name, message in cases:
            self.assert_rejected(message, full_name=full_name)

    def test_tc12_invalid_birth_date(self):
        """TC-12. Негатив: дата рождения завтра, 121 год и плохой формат."""
        self.assert_rejected(
            "Дата рождения не позже сегодня.",
            birth_date=TODAY + timedelta(days=1),
        )
        self.assert_rejected(
            "Возраст пациента от 0 до 120 лет.",
            birth_date=date(1905, 12, 6),
        )
        with self.assertRaises(AppointmentError) as bad_format:
            parse_birth_date("31.02.2000")
        self.assertEqual(str(bad_format.exception), "Дата рождения в формате ДД.ММ.ГГГГ.")
        with self.assertRaises(AppointmentError) as short:
            parse_birth_date("6.12.2000")
        self.assertEqual(str(short.exception), "Дата рождения в формате ДД.ММ.ГГГГ.")
        self.assert_rejected("Дата рождения в формате даты.", birth_date="15.03.1990")

    def test_tc13_invalid_policy(self):
        """TC-13. Негатив: длина полиса и префикс 0000."""
        message = "Номер полиса ОМС — 16 цифр и не начинается с 0000."
        for policy in (
            "123456789012345",
            "12345678901234567",
            "0000123456789012",
            "123456789012345A",
            "",
            "1234 567890123456",
        ):
            self.assert_rejected(message, policy=policy)
        with self.assertRaises(AppointmentError) as parsed:
            parse_policy("0000123456789012")
        self.assertEqual(str(parsed.exception), message)

    def test_tc14_invalid_specialization(self):
        """TC-14. Негатив: специализация не из списка."""
        message = "Специализация: Терапевт, Хирург, Невролог, Кардиолог, Окулист или ЛОР."
        for specialization in ("терапевт", "", "ЛОР ", "Терапевт.", "Педиатр"):
            self.assert_rejected(message, specialization=specialization)

    def test_tc15_invalid_slot(self):
        """TC-15. Негатив: день вне окна и время не из сетки."""
        self.assert_rejected(
            "Дата приёма не раньше завтра.",
            when=datetime(2026, 12, 6, 10, 0),
        )
        self.assert_rejected(
            "Дата приёма не позже чем через 14 дней.",
            when=datetime(2026, 12, 21, 10, 0),
        )
        for moment in (
            datetime(2026, 12, 7, 8, 30),
            datetime(2026, 12, 7, 18, 0),
            datetime(2026, 12, 7, 9, 15),
        ):
            self.assert_rejected(
                "Время приёма с 09:00 до 17:30, шаг 30 минут.",
                when=moment,
            )
        with self.assertRaises(AppointmentError) as bad:
            parse_when("7.12.2026 09:00")
        self.assertEqual(str(bad.exception), "Дата и время приёма в формате ДД.ММ.ГГГГ ЧЧ:ММ.")
        with self.assertRaises(AppointmentError) as missing_day:
            parse_when("32.13.2026 10:00")
        self.assertEqual(
            str(missing_day.exception),
            "Дата и время приёма в формате ДД.ММ.ГГГГ ЧЧ:ММ.",
        )
        self.assert_rejected("Дата и время приёма в формате даты.", when="07.12.2026 10:00")

    def test_tc16_invalid_ticket_and_clash(self):
        """TC-16. Негатив: формат талона, повтор талона и занятое время."""
        message = "Номер талона в формате XX-NNNNN, кабинет от 01 до 30."
        for ticket in ("00-12345", "31-12345", "1-12345", "01-1234", "01-123456", "AB-12345", ""):
            self.assert_rejected(message, ticket=ticket)
        with self.assertRaises(AppointmentError) as parsed:
            parse_ticket("31-12345")
        self.assertEqual(str(parsed.exception), message)

        schedule = self.schedule()
        self.book(schedule=schedule)
        self.assert_rejected(
            "Талон уже записан на приём.",
            schedule=schedule,
            when=datetime(2026, 12, 7, 11, 0),
            ticket="12-12345",
        )
        self.assert_rejected(
            "Это время приёма уже занято.",
            schedule=schedule,
            ticket="12-99999",
        )
        self.assertEqual(len(schedule.appointments), 1)
        self.assertEqual(schedule.appointments[0].ticket, "12-12345")


class FormCases(AppointmentTestCase):
    def setUp(self):
        self.form = AppointmentForm(today=TODAY)
        self.addCleanup(self.form.root.destroy)

    def fill(self, full_name, birth, policy, specialization, when, ticket):
        self.form.name.set(full_name)
        self.form.birth.set(birth if isinstance(birth, str) else birth.strftime("%d.%m.%Y"))
        self.form.policy.set(policy)
        self.form.specialization.set(specialization)
        self.form.when.set(when if isinstance(when, str) else show_when(when))
        self.form.ticket.set(ticket)

    def test_tc09_book_button(self):
        """TC-09. Кнопка «Записаться» показывает талон и время."""
        self.assertEqual(self.form.root.title(), "Записаться на приём")
        self.assertEqual(
            self.form.field_labels,
            (
                "ФИО пациента",
                "Дата рождения",
                "Номер полиса ОМС",
                "Специализация",
                "Дата и время приёма",
                "Номер талона",
            ),
        )
        self.assertEqual(len(self.form.field_labels), 6)
        self.assertEqual(
            [button.cget("text") for button in self.form.buttons],
            ["Записаться", "Отмена"],
        )
        self.assertEqual(
            tuple(self.form.specialization_box.cget("values")),
            ("Терапевт", "Хирург", "Невролог", "Кардиолог", "Окулист", "ЛОР"),
        )
        self.assertEqual(str(self.form.specialization_box.cget("state")), "readonly")

        self.fill(
            "Иванов Иван Иванович",
            date(1990, 3, 15),
            "1234567890123456",
            "Терапевт",
            datetime(2026, 12, 7, 10, 0),
            "12-12345",
        )
        self.form.book_button.invoke()
        self.assertEqual(len(self.form.schedule.appointments), 1)
        saved = self.form.schedule.appointments[0]
        self.assertEqual(saved.ticket, "12-12345")
        self.assertEqual(saved.age, 36)
        self.assertEqual(
            self.form.message.get(),
            "Запись оформлена. Талон 12-12345. Терапевт, 07.12.2026 10:00.",
        )
        self.assertEqual(format_appointment(saved), self.form.message.get())
        self.assertTrue(self.form.root.winfo_exists())

    def test_tc10_cancel_button(self):
        """TC-10. Кнопка «Отмена» очищает форму и не удаляет запись."""
        self.assertEqual(self.form.cancel_button.cget("text"), "Отмена")
        self.fill(
            "Иванов Иван Иванович",
            date(1990, 3, 15),
            "1234567890123456",
            "Терапевт",
            datetime(2026, 12, 7, 10, 0),
            "12-12345",
        )
        self.form.cancel_button.invoke()
        self.assertEqual(self.form.name.get(), "")
        self.assertEqual(self.form.birth.get(), "")
        self.assertEqual(self.form.policy.get(), "")
        self.assertEqual(self.form.specialization.get(), "")
        self.assertEqual(self.form.when.get(), "")
        self.assertEqual(self.form.ticket.get(), "")
        self.assertEqual(self.form.message.get(), "")
        self.assertEqual(self.form.schedule.appointments, ())

        self.fill(
            "Иванов Иван Иванович",
            date(1990, 3, 15),
            "1234567890123456",
            "Терапевт",
            datetime(2026, 12, 7, 10, 0),
            "12-12345",
        )
        self.form.book_button.invoke()
        self.assertEqual(len(self.form.schedule.appointments), 1)
        self.form.cancel_button.invoke()
        self.assertEqual(self.form.name.get(), "")
        self.assertEqual(self.form.message.get(), "")
        self.assertEqual(len(self.form.schedule.appointments), 1)
        self.assertEqual(self.form.schedule.appointments[0].ticket, "12-12345")
        self.assertTrue(self.form.root.winfo_exists())

    def test_tc17_form_rejects_bad_input(self):
        """TC-17. Негатив в окне: ошибка не создаёт запись."""
        self.fill(
            "Иванов1",
            date(1990, 3, 15),
            "1234567890123456",
            "Терапевт",
            datetime(2026, 12, 7, 10, 0),
            "12-12345",
        )
        self.form.book_button.invoke()
        self.assertEqual(
            self.form.message.get(),
            "В ФИО пациента нельзя использовать цифры и спецсимволы.",
        )
        self.assertEqual(self.form.schedule.appointments, ())
        self.assertTrue(self.form.root.winfo_exists())

        self.fill(
            "Иванов Иван Иванович",
            "31.02.1990",
            "1234567890123456",
            "Терапевт",
            "07.12.2026 10:00",
            "12-12345",
        )
        with self.assertRaises(AppointmentError) as bad_birth:
            parse_birth_date("31.02.1990")
        self.form.book_button.invoke()
        self.assertEqual(str(bad_birth.exception), "Дата рождения в формате ДД.ММ.ГГГГ.")
        self.assertEqual(self.form.message.get(), "Дата рождения в формате ДД.ММ.ГГГГ.")
        self.assertEqual(self.form.schedule.appointments, ())

        self.fill(
            "Иванов Иван Иванович",
            date(1990, 3, 15),
            "1234567890123456",
            "Терапевт",
            "07.12.2026 18:00",
            "12-12345",
        )
        self.form.book_button.invoke()
        self.assertEqual(
            self.form.message.get(),
            "Время приёма с 09:00 до 17:30, шаг 30 минут.",
        )
        self.assertEqual(self.form.schedule.appointments, ())

        self.form.cancel_button.invoke()
        self.assertEqual(self.form.message.get(), "")
        self.assertEqual(self.form.ticket.get(), "")


if __name__ == "__main__":
    unittest.main()
