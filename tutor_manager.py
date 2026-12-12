"""
Tutor Manager - Web App (Streamlit)
tutor_manager.py ke saath same folder mein rakho.
Run:  streamlit run tutor_app.py
"""

from datetime import date

import pandas as pd
import streamlit as st

from tutor_manager import Student, TutorManager

st.set_page_config(page_title="Tutor Manager", page_icon="📚", layout="wide")

if "app" not in st.session_state:
    st.session_state.app = TutorManager()
app = st.session_state.app

today = str(date.today())
month = date.today().strftime("%Y-%m")


def pick_student(key):
    """Dropdown se student chuno. Student ya None return karta hai."""
    if not app.students:
        st.info("Pehle Students page par student add karo.")
        return None
    sid = st.selectbox(
        "Student",
        options=list(app.students.keys()),
        format_func=lambda i: f"{app.students[i].name} (ID {i})",
        key=key,
    )
    return app.students[sid]


st.sidebar.title("📚 Tutor Manager")
page = st.sidebar.radio(
    "Menu", ["Dashboard", "Students", "Attendance", "Marks", "Fees", "Report"]
)

# ---------------- Dashboard ----------------
if page == "Dashboard":
    st.title("Dashboard")
    students = list(app.students.values())
    total_pending = sum(s.pending_for(month) for s in students)
    avg_att = (sum(s.attendance_percent() for s in students) / len(students)) if students else 0

    c1, c2, c3 = st.columns(3)
    c1.metric("Total students", len(students))
    c2.metric(f"Pending fees ({month})", f"Rs.{total_pending:,.0f}")
    c3.metric("Avg attendance", f"{avg_att:.1f}%")

    st.subheader("Pending fees")
    rows = [
        {"Naam": s.name, "Phone": s.phone, "Pending (Rs)": s.pending_for(month)}
        for s in students
        if s.pending_for(month) > 0
    ]
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.success("Sabki fees clear hai.")

# ---------------- Students ----------------
elif page == "Students":
    st.title("Students")
    with st.form("add_student", clear_on_submit=True):
        st.subheader("Naya student")
        name = st.text_input("Naam")
        phone = st.text_input("Phone")
        fee = st.number_input("Monthly fee (Rs)", min_value=0.0, step=100.0)
        if st.form_submit_button("Add"):
            if not name.strip():
                st.error("Naam zaroori hai.")
            else:
                sid = app.next_id()
                app.students[sid] = Student(sid, name.strip(), phone.strip(), fee)
                app.save()
                st.success(f"{name} add ho gaya (ID {sid}).")

    st.subheader("Saare students")
    if app.students:
        df = pd.DataFrame(
            [
                {"ID": s.sid, "Naam": s.name, "Phone": s.phone, "Fee": s.monthly_fee}
                for s in app.students.values()
            ]
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

        with st.expander("Student delete karo"):
            s = pick_student("del_pick")
            if s and st.button("Delete", type="primary"):
                del app.students[s.sid]
                app.save()
                st.rerun()
    else:
        st.info("Abhi koi student nahi hai.")

# ---------------- Attendance ----------------
elif page == "Attendance":
    st.title(f"Attendance - {today}")
    if not app.students:
        st.info("Pehle students add karo.")
    else:
        with st.form("attendance"):
            marks = {}
            for s in app.students.values():
                default = s.attendance.get(today, "P") == "P"
                marks[s.sid] = st.checkbox(s.name, value=default, key=f"att_{s.sid}")
            if st.form_submit_button("Save attendance"):
                for sid, present in marks.items():
                    app.students[sid].attendance[today] = "P" if present else "A"
                app.save()
                st.success("Attendance save ho gayi.")

# ---------------- Marks ----------------
elif page == "Marks":
    st.title("Test marks")
    s = pick_student("marks_pick")
    if s:
        with st.form("marks_form", clear_on_submit=True):
            test = st.text_input("Test ka naam")
            total = st.number_input("Total marks", min_value=1.0, value=100.0)
            score = st.number_input("Mile hue marks", min_value=0.0)
            if st.form_submit_button("Save"):
                if not test.strip():
                    st.error("Test ka naam likho.")
                elif score > total:
                    st.error("Marks total se zyada nahi ho sakte.")
                else:
                    s.marks.append(
                        {"test": test.strip(), "score": score, "total": total, "date": today}
                    )
                    app.save()
                    st.success("Marks save ho gaye.")
        if s.marks:
            st.dataframe(pd.DataFrame(s.marks), use_container_width=True, hide_index=True)

# ---------------- Fees ----------------
elif page == "Fees":
    st.title("Fees")
    s = pick_student("fee_pick")
    if s:
        st.write(
            f"**{month}** - Paid: Rs.{s.paid_for(month):,.0f} | "
            f"Pending: Rs.{s.pending_for(month):,.0f}"
        )
        with st.form("fee_form", clear_on_submit=True):
            amount = st.number_input("Amount mila (Rs)", min_value=1.0, step=100.0)
            if st.form_submit_button("Record payment"):
                s.payments.append({"month": month, "amount": amount, "date": today})
                app.save()
                st.success("Payment record ho gayi.")
                st.rerun()
        if s.payments:
            st.subheader("Payment history")
            st.dataframe(pd.DataFrame(s.payments), use_container_width=True, hide_index=True)

# ---------------- Report ----------------
elif page == "Report":
    st.title("Student report")
    s = pick_student("report_pick")
    if s:
        c1, c2, c3 = st.columns(3)
        c1.metric("Attendance", f"{s.attendance_percent():.1f}%")
        c2.metric("Avg marks", f"{s.average_marks():.1f}%")
        c3.metric(f"Pending ({month})", f"Rs.{s.pending_for(month):,.0f}")

        if s.marks:
            st.subheader("Marks progress")
            df = pd.DataFrame(s.marks)
            df["percent"] = df["score"] * 100 / df["total"]
            st.line_chart(df.set_index("test")["percent"])
