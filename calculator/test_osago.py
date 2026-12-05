#!/usr/bin/env python3
"""Прогон тест-кейсов калькулятора ОСАГО.

Ожидаемые суммы посчитаны отдельно от модуля, произведением Decimal,
и округлены до копеек половиной вверх. Тест не подгоняет ожидание под код:
если произведение в модуле другое, кейс будет Fail.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import osago_calc as calc
from osago_calc import CalcError, Driver


def rub(value: str) -> Decimal:
    return Decimal(value)


class CalculationTests(unittest.TestCase):
    def premium(self, **kwargs):
        params = dict(
            territory="Москва",
            limited=True,
            drivers=[Driver(36, 4, "4")],
            months=12,
            taxi=False,
        )
        params.update(kwargs)
        horsepower = params.pop("horsepower")
        tb = params.pop("tb")
        return calc.calculate(tb, horsepower=horsepower, **params)

    def test_tc01_basic_moscow(self):
        # 5000 × 1,8 × 1 × 0,94 × 1 × 1,1 × 1 = 9306,00
        result = self.premium(
            tb=rub("5000"),
            territory="Москва",
            horsepower=rub("100"),
            drivers=[Driver(35, 10, "4")],
            months=12,
        )
        self.assertEqual(result.premium, rub("9306.00"))
        self.assertEqual(result.kvs, rub("0.94"))
        self.assertEqual(result.km, rub("1.1"))
        self.assertEqual(result.product_text(), "9 306,00 = 5 000,00 × 1,8 × 1 × 0,94 × 1 × 1,1 × 1")

    def test_tc02_unlimited(self):
        # 2000 × 1,8 × 1,17 × 1 × 3,16 × 1,6 × 1 = 21295,872 → 21295,87
        result = self.premium(
            tb=rub("2000"),
            horsepower=rub("151"),
            limited=False,
            drivers=[Driver(19, 0, "M")],
        )
        self.assertEqual(result.premium, rub("21295.87"))
        self.assertEqual(result.kbm, rub("1.17"))
        self.assertEqual(result.kvs, rub("1"))
        self.assertEqual(result.ko, rub("3.16"))
        self.assertEqual(result.km, rub("1.6"))

    def test_tc03_two_drivers_take_max(self):
        # максимум КБМ = 1 (класс 4), максимум КВС = 2,27
        # 4500 × 1,64 × 1 × 2,27 × 1 × 1,4 × 0,7 = 16417,548 → 16417,55
        result = self.premium(
            tb=rub("4500"),
            territory="Санкт-Петербург",
            horsepower=rub("130"),
            months=6,
            drivers=[Driver(40, 15, "13"), Driver(19, 0, "4")],
        )
        self.assertEqual(result.kbm, rub("1"))
        self.assertEqual(result.kvs, rub("2.27"))
        self.assertEqual(result.premium, rub("16417.55"))

    def test_tc04_low_seasonal(self):
        # 1399 × 0,82 × 0,46 × 0,83 × 1 × 0,6 × 0,5 = 131,3979972 → 131,40
        result = self.premium(
            tb=rub("1399"),
            territory="Севастополь",
            horsepower=rub("50"),
            months=3,
            drivers=[Driver(65, 20, "13")],
        )
        self.assertEqual(result.kt, rub("0.82"))
        self.assertEqual(result.kbm, rub("0.46"))
        self.assertEqual(result.kvs, rub("0.83"))
        self.assertEqual(result.km, rub("0.6"))
        self.assertEqual(result.ks, rub("0.5"))
        self.assertEqual(result.premium, rub("131.40"))

    def test_tc05_tb_bounds_personal(self):
        # КВС = 1 при возрасте 36 и стаже 4; КМ = 1 при 60 л. с.
        # 1399 × 1,8 = 2518,20; 8665 × 1,8 = 15597,00
        low = self.premium(tb=rub("1399"), horsepower=rub("60"))
        high = self.premium(tb=rub("8665"), horsepower=rub("60"))
        self.assertEqual(low.premium, rub("2518.20"))
        self.assertEqual(high.premium, rub("15597.00"))

    def test_tc06_tb_outside_personal(self):
        with self.assertRaises(CalcError) as low:
            self.premium(tb=rub("1398.99"), horsepower=rub("60"))
        with self.assertRaises(CalcError) as high:
            self.premium(tb=rub("8665.01"), horsepower=rub("60"))
        self.assertIn("1 399", str(low.exception))
        self.assertIn("8 665", str(high.exception))

    def test_tc07_taxi_bounds(self):
        # 1267 × 1,8 × 1,17 × 1 × 3,16 × 1,6 = 13490,934912 → 13490,93
        # 18119 × 1,8 = 32614,20 при единичных КБМ, КВС, КО, КМ, КС и КТ Москвы
        low = self.premium(
            tb=rub("1267"),
            taxi=True,
            horsepower=rub("151"),
            limited=False,
        )
        high = self.premium(tb=rub("18119"), taxi=True, horsepower=rub("60"))
        self.assertEqual(low.premium, rub("13490.93"))
        self.assertEqual(high.premium, rub("32614.20"))
        with self.assertRaises(CalcError) as below:
            self.premium(tb=rub("1266.99"), taxi=True, horsepower=rub("60"))
        with self.assertRaises(CalcError) as above:
            self.premium(tb=rub("18119.01"), taxi=True, horsepower=rub("60"))
        self.assertIn("1 267", str(below.exception))
        self.assertIn("18 119", str(above.exception))

    def test_tc08_power_boundaries(self):
        expected = (
            (Decimal("50"), Decimal("0.6"), Decimal("2160.00")),
            (Decimal("50.01"), Decimal("1"), Decimal("3600.00")),
            (Decimal("70"), Decimal("1"), Decimal("3600.00")),
            (Decimal("70.01"), Decimal("1.1"), Decimal("3960.00")),
            (Decimal("100"), Decimal("1.1"), Decimal("3960.00")),
            (Decimal("100.01"), Decimal("1.2"), Decimal("4320.00")),
            (Decimal("120"), Decimal("1.2"), Decimal("4320.00")),
            (Decimal("120.01"), Decimal("1.4"), Decimal("5040.00")),
            (Decimal("150"), Decimal("1.4"), Decimal("5040.00")),
            (Decimal("150.01"), Decimal("1.6"), Decimal("5760.00")),
        )
        # 2000 × 1,8 × 1 × 1 × 1 × КМ × 1 = 3600 × КМ
        for hp, km, money in expected:
            with self.subTest(hp=hp):
                self.assertEqual(calc.power_coefficient(hp), km)
                result = self.premium(tb=rub("2000"), horsepower=hp)
                self.assertEqual(result.premium, money)

    def test_tc09_kvs_bands_and_empty_cells(self):
        samples = (
            (18, 0, "2.27"),
            (21, 0, "2.27"),
            (21, 1, "1.92"),
            (22, 0, "1.88"),
            (24, 7, "1.09"),
            (25, 9, "1.07"),
            (29, 10, "1.02"),
            (30, 15, "0.95"),
            (34, 15, "0.95"),
            (35, 3, "1"),
            (39, 14, "0.94"),
            (40, 15, "0.91"),
            (49, 2, "1.43"),
            (50, 0, "1.46"),
            (59, 15, "0.86"),
            (60, 0, "1.43"),
            (100, 15, "0.83"),
        )
        for age, experience, kvs in samples:
            with self.subTest(age=age, experience=experience):
                self.assertEqual(calc.kvs_coefficient(age, experience), Decimal(kvs))
        for age, experience in ((19, 10), (24, 12), (29, 15)):
            with self.subTest(empty=(age, experience)):
                with self.assertRaises(CalcError) as caught:
                    calc.kvs_coefficient(age, experience)
                self.assertIn("не установлен", str(caught.exception))
        with self.assertRaises(CalcError):
            calc.kvs_coefficient(17, 0)
        with self.assertRaises(CalcError):
            calc.kvs_coefficient(101, 10)

    def test_tc10_four_drivers_and_fifth_rejected(self):
        # КБМ max 1,76 (класс 2), КВС max 1,88 (23 года, стаж 0)
        # 3200 × 1,36 × 1,76 × 1,88 × 1 × 1,4 × 0,9 = 18143,870976 → 18143,87
        drivers = [
            Driver(40, 20, "13"),
            Driver(35, 2, "5"),
            Driver(23, 0, "2"),
            Driver(50, 16, "6"),
        ]
        result = self.premium(
            tb=rub("3200"),
            territory="Владивосток",
            horsepower=rub("140"),
            months=8,
            drivers=drivers,
        )
        self.assertEqual(result.kbm, rub("1.76"))
        self.assertEqual(result.kvs, rub("1.88"))
        self.assertEqual(result.premium, rub("18143.87"))
        with self.assertRaises(CalcError) as extra:
            self.premium(tb=rub("3200"), horsepower=rub("140"), drivers=drivers + [Driver(40, 10, "4")])
        self.assertIn("4", str(extra.exception))

    def test_tc11_empty_values(self):
        with self.assertRaises(CalcError) as empty_tb:
            calc.parse_decimal("", "Введите базовую ставку ТБ.", "Базовая ставка должна быть числом.")
        self.assertEqual(str(empty_tb.exception), "Введите базовую ставку ТБ.")
        with self.assertRaises(CalcError):
            self.premium(tb=rub("2000"), horsepower=rub("80"), drivers=[])
        with self.assertRaises(CalcError) as months:
            calc.usage_coefficient(0)
        self.assertIn("от 3 до 12", str(months.exception))

    def test_tc12_letters(self):
        with self.assertRaises(CalcError) as tb:
            calc.parse_decimal("абв", "Введите базовую ставку ТБ.", "Базовая ставка должна быть числом.")
        self.assertEqual(str(tb.exception), "Базовая ставка должна быть числом.")
        with self.assertRaises(CalcError):
            calc.parse_decimal("12a", "Введите мощность двигателя.", "Мощность должна быть числом больше 0.")
        with self.assertRaises(CalcError):
            calc.parse_int("два", "У водителя 1 укажите возраст целым числом от 18 до 100.")

    def test_tc13_negative(self):
        with self.assertRaises(CalcError) as power:
            calc.power_coefficient(Decimal("-5"))
        self.assertIn("больше 0", str(power.exception))
        with self.assertRaises(CalcError):
            calc.kvs_coefficient(30, -1)
        with self.assertRaises(CalcError) as age:
            self.premium(tb=rub("2000"), horsepower=rub("80"), drivers=[Driver(17, 0, "4")])
        self.assertIn("от 18 до 100", str(age.exception))

    def test_tc14_zero_power_is_not_division_by_zero(self):
        with self.assertRaises(CalcError) as caught:
            calc.power_coefficient(Decimal("0"))
        self.assertNotIsInstance(caught.exception, ZeroDivisionError)
        self.assertIn("больше 0", str(caught.exception))
        with self.assertRaises(CalcError) as kw:
            calc.kilowatts_to_hp(Decimal("0"))
        self.assertNotIsInstance(kw.exception, ZeroDivisionError)

    def test_tc15_kilowatts(self):
        # 50 кВт = 50 × 1000 / 735,499 = 67,981… л. с. → КМ = 1
        # 3000 × 1,48 × 0,91 × 1,05 × 1 × 1 × 0,8 = 3393,936 → 3393,94
        hp = calc.to_horsepower(Decimal("50"), "kw")
        self.assertGreater(hp, Decimal("50"))
        self.assertLessEqual(hp, Decimal("70"))
        self.assertEqual(calc.power_coefficient(hp), Decimal("1"))
        result = self.premium(
            tb=rub("3000"),
            territory="Самара",
            horsepower=hp,
            months=7,
            drivers=[Driver(32, 4, "5")],
        )
        self.assertEqual(result.premium, rub("3393.94"))
        exact = calc.kilowatts_to_hp(Decimal("36.77495"))
        self.assertEqual(exact, Decimal("50"))
        self.assertEqual(calc.power_coefficient(exact), Decimal("0.6"))

    def test_tc16_usage_period_bounds(self):
        # 2500 × 1,56 × 0,78 × 0,95 × 1,2 × КС
        # КС 0,5 → 1733,94; КС 0,95 → 3294,486 → 3294,49; КС 1 → 3467,88
        common = dict(
            tb=rub("2500"),
            territory="Нижний Новгород",
            horsepower=rub("110"),
            drivers=[Driver(37, 8, "7")],
        )
        self.assertEqual(self.premium(**common, months=3).premium, rub("1733.94"))
        self.assertEqual(self.premium(**common, months=9).premium, rub("3294.49"))
        self.assertEqual(self.premium(**common, months=10).premium, rub("3467.88"))
        self.assertEqual(calc.usage_coefficient(12), Decimal("1"))
        for bad in (2, 13, -1):
            with self.subTest(months=bad):
                with self.assertRaises(CalcError):
                    calc.usage_coefficient(bad)

    def test_tc17_kbm_extremes(self):
        # класс М: 4000 × 1,7 × 3,92 × 2,27 × 1,6 = 96814,592 → 96814,59
        # класс 13: 4000 × 1,7 × 0,46 × 0,83 × 0,6 = 1557,744 → 1557,74
        high = self.premium(
            tb=rub("4000"),
            territory="Казань",
            horsepower=rub("160"),
            drivers=[Driver(18, 0, "M")],
        )
        low = self.premium(
            tb=rub("4000"),
            territory="Казань",
            horsepower=rub("40"),
            drivers=[Driver(65, 20, "13")],
        )
        self.assertEqual(high.premium, rub("96814.59"))
        self.assertEqual(low.premium, rub("1557.74"))

    def test_tc21_comma_and_kopeck_rounding(self):
        parsed = calc.parse_decimal("1 399,50", "пусто", "не число")
        self.assertEqual(parsed, Decimal("1399.50"))
        # 1399,50 × 1,8 × 1 × 0,94 × 1,1 = 2604,7494 → 2604,75
        result = self.premium(
            tb=parsed,
            horsepower=rub("100"),
            drivers=[Driver(35, 10, "4")],
        )
        self.assertEqual(result.premium, rub("2604.75"))
        # 1500 × 1,08 × 1,17 × 1,13 × 1,1 × 0,65 = 1531,38843 → 1531,39
        rounded = self.premium(
            tb=rub("1500"),
            territory="Калининград",
            horsepower=rub("80"),
            months=5,
            drivers=[Driver(22, 3, "3")],
        )
        self.assertEqual(rounded.premium, rub("1531.39"))
        with self.assertRaises(CalcError) as extra:
            calc.parse_decimal("1399,001", "пусто", "не число")
        self.assertIn("двух знаков", str(extra.exception))

    def test_tc20_too_large(self):
        with self.assertRaises(CalcError) as power:
            calc.power_coefficient(Decimal("2000.01"))
        self.assertIn("2 000", str(power.exception))
        self.assertEqual(calc.power_coefficient(Decimal("2000")), Decimal("1.6"))
        with self.assertRaises(CalcError):
            calc.experience_band(81)


class GuiTests(unittest.TestCase):
    def setUp(self):
        import app as app_module

        self.app_module = app_module
        self.app = app_module.OsagoApp()
        self.app.dialogs = False
        self.app.update()

    def tearDown(self):
        self.app.destroy()

    def test_tc18_clear_help_and_breakdown(self):
        self.app.calculate_clicked()
        self.assertIn("9 306,00", self.app.premium_var.get())
        self.assertIn("9 306,00", self.app.breakdown_label.cget("text"))
        self.app.breakdown_var.set(False)
        self.app._toggle_breakdown()
        self.assertEqual(self.app.breakdown_label.cget("text"), "")
        self.app.breakdown_var.set(True)
        self.app._toggle_breakdown()
        self.assertIn("КВС", self.app.breakdown_label.cget("text"))
        self.app.help_clicked()
        self.assertIn("1 399", self.app.last_message)
        self.app.clear_clicked()
        self.assertEqual(self.app.tb_var.get(), "")
        self.assertEqual(self.app.power_var.get(), "")
        self.assertEqual(self.app.premium_var.get(), "Страховая премия: —")
        self.assertEqual(len(self.app._drivers), 1)
        self.assertEqual(self.app._drivers[0]["age"].get(), "")

    def test_tc19_save_result(self):
        self.app.calculate_clicked()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "расчёт.txt"
            self.app.write_result(path)
            text = path.read_text(encoding="utf-8")
        self.assertIn("9 306,00", text)
        self.assertIn("версия 1.0", text)
        self.app.clear_clicked()
        with self.assertRaises(CalcError):
            self.app.write_result("unused.txt")

    def test_tc22_widgets_and_button(self):
        self.assertIn("Калькулятор страховки", self.app.title())
        self.assertEqual(self.app.tb_entry.winfo_class(), "TEntry")
        self.assertEqual(self.app.tb_scale.winfo_class(), "TScale")
        self.assertEqual(self.app.power_scale.winfo_class(), "TScale")
        self.assertEqual(self.app.territory_box.winfo_class(), "TCombobox")
        self.assertEqual(self.app.period_box.winfo_class(), "TCombobox")
        self.assertEqual(str(self.app.hp_radio.cget("text")), "л. с.")
        self.assertEqual(str(self.app.kw_radio.cget("text")), "кВт")
        self.assertEqual(str(self.app.limited_radio.cget("text")), "ограниченный")
        self.assertEqual(str(self.app.unlimited_radio.cget("text")), "без ограничений")
        self.assertIn("такси", str(self.app.taxi_check.cget("text")))
        self.assertEqual(str(self.app.calc_button.cget("text")), "Рассчитать")
        self.assertEqual(str(self.app.clear_button.cget("text")), "Очистить")
        self.assertEqual(str(self.app.help_button.cget("text")), "Справка")
        self.assertEqual(str(self.app.save_button.cget("text")), "Сохранить")
        self.app.calc_button.invoke()
        self.assertIn("9 306,00", self.app.premium_var.get())
        self.assertEqual(self.app.cget("bg"), "#F4F6F8")

    def test_tc11_gui_empty_and_letters(self):
        self.app.tb_var.set("")
        self.app.calculate_clicked()
        self.assertEqual(self.app.last_message, "Введите базовую ставку ТБ.")
        self.assertEqual(self.app.premium_var.get(), "Страховая премия: —")
        self.app.tb_var.set("абв")
        self.app.calculate_clicked()
        self.assertEqual(self.app.last_message, "Базовая ставка должна быть числом.")
        self.app.tb_var.set("5000")
        self.app.power_var.set("-10")
        self.app.calculate_clicked()
        self.assertIn("больше 0", self.app.last_message)

    def test_tc02_gui_unlimited_ignores_garbage_driver(self):
        self.app.limit_mode.set("unlimited")
        self.app._on_limit_mode()
        self.app._drivers[0]["age"].set("абв")
        self.app.tb_var.set("2000")
        self.app.power_var.set("151")
        self.app.calculate_clicked()
        self.assertIn("21 295,87", self.app.premium_var.get())
        self.assertEqual(str(self.app.add_button.cget("state")), "disabled")

    def test_tc10_gui_fifth_driver(self):
        self.app.add_driver()
        self.app.add_driver()
        self.app.add_driver()
        self.assertEqual(len(self.app._drivers), 4)
        self.app.add_driver()
        self.assertEqual(len(self.app._drivers), 4)
        self.assertIn("4", self.app.last_message)

    def test_messagebox_is_used_when_dialogs_enabled(self):
        self.app.dialogs = True
        self.app.tb_var.set("")
        with patch("app.messagebox.showerror") as showerror:
            self.app.calculate_clicked()
        showerror.assert_called_once()
        self.assertIn("базовую ставку", showerror.call_args.args[1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
