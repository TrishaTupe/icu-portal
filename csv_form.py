from flask import Flask, render_template, request, jsonify, redirect, url_for
import pandas as pd
import joblib
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# ----------------- File paths -----------------
CSV_FILE = "icu_data.csv"
MODEL_FILE = "model_icu.pkl"

# ----------------- Load ML model -----------------
try:
    model = joblib.load(MODEL_FILE)
    print("✅ Model loaded successfully.")
except Exception as e:
    model = None
    print(f"⚠️ Model not loaded: {e}")

# ----------------- Load patient CSV -----------------
try:
    df_patients = pd.read_csv(CSV_FILE)
    df_patients.columns = df_patients.columns.str.strip()
    df_patients["Name"] = df_patients["Name"].apply(lambda x: x.strip() if isinstance(x, str) else x)
    df_patients["Bed_Number"] = df_patients["Bed_Number"].astype(int)
except Exception as e:
    print(f"⚠️ CSV load error: {e}")
    df_patients = pd.DataFrame()

# ----------------- Dashboard / final.html -----------------
@app.route("/final")
def final_page():
    return render_template("final.html")  # Dashboard page with Start Monitoring button

# ----------------- Start monitoring → redirect to user registration -----------------
@app.route("/start-monitoring")
def start_monitoring():
    return redirect(url_for("home"))

# ----------------- Patient selection / user_reg.html -----------------
@app.route("/")
def home():
    patients = df_patients[["Bed_Number", "Name"]].to_dict(orient="records")
    return render_template("user_reg.html", patients=patients)

# ----------------- Patient detail + ML prediction -----------------
@app.route("/patient/<int:bed_number>", methods=["GET", "POST"])
def patient_detail(bed_number):
    patient_row = df_patients.loc[df_patients["Bed_Number"] == bed_number]
    if patient_row.empty:
        return f"No patient found with Bed Number {bed_number}"

    patient = patient_row.iloc[0]
    condition = None

    if request.method == "POST":
        try:
            ecg = float(request.form["ecg"])
            temp = float(request.form["temperature"])
            resp = float(request.form["respiration"])
            features = [[ecg, temp, resp]]
            # Ensure column names match model training
            condition = model.predict(features)[0] if model else patient["Condition"]
        except Exception as e:
            condition = f"Error in prediction: {e}"

    return render_template("final.html", patient=patient, condition=condition)

# ----------------- API endpoint to check patient via JSON -----------------
@app.route("/check", methods=["POST"])
def check():
    try:
        data = request.get_json()
        name = data.get("Name", "").strip()
        bed_number_input = data.get("bed_number", "").strip()

        if not name or not bed_number_input:
            return jsonify({"error": "Please provide both name and bed number"}), 400

        try:
            bed_number_int = int(bed_number_input)
        except ValueError:
            return jsonify({"error": "Bed Number must be a valid number"}), 400

        patient = df_patients[
            (df_patients["Name"].str.lower() == name.lower()) &
            (df_patients["Bed_Number"] == bed_number_int)
        ]

        if patient.empty:
            return jsonify({"error": "Patient not found in system"}), 404

        patient = patient.iloc[0]

        features = [[
            float(patient.get("ECG", 0)),
            float(patient.get("Temperature", 0)),
            float(patient.get("Respiration Rate", 0))
        ]]

        prediction = model.predict(features)[0] if model else patient["Condition"]

        result = {
            "Name": patient["Name"],
            "Bed_Number": patient["Bed_Number"],
            "ECG": patient.get("ECG (bpm)", 0),
            "Temperature": patient.get("Temperature", 0),
            "Respiration": patient.get("Respiration Rate", 0),
            "Condition": prediction
        }

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ----------------- Run app -----------------
if __name__ == "__main__":
    app.run(debug=True)
