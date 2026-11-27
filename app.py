"""
Student Record Management System — Flask backend (web version).

Storage
-------
Student records live in ``students.json`` in the project folder (the same
file the original command-line program used).  Teacher accounts live in
``teachers.json``, written the same way.

Every change is written atomically: new data goes into a temporary file and
is then moved over the target file with ``os.replace``.

Run with:

    python app.py

then open http://127.0.0.1:5000 in your browser.
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from vercel.blob import sync as blob
import hmac
import json
import os
import re
import secrets
import time

# Resolve the data files relative to this script, not the current directory.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILE_NAME = os.path.join(BASE_DIR, "students.json")
TEMP_FILE = os.path.join(BASE_DIR, "students_temp.json")
TEACHERS_FILE = os.path.join(BASE_DIR, "teachers.json")
TEMP_TEACHERS_FILE = os.path.join(BASE_DIR, "teachers_temp.json")

# On Vercel (or when Blob credentials are present) data lives in a private
# Blob store because the Function filesystem is read-only and ephemeral.
# Locally, without credentials, the original JSON files are still used.
USE_BLOB = bool(
    os.environ.get("BLOB_READ_WRITE_TOKEN")
    or os.environ.get("VERCEL_BLOB_READ_WRITE_TOKEN")
    or os.environ.get("BLOB_STORE_ID")
)
STUDENTS_BLOB = "students.json"
TEACHERS_BLOB = "teachers.json"

app = Flask(
    __name__,
    static_folder=os.path.join(BASE_DIR, "public", "static"),
)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_urlsafe(48)

# Every student record stores these fields.
FIELDS = ["name", "roll", "class", "phone", "email", "marks", "percentage"]

# Optional fields that a student record may also store.
NEW_FIELDS = ["teacher_login"]


# ---------------------------------------------------------------- helpers

def atomic_write(file_path, temp_path, data):
    """Write JSON data to file_path atomically, retrying on locked files."""
    last_error = None

    for attempt in range(6):
        try:
            with open(temp_path, "w") as file:
                json.dump(data, file, indent=4)

            os.replace(temp_path, file_path)
            return
        except OSError as error:
            # Sync tools (OneDrive backs up Desktop files) can briefly lock
            # the destination file; retry a few times before giving up.
            last_error = error
            time.sleep(0.5)

    raise last_error


# ---------------------------------------------------------------- blob storage

def blob_load_list(pathname):
    """Read a JSON list from the private Blob store; [] when absent/invalid."""
    try:
        result = blob.get_blob(pathname, access="private")
    except blob.BlobNotFoundError:
        return []
    except blob.BlobError as error:
        app.logger.error("Blob read failed for %s: %s", pathname, error)
        return []

    try:
        data = json.loads(result.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return []

    return data if isinstance(data, list) else []


def blob_save_list(pathname, data):
    """Overwrite a JSON list in the private Blob store."""
    body = json.dumps(data, indent=4).encode("utf-8")
    blob.put_blob(
        pathname,
        body,
        access="private",
        allow_overwrite=True,
        content_type="application/json",
        cache_control_max_age=0,
    )


# ---------------------------------------------------------------- csrf

def csrf_token():
    """Return this browser session's form token, creating it if needed."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


@app.before_request
def verify_csrf_token():
    """Reject POSTs that do not include the session's hidden form token."""
    if request.method != "POST":
        return None

    expected = session.get("csrf_token")
    supplied = request.form.get("csrf_token", "")
    if not expected or not hmac.compare_digest(str(expected), str(supplied)):
        return "Invalid form token. Please reload the page and try again.", 400
    return None


def load_students():
    """Return the list of students from storage ([] if missing/broken)."""
    if USE_BLOB:
        return blob_load_list(STUDENTS_BLOB)

    if not os.path.exists(FILE_NAME):
        return []

    try:
        with open(FILE_NAME, "r") as file:
            data = json.load(file)

        if not isinstance(data, list):
            return []

        for student in data:
            if not isinstance(student, dict):
                return []
            if not all(field in student for field in FIELDS):
                return []
            if not all(isinstance(student[field], str) for field in FIELDS):
                return []
            if any(
                field in student and not isinstance(student[field], str)
                for field in NEW_FIELDS
            ):
                return []

        return data

    except (json.JSONDecodeError, OSError):
        return []


def save_students(students):
    """Write the student list back to storage atomically."""
    if USE_BLOB:
        blob_save_list(STUDENTS_BLOB, students)
    else:
        atomic_write(FILE_NAME, TEMP_FILE, students)


def find_student(students, roll):
    """Return the student whose roll number matches ``roll``, or None."""
    for student in students:
        if student.get("roll") == roll:
            return student
    return None


def valid_email(email):
    """Basic email-format check."""
    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    return re.match(pattern, email.strip()) is not None


def validate_student(data, students, exclude_roll=None):
    """
    Check one form payload.  Returns a dict of ``field -> error message``;
    an empty dict means the data is valid.  ``exclude_roll`` is the roll
    number being edited, so the student is not counted as a duplicate of itself.
    """
    errors = {}

    for field in FIELDS:
        if not data.get(field, "").strip():
            errors[field] = "{} is required.".format(
                field.replace("_", " ").title()
            )

    roll = data.get("roll", "").strip()
    if roll and find_student(students, roll) and roll != exclude_roll:
        errors["roll"] = "This roll number already exists!"

    phone = data.get("phone", "").strip()
    if phone and not re.fullmatch(r"[0-9]{10}", phone):
        errors["phone"] = "Phone number must be exactly 10 digits."

    email = data.get("email", "").strip()
    if email and not valid_email(email):
        errors["email"] = "Enter a valid email address."

    marks = data.get("marks", "").strip()
    if marks and not marks.isdigit():
        errors["marks"] = "Enter numeric marks."

    percentage = data.get("percentage", "").strip()
    if percentage and not (
        percentage.replace(".", "", 1).isdigit()
        and 0 <= float(percentage) <= 100
    ):
        errors["percentage"] = "Enter a percentage between 0 and 100."

    return errors


def collect_form(form):
    """Build the student dict from the submitted form data."""
    return {
        field: form.get(field, "").strip()
        for field in FIELDS + NEW_FIELDS
    }


def flash_errors(errors):
    for message in errors.values():
        flash(message, "error")


# ---------------------------------------------------------------- teacher accounts

def load_teachers():
    """Return the list of registered teachers ([] if missing/broken)."""
    if USE_BLOB:
        return blob_load_list(TEACHERS_BLOB)

    if not os.path.exists(TEACHERS_FILE):
        return []

    try:
        with open(TEACHERS_FILE, "r") as file:
            data = json.load(file)

        if not isinstance(data, list):
            return []

        return data

    except (json.JSONDecodeError, OSError):
        return []


def save_teachers(teachers):
    """Write the teacher list back to storage atomically."""
    if USE_BLOB:
        blob_save_list(TEACHERS_BLOB, teachers)
    else:
        atomic_write(TEACHERS_FILE, TEMP_TEACHERS_FILE, teachers)


def find_teacher_by_email(teachers, email):
    """Return the teacher whose email matches ``email``, or None."""
    for teacher in teachers:
        if teacher.get("email") == email:
            return teacher
    return None


def teacher_session():
    """Return the teacher record from the session, or None if not logged in."""
    teacher_id = session.get("teacher_id")
    if teacher_id is None:
        return None

    for teacher in load_teachers():
        if teacher.get("id") == teacher_id:
            return teacher

    return None


@app.context_processor
def inject_teacher():
    """Make the logged-in teacher and the student count available to templates."""
    return {
        "teacher": teacher_session(),
        "total_students": len(load_students()),
        "csrf_token": csrf_token(),
    }


# ---------------------------------------------------------------- pages

@app.route("/")
def index():
    """Dashboard — public view shows names/rolls only; teacher view shows all details."""
    all_students = load_students()
    teacher = teacher_session()

    query = (request.args.get("q") or "").strip()
    students = all_students
    if query:
        needle = query.lower()
        students = [
            s for s in all_students
            if needle in s["name"].lower() or needle in s["roll"].lower()
        ]

    total_marks = 0
    percentages = []
    for student in all_students:
        try:
            total_marks += int(student["marks"])
        except ValueError:
            pass
        try:
            percentages.append(float(student["percentage"]))
        except ValueError:
            pass

    average = 0
    if percentages:
        average = round(sum(percentages) / len(percentages), 1)
        if average == int(average):
            average = int(average)

    highest = None
    if percentages:
        highest = max(percentages)
        if highest == int(highest):
            highest = int(highest)

    return render_template(
        "index.html",
        students=students,
        total_students=len(all_students),
        displayed_count=len(students),
        total_marks=total_marks,
        average_percentage=average,
        highest_percentage=highest,
        search_query=query,
        teacher=teacher,
    )


@app.route("/add", methods=["GET", "POST"])
def add_student():
    """Add a new student (teacher-only; GET shows the form, POST saves it)."""
    if teacher_session() is None:
        flash("Please log in as a teacher to add student records.", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        students = load_students()
        student = collect_form(request.form)
        errors = validate_student(student, students)

        if errors:
            flash_errors(errors)
            return render_template(
                "add_student.html",
                student=student,
                editing=False,
                title="Add Student",
                roll=None,
                total_students=len(students),
            )

        students.append(student)
        save_students(students)
        flash("Student added successfully!", "success")
        return redirect(url_for("index"))

    return render_template(
        "add_student.html",
        student={},
        editing=False,
        title="Add Student",
        roll=None,
        total_students=len(load_students()),
    )


@app.route("/edit/<roll>", methods=["GET", "POST"])
def edit_student(roll):
    """Edit student — protected: only teachers can edit records."""
    if teacher_session() is None:
        flash("Please log in as a teacher to edit student records.", "error")
        return redirect(url_for("index"))

    students = load_students()
    student = find_student(students, roll)

    if student is None:
        flash("Student not found!", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        updated = collect_form(request.form)
        # The Teacher Login field was removed from the form — keep the
        # existing value unless the form submits a new one.
        if not updated.get("teacher_login"):
            updated["teacher_login"] = student.get("teacher_login", "")
        errors = validate_student(updated, students, exclude_roll=roll)

        if errors:
            flash_errors(errors)
            return render_template(
                "add_student.html",
                student=updated,
                editing=True,
                title="Edit Student",
                roll=roll,
                total_students=len(students),
            )

        student.update(updated)
        save_students(students)
        flash("Student updated successfully!", "success")
        return redirect(url_for("index"))

    return render_template(
        "add_student.html",
        student=student,
        editing=True,
        title="Edit Student",
        roll=roll,
        total_students=len(students),
    )


@app.route("/delete/<roll>", methods=["POST"])
def delete_student(roll):
    """Delete student — protected: only teachers can delete records."""
    if teacher_session() is None:
        flash("Please log in as a teacher to delete student records.", "error")
        return redirect(url_for("index"))

    students = load_students()
    student = find_student(students, roll)

    if student is None:
        flash("Student not found!", "error")
    else:
        students = [s for s in students if s.get("roll") != roll]
        save_students(students)
        flash("Student deleted successfully!", "success")

    return redirect(url_for("index"))


# ---------------------------------------------------------------- teacher login

@app.route("/teacher_login", methods=["GET", "POST"])
def teacher_login():
    """Login form for registered teachers."""
    if request.method == "POST":
        teachers = load_teachers()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        teacher = find_teacher_by_email(teachers, email) if email else None

        if teacher and teacher.get("password_hash"):
            if check_password_hash(teacher["password_hash"], password):
                session["teacher_id"] = teacher["id"]
                session["teacher_name"] = teacher["name"]
                flash("Logged in successfully!", "success")
                return redirect(url_for("index"))

        flash("Invalid email or password.", "error")
        return render_template("teacher_login.html")

    return render_template("teacher_login.html")


@app.route("/teacher_logout")
def teacher_logout():
    """Clear the teacher session and return to the normal dashboard."""
    session.pop("teacher_id", None)
    session.pop("teacher_name", None)
    flash("Logged out successfully.", "success")
    return redirect(url_for("index"))


@app.route("/add_teacher", methods=["GET", "POST"])
def add_teacher():
    """Register a new teacher (Teacher Name, Phone, Email, Password)."""
    if request.method == "POST":
        teachers = load_teachers()
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        access_code = request.form.get("access_code", "").strip()
        required_code = os.environ.get("TEACHER_REGISTRATION_CODE")

        errors = {}
        if required_code and access_code != required_code:
            errors["access_code"] = "Invalid registration code."
        if not name:
            errors["name"] = "Teacher Name is required."
        if not phone:
            errors["phone"] = "Phone Number is required."
        if not email:
            errors["email"] = "Email Address is required."
        if not password:
            errors["password"] = "Password is required."

        if "phone" not in errors and not re.fullmatch(r"[0-9]{10}", phone):
            errors["phone"] = "Phone number must be exactly 10 digits."
        if "email" not in errors and not valid_email(email):
            errors["email"] = "Enter a valid email address."
        if "email" not in errors and find_teacher_by_email(teachers, email):
            errors["email"] = "A teacher with this email is already registered."

        if errors:
            flash_errors(errors)
            return render_template(
                "add_teacher.html",
                teacher_data={"name": name, "phone": phone, "email": email},
            )

        new_id = max((t.get("id", 0) for t in teachers), default=0) + 1
        teacher = {
            "id": new_id,
            "name": name,
            "phone": phone,
            "email": email,
            "password_hash": generate_password_hash(password),
        }
        teachers.append(teacher)
        save_teachers(teachers)

        flash("Teacher registered successfully!", "success")
        return redirect(url_for("index"))

    return render_template("add_teacher.html", teacher_data={})


if __name__ == "__main__":
    # host="0.0.0.0" lets phones on the same Wi-Fi reach the dashboard.
    # Debug is opt-in so a public deployment never exposes the debugger.
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", host="0.0.0.0")
