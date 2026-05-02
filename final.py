from flask import Flask, render_template, request, jsonify
import mysql.connector
import joblib
import pandas as pd

# Flask app setup
app = Flask(__name__)

# --- MySQL Connection ---
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",          
        password="1234",      
        database="icu_system" 
    )

# --- Load ML model once ---
model = joblib.load("model_icu.pkl")

# --- Multilingual Condition Mapping ---
condition_map = {
    "Critical": {"English": "Critical", "Marathi": "गंभीर", "Hindi": "गंभीर"},
    "Stable": {"English": "Stable", "Marathi": "स्थिर", "Hindi": "स्थिर"},
    "Under Observation": {"English": "Under Observation", "Marathi": "निरीक्षणाखाली", "Hindi": "निरीक्षण में"}
}

# --- Route: Home (Displays all patients from MySQL) ---
@app.route('/')
def index():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM patients")
    patients = cursor.fetchall()
    cursor.close()
    db.close()

    # Display-ready formatting
    for p in patients:
        p["temperature_display"] = p["temperature"] if p["temperature"] != 0 else "-"
        p["respiration_display"] = p["respiration_rate"] if p["respiration_rate"] != 0 else "-"
        p["ecg_display"] = p["ecg"] if p["ecg"] != 0 else "-"

    return render_template("final.html", patients=patients)

# --- Route: Validate patient name ---
@app.route('/api/validate', methods=['POST'])
def validate():
    data = request.get_json()
    name = data.get('name', '').strip().lower()

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM patients WHERE LOWER(name)=%s", (name,))
    patient = cursor.fetchone()
    cursor.close()
    db.close()

    if patient:
        return jsonify({"status": "found"})
    else:
        return jsonify({"status": "not found"}), 404

# --- Route: Predict Condition using model ---
@app.route('/api/check_condition', methods=['POST'])
def check_condition():
    data = request.get_json()
    name = data.get('name', '').strip().lower()

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM patients WHERE LOWER(name)=%s", (name,))
    patient = cursor.fetchone()
    cursor.close()
    db.close()

    if not patient:
        return jsonify({"status": "error", "message": "Patient not found"}), 404

    try:
        temp = float(data.get('temp', patient["temperature"]))
        ecg = float(data.get('ecg', patient["ecg"]))
        rr = float(data.get('rr', patient["respiration_rate"]))
    except ValueError:
        return jsonify({"status": "error", "message": "Invalid input values"}), 400

    # Prepare input for model
    input_df = pd.DataFrame([{
        "Temperature": temp,
        "ECG": ecg,
        "RR": rr
    }])

    # Predict
    prediction = model.predict(input_df)[0]

    # Translate condition
    condition_translated = condition_map.get(prediction, {
        "English": prediction,
        "Marathi": prediction,
        "Hindi": prediction
    })

    return jsonify({
        "status": "success",
        "patient_name": patient["name"],
        "bed_number": patient["bednumber"],
        "condition": condition_translated
    })

# --- Route: Registration Form ---
@app.route("/register/<int:bed_no>")
def register_form(bed_no):
    return render_template("user_reg.html", bed_no=bed_no)

# --- Run App ---
if __name__ == "__main__":
    app.run(debug=True)
