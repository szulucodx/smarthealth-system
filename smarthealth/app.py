from __future__ import annotations

import os
import sqlite3
from contextlib import closing
from datetime import datetime
from io import BytesIO
from pathlib import Path

from flask import Flask, flash, g, redirect, render_template, request, send_file, session, url_for
from functools import wraps
from werkzeug.security import check_password_hash, generate_password_hash

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "smarthealth.db"

app = Flask(__name__)
app.secret_key = os.environ.get("SMARTHEALTH_SECRET_KEY", "smarthealth-dev-key")
app.config["DATABASE"] = str(DATABASE_PATH)


SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS user_account (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'doctor',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS department (
        dept_id INTEGER PRIMARY KEY AUTOINCREMENT,
        dept_name TEXT NOT NULL,
        location TEXT,
        contact_no TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS doctor (
        doctor_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        specialization TEXT,
        dept_id INTEGER,
        FOREIGN KEY (dept_id) REFERENCES department(dept_id) ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS patient (
        patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        date_of_birth TEXT,
        gender TEXT,
        blood_type TEXT,
        address TEXT,
        phone TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS appointment (
        appt_id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        doctor_id INTEGER NOT NULL,
        appt_date TEXT NOT NULL,
        reason TEXT,
        status TEXT DEFAULT 'Scheduled',
        FOREIGN KEY (patient_id) REFERENCES patient(patient_id) ON DELETE CASCADE,
        FOREIGN KEY (doctor_id) REFERENCES doctor(doctor_id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS lab_result (
        lab_id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        appt_id INTEGER,
        test_name TEXT NOT NULL,
        test_date TEXT NOT NULL,
        results TEXT,
        remarks TEXT,
        FOREIGN KEY (patient_id) REFERENCES patient(patient_id) ON DELETE CASCADE,
        FOREIGN KEY (appt_id) REFERENCES appointment(appt_id) ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS bill (
        bill_id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        appt_id INTEGER,
        bill_date TEXT NOT NULL,
        total_amount REAL NOT NULL DEFAULT 0.00,
        payment_method TEXT DEFAULT 'Cash',
        payment_date TEXT,
        FOREIGN KEY (patient_id) REFERENCES patient(patient_id) ON DELETE CASCADE,
        FOREIGN KEY (appt_id) REFERENCES appointment(appt_id) ON DELETE SET NULL
    )
    """,
]

SEED_DEPARTMENTS = [
    ("General Medicine", "Block A, Floor 1", "0211-100001"),
    ("Paediatrics", "Block B, Floor 2", "0211-100002"),
    ("Cardiology", "Block C, Floor 3", "0211-100003"),
    ("Laboratory", "Block A, Floor 0", "0211-100004"),
    ("Orthopaedics", "Block D, Floor 1", "0211-100005"),
]

SEED_DOCTORS = [
    ("Dr. Chanda Mwale", "General Practitioner", 1),
    ("Dr. Grace Phiri", "Paediatrician", 2),
    ("Dr. James Banda", "Cardiologist", 3),
    ("Dr. Reuben Tembo", "Orthopaedic Surgeon", 5),
]

SEED_PATIENTS = [
    ("Alice Mutale", "1990-04-12", "Female", "O+", "Chilenje, Lusaka", "0977111222"),
    ("Brian Zulu", "1985-08-23", "Male", "A+", "Matero, Lusaka", "0966333444"),
    ("Carol Phiri", "2001-01-05", "Female", "B-", "Kabulonga, Lusaka", "0955555666"),
]

SEED_APPOINTMENTS = [
    (1, 1, "2026-05-20T09:00", "Routine general check-up", "Scheduled"),
    (2, 2, "2026-05-20T11:30", "Child wellness review", "Completed"),
    (3, 3, "2026-05-21T14:15", "Cardiology follow-up", "Scheduled"),
]

SEED_LABS = [
    (1, 2, "Full Blood Count", "2026-05-20", "Hemoglobin within range. No alarming abnormalities.", "Review at next appointment."),
    (3, None, "ECG Report", "2026-05-21", "Normal sinus rhythm observed.", "Monitor blood pressure."),
]

SEED_BILLS = [
    (1, 1, "2026-05-20", 850.00, "Cash", "2026-05-20"),
    (2, 2, "2026-05-20", 430.00, "Mobile Money", "2026-05-20"),
    (3, 3, "2026-05-21", 1200.00, "Insurance", None),
]

USER_SEEDS = [
    (
        "Admin User",
        "admin",
        generate_password_hash(os.environ.get("SMARTHEALTH_ADMIN_PASSWORD", "Admin@123")),
        "admin",
    ),
]

APP_NAV_ITEMS = [
    ("dashboard", "/", "Dashboard"),
    ("patients", "/patients", "Patients"),
    ("appointments", "/appointments", "Appointments"),
    ("lab_results", "/lab-results", "Lab Results"),
    ("bills", "/bills", "Billing"),
    ("doctors", "/doctors", "Doctors"),
]


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        connection = sqlite3.connect(app.config["DATABASE"])
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


@app.teardown_appcontext
def close_db(exception: BaseException | None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.template_filter("format_date")
def format_date(value: str | None, pattern: str = "%d %b %Y") -> str:
    if not value:
        return "—"
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).strftime(pattern)
        except ValueError:
            continue
    return value


@app.template_filter("format_datetime")
def format_datetime(value: str | None) -> str:
    return format_date(value, "%d %b %Y, %H:%M")


@app.template_filter("currency")
def currency(value: float | int | None) -> str:
    amount = float(value or 0)
    return f"K {amount:,.2f}"


def _fetch_bill_row(db: sqlite3.Connection, bill_id: int) -> sqlite3.Row | None:
    return db.execute(
        """
        SELECT b.bill_id, b.bill_date, b.total_amount, b.payment_method, b.payment_date,
               p.full_name AS patient_name, p.phone, p.address,
               a.appt_id, a.appt_date, a.reason,
               d.full_name AS doctor_name, d.specialization
        FROM bill b
        JOIN patient p ON p.patient_id = b.patient_id
        LEFT JOIN appointment a ON a.appt_id = b.appt_id
        LEFT JOIN doctor d ON d.doctor_id = a.doctor_id
        WHERE b.bill_id = ?
        """,
        (bill_id,),
    ).fetchone()


def _build_bill_pdf(bill: sqlite3.Row) -> bytes:
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SmartHealthTitle",
        parent=styles["Title"],
        textColor=colors.HexColor("#1f9d6a"),
        fontSize=20,
        leading=24,
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "SmartHealthSection",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#1f9d6a"),
        spaceBefore=10,
        spaceAfter=6,
    )

    story = [
        Paragraph("SmartHealth Private Hospital", title_style),
        Paragraph("Billing Statement", styles["Heading3"]),
        Spacer(1, 6),
    ]

    details_data = [
        ["Bill #", f"BL-{bill['bill_id']:04d}"],
        ["Bill Date", format_date(bill["bill_date"])],
        ["Patient", bill["patient_name"]],
        ["Phone", bill["phone"] or "—"],
        ["Address", bill["address"] or "—"],
        ["Appointment", f"Appt #{bill['appt_id']}" if bill["appt_id"] else "—"],
        ["Doctor", bill["doctor_name"] or "—"],
        ["Specialization", bill["specialization"] or "—"],
        ["Reason", bill["reason"] or "—"],
        ["Payment Method", bill["payment_method"] or "—"],
        ["Payment Date", format_date(bill["payment_date"])],
    ]

    details_table = Table(details_data, colWidths=[42 * mm, 115 * mm])
    details_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eaf7f0")),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#052617")),
                ("TEXTCOLOR", (1, 0), (1, -1), colors.black),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("LEADING", (0, 0), (-1, -1), 13),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cfeee0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, colors.HexColor("#fbfffd")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    story.extend([Paragraph("Bill Details", section_style), details_table, Spacer(1, 10)])

    amount_table = Table(
        [["Total Amount", currency(bill["total_amount"])]],
        colWidths=[90 * mm, 67 * mm],
    )
    amount_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#1f9d6a")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 12),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.extend([amount_table, Spacer(1, 14)])

    story.append(Paragraph("Thank you for choosing SmartHealth Private Hospital.", styles["BodyText"]))

    document.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


@app.template_filter("initials")
def initials(value: str | None) -> str:
    if not value:
        return "--"
    parts = [part for part in value.split() if part]
    if not parts:
        return "--"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def get_current_user() -> sqlite3.Row | None:
    return g.get("user")


def build_nav_items() -> list[tuple[str, str]]:
    user = get_current_user()
    if user is None:
        return [("login", "/login", "Login"), ("register", "/register", "Doctor Sign Up")]

    items = list(APP_NAV_ITEMS)
    if user["role"] == "admin":
        items.append(("admin", "/admin", "Admin"))
    items.append(("logout", "/logout", "Logout"))
    return items


@app.context_processor
def inject_globals() -> dict[str, object]:
    return {
        "nav_items": build_nav_items(),
        "current_year": datetime.now().year,
        "now": datetime.now,
        "current_user": get_current_user(),
    }


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.get("user") is None:
            flash("Please log in to continue.", "message")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped_view


def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        user = g.get("user")
        if user is None:
            flash("Please log in to continue.", "message")
            return redirect(url_for("login"))
        if user["role"] != "admin":
            flash("Admin access is required for that page.", "error")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)

    return wrapped_view


def init_db() -> None:
    with closing(sqlite3.connect(app.config["DATABASE"])) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        cursor = connection.cursor()
        for statement in SCHEMA_STATEMENTS:
            cursor.execute(statement)

        # seed admin user if missing
        if cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='user_account'").fetchone() and cursor.execute("SELECT COUNT(*) FROM user_account").fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO user_account (full_name, username, password_hash, role) VALUES (?, ?, ?, ?)",
                USER_SEEDS,
            )

        if cursor.execute("SELECT COUNT(*) FROM department").fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO department (dept_name, location, contact_no) VALUES (?, ?, ?)",
                SEED_DEPARTMENTS,
            )
        if cursor.execute("SELECT COUNT(*) FROM doctor").fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO doctor (full_name, specialization, dept_id) VALUES (?, ?, ?)",
                SEED_DOCTORS,
            )
        if cursor.execute("SELECT COUNT(*) FROM patient").fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO patient (full_name, date_of_birth, gender, blood_type, address, phone) VALUES (?, ?, ?, ?, ?, ?)",
                SEED_PATIENTS,
            )
        if cursor.execute("SELECT COUNT(*) FROM appointment").fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO appointment (patient_id, doctor_id, appt_date, reason, status) VALUES (?, ?, ?, ?, ?)",
                SEED_APPOINTMENTS,
            )
        if cursor.execute("SELECT COUNT(*) FROM lab_result").fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO lab_result (patient_id, appt_id, test_name, test_date, results, remarks) VALUES (?, ?, ?, ?, ?, ?)",
                SEED_LABS,
            )
        if cursor.execute("SELECT COUNT(*) FROM bill").fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO bill (patient_id, appt_id, bill_date, total_amount, payment_method, payment_date) VALUES (?, ?, ?, ?, ?, ?)",
                SEED_BILLS,
            )
        connection.commit()


@app.before_request
def load_current_user() -> None:
    user_id = session.get("user_id")
    g.user = None
    if user_id is None:
        return
    db = get_db()
    user = db.execute("SELECT * FROM user_account WHERE user_id = ?", (user_id,)).fetchone()
    if user is None:
        session.clear()
        return
    g.user = user


@app.before_request
def prepare_database() -> None:
    if not app.config.get("_schema_initialized"):
        init_db()
        app.config["_schema_initialized"] = True


@app.route("/login", methods=["GET", "POST"])
def login() -> str:
    if g.get("user") is not None:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute("SELECT * FROM user_account WHERE lower(username) = ?", (username,)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid username or password.", "error")
        else:
            session.clear()
            session["user_id"] = user["user_id"]
            flash(f"Welcome back, {user['full_name']}.", "success")
            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register() -> str:
    if g.get("user") is not None:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        if not full_name or not username or not password:
            flash("All registration fields are required.", "error")
        elif password != confirm_password:
            flash("Passwords do not match.", "error")
        else:
            db = get_db()
            existing_user = db.execute("SELECT 1 FROM user_account WHERE lower(username) = ?", (username,)).fetchone()
            if existing_user is not None:
                flash("That username is already taken.", "error")
            else:
                db.execute("INSERT INTO user_account (full_name, username, password_hash, role) VALUES (?, ?, ?, ?)", (full_name, username, generate_password_hash(password), "doctor"))
                db.commit()
                flash("Doctor account created successfully. Please log in.", "success")
                return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/logout")
def logout() -> str:
    session.clear()
    flash("You have been logged out.", "message")
    return redirect(url_for("login"))


@app.route("/admin")
@admin_required
def admin_dashboard() -> str:
    db = get_db()
    counts = {
        table: db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in ("user_account", "doctor", "patient", "appointment", "lab_result", "bill")
    }
    users = db.execute("SELECT user_id, full_name, username, role, created_at FROM user_account ORDER BY user_id DESC").fetchall()
    return render_template("admin_dashboard.html", counts=counts, users=users)


@app.route("/")
@login_required
def dashboard() -> str:
    db = get_db()
    counts = {
        table: db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in ("patient", "doctor", "appointment", "lab_result", "bill", "department")
    }
    upcoming = db.execute(
        """
        SELECT a.appt_id, a.appt_date, a.status, p.full_name AS patient, d.full_name AS doctor
        FROM appointment a
        JOIN patient p ON p.patient_id = a.patient_id
        JOIN doctor d ON d.doctor_id = a.doctor_id
        ORDER BY a.appt_date DESC
        LIMIT 8
        """
    ).fetchall()
    recent_bills = db.execute(
        """
        SELECT b.bill_id, b.bill_date, b.total_amount, b.payment_method, p.full_name
        FROM bill b
        JOIN patient p ON p.patient_id = b.patient_id
        ORDER BY b.bill_id DESC
        LIMIT 6
        """
    ).fetchall()
    return render_template("dashboard.html", counts=counts, upcoming=upcoming, recent_bills=recent_bills)


@app.route("/patients", methods=["GET", "POST"])
@login_required
def patients() -> str:
    db = get_db()
    if request.method == "POST":
        db.execute(
            "INSERT INTO patient (full_name, date_of_birth, gender, blood_type, address, phone) VALUES (?, ?, ?, ?, ?, ?)",
            (
                request.form.get("full_name", "").strip(),
                request.form.get("date_of_birth") or None,
                request.form.get("gender") or None,
                request.form.get("blood_type", "").strip().upper(),
                request.form.get("address", "").strip(),
                request.form.get("phone", "").strip(),
            ),
        )
        db.commit()
        flash("Patient added successfully.", "success")
        return redirect(url_for("patients"))

    delete_id = request.args.get("delete", type=int)
    if delete_id:
        db.execute("DELETE FROM patient WHERE patient_id = ?", (delete_id,))
        db.commit()
        flash("Patient record deleted.", "success")
        return redirect(url_for("patients"))

    rows = db.execute("SELECT * FROM patient ORDER BY patient_id DESC").fetchall()
    return render_template("patients.html", patients=rows)


@app.route("/appointments", methods=["GET", "POST"])
@login_required
def appointments() -> str:
    db = get_db()
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            db.execute(
                "INSERT INTO appointment (patient_id, doctor_id, appt_date, reason, status) VALUES (?, ?, ?, ?, ?)",
                (
                    int(request.form.get("patient_id", 0)),
                    int(request.form.get("doctor_id", 0)),
                    request.form.get("appt_date", "").replace("T", " "),
                    request.form.get("reason", "").strip(),
                    request.form.get("status", "Scheduled"),
                ),
            )
            db.commit()
            flash("Appointment scheduled successfully.", "success")
        elif action == "status":
            db.execute(
                "UPDATE appointment SET status = ? WHERE appt_id = ?",
                (request.form.get("status", "Scheduled"), int(request.form.get("appt_id", 0))),
            )
            db.commit()
            flash("Appointment status updated.", "success")
        return redirect(url_for("appointments"))

    delete_id = request.args.get("delete", type=int)
    if delete_id:
        db.execute("DELETE FROM appointment WHERE appt_id = ?", (delete_id,))
        db.commit()
        flash("Appointment deleted.", "success")
        return redirect(url_for("appointments"))

    patients_rows = db.execute("SELECT patient_id, full_name FROM patient ORDER BY full_name").fetchall()
    doctors_rows = db.execute("SELECT doctor_id, full_name, specialization FROM doctor ORDER BY full_name").fetchall()
    appts = db.execute(
        """
        SELECT a.*, p.full_name AS patient_name, d.full_name AS doctor_name, d.specialization
        FROM appointment a
        JOIN patient p ON p.patient_id = a.patient_id
        JOIN doctor d ON d.doctor_id = a.doctor_id
        ORDER BY a.appt_date DESC
        """
    ).fetchall()
    return render_template("appointments.html", patients=patients_rows, doctors=doctors_rows, appointments=appts)


@app.route("/lab-results", methods=["GET", "POST"])
@login_required
def lab_results() -> str:
    db = get_db()
    if request.method == "POST":
        db.execute(
            "INSERT INTO lab_result (patient_id, appt_id, test_name, test_date, results, remarks) VALUES (?, ?, ?, ?, ?, ?)",
            (
                int(request.form.get("patient_id", 0)),
                int(request.form.get("appt_id", 0)) if request.form.get("appt_id") else None,
                request.form.get("test_name", "").strip(),
                request.form.get("test_date") or None,
                request.form.get("results", "").strip(),
                request.form.get("remarks", "").strip(),
            ),
        )
        db.commit()
        flash("Lab result recorded successfully.", "success")
        return redirect(url_for("lab_results"))

    delete_id = request.args.get("delete", type=int)
    if delete_id:
        db.execute("DELETE FROM lab_result WHERE lab_id = ?", (delete_id,))
        db.commit()
        flash("Lab result deleted.", "success")
        return redirect(url_for("lab_results"))

    patients_rows = db.execute("SELECT patient_id, full_name FROM patient ORDER BY full_name").fetchall()
    appts_rows = db.execute(
        """
        SELECT a.appt_id, p.full_name, a.appt_date
        FROM appointment a
        JOIN patient p ON p.patient_id = a.patient_id
        ORDER BY a.appt_date DESC
        """
    ).fetchall()
    labs = db.execute(
        """
        SELECT l.*, p.full_name AS patient_name,
               CASE
                 WHEN a.appt_id IS NOT NULL THEN 'Appt #' || a.appt_id || ' - ' || date(a.appt_date)
                 ELSE NULL
               END AS appt_info
        FROM lab_result l
        JOIN patient p ON p.patient_id = l.patient_id
        LEFT JOIN appointment a ON a.appt_id = l.appt_id
        ORDER BY l.lab_id DESC
        """
    ).fetchall()
    return render_template("lab_results.html", patients=patients_rows, appointments=appts_rows, lab_results=labs)


@app.route("/bills", methods=["GET", "POST"])
@login_required
def bills() -> str:
    db = get_db()
    if request.method == "POST":
        db.execute(
            "INSERT INTO bill (patient_id, appt_id, bill_date, total_amount, payment_method, payment_date) VALUES (?, ?, ?, ?, ?, ?)",
            (
                int(request.form.get("patient_id", 0)),
                int(request.form.get("appt_id", 0)) if request.form.get("appt_id") else None,
                request.form.get("bill_date") or None,
                float(request.form.get("total_amount", 0) or 0),
                request.form.get("payment_method", "Cash"),
                request.form.get("payment_date") or None,
            ),
        )
        db.commit()
        flash("Bill generated successfully.", "success")
        return redirect(url_for("bills"))

    delete_id = request.args.get("delete", type=int)
    if delete_id:
        db.execute("DELETE FROM bill WHERE bill_id = ?", (delete_id,))
        db.commit()
        flash("Bill deleted.", "success")
        return redirect(url_for("bills"))

    patients_rows = db.execute("SELECT patient_id, full_name FROM patient ORDER BY full_name").fetchall()
    appts_rows = db.execute(
        """
        SELECT a.appt_id, p.full_name, a.appt_date
        FROM appointment a
        JOIN patient p ON p.patient_id = a.patient_id
        ORDER BY a.appt_date DESC
        """
    ).fetchall()
    bills_rows = db.execute(
        """
        SELECT b.*, p.full_name AS patient_name,
               CASE WHEN a.appt_id IS NOT NULL THEN 'Appt #' || a.appt_id ELSE NULL END AS appt_ref
        FROM bill b
        JOIN patient p ON p.patient_id = b.patient_id
        LEFT JOIN appointment a ON a.appt_id = b.appt_id
        ORDER BY b.bill_id DESC
        """
    ).fetchall()
    total_revenue = db.execute("SELECT COALESCE(SUM(total_amount), 0) FROM bill").fetchone()[0]
    return render_template(
        "bills.html",
        patients=patients_rows,
        appointments=appts_rows,
        bills=bills_rows,
        total_revenue=total_revenue,
    )


@app.route("/bills/<int:bill_id>/pdf")
@login_required
def bill_pdf(bill_id: int):
    db = get_db()
    bill = _fetch_bill_row(db, bill_id)
    if bill is None:
        flash("Bill not found.", "error")
        return redirect(url_for("bills"))

    pdf_data = _build_bill_pdf(bill)
    file_name = f"smarthealth-bill-{bill_id:04d}.pdf"
    return send_file(
        BytesIO(pdf_data),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=file_name,
    )


@app.route("/doctors", methods=["GET", "POST"])
@login_required
def doctors() -> str:
    db = get_db()
    if request.method == "POST":
        db.execute(
            "INSERT INTO doctor (full_name, specialization, dept_id) VALUES (?, ?, ?)",
            (
                request.form.get("full_name", "").strip(),
                request.form.get("specialization", "").strip(),
                int(request.form.get("dept_id", 0)) or None,
            ),
        )
        db.commit()
        flash("Doctor added successfully.", "success")
        return redirect(url_for("doctors"))

    delete_id = request.args.get("delete", type=int)
    if delete_id:
        db.execute("DELETE FROM doctor WHERE doctor_id = ?", (delete_id,))
        db.commit()
        flash("Doctor record deleted.", "success")
        return redirect(url_for("doctors"))

    departments_rows = db.execute("SELECT dept_id, dept_name FROM department ORDER BY dept_name").fetchall()
    doctors_rows = db.execute(
        """
        SELECT d.*, dept.dept_name,
               (SELECT COUNT(*) FROM appointment a WHERE a.doctor_id = d.doctor_id) AS appt_count
        FROM doctor d
        LEFT JOIN department dept ON dept.dept_id = d.dept_id
        ORDER BY d.doctor_id DESC
        """
    ).fetchall()
    return render_template("doctors.html", departments=departments_rows, doctors=doctors_rows)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
