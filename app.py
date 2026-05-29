import streamlit as st
import sqlite3
import hashlib
from datetime import datetime
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="HealthGuard AI", page_icon="🩺")

DB_NAME = "healthguard.db"

# ------------------------ Database functions ------------------------
def get_db():
    conn = sqlite3.connect(DB_NAME)
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password_hash TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS health_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            age INTEGER,
            gender TEXT,
            height_cm REAL,
            weight_kg REAL,
            systolic_bp INTEGER,
            diastolic_bp INTEGER,
            sugar_level REAL,
            sleep_hours REAL,
            stress_level INTEGER,
            symptoms TEXT,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()

def hash_password(pwd: str) -> str:
    return hashlib.sha256(pwd.encode()).hexdigest()

def signup_user(username: str, password: str):
    conn = get_db()
    cur = conn.cursor()
    pwd_hash = hash_password(password)
    try:
        cur.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, pwd_hash))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def login_user(username: str, password: str) -> bool:
    conn = get_db()
    cur = conn.cursor()
    pwd_hash = hash_password(password)
    cur.execute("SELECT id FROM users WHERE username=? AND password_hash=?", (username, pwd_hash))
    row = cur.fetchone()
    conn.close()
    return row is not None

def save_health_log(username, data):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO health_logs
        (username, age, gender, height_cm, weight_kg, systolic_bp, diastolic_bp,
         sugar_level, sleep_hours, stress_level, symptoms, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        username,
        data["age"],
        data["gender"],
        data["height_cm"],
        data["weight_kg"],
        data["systolic_bp"],
        data["diastolic_bp"],
        data["sugar_level"],
        data["sleep_hours"],
        data["stress_level"],
        data["symptoms"],
        datetime.now().isoformat()
    ))
    conn.commit()
    conn.close()

def get_health_logs(username):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT age, gender, height_cm, weight_kg, systolic_bp, diastolic_bp,
               sugar_level, sleep_hours, stress_level, symptoms, created_at
        FROM health_logs
        WHERE username = ?
        ORDER BY created_at ASC
    """, (username,))
    rows = cur.fetchall()
    conn.close()
    return rows

# ------------------------ AI Risk Scoring ------------------------
def calculate_risk_score(data):
    points = 0
    insights = []

    systolic = data["systolic_bp"]
    diastolic = data["diastolic_bp"]
    if systolic > 140:
        points += 3
        insights.append("Your systolic BP is high (>140).")
    elif systolic > 130:
        points += 2
        insights.append("Your systolic BP is elevated (130–140).")
    if diastolic > 90:
        points += 2
        insights.append("Your diastolic BP is high (>90).")

    sugar = data["sugar_level"]
    if sugar > 140:
        points += 3
        insights.append("Your blood sugar is elevated (>140 mg/dL).")
    elif sugar > 110:
        points += 2
        insights.append("Your blood sugar is slightly high (110–140 mg/dL).")

    sleep = data["sleep_hours"]
    if sleep < 5:
        points += 3
        insights.append("Your sleep is very low (<5 hours).")
    elif sleep < 6:
        points += 2
        insights.append("Your sleep is low (5–6 hours).")

    stress = data["stress_level"]
    if stress == 5:
        points += 2
        insights.append("Your stress level is very high (5/5).")
    elif stress == 4:
        points += 1
        insights.append("Your stress level is high (4/5).")

    if data["symptoms"].strip() != "":
        points += 2
        insights.append("You reported symptoms; monitor closely.")

    if points <= 3:
        risk_category = "Low Risk"
    elif points <= 7:
        risk_category = "Moderate Risk"
    else:
        risk_category = "High Risk"

    return points, risk_category, insights

# ------------------------ Initialize DB ------------------------
init_db()

# ------------------------ Page Title ------------------------
st.title("🩺 HealthGuard AI – Preventive Health Monitoring System")
st.write("AI-powered health assistant for early risk detection.")

# ------------------------ Session state ------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = None

# ------------------------ Tabs ------------------------
tab_login, tab_signup, tab_health, tab_dashboard = st.tabs(["Login", "Signup", "Health Data Entry", "Dashboard"])

# ------------------------ Login Tab ------------------------
if not st.session_state.logged_in:
    with tab_login:
        st.header("Login")
        username_input = st.text_input("Username")
        password_input = st.text_input("Password", type="password")
        if st.button("Login"):
            if login_user(username_input, password_input):
                st.session_state.logged_in = True
                st.session_state.username = username_input
                st.success(f"Welcome, {username_input}!")
                st.rerun()
            else:
                st.error("Invalid username/password")

    with tab_signup:
        st.header("Signup")
        new_user = st.text_input("New Username")
        new_pass = st.text_input("New Password", type="password")
        confirm_pass = st.text_input("Confirm Password", type="password")
        if st.button("Signup"):
            if new_pass != confirm_pass:
                st.error("Passwords do not match")
            elif len(new_pass) < 4:
                st.error("Password too short (min 4 chars)")
            else:
                if signup_user(new_user, new_pass):
                    st.success("Signup successful! Please login.")
                else:
                    st.error("Username already exists.")

else:
    st.header(f"Hello, {st.session_state.username}")
    if st.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.username = None
        st.rerun()

    with tab_health:
        st.subheader("Enter Your Health Data")
        with st.form("health_form"):
            age = st.number_input("Age", 1, 120, 25)
            gender = st.selectbox("Gender", ["Male", "Female", "Other"])
            height_cm = st.number_input("Height (cm)", 100.0, 250.0, 170.0)
            weight_kg = st.number_input("Weight (kg)", 30.0, 200.0, 70.0)
            systolic_bp = st.number_input("Systolic BP (mmHg)", 70, 220, 120)
            diastolic_bp = st.number_input("Diastolic BP (mmHg)", 40, 140, 80)
            sugar_level = st.number_input("Blood Sugar (mg/dL)", 40.0, 400.0, 100.0)
            sleep_hours = st.number_input("Sleep (hours)", 0.0, 24.0, 7.0)
            stress_level = st.slider("Stress Level (1–5)", 1, 5, 3)
            symptoms = st.text_area("Any symptoms? (e.g. headache, dizziness)")

            submit_health = st.form_submit_button("Save Health Data")

            if submit_health:
                data = {
                    "age": age,
                    "gender": gender,
                    "height_cm": height_cm,
                    "weight_kg": weight_kg,
                    "systolic_bp": systolic_bp,
                    "diastolic_bp": diastolic_bp,
                    "sugar_level": sugar_level,
                    "sleep_hours": sleep_hours,
                    "stress_level": stress_level,
                    "symptoms": symptoms
                }
                save_health_log(st.session_state.username, data)
                st.success("Health data saved!")

    with tab_dashboard:
        st.subheader("Dashboard")
        rows = get_health_logs(st.session_state.username)

        if not rows:
            st.write("No health data yet. Go to **Health Data Entry** to add your first record.")
        else:
            # Create DataFrame
            df = pd.DataFrame(rows, columns=[
                "age", "gender", "height_cm", "weight_kg",
                "systolic_bp", "diastolic_bp", "sugar_level",
                "sleep_hours", "stress_level", "symptoms", "created_at"
            ])
            df["created_at"] = pd.to_datetime(df["created_at"])
            df["Date"] = df["created_at"].dt.date
            df["Time"] = df["created_at"].dt.time

            # Use latest entry
            latest = df.iloc[-1]
            (
                age, gender, height_cm, weight_kg,
                systolic_bp, diastolic_bp, sugar_level,
                sleep_hours, stress_level, symptoms, created_at, _, _
            ) = latest

            bmi = weight_kg / ((height_cm / 100) ** 2)

            data = {
                "systolic_bp": systolic_bp,
                "diastolic_bp": diastolic_bp,
                "sugar_level": sugar_level,
                "sleep_hours": sleep_hours,
                "stress_level": stress_level,
                "symptoms": symptoms
            }

            risk_points, risk_category, insights = calculate_risk_score(data)

            st.metric("BMI", f"{bmi:.1f}")
            st.metric("Risk Score", f"{risk_points}/10")
            st.metric("Risk Category", risk_category)

            st.subheader("Latest Health Data")
            st.write(f"- **BP**: {systolic_bp}/{diastolic_bp} mmHg")
            st.write(f"- **Sugar**: {sugar_level} mg/dL")
            st.write(f"- **Sleep**: {sleep_hours} hours")
            st.write(f"- **Stress**: {stress_level}/5")
            if symptoms:
                st.write(f"- **Symptoms**: {symptoms}")

            st.subheader("Health Insights")
            if insights:
                for insight in insights:
                    st.write(f"- {insight}")
            else:
                st.write("Your health patterns look normal.")

            st.subheader("Reminders")
            st.write("✅ Log your health data daily")
            st.write("✅ Take your medicines on time")
            st.write("✅ Get regular checkups as advised by your doctor")

            # Charts
            st.subheader("Health Trends Over Time")
            
            col1, col2 = st.columns(2)
            
            with col1:
                fig_bp = px.line(df, x="Date", y=["systolic_bp", "diastolic_bp"], 
                                 title="Blood Pressure Over Time",
                                 labels={"value": "BP (mmHg)", "variable": "BP Type"})
                st.plotly_chart(fig_bp, use_container_width=True)
            
            with col2:
                fig_sugar = px.line(df, x="Date", y="sugar_level", 
                                    title="Blood Sugar Over Time",
                                    labels={"sugar_level": "Sugar (mg/dL)"})
                st.plotly_chart(fig_sugar, use_container_width=True)

            col3, col4 = st.columns(2)
            
            with col3:
                fig_sleep = px.line(df, x="Date", y="sleep_hours", 
                                    title="Sleep Over Time",
                                    labels={"sleep_hours": "Sleep (hours)"})
                st.plotly_chart(fig_sleep, use_container_width=True)
            
            with col4:
                fig_stress = px.line(df, x="Date", y="stress_level", 
                                     title="Stress Level Over Time",
                                     labels={"stress_level": "Stress (1–5)"})
                st.plotly_chart(fig_stress, use_container_width=True)

            st.caption("⚠️ This system is for preventive monitoring only. It is not a substitute for professional medical advice.")