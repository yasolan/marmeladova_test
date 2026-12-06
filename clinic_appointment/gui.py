"""Окно «Записаться на приём». Проверки живут в appointment.py."""

import tkinter as tk
from datetime import date
from tkinter import ttk

from clinic_appointment.appointment import (
    SPECIALIZATIONS,
    AppointmentError,
    ClinicSchedule,
    format_appointment,
    parse_birth_date,
    parse_policy,
    parse_ticket,
    parse_when,
)


class AppointmentForm:
    def __init__(self, today=None, schedule=None):
        self.today = today or date.today()
        self.schedule = schedule or ClinicSchedule(today=self.today)
        self.root = tk.Tk()
        self.root.title("Записаться на приём")
        self.root.resizable(False, False)
        self.root.grab_set()

        self.name = tk.StringVar()
        self.birth = tk.StringVar()
        self.policy = tk.StringVar()
        self.specialization = tk.StringVar()
        self.when = tk.StringVar()
        self.ticket = tk.StringVar()
        self.message = tk.StringVar()
        self.field_labels = (
            "ФИО пациента",
            "Дата рождения",
            "Номер полиса ОМС",
            "Специализация",
            "Дата и время приёма",
            "Номер талона",
        )

        frame = tk.Frame(self.root, padx=16, pady=14)
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text="Записаться на приём").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )

        entries = (
            ("ФИО пациента", self.name),
            ("Дата рождения", self.birth),
            ("Номер полиса ОМС", self.policy),
        )
        for row, (label, variable) in enumerate(entries, start=1):
            tk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=4, padx=(0, 12))
            tk.Entry(frame, textvariable=variable, width=36).grid(row=row, column=1, sticky="we", pady=4)

        tk.Label(frame, text="Специализация").grid(row=4, column=0, sticky="w", pady=4, padx=(0, 12))
        self.specialization_box = ttk.Combobox(
            frame,
            textvariable=self.specialization,
            values=SPECIALIZATIONS,
            state="readonly",
            width=34,
        )
        self.specialization_box.grid(row=4, column=1, sticky="we", pady=4)

        later = (
            (5, "Дата и время приёма", self.when),
            (6, "Номер талона", self.ticket),
        )
        for row, label, variable in later:
            tk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=4, padx=(0, 12))
            tk.Entry(frame, textvariable=variable, width=36).grid(row=row, column=1, sticky="we", pady=4)

        tk.Label(frame, text="Дата рождения — ДД.ММ.ГГГГ, приём — ДД.ММ.ГГГГ ЧЧ:ММ").grid(
            row=7, column=0, columnspan=2, sticky="w", pady=(2, 8)
        )

        buttons = tk.Frame(frame)
        buttons.grid(row=8, column=0, columnspan=2, sticky="w")
        self.book_button = tk.Button(buttons, text="Записаться", command=self.submit, width=16)
        self.cancel_button = tk.Button(buttons, text="Отмена", command=self.cancel, width=16)
        self.book_button.pack(side="left")
        self.cancel_button.pack(side="left", padx=(8, 0))
        self.buttons = (self.book_button, self.cancel_button)

        tk.Label(frame, textvariable=self.message, wraplength=460, justify="left").grid(
            row=9, column=0, columnspan=2, sticky="w", pady=(12, 0)
        )

    def submit(self):
        try:
            birth_date = parse_birth_date(self.birth.get())
            policy = parse_policy(self.policy.get())
            when = parse_when(self.when.get())
            ticket = parse_ticket(self.ticket.get())
            result = self.schedule.book(
                full_name=self.name.get(),
                birth_date=birth_date,
                policy=policy,
                specialization=self.specialization.get(),
                when=when,
                ticket=ticket,
            )
        except AppointmentError as error:
            self.message.set(str(error))
            return
        self.message.set(format_appointment(result))

    def cancel(self):
        self.name.set("")
        self.birth.set("")
        self.policy.set("")
        self.specialization.set("")
        self.when.set("")
        self.ticket.set("")
        self.message.set("")


def main():
    AppointmentForm().root.mainloop()


if __name__ == "__main__":
    main()
