
import pandas as pd
import numpy as np
import os

np.random.seed(42)

os.makedirs("data", exist_ok=True)

# 1. STUDENT DATA
students = []

for i in range(1, 41):
    students.append({
        "Student_ID": f"S{i:03}",
        "Name": f"Student_{i}",
        "Gender": np.random.choice(["Boys", "Girls"]),
        "Tamil": np.random.randint(20, 101),
        "English": np.random.randint(20, 101),
        "Maths": np.random.randint(20, 101),
        "Science": np.random.randint(20, 101),
        "Social": np.random.randint(20, 101)
    })

students_df = pd.DataFrame(students)

# 2. ATTENDANCE DATA
attendance = []

dates = pd.bdate_range("2026-06-01", "2026-11-30")

for sid in students_df["Student_ID"]:
    for date in dates:
        attendance.append({
            "Student_ID": sid,
            "Date": date,
            "Status": np.random.choice(
                ["Present", "Absent"],
                p=[0.9, 0.1]
            )
        })

attendance_df = pd.DataFrame(attendance)

# 3. MONTHLY MARKS
months = [
    "June", "July", "August",
    "September", "October", "November"
]

monthly = []

for _, student in students_df.iterrows():
    base = np.mean([
        student["Tamil"],
        student["English"],
        student["Maths"],
        student["Science"],
        student["Social"]
    ])

    for month_index, month in enumerate(months):
        marks = base - 10 + month_index * 2 + np.random.randint(-5, 6)

        monthly.append({
            "Student_ID": student["Student_ID"],
            "Month": month,
            "Average_Marks": max(0, min(100, marks))
        })

monthly_df = pd.DataFrame(monthly)

# 4. ASSIGNMENT DATA
assignments = []

for sid in students_df["Student_ID"]:
    submitted = np.random.randint(5, 11)

    assignments.append({
        "Student_ID": sid,
        "Assignments_Total": 10,
        "Assignments_Submitted": submitted
    })

assignments_df = pd.DataFrame(assignments)

# 5. CREATE EXCEL WITH FOUR SHEETS

with pd.ExcelWriter(
    "data/students.xlsx",
    engine="openpyxl"
) as writer:

    students_df.to_excel(
        writer,
        sheet_name="Students",
        index=False
    )

    attendance_df.to_excel(
        writer,
        sheet_name="Attendance",
        index=False
    )

    monthly_df.to_excel(
        writer,
        sheet_name="Monthly_Marks",
        index=False
    )

    assignments_df.to_excel(
        writer,
        sheet_name="Assignments",
        index=False
    )

print("SUCCESS! Excel file created.")
print("Total Students:", len(students_df))
print("Excel Sheets:")

print(
    pd.ExcelFile("data/students.xlsx").sheet_names
)
