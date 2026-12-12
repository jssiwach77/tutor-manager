"""
Tutor Manager - simple CLI software for a tutor.
Features: students, attendance, test marks, fees, reports.
Data is saved in tutor_data.json (same folder).
Run:  python tutor_manager.py
"""

import json
from datetime import date
from pathlib import Path

DATA_FILE = Path("tutor_data.json")


# ---------- Helpers ----------
def ask_text(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Khali nahi ho sakta.")


def ask_number(prompt, cast=float, minimum=0):
    while True:
        try:
            value = cast(input(prompt))
            if value < minimum:
                raise ValueError
            return value
        except ValueError:
            print(f"Sahi number daalo (>= {minimum}).")


# ---------- Student class ----------
class Student:
    def __init__(self, sid, name, phone, monthly_fee,
                 attendance=None, marks=None, payments=None):
        self.sid = sid
        self.name = name
        self.phone = phone
        self.monthly_fee = monthly_fee
        self.attendance = attendance or {}   # {"2026-12-12": "P"}
        self.marks = marks or []             # [{"test","score","total","date"}]
        self.payments = payments or []       # [{"month","amount","date"}]

    # attendance
    def attendance_percent(self):
        if not self.attendance:
            return 0.0
        present = sum(1 for v in self.attendance.values() if v == "P")
        return present * 100 / len(self.attendance)

    # marks
    def average_marks(self):
        if not self.marks:
            return 0.0
        return sum(m["score"] * 100 / m["total"] for m in self.marks) / len(self.marks)

    # fees
    def paid_for(self, month):
        return sum(p["amount"] for p in self.payments if p["month"] == month)

    def pending_for(self, month):
        return max(self.monthly_fee - self.paid_for(month), 0)

    def to_dict(self):
        return self.__dict__.copy()

    @classmethod
    def from_dict(cls, d):
        return cls(**d)

    def __str__(self):
        return f"[{self.sid}] {self.name} | {self.phone} | Fee: Rs.{self.monthly_fee:.0f}"


# ---------- Manager class ----------
class TutorManager:
    def __init__(self):
        self.students = {}
        self.load()

    def load(self):
        try:
            raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            self.students = {int(k): Student.from_dict(v) for k, v in raw.items()}
        except FileNotFoundError:
            self.students = {}
        except (json.JSONDecodeError, TypeError):
            print("Data file kharab hai, naye sire se shuru kar rahe hain.")
            self.students = {}

    def save(self):
        raw = {str(k): s.to_dict() for k, s in self.students.items()}
        DATA_FILE.write_text(json.dumps(raw, indent=2), encoding="utf-8")

    def get(self, sid):
        if sid not in self.students:
            raise KeyError(f"Student ID {sid} nahi mila.")
        return self.students[sid]

    def next_id(self):
        return max(self.students, default=0) + 1

    # --- actions ---
    def add_student(self):
        name = ask_text("Naam: ")
        phone = ask_text("Phone: ")
        fee = ask_number("Monthly fee (Rs): ")
        sid = self.next_id()
        self.students[sid] = Student(sid, name, phone, fee)
        self.save()
        print(f"Student add hua. ID = {sid}")

    def list_students(self):
        if not self.students:
            print("Koi student nahi hai.")
            return
        for s in self.students.values():
            print(s)

    def mark_attendance(self):
        today = str(date.today())
        print(f"Attendance for {today} (p = present, a = absent)")
        for s in self.students.values():
            while True:
                ans = input(f"  {s.name}: ").strip().lower()
                if ans in ("p", "a"):
                    s.attendance[today] = ans.upper()
                    break
                print("  Sirf p ya a likho.")
        self.save()
        print("Attendance save ho gayi.")

    def add_marks(self):
        s = self.get(ask_number("Student ID: ", int, 1))
        test = ask_text("Test ka naam: ")
        total = ask_number("Total marks: ", float, 1)
        score = ask_number("Mile hue marks: ")
        if score > total:
            print("Marks total se zyada nahi ho sakte.")
            return
        s.marks.append({"test": test, "score": score, "total": total,
                        "date": str(date.today())})
        self.save()
        print("Marks save ho gaye.")

    def record_payment(self):
        s = self.get(ask_number("Student ID: ", int, 1))
        month = date.today().strftime("%Y-%m")
        print(f"Is mahine ({month}) pending: Rs.{s.pending_for(month):.0f}")
        amount = ask_number("Amount mila (Rs): ", float, 1)
        s.payments.append({"month": month, "amount": amount,
                           "date": str(date.today())})
        self.save()
        print(f"Payment save hui. Ab pending: Rs.{s.pending_for(month):.0f}")

    def pending_fees(self):
        month = date.today().strftime("%Y-%m")
        found = False
        print(f"--- Pending fees ({month}) ---")
        for s in self.students.values():
            p = s.pending_for(month)
            if p > 0:
                found = True
                print(f"{s.name} ({s.phone}): Rs.{p:.0f}")
        if not found:
            print("Sabki fees clear hai.")

    def report(self):
        s = self.get(ask_number("Student ID: ", int, 1))
        month = date.today().strftime("%Y-%m")
        print("\n" + "=" * 40)
        print(f"Report: {s.name}")
        print("=" * 40)
        print(f"Attendance : {s.attendance_percent():.1f}% ({len(s.attendance)} days)")
        print(f"Avg marks  : {s.average_marks():.1f}%")
        for m in s.marks:
            print(f"   {m['date']}  {m['test']}: {m['score']:.0f}/{m['total']:.0f}")
        print(f"Fee {month}: paid Rs.{s.paid_for(month):.0f}, "
              f"pending Rs.{s.pending_for(month):.0f}")
        print("=" * 40)

    def delete_student(self):
        s = self.get(ask_number("Student ID: ", int, 1))
        if input(f"{s.name} ko delete karna hai? (y/n): ").lower() == "y":
            del self.students[s.sid]
            self.save()
            print("Delete ho gaya.")


# ---------- Menu ----------
MENU = """
===== TUTOR MANAGER =====
1. Student add karo
2. Students ki list
3. Aaj ki attendance
4. Test marks add karo
5. Fee payment record karo
6. Pending fees
7. Student report
8. Student delete karo
0. Exit
"""


def main():
    app = TutorManager()
    actions = {
        "1": app.add_student, "2": app.list_students,
        "3": app.mark_attendance, "4": app.add_marks,
        "5": app.record_payment, "6": app.pending_fees,
        "7": app.report, "8": app.delete_student,
    }
    while True:
        print(MENU)
        choice = input("Option chuno: ").strip()
        if choice == "0":
            print("Bye!")
            break
        action = actions.get(choice)
        if not action:
            print("Galat option.")
            continue
        try:
            action()
        except KeyError as e:
            print(e)
        except KeyboardInterrupt:
            print("\nCancel kiya.")


if __name__ == "__main__":
    main()
