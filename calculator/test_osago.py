#!/usr/bin/env python3
"""Тесты прямого расчёта премии и простого окна."""

from __future__ import annotations

import unittest
from decimal import Decimal

from osago_calc import CalcError, calculate


def rub(value: str) -> Decimal:
    return Decimal(value)


BASE = dict(tb="5000", kt="1,8", kbm="1", kvs="0,94", ko="1", km="1,1", ks="1")


def calc(**overrides):
    data = dict(BASE)
    data.update(overrides)
    return calculate(**data)


class CalculationTests(unittest.TestCase):
    def test_tc01_basic_product(self):
        result = calc()
        self.assertEqual(result.premium, rub("9306.00"))
        self.assertEqual(result.product_text, "9 306,00 = 5 000,00 × 1,8 × 1 × 0,94 × 1 × 1,1 × 1")

    def test_tc02_low_coefficients(self):
        result = calculate(tb="1399", kt="0,82", kbm="0,46", kvs="0,83", ko="1", km="0,6", ks="0,5")
        self.assertEqual(result.premium, rub("131.40"))

    def test_tc03_half_up_rounding(self):
        result = calculate(tb="1500", kt="1,08", kbm="1,17", kvs="1,13", ko="1", km="1,1", ks="0,65")
        self.assertEqual(result.premium, rub("1531.39"))

    def test_tc04_tb_bounds(self):
        self.assertEqual(calc(tb="1399", kt="1", kbm="1", kvs="1", ko="1", km="1", ks="1").premium, rub("1399.00"))
        self.assertEqual(calc(tb="8665", kt="1", kbm="1", kvs="1", ko="1", km="1", ks="1").premium, rub("8665.00"))

    def test_tc05_tb_outside(self):
        with self.assertRaises(CalcError) as low:
            calc(tb="1398,99")
        with self.assertRaises(CalcError) as high:
            calc(tb="8665,01")
        self.assertIn("1 399 до 8 665", str(low.exception))
        self.assertIn("1 399 до 8 665", str(high.exception))

    def test_tc06_kt_bounds(self):
        self.assertEqual(calc(tb="2000", kt="0,82", kbm="1", kvs="1", ko="1", km="1", ks="1").premium, rub("1640.00"))
        self.assertEqual(calc(tb="2000", kt="1,8", kbm="1", kvs="1", ko="1", km="1", ks="1").premium, rub("3600.00"))

    def test_tc07_kt_outside(self):
        with self.assertRaises(CalcError) as low:
            calc(kt="0,81")
        with self.assertRaises(CalcError) as high:
            calc(kt="1,81")
        self.assertIn("КТ", str(low.exception))
        self.assertIn("КТ", str(high.exception))

    def test_tc08_kbm_and_kvs_bounds(self):
        ones = dict(tb="2000", kt="1", ko="1", km="1", ks="1")
        self.assertEqual(calc(**ones, kbm="0,46", kvs="1").premium, rub("920.00"))
        self.assertEqual(calc(**ones, kbm="3,92", kvs="1").premium, rub("7840.00"))
        self.assertEqual(calc(**ones, kbm="1", kvs="0,83").premium, rub("1660.00"))
        self.assertEqual(calc(**ones, kbm="1", kvs="2,27").premium, rub("4540.00"))
        with self.assertRaises(CalcError):
            calc(**ones, kbm="0,45", kvs="1")
        with self.assertRaises(CalcError):
            calc(**ones, kbm="1", kvs="2,28")

    def test_tc09_ko_km_ks_bounds(self):
        ones = dict(tb="2000", kt="1", kbm="1", kvs="1")
        self.assertEqual(calc(**ones, ko="1", km="1", ks="1").premium, rub("2000.00"))
        self.assertEqual(calc(**ones, ko="3,16", km="1", ks="1").premium, rub("6320.00"))
        self.assertEqual(calc(**ones, ko="1", km="0,6", ks="1").premium, rub("1200.00"))
        self.assertEqual(calc(**ones, ko="1", km="1,6", ks="1").premium, rub("3200.00"))
        self.assertEqual(calc(**ones, ko="1", km="1", ks="0,5").premium, rub("1000.00"))
        with self.assertRaises(CalcError):
            calc(**ones, ko="0,99", km="1", ks="1")
        with self.assertRaises(CalcError):
            calc(**ones, ko="1", km="1,61", ks="1")
        with self.assertRaises(CalcError):
            calc(**ones, ko="1", km="1", ks="0,49")

    def test_tc10_empty_fields(self):
        with self.assertRaises(CalcError) as error:
            calc(tb="  ")
        self.assertEqual(str(error.exception), "Введите базовую ставку ТБ.")
        with self.assertRaises(CalcError) as later:
            calc(ks="")
        self.assertEqual(str(later.exception), "Введите коэффициент КС.")

    def test_tc11_letters(self):
        with self.assertRaises(CalcError) as error:
            calc(tb="абв")
        self.assertIn("числом", str(error.exception))
        with self.assertRaises(CalcError):
            calc(km="12a")

    def test_tc12_negative_and_zero(self):
        with self.assertRaises(CalcError):
            calc(tb="-10")
        with self.assertRaises(CalcError):
            calc(km="0")
        with self.assertRaises(CalcError):
            calc(kt="-0,1")

    def test_tc13_comma_spaces_and_extra_decimals(self):
        result = calc(tb="1 399,50")
        self.assertEqual(result.premium, rub("2604.75"))
        with self.assertRaises(CalcError) as error:
            calc(tb="5000,001")
        self.assertEqual(str(error.exception), "Не больше двух знаков после запятой.")

    def test_tc14_first_empty_field_stops_the_loop(self):
        with self.assertRaises(CalcError) as error:
            calculate(tb="", kt="", kbm="1", kvs="1", ko="1", km="1", ks="1")
        self.assertIn("базовую ставку", str(error.exception))


class GuiTests(unittest.TestCase):
    def setUp(self):
        from app import OsagoApp

        self.app = OsagoApp()
        self.app.update_idletasks()

    def tearDown(self):
        self.app.destroy()

    def fill(self, **overrides):
        data = dict(BASE)
        data.update(overrides)
        for key, value in data.items():
            entry = self.app.entries[key]
            entry.delete(0, "end")
            entry.insert(0, value)

    def test_tc15_gui_calculate_and_clear(self):
        self.fill()
        self.app.calculate_clicked()
        self.assertIn("9 306,00", self.app.premium_label.cget("text"))
        self.assertIn("×", self.app.product_label.cget("text"))
        self.assertEqual(self.app.status_label.cget("text"), "")
        self.app.clear_clicked()
        self.assertEqual(self.app.entries["tb"].get(), "")
        self.assertIn("—", self.app.premium_label.cget("text"))
        self.assertEqual(self.app.product_label.cget("text"), "")

    def test_tc16_gui_error_is_a_label(self):
        self.fill(tb="")
        self.app.calculate_clicked()
        self.assertIn("Введите базовую ставку", self.app.status_label.cget("text"))
        self.assertIn("—", self.app.premium_label.cget("text"))
        self.assertEqual(self.app.product_label.cget("text"), "")


if __name__ == "__main__":
    unittest.main()
