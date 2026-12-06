"""Форма «Забронировать номер». Расчёт и проверки живут в booking.py."""

import tkinter as tk
from datetime import date
from tkinter import ttk

from hotel_booking.booking import (
    CATEGORY_MSG,
    PRICES,
    BookingError,
    HotelBooking,
    format_booking,
    normalize_name,
    parse_date,
    parse_guests,
)

CATEGORIES = tuple(PRICES)


class BookingForm:
    def __init__(self, today=None, hotel=None):
        self.today = today or date.today()
        self.hotel = hotel or HotelBooking(today=self.today)
        self.root = tk.Tk()
        self.root.title("Забронировать номер")
        self.root.resizable(False, False)

        self.name = tk.StringVar()
        self.check_in = tk.StringVar()
        self.check_out = tk.StringVar()
        self.category = tk.StringVar()
        self.guests = tk.StringVar()
        self.message = tk.StringVar()
        self.field_labels = ("ФИО", "Дата заезда", "Дата выезда", "Категория", "Гостей")

        frame = tk.Frame(self.root, padx=16, pady=14)
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text="Забронировать номер").grid(row=0, column=0, columnspan=2, sticky="w")

        fields = (
            ("ФИО", self.name),
            ("Дата заезда", self.check_in),
            ("Дата выезда", self.check_out),
        )
        for row, (label, variable) in enumerate(fields, start=1):
            tk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=4, padx=(0, 12))
            tk.Entry(frame, textvariable=variable, width=34).grid(row=row, column=1, sticky="we", pady=4)

        tk.Label(frame, text="Категория").grid(row=4, column=0, sticky="w", pady=4, padx=(0, 12))
        self.category_box = ttk.Combobox(
            frame,
            textvariable=self.category,
            values=CATEGORIES,
            state="readonly",
            width=32,
        )
        self.category_box.grid(row=4, column=1, sticky="we", pady=4)

        tk.Label(frame, text="Гостей").grid(row=5, column=0, sticky="w", pady=4, padx=(0, 12))
        tk.Entry(frame, textvariable=self.guests, width=34).grid(row=5, column=1, sticky="we", pady=4)

        tk.Label(frame, text="Даты в формате ДД.ММ.ГГГГ").grid(
            row=6, column=0, columnspan=2, sticky="w", pady=(2, 8)
        )

        buttons = tk.Frame(frame)
        buttons.grid(row=7, column=0, columnspan=2, sticky="w")
        self.book_button = tk.Button(buttons, text="Забронировать", command=self.submit, width=16)
        self.cancel_button = tk.Button(buttons, text="Отмена", command=self.cancel, width=16)
        self.book_button.pack(side="left")
        self.cancel_button.pack(side="left", padx=(8, 0))
        self.buttons = (self.book_button, self.cancel_button)

        tk.Label(frame, textvariable=self.message, wraplength=420, justify="left").grid(
            row=8, column=0, columnspan=2, sticky="w", pady=(12, 0)
        )

    def submit(self):
        try:
            normalize_name(self.name.get())
            check_in = parse_date(self.check_in.get())
            check_out = parse_date(self.check_out.get())
            category = self.category.get()
            if category not in PRICES:
                raise BookingError(CATEGORY_MSG)
            guests = parse_guests(self.guests.get())
            result = self.hotel.book(self.name.get(), check_in, check_out, category, guests)
        except BookingError as exc:
            self.message.set(str(exc))
            return
        self.message.set(format_booking(result))

    def cancel(self):
        self.name.set("")
        self.check_in.set("")
        self.check_out.set("")
        self.category.set("")
        self.guests.set("")
        self.message.set("")


def main():
    BookingForm().root.mainloop()


if __name__ == "__main__":
    main()
