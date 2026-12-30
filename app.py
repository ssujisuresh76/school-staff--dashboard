
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from io import BytesIO

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Class Teacher Dashboard",
    page_icon="🎓",
    layout="wide"
)

st.markdown("""
<style>
.block-container {
    padding-top: 3.5rem;
    padding-bottom: 0.35rem;
    padding-left: 1.25rem;
    padding-right: 1.25rem;
}
.main-title {
    text-align: center;
    font-size: 23px;
    font-weight: 700;
    margin: 0 0 2px 0;
    padding: 0;
}
.main-caption {
    text-align: center;
    font-size: 11px;
    color: #64748B;
    margin: 0 0 8px 0;
}
.section-title {
    font-size: 15px;
    font-weight: 650;
    margin: 5px 0 3px 0;
}
[data-testid="stMetric"] {
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    padding: 6px 9px;
    border-radius: 8px;
    min-height: 62px;
}
[data-testid="stMetricLabel"] {
    font-size: 11px !important;
}
[data-testid="stMetricValue"] {
    font-size: 20px !important;
    font-weight: 600;
}
div[data-testid="stVerticalBlock"] {
    gap: 0.35rem;
}
div[data-testid="stPlotlyChart"] {
    padding: 0 !important;
}
h1, h2, h3 {
    margin-top: 0.2rem !important;
    margin-bottom: 0.25rem !important;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. LOAD EXCEL DATA
# ==========================================

FILE = Path("data/students.xlsx")

if not FILE.exists():
    st.error("students.xlsx not found inside data folder.")
    st.info("Please run: python create_excel.py")
    st.stop()

try:
    students = pd.read_excel(FILE, sheet_name="Students")
    attendance = pd.read_excel(FILE, sheet_name="Attendance")
    monthly = pd.read_excel(FILE, sheet_name="Monthly_Marks")
    assignments = pd.read_excel(FILE, sheet_name="Assignments")

except Exception as e:
    st.error(f"Excel Error: {e}")
    st.stop()

subjects = [
    "Tamil",
    "English",
    "Maths",
    "Science",
    "Social"
]

# ==========================================
# 3. VALIDATE EXCEL DATA
# ==========================================

required_columns = [
    "Student_ID",
    "Name",
    "Gender"
] + subjects

missing_columns = [
    col for col in required_columns
    if col not in students.columns
]

if missing_columns:
    st.error(f"Missing columns: {missing_columns}")
    st.stop()

if students.empty:
    st.error("No student data found.")
    st.stop()

attendance_required = [
    "Student_ID", "Date", "Status"
]

if not all(col in attendance.columns for col in attendance_required):
    st.error("Attendance sheet columns are incorrect.")
    st.stop()

monthly_required = [
    "Student_ID", "Month", "Average_Marks"
]

if not all(col in monthly.columns for col in monthly_required):
    st.error("Monthly_Marks sheet columns are incorrect.")
    st.stop()

assignment_required = [
    "Assignments_Total", "Assignments_Submitted"
]

if not all(col in assignments.columns for col in assignment_required):
    st.error("Assignments sheet columns are incorrect.")
    st.stop()

# ==========================================
# 4. STUDENT DATA CALCULATIONS
# ==========================================

df = students.copy()

for subject in subjects:
    df[subject] = pd.to_numeric(
        df[subject],
        errors="coerce"
    ).fillna(0)

df["Total"] = df[subjects].sum(axis=1)

df["Average"] = df[subjects].mean(axis=1)

df["Result"] = np.where(
    df[subjects].ge(35).all(axis=1),
    "Pass",
    "Fail"
)

df["Rank"] = df["Average"].rank(
    ascending=False,
    method="min"
).astype(int)

df["Grade"] = pd.cut(
    df["Average"],
    bins=[-1, 35, 50, 60, 75, 101],
    labels=["F", "D", "C", "B", "A"]
)

# ==========================================
# 5. ATTENDANCE DATA
# ==========================================

att = attendance.copy()

att["Date"] = pd.to_datetime(
    att["Date"],
    errors="coerce"
)

att["Status"] = (
    att["Status"]
    .astype(str)
    .str.strip()
    .str.title()
)

att = att[
    att["Student_ID"].isin(df["Student_ID"])
].copy()

# ==========================================
# 6. MONTHLY MARKS DATA
# ==========================================

mon = monthly.copy()

mon["Average_Marks"] = pd.to_numeric(
    mon["Average_Marks"],
    errors="coerce"
)

mon = mon[
    mon["Student_ID"].isin(df["Student_ID"])
].copy()

month_order = [
    "January", "February", "March",
    "April", "May", "June",
    "July", "August", "September",
    "October", "November", "December"
]

mon["Month"] = mon["Month"].astype(str).str.strip()

mon["Month_Number"] = mon["Month"].map(
    {name: i for i, name in enumerate(month_order)}
)

mon = mon.sort_values(
    ["Student_ID", "Month_Number"]
)

# ==========================================
# 7. ASSIGNMENT DATA
# ==========================================

ass = assignments.copy()

ass["Assignments_Total"] = pd.to_numeric(
    ass["Assignments_Total"],
    errors="coerce"
).fillna(0)

ass["Assignments_Submitted"] = pd.to_numeric(
    ass["Assignments_Submitted"],
    errors="coerce"
).fillna(0)

# ==========================================
# 8. MAIN KPI CALCULATIONS
# ==========================================

total = len(df)

gender = df["Gender"].astype(str).str.strip().str.lower()

boys = int((gender == "boys").sum())
girls = int((gender == "girls").sum())

passed = int((df["Result"] == "Pass").sum())
failed = int((df["Result"] == "Fail").sum())

average = float(df["Average"].mean())

pass_pct = passed / total * 100 if total else 0
fail_pct = failed / total * 100 if total else 0

highest = float(df["Total"].max())
lowest = float(df["Total"].min())

# Latest attendance date

if not att.empty and att["Date"].notna().any():

    selected_date = att["Date"].max().date()

    daily = att[
        att["Date"].dt.date == selected_date
    ].copy()

else:
    selected_date = None
    daily = pd.DataFrame(columns=att.columns)

present = int(
    (daily["Status"] == "Present").sum()
)

absent = int(
    (daily["Status"] == "Absent").sum()
)

attendance_pct = (
    (att["Status"] == "Present").mean() * 100
    if len(att) else 0
)

# ==========================================
# 9. STUDENT ATTENDANCE PERCENTAGE
# ==========================================

if not att.empty:

    student_att = (
        att.groupby("Student_ID")["Status"]
        .apply(
            lambda x: (x == "Present").mean() * 100
        )
        .reset_index(name="Attendance_Percentage")
    )

else:

    student_att = pd.DataFrame(
        columns=["Student_ID", "Attendance_Percentage"]
    )

student_att = df[
    ["Student_ID", "Name"]
].merge(
    student_att,
    on="Student_ID",
    how="left"
)

student_att["Attendance_Percentage"] = (
    student_att["Attendance_Percentage"].fillna(0)
)

# ==========================================
# 10. SUBJECT-WISE CALCULATIONS
# ==========================================

subject_avg = df[subjects].mean().reset_index()

subject_avg.columns = [
    "Subject",
    "Average"
]

subject_result = []

for subject in subjects:

    subject_result.append({
        "Subject": subject,
        "Pass": int((df[subject] >= 35).sum()),
        "Fail": int((df[subject] < 35).sum())
    })

subject_df = pd.DataFrame(subject_result)

# ==========================================
# 11. GRADE-WISE CALCULATIONS
# ==========================================

grade_data = (
    df["Grade"]
    .value_counts()
    .reindex(["A", "B", "C", "D", "F"], fill_value=0)
    .rename_axis("Grade")
    .reset_index(name="Count")
)

# ==========================================
# 12. TOP AND LOW PERFORMING STUDENTS
# ==========================================

top10 = df.nlargest(10, "Total").copy()

low10 = df.nsmallest(10, "Average").copy()

ranking = df.sort_values(
    ["Rank", "Name"]
).copy()

below35 = df[
    df[subjects].lt(35).any(axis=1)
].copy()

# ==========================================
# 13. MONTHLY ATTENDANCE TREND
# ==========================================

if not att.empty:

    attendance_trend = (
        att.dropna(subset=["Date"])
        .assign(
            Month=lambda x: x["Date"].dt.strftime("%B"),
            Present=lambda x: x["Status"] == "Present"
        )
        .groupby("Month")["Present"]
        .mean()
        .mul(100)
        .reindex(month_order)
        .dropna()
        .reset_index()
    )

    attendance_trend.columns = [
        "Month",
        "Attendance"
    ]

else:

    attendance_trend = pd.DataFrame(
        columns=["Month", "Attendance"]
    )

# ==========================================
# 14. MONTHLY MARKS PROGRESS
# ==========================================

if not mon.empty:

    marks_trend = (
        mon.groupby("Month")["Average_Marks"]
        .mean()
        .reset_index()
    )

    marks_trend["Month_Number"] = (
        marks_trend["Month"].map(
            {name: i for i, name in enumerate(month_order)}
        )
    )

    marks_trend = (
        marks_trend.sort_values("Month_Number")
        .drop(columns="Month_Number")
    )

else:

    marks_trend = pd.DataFrame(
        columns=["Month", "Average_Marks"]
    )

# ==========================================
# 15. STUDENT IMPROVEMENT
# ==========================================

improvement_list = []

for sid, group in mon.groupby("Student_ID"):

    group = group.sort_values("Month_Number")

    values = group["Average_Marks"].dropna()

    if len(values) >= 2:

        first = values.iloc[0]
        last = values.iloc[-1]

        improvement = (
            (last - first) / first * 100
            if first != 0 else 0
        )

        improvement_list.append({
            "Student_ID": sid,
            "Improvement": improvement
        })

improvement_df = pd.DataFrame(
    improvement_list,
    columns=["Student_ID", "Improvement"]
)

improvement_df = df[
    ["Student_ID", "Name"]
].merge(
    improvement_df,
    on="Student_ID",
    how="left"
)

improvement_df["Improvement"] = (
    improvement_df["Improvement"].fillna(0)
)

# ==========================================
# 16. ASSIGNMENT SUBMISSION
# ==========================================

total_assignments = ass["Assignments_Total"].sum()

submitted = ass["Assignments_Submitted"].sum()

not_submitted = max(
    0,
    total_assignments - submitted
)

submission_pct = (
    submitted / total_assignments * 100
    if total_assignments > 0 else 0
)

# ==========================================
# 17. SIDEBAR - 25 KPI NAVIGATION
# ==========================================

kpi_menu = [
    "1. Total Students",
    "2. Boys Student Count",
    "3. Girls Student Count",
    "4. Daily Present Students",
    "5. Daily Absent Students",
    "6. Class Attendance Percentage",
    "7. Student-wise Attendance",
    "8. Overall Class Average",
    "9. Class Pass Percentage",
    "10. Class Fail Percentage",
    "11. Grade-wise Student Count",
    "12. Top 10 Students",
    "13. Low Performing Students",
    "14. Highest Total Marks",
    "15. Lowest Total Marks",
    "16. Subject-wise Average",
    "17. Subject-wise Pass Count",
    "18. Subject-wise Fail Count",
    "19. Student Individual Performance",
    "20. Student Improvement",
    "21. Monthly Attendance Trend",
    "22. Monthly Marks Progress",
    "23. Assignment Submission",
    "24. Students Below 35 Marks",
    "25. Class Performance Ranking"
]

st.sidebar.title("🎓 Class Teacher")
st.sidebar.subheader("📊 KPI Navigation")

selected_kpi = st.sidebar.radio(
    "Select KPI Chart",
    ["Choose KPI"] + kpi_menu,
    index=0
)

st.sidebar.divider()

st.sidebar.caption(
    "Select one KPI to view its individual analysis."
)

# Main dashboard heading - native Streamlit title for reliable rendering
st.markdown(
    """
    <style>
    .main-heading-wrap { text-align: center; margin: 0 0 14px 0; padding-top: 2px; }
    .main-heading-wrap h1 { font-size: 27px !important; font-weight: 750 !important; margin: 0 !important; padding: 0 !important; }
    .main-heading-wrap p { font-size: 13px; color: #64748B; margin: 2px 0 0 0; }
    </style>
    <div class="main-heading-wrap">
      <h1>🎓 Class Teacher Performance Dashboard</h1>
      <p>Student Attendance &amp; Academic Analysis</p>
    </div>
    """,
    unsafe_allow_html=True
)

# ==========================================
# 18. COMPACT OVERALL DASHBOARD
# ==========================================

if selected_kpi == "Choose KPI":

    # Four compact KPI cards
    k1, k2, k3, k4 = st.columns(4, gap="small")
    k1.metric("Total Students", total)
    k2.metric("Boys", boys)
    k3.metric("Girls", girls)
    k4.metric("Pass Rate", f"{pass_pct:.1f}%")

    # First chart row
    col1, col2 = st.columns(2, gap="small")

    with col1:
        result_data = pd.DataFrame({
            "Result": ["Pass", "Fail"],
            "Count": [passed, failed]
        })
        fig1 = px.pie(
            result_data, names="Result", values="Count",
            title="Pass vs Fail", hole=0.45,
            color="Result",
            color_discrete_map={"Pass": "#16A34A", "Fail": "#EF4444"}
        )
        fig1.update_layout(
            height=205, margin=dict(l=5, r=5, t=35, b=5),
            font=dict(size=9), title_font=dict(size=13),
            legend=dict(font=dict(size=9), orientation="h",
                        yanchor="bottom", y=-0.05,
                        xanchor="center", x=0.5)
        )
        st.plotly_chart(fig1, use_container_width=True,
                        config={"displayModeBar": False})

    with col2:
        fig2 = px.bar(
            subject_avg, x="Subject", y="Average",
            color="Subject", text_auto=".1f",
            title="Subject Average"
        )
        fig2.update_layout(
            height=205, margin=dict(l=5, r=5, t=35, b=5),
            font=dict(size=9), title_font=dict(size=13),
            showlegend=False
        )
        fig2.update_traces(textfont_size=9)
        st.plotly_chart(fig2, use_container_width=True,
                        config={"displayModeBar": False})

    # Second chart row
    col3, col4 = st.columns(2, gap="small")

    with col3:
        if not attendance_trend.empty:
            fig3 = px.line(
                attendance_trend, x="Month", y="Attendance",
                markers=True, title="Attendance Trend"
            )
            fig3.update_yaxes(range=[0, 100], title=None)
            fig3.update_layout(
                height=205, margin=dict(l=5, r=5, t=35, b=5),
                font=dict(size=9), title_font=dict(size=13),
                xaxis_title=None
            )
            fig3.update_traces(line_width=2, marker_size=5)
            st.plotly_chart(fig3, use_container_width=True,
                            config={"displayModeBar": False})
        else:
            st.info("Monthly attendance data not available.")

    with col4:
        fig4 = px.bar(
            top10.sort_values("Total"), x="Total", y="Name",
            orientation="h", color="Total", title="Top 10 Students"
        )
        fig4.update_layout(
            height=205, margin=dict(l=5, r=5, t=35, b=5),
            font=dict(size=9), title_font=dict(size=13),
            xaxis_title=None, yaxis_title=None,
            coloraxis_showscale=False
        )
        fig4.update_traces(marker_showscale=False)
        st.plotly_chart(fig4, use_container_width=True,
                        config={"displayModeBar": False})

    st.caption("Select a KPI from the sidebar to view its individual analysis.")

# ==========================================
# 20. INDIVIDUAL KPI ANALYSIS
# ==========================================

st.markdown("### Individual KPI Analysis")

# ==========================================
# KPI 1 - TOTAL STUDENTS
# ==========================================

if selected_kpi == "1. Total Students":

    st.subheader("1. Total Students in Class")

    st.metric("Total Students", total)

    gender_data = pd.DataFrame({
        "Gender": ["Boys", "Girls"],
        "Count": [boys, girls]
    })

    fig = px.pie(
        gender_data,
        names="Gender",
        values="Count",
        title="Total Student Distribution",
        hole=0.4
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 2 - BOYS STUDENTS
# ==========================================

elif selected_kpi == "2. Boys Student Count":

    st.subheader("2. Boys Student Count")

    st.metric("Total Boys", boys)

    boys_data = df[
        df["Gender"].astype(str).str.lower() == "boys"
    ]

    fig = px.bar(
        boys_data,
        x="Name",
        y="Total",
        color="Total",
        title="Boys Academic Performance"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 3 - GIRLS STUDENTS
# ==========================================

elif selected_kpi == "3. Girls Student Count":

    st.subheader("3. Girls Student Count")

    st.metric("Total Girls", girls)

    girls_data = df[
        df["Gender"].astype(str).str.lower() == "girls"
    ]

    fig = px.bar(
        girls_data,
        x="Name",
        y="Total",
        color="Total",
        title="Girls Academic Performance"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 4 - DAILY PRESENT
# ==========================================

elif selected_kpi == "4. Daily Present Students":

    st.subheader("4. Daily Present Students")

    st.metric("Daily Present Students", present)

    if selected_date is not None:
        st.caption(f"Date: {selected_date}")

    fig = px.bar(
        pd.DataFrame({
            "Status": ["Present"],
            "Count": [present]
        }),
        x="Status",
        y="Count",
        text="Count",
        color="Status",
        title="Daily Present Students"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 5 - DAILY ABSENT
# ==========================================

elif selected_kpi == "5. Daily Absent Students":

    st.subheader("5. Daily Absent Students")

    st.metric("Daily Absent Students", absent)

    if selected_date is not None:
        st.caption(f"Date: {selected_date}")

    fig = px.bar(
        pd.DataFrame({
            "Status": ["Absent"],
            "Count": [absent]
        }),
        x="Status",
        y="Count",
        text="Count",
        color="Status",
        title="Daily Absent Students"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 6 - ATTENDANCE PERCENTAGE
# ==========================================

elif selected_kpi == "6. Class Attendance Percentage":

    st.subheader("6. Class Attendance Percentage")

    st.metric(
        "Class Attendance",
        f"{attendance_pct:.2f}%"
    )

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=attendance_pct,
            title={"text": "Class Attendance Percentage"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": "#16A34A"},
                "steps": [
                    {"range": [0, 35], "color": "#FEE2E2"},
                    {"range": [35, 75], "color": "#FEF3C7"},
                    {"range": [75, 100], "color": "#DCFCE7"}
                ]
            }
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 7 - STUDENT-WISE ATTENDANCE
# ==========================================

elif selected_kpi == "7. Student-wise Attendance":

    st.subheader("7. Student-wise Attendance Percentage")

    fig = px.bar(
        student_att.sort_values("Attendance_Percentage"),
        x="Attendance_Percentage",
        y="Name",
        orientation="h",
        color="Attendance_Percentage",
        title="Student-wise Attendance Percentage"
    )

    fig.update_xaxes(range=[0, 100])

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        student_att,
        use_container_width=True
    )

# ==========================================
# KPI 8 - CLASS AVERAGE
# ==========================================

elif selected_kpi == "8. Overall Class Average":

    st.subheader("8. Overall Class Average Marks")

    st.metric("Class Average", f"{average:.2f}")

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=average,
            title={"text": "Overall Class Average"},
            gauge={"axis": {"range": [0, 100]}}
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 9 - PASS PERCENTAGE
# ==========================================

elif selected_kpi == "9. Class Pass Percentage":

    st.subheader("9. Class Pass Percentage")

    st.metric("Pass Percentage", f"{pass_pct:.2f}%")

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=pass_pct,
            title={"text": "Class Pass Percentage"},
            gauge={"axis": {"range": [0, 100]}}
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 10 - FAIL PERCENTAGE
# ==========================================

elif selected_kpi == "10. Class Fail Percentage":

    st.subheader("10. Class Fail Percentage")

    st.metric("Fail Percentage", f"{fail_pct:.2f}%")

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=fail_pct,
            title={"text": "Class Fail Percentage"},
            gauge={"axis": {"range": [0, 100]}}
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 11 - GRADE-WISE STUDENTS
# ==========================================

elif selected_kpi == "11. Grade-wise Student Count":

    st.subheader("11. Grade-wise Student Count")

    fig = px.bar(
        grade_data,
        x="Grade",
        y="Count",
        color="Grade",
        text="Count",
        title="Grade-wise Student Distribution"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 12 - TOP 10 STUDENTS
# ==========================================

elif selected_kpi == "12. Top 10 Students":

    st.subheader("12. Top 10 Students")

    fig = px.bar(
        top10.sort_values("Total"),
        x="Total",
        y="Name",
        orientation="h",
        color="Total",
        text="Total",
        title="Top 10 Students Performance"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        top10[
            ["Student_ID", "Name", "Total", "Average", "Rank"]
        ],
        use_container_width=True
    )

# ==========================================
# KPI 13 - LOW PERFORMING STUDENTS
# ==========================================

elif selected_kpi == "13. Low Performing Students":

    st.subheader("13. Low Performing Students")

    fig = px.bar(
        low10,
        x="Name",
        y="Average",
        color="Average",
        title="Lowest 10 Student Averages"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        low10[
            ["Student_ID", "Name", "Average", "Result"]
        ],
        use_container_width=True
    )

# ==========================================
# KPI 14 - HIGHEST TOTAL MARKS
# ==========================================

elif selected_kpi == "14. Highest Total Marks":

    st.subheader("14. Highest Total Marks")

    highest_student = df.loc[df["Total"].idxmax()]

    st.metric("Highest Total Marks", f"{highest:.0f}")

    st.write("Student Name:", highest_student["Name"])

    fig = px.bar(
        df.nlargest(10, "Total"),
        x="Name",
        y="Total",
        color="Total",
        title="Highest Total Marks"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 15 - LOWEST TOTAL MARKS
# ==========================================

elif selected_kpi == "15. Lowest Total Marks":

    st.subheader("15. Lowest Total Marks")

    lowest_student = df.loc[df["Total"].idxmin()]

    st.metric("Lowest Total Marks", f"{lowest:.0f}")

    st.write("Student Name:", lowest_student["Name"])

    fig = px.bar(
        df.nsmallest(10, "Total"),
        x="Name",
        y="Total",
        color="Total",
        title="Lowest Total Marks"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 16 - SUBJECT-WISE AVERAGE
# ==========================================

elif selected_kpi == "16. Subject-wise Average":

    st.subheader("16. Subject-wise Average Marks")

    fig = px.bar(
        subject_avg,
        x="Subject",
        y="Average",
        color="Subject",
        text_auto=".1f",
        title="Subject-wise Average Marks"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 17 - SUBJECT-WISE PASS COUNT
# ==========================================

elif selected_kpi == "17. Subject-wise Pass Count":

    st.subheader("17. Subject-wise Pass Count")

    fig = px.bar(
        subject_df,
        x="Subject",
        y="Pass",
        color="Subject",
        text="Pass",
        title="Subject-wise Pass Count"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI 18 - SUBJECT-WISE FAIL COUNT
# ==========================================

elif selected_kpi == "18. Subject-wise Fail Count":

    st.subheader("18. Subject-wise Fail Count")

    fig = px.bar(
        subject_df,
        x="Subject",
        y="Fail",
        color="Subject",
        text="Fail",
        title="Subject-wise Fail Count"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ==========================================
# KPI 19 - STUDENT INDIVIDUAL PERFORMANCE
# ==========================================

elif selected_kpi == "19. Student Individual Performance":

    st.subheader("19. Student Individual Performance")

    selected_student = st.selectbox(
        "Select Student",
        df["Name"].tolist()
    )

    student = df[
        df["Name"] == selected_student
    ].iloc[0]

    individual_data = pd.DataFrame({
        "Subject": subjects,
        "Marks": [student[s] for s in subjects]
    })

    fig = px.bar(
        individual_data,
        x="Subject",
        y="Marks",
        color="Subject",
        text="Marks",
        title=f"Individual Performance - {selected_student}"
    )

    fig.update_yaxes(range=[0, 100])

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.metric("Total Marks", f"{student['Total']:.0f}")
    st.metric("Average Marks", f"{student['Average']:.2f}")
    st.metric("Class Rank", int(student["Rank"]))
    st.metric("Result", student["Result"])

# ==========================================
# KPI 20 - STUDENT IMPROVEMENT
# ==========================================

elif selected_kpi == "20. Student Improvement":

    st.subheader("20. Student Improvement Percentage")

    fig = px.bar(
        improvement_df.sort_values("Improvement"),
        x="Name",
        y="Improvement",
        color="Improvement",
        title="Student Improvement Percentage"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        improvement_df,
        use_container_width=True
    )

# ==========================================
# KPI 21 - MONTHLY ATTENDANCE TREND
# ==========================================

elif selected_kpi == "21. Monthly Attendance Trend":

    st.subheader("21. Monthly Attendance Trend")

    if not attendance_trend.empty:

        fig = px.line(
            attendance_trend,
            x="Month",
            y="Attendance",
            markers=True,
            text="Attendance",
            title="Monthly Attendance Trend"
        )

        fig.update_yaxes(range=[0, 100])

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.warning(
            "Monthly attendance data not available."
        )

# ==========================================
# KPI 22 - MONTHLY MARKS PROGRESS
# ==========================================

elif selected_kpi == "22. Monthly Marks Progress":

    st.subheader("22. Monthly Marks Progress")

    if not marks_trend.empty:

        fig = px.line(
            marks_trend,
            x="Month",
            y="Average_Marks",
            markers=True,
            text="Average_Marks",
            title="Monthly Marks Progress"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.warning(
            "Monthly marks data not available."
        )

# ==========================================
# KPI 23 - ASSIGNMENT SUBMISSION
# ==========================================

elif selected_kpi == "23. Assignment Submission":

    st.subheader("23. Assignment Submission Percentage")

    st.metric(
        "Submission Percentage",
        f"{submission_pct:.2f}%"
    )

    assignment_data = pd.DataFrame({
        "Status": ["Submitted", "Not Submitted"],
        "Count": [
            submitted,
            not_submitted
        ]
    })

    if total_assignments > 0:

        fig = px.pie(
            assignment_data,
            names="Status",
            values="Count",
            hole=0.4,
            title="Assignment Submission Status",
            color="Status",
            color_discrete_map={
                "Submitted": "#16A34A",
                "Not Submitted": "#EF4444"
            }
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.warning(
            "Assignment data not available."
        )

# ==========================================
# KPI 24 - STUDENTS BELOW 35 MARKS
# ==========================================

elif selected_kpi == "24. Students Below 35 Marks":

    st.subheader("24. Students Below 35 Marks")

    st.metric(
        "Students Below 35",
        len(below35)
    )

    if not below35.empty:

        below35_data = below35.melt(
            id_vars=["Student_ID", "Name"],
            value_vars=subjects,
            var_name="Subject",
            value_name="Marks"
        )

        below35_data = below35_data[
            below35_data["Marks"] < 35
        ]

        fig = px.bar(
            below35_data,
            x="Name",
            y="Marks",
            color="Subject",
            barmode="group",
            title="Students Below 35 Marks"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            below35[
                ["Student_ID", "Name"] + subjects
            ],
            use_container_width=True
        )

    else:

        st.success(
            "No students below 35 marks."
        )

# ==========================================
# KPI 25 - CLASS PERFORMANCE RANKING
# ==========================================

elif selected_kpi == "25. Class Performance Ranking":

    st.subheader("25. Class Performance Ranking")

    ranking = df.sort_values(
        ["Rank", "Name"]
    )

    fig = px.bar(
        ranking,
        x="Name",
        y="Average",
        color="Average",
        title="Class Performance Ranking"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        ranking[
            [
                "Rank",
                "Student_ID",
                "Name",
                "Total",
                "Average",
                "Result"
            ]
        ],
        use_container_width=True
    )

