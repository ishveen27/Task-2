import streamlit as st
import pandas as pd
import plotly.express as px
from sklearn.ensemble import IsolationForest

# page setup
st.set_page_config(page_title="Placemux Dashboard", layout="wide")

st.title("📊 Placemux Analytics Dashboard")
st.write("A simple dashboard to analyze student performance, skills and placements")

# load data
@st.cache_data
def load_data():
    students = pd.read_csv("Data/1_students.csv")
    skills = pd.read_csv("Data/2_skills.csv")
    placements = pd.read_csv("Data/3_placement.csv")
    colleges = pd.read_csv("Data/4_college.csv")
    activity = pd.read_csv("Data/5_activity.csv")
    activity["date"] = pd.to_datetime(activity["date"], errors="coerce")
    activity = activity.dropna(subset=["date"])
    return students, skills, placements, colleges, activity
students, skills, placements, colleges, activity = load_data()

# sidebar filters
st.sidebar.header("Filters")
college = st.sidebar.selectbox(
    "Select College",
    ["All"] + sorted(students["college_name"].unique())
)
skill = st.sidebar.selectbox(
    "Select Skill",
    ["All"] + sorted(activity["skill_id"].unique())
)
date_range = st.sidebar.date_input(
    "Select Date Range",
    [activity["date"].min().date(), activity["date"].max().date()]
)
# apply filters
df_students = students.copy()
df_activity = activity.copy()
if college != "All":
    df_students = df_students[df_students["college_name"] == college]
if skill != "All":
    df_activity = df_activity[df_activity["skill_id"] == skill]
df_activity = df_activity[
    (df_activity["date"].dt.date >= date_range[0]) &
    (df_activity["date"].dt.date <= date_range[1])
]

# KPI SECTION
st.subheader("📌 Overview")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Students", len(df_students))
c2.metric("Avg Score", round(df_students["avg_score"].mean(), 2))
c3.metric("Avg Level", round(df_students["current_level"].mean(), 2))
c4.metric("Placement %", round(df_students["placed"].mean() * 100, 2))
st.markdown("---")

# DAU + weekly trend
st.subheader("📈 Activity Trends")
col1, col2 = st.columns(2)
dau = df_activity.groupby("date")["student_id"].nunique().reset_index()
fig1 = px.line(
    dau,
    x="date",
    y="student_id",
    markers=True,
    title="Daily Active Users"
)
col1.plotly_chart(fig1, use_container_width=True)

# weekly trend
weekly = df_activity.copy()
weekly["week"] = weekly["date"].dt.to_period("W").astype(str)
weekly = weekly.groupby("week").size().reset_index(name="activity")
fig2 = px.bar(
    weekly,
    x="week",
    y="activity",
    color="activity",
    title="Weekly Activity Trend"
)
col2.plotly_chart(fig2, use_container_width=True)
st.markdown("---")

# student funnel
st.subheader("🎯 Student Journey")
funnel = pd.DataFrame({
    "Stage": ["Signup", "Level 50+", "Interview", "Placed"],
    "Count": [
        len(df_students),
        len(df_students[df_students["current_level"] >= 50]),
        len(df_students[df_students["interview_status"] == "Yes"]),
        len(df_students[df_students["placed"] == 1])
    ]
})
fig3 = px.funnel(funnel, x="Count", y="Stage", title="Placement Funnel")
st.plotly_chart(fig3, use_container_width=True)
st.markdown("---")

# skill analysis
st.subheader("🧠 Skill Insights")
col1, col2 = st.columns(2)
skill_score = df_activity.groupby("skill_id")["score"].mean().reset_index()
fig4 = px.bar(
    skill_score,
    x="skill_id",
    y="score",
    color="score",
    title="Skill Difficulty (lower score = harder skill)"
)
col1.plotly_chart(fig4, use_container_width=True)
fig5 = px.bar(
    skills,
    x="skill",
    y="pass_rate",
    color="difficulty_level",
    title="Skill Pass Rate"
)
col2.plotly_chart(fig5, use_container_width=True)
st.markdown("---")

# college analysis
st.subheader("🏫 College Performance")
fig6 = px.bar(
    colleges,
    x="college_name",
    y="placement_rate",
    color="placement_rate",
    title="College Ranking"
)
st.plotly_chart(fig6, use_container_width=True)
st.markdown("---")


# student distribution
st.subheader("📊 Student Analysis")
col1, col2 = st.columns(2)
fig7 = px.histogram(
    df_students,
    x="avg_score",
    nbins=20,
    color_discrete_sequence=["#636EFA"],
    title="Score Distribution"
)
col1.plotly_chart(fig7, use_container_width=True)
fig8 = px.scatter(
    df_students,
    x="current_level",
    y="avg_score",
    color="placed",
    title="Level vs Score vs Placement"
)
col2.plotly_chart(fig8, use_container_width=True)
st.markdown("---")

# heatmap
st.subheader(" Skill Heatmap")
heatmap = df_activity.pivot_table(
    index="skill_id",
    columns="activity_type",
    values="score",
    aggfunc="mean"
).fillna(0)
fig9 = px.imshow(
    heatmap,
    aspect="auto",
    title="Skill vs Activity Performance"
)
st.plotly_chart(fig9, use_container_width=True)
st.markdown("---")

# anomaly detection
st.subheader("⚠️ At Risk Students")
model = IsolationForest(contamination=0.1, random_state=42)
risk_df = df_students.dropna(subset=["current_level", "avg_score"]).copy()
risk_df["risk"] = model.fit_predict(
    risk_df[["current_level", "avg_score"]]
)
anomalies = risk_df[risk_df["risk"] == -1]
st.dataframe(anomalies[["college_name", "avg_score", "current_level"]])
st.markdown("---")

# insights
st.subheader("📌 Quick Insights")
low_skill = skill_score.sort_values("score").iloc[0]["skill_id"]
top_college = colleges.sort_values("placement_rate", ascending=False).iloc[0]["college_name"]
st.success(f"""
- Weakest skill area: {low_skill}  
- Best performing college: {top_college}  
- Focus on students with low score + low level  
""")