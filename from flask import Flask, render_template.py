from flask import Flask, render_template, request, redirect, flash
from werkzeug.utils import secure_filename
import mysql.connector
from pypdf import PdfReader
import os

app = Flask(_name_)
app.secret_key = "talentai_secret_key"

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Database connection
def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="talentai"
    )

# Create database and table
def setup_database():
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password=""
    )
    cursor = connection.cursor()
    cursor.execute("CREATE DATABASE IF NOT EXISTS talentai")
    cursor.close()
    connection.close()

    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100),
            filename VARCHAR(255),
            skills TEXT,
            score INT
        )
    """)
    db.commit()
    cursor.close()
    db.close()

# Extract text from resume
def extract_text(path):
    if path.lower().endswith(".pdf"):
        reader = PdfReader(path)
        return " ".join(page.extract_text() or "" for page in reader.pages)

    if path.lower().endswith(".txt"):
        with open(path, "r", encoding="utf-8", errors="ignore") as file:
            return file.read()

    return ""

# Simple skill matching
def calculate_score(resume_text, job_skills):
    skills = [s.strip().lower() for s in job_skills.split(",") if s.strip()]
    matched = [s for s in skills if s in resume_text.lower()]

    if not skills:
        return 0, []

    score = int((len(matched) / len(skills)) * 100)
    return score, matched

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        job_skills = request.form.get("job_skills", "").strip()
        resume = request.files.get("resume")

        if not name or not job_skills or not resume:
            flash("Please fill all fields and upload a resume.")
            return redirect("/")

        if not resume.filename.lower().endswith((".pdf", ".txt")):
            flash("Upload only PDF or TXT resumes.")
            return redirect("/")

        filename = secure_filename(resume.filename)
        path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        resume.save(path)

        resume_text = extract_text(path)
        score, matched = calculate_score(resume_text, job_skills)

        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO candidates (name, filename, skills, score)
            VALUES (%s, %s, %s, %s)
        """, (name, filename, ", ".join(matched), score))

        db.commit()
        cursor.close()
        db.close()

        flash("Resume uploaded and analyzed successfully!")
        return redirect("/")

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM candidates ORDER BY score DESC")
    candidates = cursor.fetchall()
    cursor.close()
    db.close()

    return render_template("index.html", candidates=candidates)

if _name_ == "_main_":
    setup_database()
    app.run(debug=True)