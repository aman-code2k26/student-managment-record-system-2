
import json
import os

FILE_NAME = "students.json"
TEMP_FILE = "students_temp.json"

students = []
file_error = False

# Required student fields
FIELDS = [
    "name", "roll", "class", "phone",
    "email", "marks", "percentage"
]


# Load student records
def load_students():
    global students, file_error

    if not os.path.exists(FILE_NAME):
        students = []
        file_error = False
        return

    try:
        with open(FILE_NAME, "r") as file:
            data = json.load(file)

        if not isinstance(data, list):
            raise ValueError("JSON data must be a list.")

        for student in data:
            if not isinstance(student, dict):
                raise ValueError("Invalid student record.")

            if not all(field in student for field in FIELDS):
                raise ValueError("Student record has missing fields.")

            if not all(isinstance(student[field], str) for field in FIELDS):
                raise ValueError("Student fields must contain text values.")

        students = data
        file_error = False
        print("Student records loaded successfully!")

    except (json.JSONDecodeError, ValueError) as error:
        print("JSON file error:", error)
        print("Please correct the JSON file before continuing.")
        students = []
        file_error = True

    except OSError as error:
        print("File error:", error)
        students = []
        file_error = True


# Save student records
def save_students():
    if file_error:
        print("Cannot save: Please fix the JSON file first.")
        return False

    try:
        with open(TEMP_FILE, "w") as file:
            json.dump(students, file, indent=4)

        os.replace(TEMP_FILE, FILE_NAME)
        return True

    except OSError as error:
        print("Unable to save data:", error)

        if os.path.exists(TEMP_FILE):
            os.remove(TEMP_FILE)

        return False


# Add a student
def add_student():
    print("\n--- ADD NEW STUDENT ---")

    roll = input("Enter Roll Number: ").strip()

    if not roll:
        print("Roll number cannot be empty!")
        return

    for student in students:
        if student["roll"] == roll:
            print("Roll number already exists!")
            return

    name = input("Enter Name: ").strip()

    if not name:
        print("Name cannot be empty!")
        return

    student = {
        "name": name,
        "roll": roll,
        "class": input("Enter Class: ").strip(),
        "phone": input("Enter Phone Number: ").strip(),
        "email": input("Enter Email: ").strip(),
        "marks": input("Enter Marks: ").strip(),
        "percentage": input("Enter Percentage: ").strip()
    }

    students.append(student)

    if save_students():
        print("Student added successfully!")
    else:
        students.pop()


# Display all students
def display_students():
    print("\n--- ALL STUDENT RECORDS ---")

    if not students:
        print("No student records found.")
        return

    for student in students:
        print("\n-----------------------------")
        print("Name:", student["name"])
        print("Roll Number:", student["roll"])
        print("Class:", student["class"])
        print("Phone:", student["phone"])
        print("Email:", student["email"])
        print("Marks:", student["marks"])
        print("Percentage:", student["percentage"] + "%")


# Search student
def search_student():
    print("\n--- SEARCH STUDENT ---")
    print("1. Search by Name")
    print("2. Search by Roll Number")

    choice = input("Enter your choice: ").strip()

    if choice == "1":
        name = input("Enter student name: ").strip().lower()

        if not name:
            print("Name cannot be empty!")
            return

        found = [
            student for student in students
            if name in student["name"].lower()
        ]

    elif choice == "2":
        roll = input("Enter Roll Number: ").strip()

        if not roll:
            print("Roll number cannot be empty!")
            return

        found = [
            student for student in students
            if student["roll"] == roll
        ]

    else:
        print("Invalid choice!")
        return

    if not found:
        print("Student not found!")
        return

    for student in found:
        print("\nName:", student["name"])
        print("Roll Number:", student["roll"])
        print("Class:", student["class"])
        print("Phone:", student["phone"])
        print("Email:", student["email"])
        print("Marks:", student["marks"])
        print("Percentage:", student["percentage"] + "%")


# Update student
def update_student():
    print("\n--- UPDATE STUDENT ---")

    roll = input("Enter Roll Number: ").strip()

    for student in students:
        if student["roll"] == roll:
            print("Press Enter to keep the old value.")

            old_data = student.copy()

            for field in [
                "name", "class", "phone",
                "email", "marks", "percentage"
            ]:
                value = input(
                    f"Enter new {field} ({student[field]}): "
                ).strip()

                if value:
                    student[field] = value

            if save_students():
                print("Student updated successfully!")
            else:
                student.update(old_data)

            return

    print("Student not found!")


# Delete student
def delete_student():
    print("\n--- DELETE STUDENT ---")

    roll = input("Enter Roll Number: ").strip()

    for index, student in enumerate(students):
        if student["roll"] == roll:
            removed_student = students.pop(index)

            if save_students():
                print("Student deleted successfully!")
            else:
                students.insert(index, removed_student)

            return

    print("Student not found!")


# Main menu
def main():
    load_students()

    if file_error:
        print("\nProgram is in read-only mode.")
        print("Fix students.json and restart the program.")
        return

    while True:
        print("\n================================")
        print(" STUDENT RECORD MANAGEMENT SYSTEM")
        print("================================")
        print("1. Add Student")
        print("2. Display All Students")
        print("3. Search Student")
        print("4. Update Student")
        print("5. Delete Student")
        print("6. Exit")

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            add_student()

        elif choice == "2":
            display_students()

        elif choice == "3":
            search_student()

        elif choice == "4":
            update_student()

        elif choice == "5":
            delete_student()

        elif choice == "6":
            print("Thank you for using the system!")
            break

        else:
            print("Invalid choice! Please try again.")


# Start program
if __name__ == "__main__":
    main()
