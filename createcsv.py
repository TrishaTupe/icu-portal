import pandas as pd
import random
import time

# Patient data
patients = [
    {"Bed_Number": 1, "Name": "Rohit Patil"},
    {"Bed_Number": 2, "Name": "Sneha Deshmukh"},
    {"Bed_Number": 3, "Name": "Amit Jadhav"}
]

# Normal ranges
normal_ranges = {
    "Respiration Rate": (12, 20),
    "Temperature": (36.5, 37.5),
    "ECG": (60, 100)
}

def generate_vitals():
    return {
        "Respiration Rate": random.randint(12, 25),
        "Temperature": round(random.uniform(36.0, 39.0), 1),
        "ECG": random.randint(50, 110)
    }

def get_condition(vitals):
    for key, (low, high) in normal_ranges.items():
        if vitals[key] < low or vitals[key] > high:
            return "Critical"
    return "Stable"

# Update CSV every 30 seconds
while True:
    data = []
    for patient in patients:
        vitals = generate_vitals()
        condition = get_condition(vitals)
        row = {
            "Bed_Number": patient["Bed_Number"],
            "Name": patient["Name"],
            **vitals,
            "Condition": condition
        }
        data.append(row)

    df = pd.DataFrame(data)
    df.to_csv("icu_data.csv", index=False)  # overwrite CSV with new values
    print(f"CSV updated at {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    time.sleep(30)  # wait 30 seconds before next update
