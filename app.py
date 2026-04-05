import json
import os
import csv
from datetime import datetime
from dataclasses import dataclass

import streamlit as st


@dataclass
class SurveyResult:
    given_name: str
    surname: str
    date_of_birth: str
    student_id: str
    score: int
    result: str

    def to_dict(self):
        return {
            "given_name": self.given_name,
            "surname": self.surname,
            "date_of_birth": self.date_of_birth,
            "student_id": self.student_id,
            "score": self.score,
            "result": self.result,
        }


def load_questions_from_file():
    try:
        with open("questions.json", "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        st.error("questions.json not found")
        return []
    except json.JSONDecodeError:
        st.error("Invalid JSON format in questions.json")
        return []


def interpret_score(score):
    if 0 <= score <= 9:
        return "Very low stress, help is not required"
    elif 10 <= score <= 18:
        return "Low stress, self-care is recommended"
    elif 19 <= score <= 27:
        return "Moderate stress levels, consider discussing with team"
    elif 28 <= score <= 36:
        return "High stress, consider psychological support"
    elif 37 <= score <= 45:
        return "Very high stress, talk to teacher/admin"
    elif 46 <= score <= 54:
        return "Severe stress, reduce workload"
    elif 55 <= score <= 60:
        return "Critical stress level"
    return "Error"


def save_results_to_file(data, fmt):
    if fmt == "json":
        save_json(data)
    elif fmt == "txt":
        save_txt(data)
    elif fmt == "csv":
        save_csv(data)


def save_json(data):
    try:
        with open("results.json", "r", encoding="utf-8") as f:
            existing = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        existing = []

    existing.append(data)

    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=4)


def save_txt(data):
    with open("results.txt", "a", encoding="utf-8") as f:
        for k, v in data.items():
            f.write(f"{k}: {v}\n")
        f.write("=" * 30 + "\n")


def save_csv(data):
    file_exists = os.path.isfile("results.csv")

    with open("results.csv", "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=data.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(data)


def is_valid_person_name(value):
    if not value:
        return False
    return all(ch.isalpha() or ch in " -'" for ch in value)


def validate_date_of_birth(value):
    try:
        parsed_date = datetime.strptime(value, "%d/%m/%Y").date()
        if parsed_date > datetime.today().date():
            return False, None
        return True, parsed_date
    except ValueError:
        return False, None


def validate_student_id(student_id):
    return student_id.isdigit() and len(student_id) == 8


def calculate_total_score(questions, selected_indexes):
    total_score = 0
    for question, choice_index in zip(questions, selected_indexes):
        total_score += question["options"][choice_index]["score"]
    return total_score


def render_app():
    st.set_page_config(page_title="Psychological Survey", layout="centered")
    st.title("Psychological State Survey")

    questions = load_questions_from_file()
    if not questions:
        st.stop()

    with st.form("survey_form"):
        st.subheader("Personal Information")
        given_name = st.text_input("Given Name")
        surname = st.text_input("Surname")
        dob = st.text_input("Date of Birth (DD/MM/YYYY)")
        student_id = st.text_input("Student ID (8 digits)")

        st.subheader("Questions")
        selected_indexes = []
        for idx, question in enumerate(questions):
            option_indexes = list(range(len(question["options"])))
            selected = st.radio(
                question["question"],
                options=option_indexes,
                format_func=lambda opt_idx, q=question: q["options"][opt_idx]["text"],
                index=None,
                key=f"q_{idx}",
            )
            selected_indexes.append(selected)

        submitted = st.form_submit_button("Submit")

    if submitted:
        errors = []

        if not is_valid_person_name(given_name.strip()):
            errors.append("Invalid given name. Use only letters, spaces, hyphen (-), apostrophe (').")

        if not is_valid_person_name(surname.strip()):
            errors.append("Invalid surname. Use only letters, spaces, hyphen (-), apostrophe (').")

        is_dob_valid, parsed_dob = validate_date_of_birth(dob.strip())
        if not is_dob_valid:
            errors.append("Invalid date of birth. Use DD/MM/YYYY and a real past date.")

        if not validate_student_id(student_id.strip()):
            errors.append("Invalid Student ID. It must contain exactly 8 digits.")

        unanswered = [i + 1 for i, value in enumerate(selected_indexes) if value is None]
        if unanswered:
            errors.append(f"Please answer all questions. Missing: {', '.join(map(str, unanswered))}.")

        if errors:
            for error in errors:
                st.error(error)
            return

        score = calculate_total_score(questions, selected_indexes)
        result = interpret_score(score)

        survey_result = SurveyResult(
            given_name=given_name.strip(),
            surname=surname.strip(),
            date_of_birth=parsed_dob.strftime("%d/%m/%Y"),
            student_id=student_id.strip(),
            score=score,
            result=result,
        ).to_dict()

        st.session_state["last_result"] = survey_result

    if "last_result" in st.session_state:
        data = st.session_state["last_result"]

        st.subheader("Result")
        st.write(f"Score: {data['score']}")
        st.write(f"Interpretation: {data['result']}")

        st.subheader("Save Result")
        save_format = st.selectbox("Choose file format", ["json", "csv", "txt"], key="save_format")

        if st.button("Save"):
            save_results_to_file(data, save_format)
            st.success(f"Saved to results.{save_format if save_format != 'json' else 'json'}")


if __name__ == "__main__":
    render_app()
