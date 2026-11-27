"""
Smoke tests for the Student Management System website + teacher system.

Prerequisite: the app is running at http://127.0.0.1:5000
(start it with: python app.py).

Run:  python test_app.py
"""

import http.cookiejar
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:5000")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STUDENTS_FILE = os.path.join(BASE_DIR, "students.json")
TEACHERS_FILE = os.path.join(BASE_DIR, "teachers.json")

visitor = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
)
teacher = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
)

failures = []
csrf_tokens = {}
CSRF_PATTERN = re.compile(r'<input type="hidden" name="csrf_token" value="([^"]+)"')
REGISTRATION_CODE = os.environ.get("TEACHER_REGISTRATION_CODE", "")


def check(name, condition, detail=""):
    if condition:
        print("[PASS] " + name)
    else:
        print("[FAIL] " + name + ("  -- " + detail if detail else ""))
        failures.append(name)


def fetch(opener, path, method="GET", data=None):
    if method == "POST":
        data = dict(data or {})
        token = csrf_tokens.get(id(opener))
        if token:
            data["csrf_token"] = token
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    request = urllib.request.Request(BASE_URL + path, data=body, method=method)
    try:
        with opener.open(request) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace")


def remember_csrf(opener, path):
    """Load a page and store its hidden CSRF token for this browser session."""
    status, body = fetch(opener, path)
    match = CSRF_PATTERN.search(body)
    csrf_tokens[id(opener)] = match.group(1) if match else ""
    return status, body


def read_json(path):
    with open(path, "r") as file:
        return json.load(file)


def students_private_values():
    values = []
    for student in read_json(STUDENTS_FILE):
        values.extend([
            student["email"], student["phone"],
            student["marks"], student["percentage"],
        ])
    return values


print("== 1. Visitor dashboard (private details hidden) ==")
status, body = fetch(visitor, "/")
check("visitor dashboard returns 200", status == 200)
for fragment in ["Total Students", "Rahul kumar", "Aditya Raj", "145", "185"]:
    check("visitor dashboard shows " + fragment, fragment in body)
for value in students_private_values():
    check("visitor dashboard hides " + value, value not in body)
check("sidebar has Teacher Login option", 'href="/teacher_login"' in body)
check("sidebar has Add Teacher option", 'href="/add_teacher"' in body)

print("== 2. Teacher registration ==")
status, body = remember_csrf(teacher, "/add_teacher")
check("add teacher page returns 200", status == 200)
for field in ["name", "phone", "email", "password", "access_code"]:
    check("add teacher form has " + field + " field",
          'name="%s"' % field in body)

TEACHER = {
    "name": "Mr. Smith",
    "phone": "9876543210",
    "email": "smith@example.com",
    "password": "TeacherPass123",
    "access_code": REGISTRATION_CODE,
}
status, body = fetch(teacher, "/add_teacher", method="POST", data=TEACHER)
check("registration redirects to dashboard", status == 200)
check("registration success message shown",
      "Teacher registered successfully!" in body)

teachers = read_json(TEACHERS_FILE)
record = next((t for t in teachers if t["email"] == TEACHER["email"]), None)
check("teacher stored in teachers.json", record is not None)
check("teacher stored with name",
      record is not None and record["name"] == TEACHER["name"])
check("teacher stored with phone",
      record is not None and record["phone"] == TEACHER["phone"])
check("teacher password is hashed",
      record is not None and bool(record.get("password_hash"))
      and record["password_hash"] != TEACHER["password"])
check("plain password not stored anywhere",
      TEACHER["password"] not in open(TEACHERS_FILE).read())

print("== 3. Duplicate teacher email rejected ==")
status, body = fetch(teacher, "/add_teacher", method="POST", data=TEACHER)
check("duplicate teacher email rejected", "already registered" in body)
check("still one teacher in teachers.json", len(read_json(TEACHERS_FILE)) == 1)

print("== 4. Teacher login — incorrect credentials ==")
status, body = fetch(teacher, "/teacher_login", method="POST",
                     data={"email": TEACHER["email"], "password": "wrong"})
check("wrong password rejected", "Invalid email or password." in body)
status, body = fetch(teacher, "/teacher_login", method="POST",
                     data={"email": "noone@example.com",
                           "password": TEACHER["password"]})
check("unknown email rejected", "Invalid email or password." in body)
status, body = fetch(teacher, "/")
check("details still hidden after failed logins", "Rahul123@gmail.com" not in body)

print("== 5. Teacher login — correct credentials ==")
status, body = fetch(teacher, "/teacher_login", method="POST",
                     data={"email": TEACHER["email"],
                           "password": TEACHER["password"]})
check("login succeeds", status == 200 and "Rahul kumar" in body)
check("teacher name shown after login", TEACHER["name"] in body)
check("logout option shown after login", "/teacher_logout" in body)

print("== 6. Teacher dashboard — all student details visible ==")
status, body = fetch(teacher, "/")
for fragment in ["Rahul kumar", "Aditya Raj", "Class", "Phone",
                 "Email", "Marks", "Percentage"]:
    check("teacher dashboard shows " + fragment, fragment in body)
for value in students_private_values():
    check("teacher dashboard shows " + value, value in body)

print("== 7. Student detail routes protected ==")
status, body = fetch(visitor, "/edit/145")
check("visitor blocked from /edit/<roll>", "Edit Student" not in body)
status, body = fetch(visitor, "/delete/145", method="POST")
check("visitor delete attempt blocked",
      any(s["roll"] == "145" for s in read_json(STUDENTS_FILE)))
status, body = fetch(teacher, "/edit/145")
check("teacher can open /edit/<roll>", "Edit Student" in body)

print("== 8. Student management features (teacher) ==")
status, body = fetch(teacher, "/add")
check("add student form does not show Teacher Login",
      'name="teacher_login"' not in body)
new_student = {
    "name": "Test Student",
    "roll": "300",
    "teacher_login": "TR-101",
    "class": "CSE",
    "phone": "1234567890",
    "email": "test300@example.com",
    "marks": "500",
    "percentage": "100",
}
status, body = fetch(teacher, "/add", method="POST", data=new_student)
check("add student returns 200 after redirect", status == 200)
check("new student stored", any(s["roll"] == "300" for s in read_json(STUDENTS_FILE)))
check("add success flash shown", "Student added successfully!" in body)

status, body = fetch(teacher, "/add", method="POST", data={**new_student, "name": "Dup"})
check("duplicate roll rejected", "already exists" in body)

status, body = fetch(visitor, "/?q=rahul")
check("search by name works", "Rahul kumar" in body and "Aditya Raj" not in body)
status, body = fetch(visitor, "/?q=145")
check("search by roll works", "Rahul kumar" in body)

status, body = fetch(teacher, "/edit/300", method="POST",
                     data={**new_student, "name": "Edited Student"})
edited = next((s for s in read_json(STUDENTS_FILE) if s["roll"] == "300"), None)
check("edited student updated",
      edited is not None and edited["name"] == "Edited Student")
check("edited student keeps teacher_login",
      edited is not None and edited.get("teacher_login") == "TR-101")

status, body = fetch(teacher, "/delete/300", method="POST")
check("student deleted", all(s["roll"] != "300" for s in read_json(STUDENTS_FILE)))
check("delete flash shown", "Student deleted successfully!" in body)

print("== 9. Logout hides private details again ==")
status, body = fetch(teacher, "/teacher_logout")
status, body = fetch(teacher, "/")
check("visitor view after logout", "Rahul123@gmail.com" not in body)
for value in students_private_values():
    check("details hidden after logout (" + value + ")", value not in body)

print("== 10. Data integrity ==")
students = read_json(STUDENTS_FILE)
rolls = sorted(s["roll"] for s in students)
check("original student records preserved",
      any(s["roll"] == "145" and s["name"] == "Rahul kumar" for s in students)
      and any(s["roll"] == "185" and s["name"] == "Aditya Raj" for s in students),
      "rolls=" + str(rolls))
check("test student record removed",
      all(s["roll"] != "300" for s in students))

print()
if failures:
    print(str(len(failures)) + " check(s) FAILED")
    raise SystemExit(1)
print("All checks passed!")
