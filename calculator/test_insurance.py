#!/usr/bin/env python3
"""Проверка калькулятора стоимости страховки на его собственных формулах."""

from __future__ import annotations

import unittest
from unittest import mock

from insurance_calculator import InsuranceCalculatorApp


def set_entry(entry, value):
    entry.delete(0, "end")
    entry.insert(0, str(value))


class InsuranceTests(unittest.TestCase):
    def setUp(self):
        self.app = InsuranceCalculatorApp()
        self.app.update_idletasks()

    def tearDown(self):
        self.app.destroy()

    def total(self):
        premium, _details = {
            "Автомобиль": self.app._calculate_car,
            "Недвижимость": self.app._calculate_property,
            "Жизнь": self.app._calculate_life,
        }[self.app.insurance_type_var.get()]()
        return premium

    def test_tc01_car_defaults(self):
        premium, details = self.app._calculate_car()
        self.assertEqual(f"{premium:,.2f}", "78,000.00")
        self.assertIn("x1.2", " ".join(details))
        self.assertIn("x1.3", " ".join(details))

    def test_tc02_car_high_risk_and_franchise(self):
        set_entry(self.app.sum_entry, "1000000")
        set_entry(self.app.age_entry, "21")
        set_entry(self.app.experience_entry, "1")
        set_entry(self.app.power_entry, "69")
        self.app.region_var.set("Сельская местность")
        self.app.accidents_var.set(True)
        set_entry(self.app.franchise_entry, "100000")
        self.assertAlmostEqual(self.total(), 65610.0, places=2)

    def test_tc03_franchise_share_and_floor(self):
        set_entry(self.app.sum_entry, "1000000")
        set_entry(self.app.age_entry, "30")
        set_entry(self.app.experience_entry, "5")
        set_entry(self.app.power_entry, "100")
        self.app.region_var.set("Город (большой)")
        self.app.accidents_var.set(False)
        set_entry(self.app.franchise_entry, "200000")
        self.assertAlmostEqual(self.total(), 26000.0, places=2)
        set_entry(self.app.franchise_entry, "1000000")
        self.assertAlmostEqual(self.total(), 16250.0, places=2)
        set_entry(self.app.franchise_entry, "0")
        self.assertAlmostEqual(self.total(), 32500.0, places=2)

    def test_tc04_car_age_boundaries(self):
        set_entry(self.app.sum_entry, "100000")
        set_entry(self.app.experience_entry, "5")
        set_entry(self.app.power_entry, "100")
        self.app.region_var.set("Город (малый)")
        expected = {21: 4400.0, 22: 3575.0, 29: 3575.0, 30: 2750.0, 49: 2750.0, 50: 3025.0}
        for age, premium in expected.items():
            set_entry(self.app.age_entry, age)
            self.assertAlmostEqual(self.total(), premium, places=2, msg=age)

    def test_tc05_experience_and_power_boundaries(self):
        set_entry(self.app.sum_entry, "100000")
        set_entry(self.app.age_entry, "30")
        set_entry(self.app.power_entry, "100")
        self.app.region_var.set("Город (малый)")
        for experience, premium in {1: 4125.0, 2: 3300.0, 4: 3300.0, 5: 2750.0}.items():
            set_entry(self.app.experience_entry, experience)
            self.assertAlmostEqual(self.total(), premium, places=2, msg=experience)
        set_entry(self.app.experience_entry, "5")
        for power, premium in {69: 2475.0, 70: 2750.0, 120: 2750.0, 121: 3300.0, 180: 3300.0, 181: 3850.0}.items():
            set_entry(self.app.power_entry, power)
            self.assertAlmostEqual(self.total(), premium, places=2, msg=power)

    def test_tc06_region_and_accidents(self):
        set_entry(self.app.sum_entry, "100000")
        set_entry(self.app.age_entry, "30")
        set_entry(self.app.experience_entry, "5")
        set_entry(self.app.power_entry, "100")
        self.app.accidents_var.set(False)
        for region, premium in {
            "Город (большой)": 3250.0,
            "Город (малый)": 2750.0,
            "Сельская местность": 2250.0,
        }.items():
            self.app.region_var.set(region)
            self.assertAlmostEqual(self.total(), premium, places=2, msg=region)
        self.app.region_var.set("Город (большой)")
        self.app.accidents_var.set(True)
        self.assertAlmostEqual(self.total(), 4875.0, places=2)

    def test_tc07_car_invalid_input(self):
        set_entry(self.app.sum_entry, "абв")
        with self.assertRaises(ValueError):
            self.app._calculate_car()
        set_entry(self.app.sum_entry, "0")
        with self.assertRaises(ValueError):
            self.app._calculate_car()
        set_entry(self.app.sum_entry, "100000")
        set_entry(self.app.age_entry, "15")
        with self.assertRaises(ValueError):
            self.app._calculate_car()
        set_entry(self.app.age_entry, "30")
        set_entry(self.app.power_entry, "-1")
        with self.assertRaises(ValueError):
            self.app._calculate_car()
        set_entry(self.app.power_entry, "100")
        set_entry(self.app.franchise_entry, "-1")
        with self.assertRaises(ValueError):
            self.app._calculate_car()

    def test_tc08_property_defaults(self):
        self.app.insurance_type_var.set("Недвижимость")
        self.app.on_type_change()
        premium, details = self.app._calculate_property()
        self.assertEqual(f"{premium:,.2f}", "44,000.00")
        self.assertTrue(any("16 лет" in line for line in details))

    def test_tc09_property_factors(self):
        self.app.insurance_type_var.set("Недвижимость")
        self.app.on_type_change()
        set_entry(self.app.sum_entry, "1000000")
        set_entry(self.app.year_entry, "2026")
        self.app.kind_var.set("Частный дом")
        self.app.security_var.set(True)
        self.app.risks_var.set("Только пожар и залив")
        self.assertAlmostEqual(self.total(), 3332.0, places=2)
        self.app.kind_var.set("Дача")
        self.app.security_var.set(False)
        self.app.risks_var.set("Пожар, залив, кража")
        set_entry(self.app.year_entry, "1985")
        self.assertAlmostEqual(self.total(), 8640.0, places=2)

    def test_tc10_building_age_boundaries(self):
        self.app.insurance_type_var.set("Недвижимость")
        self.app.on_type_change()
        set_entry(self.app.sum_entry, "1000000")
        self.app.kind_var.set("Квартира")
        self.app.security_var.set(False)
        self.app.risks_var.set("Полный пакет")
        expected = {2026: 4000.0, 2021: 4000.0, 2020: 4400.0, 2006: 4400.0, 2005: 5000.0, 1986: 5000.0, 1985: 6000.0}
        for year, premium in expected.items():
            set_entry(self.app.year_entry, year)
            self.assertAlmostEqual(self.total(), premium, places=2, msg=year)
        set_entry(self.app.year_entry, "2027")
        with self.assertRaises(ValueError):
            self.app._calculate_property()

    def test_tc11_area_is_shown_and_not_multiplied(self):
        self.app.insurance_type_var.set("Недвижимость")
        self.app.on_type_change()
        set_entry(self.app.area_entry, "60")
        first, details = self.app._calculate_property()
        set_entry(self.app.area_entry, "200")
        second, details_wide = self.app._calculate_property()
        self.assertEqual(first, second)
        self.assertTrue(any("60" in line for line in details))
        self.assertTrue(any("200" in line for line in details_wide))

    def test_tc12_property_invalid_input(self):
        self.app.insurance_type_var.set("Недвижимость")
        self.app.on_type_change()
        set_entry(self.app.area_entry, "0")
        with self.assertRaises(ValueError):
            self.app._calculate_property()
        set_entry(self.app.area_entry, "60")
        set_entry(self.app.year_entry, "1799")
        with self.assertRaises(ValueError):
            self.app._calculate_property()

    def test_tc13_life_defaults(self):
        self.app.insurance_type_var.set("Жизнь")
        self.app.on_type_change()
        premium, details = self.app._calculate_life()
        self.assertEqual(f"{premium:,.2f}", "216,000.00")
        self.assertTrue(any("один год" in line and "24 000,00" in line for line in details))

    def test_tc14_life_boundaries(self):
        self.app.insurance_type_var.set("Жизнь")
        self.app.on_type_change()
        set_entry(self.app.sum_entry, "100000")
        set_entry(self.app.term_entry, "1")
        self.app.gender_var.set("Мужской")
        self.app.health_var.set("Хорошее")
        self.app.smoking_var.set(False)
        expected = {24: 640.0, 25: 800.0, 39: 800.0, 40: 1120.0, 54: 1120.0, 55: 1600.0, 64: 1600.0, 65: 2400.0}
        for age, premium in expected.items():
            set_entry(self.app.age_entry, age)
            self.assertAlmostEqual(self.total(), premium, places=2, msg=age)
        set_entry(self.app.age_entry, "35")
        for term, premium in {4: 3200.0, 5: 3800.0, 9: 6840.0, 10: 7200.0}.items():
            set_entry(self.app.term_entry, term)
            self.assertAlmostEqual(self.total(), premium, places=2, msg=term)
        set_entry(self.app.term_entry, "1")
        self.app.gender_var.set("Женский")
        self.assertAlmostEqual(self.total(), 720.0, places=2)
        self.app.gender_var.set("Мужской")
        self.app.health_var.set("Отличное")
        self.assertAlmostEqual(self.total(), 680.0, places=2)
        self.app.health_var.set("Есть хронические заболевания")
        self.assertAlmostEqual(self.total(), 1200.0, places=2)
        self.app.health_var.set("Хорошее")
        self.app.smoking_var.set(True)
        self.assertAlmostEqual(self.total(), 1040.0, places=2)

    def test_tc15_life_invalid_and_comma_sum(self):
        self.app.insurance_type_var.set("Жизнь")
        self.app.on_type_change()
        set_entry(self.app.age_entry, "15")
        with self.assertRaises(ValueError):
            self.app._calculate_life()
        set_entry(self.app.age_entry, "35")
        set_entry(self.app.term_entry, "0")
        with self.assertRaises(ValueError):
            self.app._calculate_life()
        self.app.insurance_type_var.set("Автомобиль")
        self.app.on_type_change()
        set_entry(self.app.sum_entry, "2 000 000,50")
        self.assertAlmostEqual(self.total(), 78000.0195, places=4)

    def test_tc16_button_switches_type_and_shows_error(self):
        with mock.patch("insurance_calculator.messagebox.showerror") as show:
            self.app.calculate()
        show.assert_not_called()
        self.assertIn("78 000,00 руб.", self.app.result_text.get())
        self.app.insurance_type_var.set("Недвижимость")
        self.app.on_type_change()
        self.assertTrue(hasattr(self.app, "area_entry"))
        self.app.calculate()
        self.assertIn("44 000,00 руб.", self.app.result_text.get())
        self.app.insurance_type_var.set("Жизнь")
        self.app.on_type_change()
        self.app.calculate()
        self.assertIn("216 000,00 руб.", self.app.result_text.get())
        set_entry(self.app.sum_entry, "")
        before = self.app.result_text.get()
        with mock.patch("insurance_calculator.messagebox.showerror") as show:
            self.app.calculate()
        show.assert_called_once()
        self.assertIn("число", show.call_args.args[1])
        self.assertEqual(self.app.result_text.get(), before)

    def test_tc17_result_label_fits_in_the_window(self):
        self.app.calculate()
        self.app.update_idletasks()
        result_frame = self.app.winfo_children()[2]
        label = result_frame.winfo_children()[1]
        self.assertGreaterEqual(
            label.winfo_height() + 1,
            label.winfo_reqheight(),
            "строка «ИТОГО» не помещается в окно 640×520",
        )


if __name__ == "__main__":
    unittest.main()
