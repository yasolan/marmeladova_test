"""Тесты бронирования номера. Сначала они, потом реализация.

Сегодня в тестах зафиксировано: 06.12.2026.
Сутки = дата выезда минус дата заезда.
Сумма посчитана отдельно: цена суток × сутки, от 7 суток скидка 10%.
Число гостей на цену не влияет.

Классы и границы:
ФИО — пусто, одна буква, 50 и 51 символ, цифра, спецсимвол, пробелы по краям.
Заезд — вчера, сегодня, сегодня+365, сегодня+366.
Выезд — раньше заезда, в тот же день, 1, 6, 7, 30 и 31 сутки.
Категория — ровно четыре цены и значение вне списка.
Гости — 0, 1, 4, 5 для Стандарт/Комфорт; 0, 1, 6, 7 для Люкс/Семейный.
Номер — BR- и 6 цифр, следующий номер другой.
Кнопки — «Забронировать» и «Отмена».
"""

import unittest
from datetime import date, timedelta

from hotel_booking.booking import (
    BookingError,
    HotelBooking,
    format_booking,
    parse_date,
    parse_guests,
)
from hotel_booking.gui import BookingForm

TODAY = date(2026, 12, 6)

BASE = {
    "full_name": "Иванов Иван Иванович",
    "check_in": TODAY + timedelta(days=10),
    "check_out": TODAY + timedelta(days=13),
    "category": "Стандарт",
    "guests": 2,
}


def show(day):
    return day.strftime("%d.%m.%Y")


class BookingTestCase(unittest.TestCase):
    def hotel(self, issued=None):
        return HotelBooking(today=TODAY, issued=issued)

    def book(self, hotel=None, **overrides):
        data = dict(BASE)
        data.update(overrides)
        target = self.hotel() if hotel is None else hotel
        return target, target.book(**data)

    def assert_booked(
        self,
        result,
        hotel,
        *,
        number="BR-000001",
        full_name,
        check_in,
        check_out,
        category,
        guests,
        nights,
        price,
        discount,
        total,
    ):
        self.assertEqual(result.number, number)
        self.assertRegex(result.number, r"^BR-\d{6}$")
        self.assertEqual(result.full_name, full_name)
        self.assertEqual(result.check_in, check_in)
        self.assertEqual(result.check_out, check_out)
        self.assertEqual(result.category, category)
        self.assertEqual(result.guests, guests)
        self.assertEqual(result.nights, nights)
        self.assertEqual(result.price_per_night, price)
        self.assertEqual(result.discount_percent, discount)
        self.assertEqual(result.total, total)
        self.assertEqual(hotel.bookings, (result,))
        self.assertEqual(len({item.number for item in hotel.bookings}), len(hotel.bookings))

    def assert_rejected(self, message, hotel=None, **overrides):
        target = self.hotel() if hotel is None else hotel
        data = dict(BASE)
        data.update(overrides)
        with self.assertRaises(BookingError) as caught:
            target.book(**data)
        self.assertEqual(str(caught.exception), message)
        self.assertEqual(target.bookings, ())
        return target


class BookingCases(BookingTestCase):
    def test_tc01_standard_three_nights(self):
        """TC-01. Обычная бронь, Стандарт, без скидки."""
        check_in = TODAY + timedelta(days=10)
        check_out = TODAY + timedelta(days=13)
        hotel, result = self.book()
        # 3 000 × 3 = 9 000. Три суток меньше семи, скидки нет.
        self.assert_booked(
            result,
            hotel,
            full_name="Иванов Иван Иванович",
            check_in=check_in,
            check_out=check_out,
            category="Стандарт",
            guests=2,
            nights=3,
            price=3000,
            discount=0,
            total=9000,
        )

    def test_tc02_check_in_today_one_night(self):
        """TC-02. Заезд сегодня, одни сутки, Комфорт, один гость."""
        hotel, result = self.book(
            full_name="Петров Пётр Петрович",
            check_in=TODAY,
            check_out=TODAY + timedelta(days=1),
            category="Комфорт",
            guests=1,
        )
        # 5 000 × 1 = 5 000. Границы: заезд = сегодня, срок = 1, гости = 1.
        self.assert_booked(
            result,
            hotel,
            full_name="Петров Пётр Петрович",
            check_in=TODAY,
            check_out=TODAY + timedelta(days=1),
            category="Комфорт",
            guests=1,
            nights=1,
            price=5000,
            discount=0,
            total=5000,
        )

    def test_tc03_check_in_plus_365_and_six_guests(self):
        """TC-03. Заезд через 365 дней, шесть гостей в Люкс и Семейный."""
        check_in = TODAY + timedelta(days=365)
        check_out = check_in + timedelta(days=1)
        hotel, result = self.book(
            full_name="Сидорова Мария Сергеевна",
            check_in=check_in,
            check_out=check_out,
            category="Люкс",
            guests=6,
        )
        # 10 000 × 1 = 10 000. Заезд включительно «не позже чем через 365 дней».
        self.assert_booked(
            result,
            hotel,
            full_name="Сидорова Мария Сергеевна",
            check_in=check_in,
            check_out=check_out,
            category="Люкс",
            guests=6,
            nights=1,
            price=10000,
            discount=0,
            total=10000,
        )
        family_hotel, family = self.book(
            full_name="Сидорова Мария Сергеевна",
            check_in=check_in,
            check_out=check_out,
            category="Семейный",
            guests=6,
        )
        # Та же верхняя граница гостей у «Семейный»: 7 000 × 1 = 7 000.
        self.assert_booked(
            family,
            family_hotel,
            full_name="Сидорова Мария Сергеевна",
            check_in=check_in,
            check_out=check_out,
            category="Семейный",
            guests=6,
            nights=1,
            price=7000,
            discount=0,
            total=7000,
        )

    def test_tc04_seven_nights_discount(self):
        """TC-04. Семь суток, скидка 10%, Семейный."""
        check_in = TODAY
        check_out = TODAY + timedelta(days=7)
        hotel, result = self.book(
            full_name="Кузнецов Олег Игоревич",
            check_in=check_in,
            check_out=check_out,
            category="Семейный",
            guests=1,
        )
        # 7 000 × 7 = 49 000. Скидка 10%: 49 000 × 0,9 = 44 100.
        self.assert_booked(
            result,
            hotel,
            full_name="Кузнецов Олег Игоревич",
            check_in=check_in,
            check_out=check_out,
            category="Семейный",
            guests=1,
            nights=7,
            price=7000,
            discount=10,
            total=44100,
        )
        self.assertEqual(
            format_booking(result),
            "Бронь BR-000001. 7 сут. × 7 000 ₽, скидка 10%. Итого 44 100 ₽.",
        )

    def test_tc05_six_nights_no_discount(self):
        """TC-05. Шесть суток без скидки, четыре гостя Стандарт и Комфорт."""
        check_in = TODAY + timedelta(days=4)
        check_out = TODAY + timedelta(days=10)
        hotel, result = self.book(
            full_name="Орлова Елена Викторовна",
            check_in=check_in,
            check_out=check_out,
            category="Стандарт",
            guests=4,
        )
        # 3 000 × 6 = 18 000. Шесть суток — скидки ещё нет. Гости = 4, верх Стандарт.
        self.assert_booked(
            result,
            hotel,
            full_name="Орлова Елена Викторовна",
            check_in=check_in,
            check_out=check_out,
            category="Стандарт",
            guests=4,
            nights=6,
            price=3000,
            discount=0,
            total=18000,
        )
        same_price, one_guest = self.book(
            full_name="Орлова Елена Викторовна",
            check_in=check_in,
            check_out=check_out,
            category="Стандарт",
            guests=1,
        )
        # Один гость при тех же сутках: сумма та же, гости цену не меняют.
        self.assertEqual(one_guest.total, 18000)
        self.assertEqual(one_guest.discount_percent, 0)
        self.assertEqual(len(same_price.bookings), 1)

        comfort, comfort_result = self.book(
            full_name="Орлова Елена Викторовна",
            check_in=check_in,
            check_out=check_out,
            category="Комфорт",
            guests=4,
        )
        # 5 000 × 6 = 30 000. Верх гостей для Комфорт тоже 4, скидки нет.
        self.assert_booked(
            comfort_result,
            comfort,
            full_name="Орлова Елена Викторовна",
            check_in=check_in,
            check_out=check_out,
            category="Комфорт",
            guests=4,
            nights=6,
            price=5000,
            discount=0,
            total=30000,
        )

    def test_tc06_thirty_nights_all_categories(self):
        """TC-06. Тридцать суток по всем категориям, скидка 10%."""
        check_in = TODAY
        check_out = TODAY + timedelta(days=30)
        expected = (
            ("Стандарт", 3000, 81000),
            ("Комфорт", 5000, 135000),
            ("Люкс", 10000, 270000),
            ("Семейный", 7000, 189000),
        )
        for category, price, total in expected:
            hotel, result = self.book(
                full_name="Волков Андрей Павлович",
                check_in=check_in,
                check_out=check_out,
                category=category,
                guests=1,
            )
            # цена × 30 × 0,9. 30 суток — верхняя граница срока.
            self.assert_booked(
                result,
                hotel,
                full_name="Волков Андрей Павлович",
                check_in=check_in,
                check_out=check_out,
                category=category,
                guests=1,
                nights=30,
                price=price,
                discount=10,
                total=total,
            )
        self.assertEqual(
            format_booking(result),
            "Бронь BR-000001. 30 сут. × 7 000 ₽, скидка 10%. Итого 189 000 ₽.",
        )

    def test_tc07_name_length_and_spaces(self):
        """TC-07. ФИО: одна буква, 50 символов, пробелы по краям."""
        long_name = "А" * 50
        check_in = TODAY + timedelta(days=14)
        check_out = check_in + timedelta(days=2)
        hotel, result = self.book(
            full_name=long_name,
            check_in=check_in,
            check_out=check_out,
            category="Люкс",
            guests=3,
        )
        # 10 000 × 2 = 20 000. Длина 50 ещё входит.
        self.assertEqual(len(result.full_name), 50)
        self.assert_booked(
            result,
            hotel,
            full_name=long_name,
            check_in=check_in,
            check_out=check_out,
            category="Люкс",
            guests=3,
            nights=2,
            price=10000,
            discount=0,
            total=20000,
        )

        padded, padded_result = self.book(
            full_name="  Иванов Иван Иванович  ",
        )
        self.assertEqual(padded_result.full_name, "Иванов Иван Иванович")
        self.assertEqual(padded_result.total, 9000)

        one, one_result = self.book(full_name="Я", guests=1)
        self.assertEqual(one_result.full_name, "Я")
        # 3 000 × 3 = 9 000. Одна буква — нижняя граница непустого ФИО.
        self.assertEqual(one_result.total, 9000)
        self.assertEqual(len(one.bookings), 1)

    def test_tc08_four_category_prices(self):
        """TC-08. Четыре категории, двое суток, один гость, без скидки."""
        check_in = TODAY + timedelta(days=10)
        check_out = TODAY + timedelta(days=12)
        expected = (
            ("Стандарт", 3000, 6000),
            ("Комфорт", 5000, 10000),
            ("Люкс", 10000, 20000),
            ("Семейный", 7000, 14000),
        )
        for category, price, total in expected:
            hotel, result = self.book(
                full_name="Новикова Ирина Олеговна",
                check_in=check_in,
                check_out=check_out,
                category=category,
                guests=1,
            )
            # Двое суток меньше семи: цена × 2, без скидки.
            self.assert_booked(
                result,
                hotel,
                full_name="Новикова Ирина Олеговна",
                check_in=check_in,
                check_out=check_out,
                category=category,
                guests=1,
                nights=2,
                price=price,
                discount=0,
                total=total,
            )

    def test_tc09_unique_booking_numbers(self):
        """TC-09. Номер BR-NNNNNN, вторая бронь и занятые номера."""
        hotel = self.hotel()
        _, first = self.book(hotel=hotel)
        _, second = self.book(
            hotel=hotel,
            full_name="Петров Пётр Петрович",
            check_in=TODAY,
            check_out=TODAY + timedelta(days=1),
            category="Комфорт",
            guests=1,
        )
        self.assertEqual(first.number, "BR-000001")
        self.assertEqual(second.number, "BR-000002")
        self.assertRegex(first.number, r"^BR-\d{6}$")
        self.assertRegex(second.number, r"^BR-\d{6}$")
        self.assertNotEqual(first.number, second.number)
        self.assertEqual(tuple(item.number for item in hotel.bookings), ("BR-000001", "BR-000002"))

        skipped = self.hotel(issued=["BR-000001", "BR-000002"])
        _, skipped_result = self.book(hotel=skipped)
        # BR-000001 и BR-000002 уже заняты, берётся следующий свободный.
        self.assertEqual(skipped_result.number, "BR-000003")
        self.assertEqual(tuple(item.number for item in skipped.bookings), ("BR-000003",))

    def test_tc12_invalid_names(self):
        """TC-12. Негатив: цифра, спецсимвол, пустое ФИО, 51 символ."""
        cases = (
            ("Иванов Иван 2", "В ФИО нельзя использовать цифры и спецсимволы."),
            ("Иванов Иван!", "В ФИО нельзя использовать цифры и спецсимволы."),
            ("Анна-Мария", "В ФИО нельзя использовать цифры и спецсимволы."),
            ("Иванов И.И.", "В ФИО нельзя использовать цифры и спецсимволы."),
            ("", "Укажите ФИО."),
            ("   ", "Укажите ФИО."),
            ("А" * 51, "ФИО не длиннее 50 символов."),
        )
        for full_name, message in cases:
            self.assert_rejected(message, full_name=full_name)

        hotel = self.assert_rejected(
            "В ФИО нельзя использовать цифры и спецсимволы.",
            full_name="Иванов1",
        )
        # Отказ не занимает номер: следующая верная бронь снова BR-000001.
        _, result = self.book(hotel=hotel)
        self.assertEqual(result.number, "BR-000001")
        self.assertEqual(result.total, 9000)

    def test_tc13_check_in_outside_year(self):
        """TC-13. Негатив: заезд вчера и через 366 дней."""
        self.assert_rejected(
            "Дата заезда не раньше сегодня.",
            full_name="Петров Пётр Петрович",
            check_in=TODAY - timedelta(days=1),
            check_out=TODAY + timedelta(days=1),
            category="Комфорт",
            guests=1,
        )
        late = TODAY + timedelta(days=366)
        self.assert_rejected(
            "Дата заезда не позже чем через 365 дней.",
            full_name="Петров Пётр Петрович",
            check_in=late,
            check_out=late + timedelta(days=1),
            category="Комфорт",
            guests=1,
        )
        self.assert_rejected(
            "Дата заезда в формате даты.",
            check_in="06.12.2026",
            check_out=TODAY + timedelta(days=1),
        )
        self.assert_rejected(
            "Дата выезда в формате даты.",
            check_out="07.12.2026",
        )

    def test_tc14_checkout_not_after_check_in(self):
        """TC-14. Негатив: выезд не позже заезда и 31 сутки."""
        same = TODAY + timedelta(days=4)
        self.assert_rejected(
            "Дата выезда строго позже даты заезда.",
            check_in=same,
            check_out=same,
        )
        self.assert_rejected(
            "Дата выезда строго позже даты заезда.",
            check_in=TODAY + timedelta(days=14),
            check_out=TODAY + timedelta(days=12),
        )
        self.assert_rejected(
            "Срок проживания не больше 30 дней.",
            check_in=TODAY,
            check_out=TODAY + timedelta(days=31),
        )

    def test_tc15_category_not_in_list(self):
        """TC-15. Негатив: категория не из списка."""
        message = "Категория должна быть одной из: Стандарт, Комфорт, Люкс, Семейный."
        for category in ("Эконом", "стандарт", "", "Люкс ", "Семейный."):
            self.assert_rejected(message, category=category)

    def test_tc16_guests_out_of_range(self):
        """TC-16. Негатив: гости вне диапазона категории."""
        ranged = (
            ("Стандарт", 0, "Для категории «Стандарт» число гостей от 1 до 4."),
            ("Стандарт", 5, "Для категории «Стандарт» число гостей от 1 до 4."),
            ("Комфорт", 0, "Для категории «Комфорт» число гостей от 1 до 4."),
            ("Комфорт", 5, "Для категории «Комфорт» число гостей от 1 до 4."),
            ("Люкс", 0, "Для категории «Люкс» число гостей от 1 до 6."),
            ("Люкс", 7, "Для категории «Люкс» число гостей от 1 до 6."),
            ("Семейный", 0, "Для категории «Семейный» число гостей от 1 до 6."),
            ("Семейный", 7, "Для категории «Семейный» число гостей от 1 до 6."),
        )
        for category, guests, message in ranged:
            self.assert_rejected(message, category=category, guests=guests)
        for guests in (True, "2", 2.5):
            self.assert_rejected("Число гостей — целое число.", guests=guests)


class FormCases(BookingTestCase):
    def setUp(self):
        self.form = BookingForm(today=TODAY)
        self.addCleanup(self.form.root.destroy)

    def fill(self, full_name, check_in, check_out, category, guests):
        self.form.name.set(full_name)
        self.form.check_in.set(check_in if isinstance(check_in, str) else show(check_in))
        self.form.check_out.set(check_out if isinstance(check_out, str) else show(check_out))
        self.form.category.set(category)
        self.form.guests.set(guests if isinstance(guests, str) else str(guests))

    def test_tc10_book_button(self):
        """TC-10. Кнопка «Забронировать» показывает номер и сумму."""
        self.assertEqual(self.form.root.title(), "Забронировать номер")
        self.assertEqual(
            self.form.field_labels,
            ("ФИО", "Дата заезда", "Дата выезда", "Категория", "Гостей"),
        )
        self.assertEqual(
            [button.cget("text") for button in self.form.buttons],
            ["Забронировать", "Отмена"],
        )
        self.assertEqual(
            tuple(self.form.category_box.cget("values")),
            ("Стандарт", "Комфорт", "Люкс", "Семейный"),
        )
        self.assertEqual(str(self.form.category_box.cget("state")), "readonly")

        self.fill(
            "Иванов Иван Иванович",
            TODAY + timedelta(days=10),
            TODAY + timedelta(days=13),
            "Стандарт",
            2,
        )
        self.form.book_button.invoke()

        self.assertEqual(len(self.form.hotel.bookings), 1)
        booked = self.form.hotel.bookings[0]
        self.assertEqual(booked.number, "BR-000001")
        self.assertEqual(booked.total, 9000)
        self.assertEqual(booked.discount_percent, 0)
        self.assertEqual(
            self.form.message.get(),
            "Бронь BR-000001. 3 сут. × 3 000 ₽, скидки нет. Итого 9 000 ₽.",
        )
        self.assertTrue(self.form.root.winfo_exists())

    def test_tc11_cancel_button(self):
        """TC-11. Кнопка «Отмена» очищает форму и не удаляет бронь."""
        self.assertEqual(self.form.cancel_button.cget("text"), "Отмена")
        self.fill(
            "Иванов Иван Иванович",
            TODAY + timedelta(days=10),
            TODAY + timedelta(days=13),
            "Стандарт",
            2,
        )
        self.form.cancel_button.invoke()
        self.assertEqual(self.form.name.get(), "")
        self.assertEqual(self.form.check_in.get(), "")
        self.assertEqual(self.form.check_out.get(), "")
        self.assertEqual(self.form.category.get(), "")
        self.assertEqual(self.form.guests.get(), "")
        self.assertEqual(self.form.message.get(), "")
        self.assertEqual(self.form.hotel.bookings, ())

        self.fill(
            "Иванов Иван Иванович",
            TODAY + timedelta(days=10),
            TODAY + timedelta(days=13),
            "Стандарт",
            2,
        )
        self.form.book_button.invoke()
        self.assertEqual(len(self.form.hotel.bookings), 1)
        self.form.cancel_button.invoke()
        self.assertEqual(self.form.name.get(), "")
        self.assertEqual(self.form.message.get(), "")
        self.assertEqual(len(self.form.hotel.bookings), 1)
        self.assertEqual(self.form.hotel.bookings[0].number, "BR-000001")
        self.assertTrue(self.form.root.winfo_exists())

    def test_tc17_form_rejects_bad_input(self):
        """TC-17. Негатив в окне: ошибка не создаёт бронь."""
        self.fill("Иванов1", TODAY + timedelta(days=10), TODAY + timedelta(days=13), "Стандарт", 2)
        self.form.book_button.invoke()
        self.assertEqual(self.form.message.get(), "В ФИО нельзя использовать цифры и спецсимволы.")
        self.assertEqual(self.form.hotel.bookings, ())
        self.assertTrue(self.form.root.winfo_exists())

        self.fill(
            "Иванов Иван Иванович",
            "31.02.2026",
            show(TODAY + timedelta(days=13)),
            "Стандарт",
            2,
        )
        with self.assertRaises(BookingError) as bad_date:
            parse_date("31.02.2026")
        self.form.book_button.invoke()
        self.assertEqual(str(bad_date.exception), "Дата в формате ДД.ММ.ГГГГ.")
        self.assertEqual(self.form.message.get(), "Дата в формате ДД.ММ.ГГГГ.")
        self.assertEqual(self.form.hotel.bookings, ())

        self.fill(
            "Иванов Иван Иванович",
            "6.12.2026",
            show(TODAY + timedelta(days=1)),
            "Комфорт",
            1,
        )
        self.form.book_button.invoke()
        self.assertEqual(self.form.message.get(), "Дата в формате ДД.ММ.ГГГГ.")

        self.fill("Иванов Иван Иванович", TODAY, TODAY + timedelta(days=1), "Комфорт", "два")
        with self.assertRaises(BookingError) as bad_guests:
            parse_guests("два")
        self.form.book_button.invoke()
        self.assertEqual(str(bad_guests.exception), "Число гостей — целое число.")
        self.assertEqual(self.form.message.get(), str(bad_guests.exception))
        self.assertEqual(self.form.hotel.bookings, ())

        self.form.cancel_button.invoke()
        self.assertEqual(self.form.message.get(), "")
        self.assertEqual(self.form.name.get(), "")


if __name__ == "__main__":
    unittest.main()
