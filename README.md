# Student Management Record System

## Project Overview

This is a simple **Student Management Record System** made using **Python and Flask**.  
It helps manage student records in an easy way through a web page.

In this project, a teacher can:
- Add new student records
- View all student records
- Search students by name or roll number
- Edit student details
- Delete student records

Students/public users can see only limited information on the dashboard (name and roll number). Full details are visible after teacher login.

---

## Live Project

- **Live Website:** https://student-record-system-sigma.vercel.app
- **GitHub Repository:** https://github.com/aman-code2k26/student-managment-record-system-2

---

## Main Features

- **Dashboard:** Shows student records and summary information.
- **Search:** Find a student by name or roll number.
- **Add Student:** Teacher can add a new student record.
- **Edit Student:** Teacher can update existing student details.
- **Delete Student:** Teacher can remove a student record.
- **Teacher Registration:** A new teacher can create an account.
- **Teacher Login/Logout:** Only logged-in teachers can add, edit, or delete records.
- **Form Validation:** Checks for required fields, valid email, 10-digit phone number, numeric marks, and percentage between 0 and 100.
- **Duplicate Roll Number Check:** Two students cannot have the same roll number.

---

## Technologies Used

- **Python** - Programming language
- **Flask** - Web framework for creating the website
- **HTML** - For page structure
- **CSS** - For design and styling
- **JavaScript** - For frontend behavior
- **JSON Files** - For storing student and teacher data locally
- **Vercel** - For deployment (hosting the project online)
- **Vercel Blob** - For storage when deployed on Vercel

---

## Project Files

```text
student management record system/
│
├── app.py                  # Main Flask web application
├── student_management.py   # Command-line (terminal) version of the project
├── requirements.txt        # Required Python packages
├── vercel.json             # Vercel configuration file
├── students.json           # Student records data
├── teachers.json           # Teacher account data
├── templates/              # HTML pages
│   ├── base.html
│   ├── index.html
│   ├── add_student.html
│   ├── add_teacher.html
│   └── teacher_login.html
├── static/                 # CSS and JavaScript files
│   ├── style.css
│   └── main.js
└── public/static/          # Static files used by Flask app
    ├── style.css
    └── main.js
```

---

## How to Run the Project Locally

1. **Open the project folder** in VS Code or Terminal.

2. **Install the required packages:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Run the Flask app:**

   ```bash
   python app.py
   ```

4. **Open the browser** and go to:

   ```text
   http://127.0.0.1:5000
   ```

---

## How to Use the Project

1. Open the home page/dashboard.
2. Register as a teacher from the **Add Teacher** page.
3. Login from the **Teacher Login** page.
4. After login, you can:
   - Add a student
   - Edit a student
   - Delete a student
5. Use the search box to find students by name or roll number.
6. Logout when finished.

---

## Data Storage

- On a local computer, the project stores data in `students.json` and `teachers.json`.
- On Vercel, the project can use **Vercel Blob** storage when Blob credentials are available.
- Student records are saved carefully using atomic writing, which helps reduce file damage during saving.

---

## Conclusion

This project is a simple and useful system for managing student records.  
It shows how Python, Flask, HTML, CSS, and JSON can be used together to build a complete web application.