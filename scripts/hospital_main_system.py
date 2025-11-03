#!/usr/bin/env python3
"""
Hospital Robot - Integrated System
Combines Face Recognition + Vital Signs Monitoring
"""

import cv2
import face_recognition
import numpy as np
import pandas as pd
import os
import pickle
from datetime import datetime
import time
import serial
import serial.tools.list_ports

class HospitalRobotSystem:
    def __init__(self):
        """Initialize the complete hospital robot system"""
        # Database and folder paths
        self.db_path = "patient_database/patients.xlsx"
        self.visit_log_path = "patient_database/visit_log.xlsx"
        self.encodings_folder = "face_data/encodings"
        self.photos_folder = "face_data/known_faces"
        
        # Create necessary folders if they don't exist
        os.makedirs(self.encodings_folder, exist_ok=True)
        os.makedirs(self.photos_folder, exist_ok=True)
        
        # --- Face Recognition Setup ---
        self.known_face_encodings = []
        self.known_face_names = []
        self.load_known_faces()
        
        # --- Arduino Connection Setup ---
        self.arduino = None
        self.connect_arduino()
        
        print("\n✅ Hospital Robot System Initialized and Ready!")
    
    def connect_arduino(self):
        """Automatically find and connect to the Arduino."""
        print("🔌 Searching for Arduino...")
        try:
            ports = serial.tools.list_ports.comports()
            arduino_port = None
            for port in ports:
                # Arduino R4 Minima often shows up with 'Arduino' or on ttyACM/ttyUSB
                if 'Arduino' in port.description or 'ACM' in port.device or 'USB' in port.device:
                    arduino_port = port.device
                    break
            
            if arduino_port:
                self.arduino = serial.Serial(arduino_port, 115200, timeout=2)
                time.sleep(2)  # Wait for the connection to establish
                print(f"✅ Arduino connected successfully on {arduino_port}")
            else:
                print("⚠️ Arduino not found. Vital signs monitoring will be disabled.")
                self.arduino = None
        
        except Exception as e:
            print(f"❌ Arduino connection failed: {e}")
            self.arduino = None
    
    def load_known_faces(self):
        """Load face encodings and names from the database."""
        print("📂 Loading known patient faces...")
        if not os.path.exists(self.db_path):
            print("   -> No patient database found. Please register a patient first.")
            return
        
        try:
            df = pd.read_excel(self.db_path)
            for _, row in df.iterrows():
                encoding_path = row['Face_Encoding_Path']
                if pd.notna(encoding_path) and os.path.exists(encoding_path):
                    with open(encoding_path, 'rb') as f:
                        encoding = pickle.load(f)
                        self.known_face_encodings.append(encoding)
                        self.known_face_names.append(row['Name'])
            print(f"   -> Loaded {len(self.known_face_names)} registered patients.")
        except Exception as e:
            print(f"❌ Error loading faces: {e}")

    def capture_training_photos(self, name):
        """Capture 25 photos of a new patient for training the model."""
        print(f"\n📸 Starting photo capture for {name}")
        print("   -> Please look at the camera and move your head slightly.")
        print("   -> Capturing will begin in 3 seconds...")
        time.sleep(3)
        
        cap = cv2.VideoCapture(0)
        photos = []
        target_photos = 25
        
        patient_folder = os.path.join(self.photos_folder, name.replace(" ", "_"))
        os.makedirs(patient_folder, exist_ok=True)
        
        while len(photos) < target_photos:
            ret, frame = cap.read()
            if not ret: break

            display_frame = frame.copy()
            # Show progress on the screen
            text = f"Photos: {len(photos)}/{target_photos}"
            cv2.putText(display_frame, text, (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # Use a simple face detector to ensure a face is in the frame
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame, model="hog") # 'hog' is faster
            
            for (top, right, bottom, left) in face_locations:
                cv2.rectangle(display_frame, (left, top), (right, bottom), (0, 255, 0), 2)

            cv2.imshow('Capture Training Photos', display_frame)

            # Save a photo if one face is detected
            if len(face_locations) == 1:
                photo_path = os.path.join(patient_folder, f"photo_{len(photos):02d}.jpg")
                cv2.imwrite(photo_path, frame)
                photos.append(photo_path)
                print(f"   -> Captured photo {len(photos)}/{target_photos}")
                time.sleep(0.3) # Pause between shots
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        print(f"✅ Captured {len(photos)} photos.")
        return photos

    def train_face_model(self, name, photos):
        """Create and save a face encoding from the captured photos."""
        print(f"🧠 Training face model for {name}...")
        encodings = []
        for photo_path in photos:
            image = face_recognition.load_image_file(photo_path)
            # Use the first face found in the image
            face_encodings = face_recognition.face_encodings(image)
            if face_encodings:
                encodings.append(face_encodings[0])
        
        if not encodings:
            print("❌ Training failed: No faces found in the captured photos.")
            return None
        
        # Average the encodings to create a more robust representation
        avg_encoding = np.mean(encodings, axis=0)
        
        encoding_path = os.path.join(self.encodings_folder, f"{name.replace(' ', '_')}.pkl")
        with open(encoding_path, 'wb') as f:
            pickle.dump(avg_encoding, f)
            
        print(f"   -> Model trained with {len(encodings)} samples and saved.")
        return encoding_path

    def read_vitals_from_arduino(self, duration=10):
        """Read and average vitals from Arduino for a set duration."""
        if not self.arduino or not self.arduino.is_open:
            print("⚠️ Arduino not connected. Using dummy data for vitals.")
            return 75.0 + round(np.random.randn(), 1), 37.0 + round(np.random.randn()/10, 1)

        print(f"📊 Reading vitals for {duration} seconds... Please place hand near sensors.")
        heart_rates, temperatures = [], []
        start_time = time.time()
        
        self.arduino.flushInput() # Clear any old data
        
        while time.time() - start_time < duration:
            if self.arduino.in_waiting > 0:
                line = self.arduino.readline().decode('utf-8', errors='ignore').strip()
                if line.startswith("DATA:"):
                    try:
                        _, data = line.split(":")
                        hr, temp = data.split(",")
                        heart_rates.append(float(hr))
                        temperatures.append(float(temp))
                        print(f"   -> Reading: HR: {hr} bpm | Temp: {temp}°C")
                    except (ValueError, IndexError):
                        pass # Ignore malformed lines
        
        if not heart_rates or not temperatures:
            print("⚠️ No valid data received from Arduino. Using dummy data.")
            return 75.0, 37.0

        avg_hr = round(np.mean(heart_rates), 1)
        avg_temp = round(np.mean(temperatures), 1)
        print(f"📈 Average Vitals: HR: {avg_hr} bpm | Temp: {avg_temp}°C")
        return avg_hr, avg_temp

    def register_new_patient(self):
        """Handle the full workflow for registering a new patient."""
        print("\n" + "="*50)
        print("🆕 NEW PATIENT REGISTRATION")
        print("="*50)
        
        name = input("   -> Patient Name: ").strip()
        if not name:
            print("❌ Name cannot be empty. Registration cancelled.")
            return

        age = input("   -> Age: ").strip()
        blood_group = input("   -> Blood Group (e.g., O+): ").strip().upper()
        medical_history = input("   -> Medical History (or press Enter for None): ").strip() or "None"

        input("\n   -> Press Enter to start photo capture...")
        photos = self.capture_training_photos(name)
        
        if len(photos) < 5: # Set a minimum threshold for successful capture
            print("❌ Not enough photos captured. Registration cancelled.")
            return

        encoding_path = self.train_face_model(name, photos)
        if not encoding_path:
            return # Training failed
        
        # --- Update Database ---
        df = pd.read_excel(self.db_path) if os.path.exists(self.db_path) else pd.DataFrame()
        patient_id = f"P{len(df) + 1:04d}"
        current_time = datetime.now()

        print("\n" + "-"*50)
        hr, temp = self.read_vitals_from_arduino(duration=8)
        print("-"*50)

        new_patient_data = {
            'Patient_ID': patient_id, 'Name': name, 'Age': age, 'Blood_Group': blood_group,
            'Medical_History': medical_history, 'Registration_Date': current_time.strftime("%Y-%m-%d %H:%M"),
            'Last_Visit': current_time.strftime("%Y-%m-%d %H:%M"), 'Total_Visits': 1,
            'Face_Encoding_Path': encoding_path
        }
        
        df = pd.concat([df, pd.DataFrame([new_patient_data])], ignore_index=True)
        df.to_excel(self.db_path, index=False)
        
        self.log_visit(patient_id, name, hr, temp, "First registration visit.")

        # Add to live recognition system
        self.known_face_encodings.append(np.load(encoding_path, allow_pickle=True))
        self.known_face_names.append(name)

        print("\n" + "="*50)
        print(f"✅ REGISTRATION SUCCESSFUL for {name.upper()}!")
        print(f"   Patient ID: {patient_id}")
        print("="*50)

    def log_visit(self, patient_id, name, hr, temp, notes):
        """Logs a visit to the visit_log.xlsx file."""
        visit_df = pd.read_excel(self.visit_log_path) if os.path.exists(self.visit_log_path) else pd.DataFrame()
        
        visit_data = {
            'Visit_ID': f"V{int(time.time())}", 'Patient_ID': patient_id, 'Patient_Name': name,
            'Visit_DateTime': datetime.now().strftime("%Y-%m-%d %H:%M"),
            'Heart_Rate': hr, 'Temperature': temp, 'Notes': notes
        }
        
        visit_df = pd.concat([visit_df, pd.DataFrame([visit_data])], ignore_index=True)
        visit_df.to_excel(self.visit_log_path, index=False)

    def run_recognition_flow(self):
        """The main loop to find and identify patients from the camera."""
        print("\n" + "="*50)
        print("👁️ LAUNCHING PATIENT RECOGNITION SYSTEM")
        print("   -> Looking for patients. Press 'q' to exit.")
        print("="*50)
        
        cap = cv2.VideoCapture(0)
        
        while True:
            ret, frame = cap.read()
            if not ret: break

            # Find all faces in the current frame
            rgb_small_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_small_frame)
            face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

            for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                matches = face_recognition.compare_faces(self.known_face_encodings, face_encoding, tolerance=0.55)
                name = "Unknown Patient"
                color = (0, 0, 255) # Red for unknown

                if True in matches:
                    first_match_index = matches.index(True)
                    name = self.known_face_names[first_match_index]
                    color = (0, 255, 0) # Green for known
                    
                    # --- ACTION: Patient Recognized ---
                    cap.release()
                    cv2.destroyAllWindows()
                    self.handle_returning_patient(name)
                    return # Exit the function to go back to the main menu

                # Draw a box and label on the frame
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                cv2.rectangle(frame, (left, bottom - 35), (right, bottom), color, cv2.FILLED)
                cv2.putText(frame, name, (left + 6, bottom - 6), cv2.FONT_HERSHEY_DUPLEX, 0.8, (255, 255, 255), 1)

            cv2.imshow('Patient Recognition', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()

    def handle_returning_patient(self, name):
        """Handles the workflow when a known patient is identified."""
        print("\n" + "="*50)
        print(f"👋 WELCOME BACK, {name.upper()}!")
        print("="*50)

        # --- Update Database ---
        df = pd.read_excel(self.db_path)
        patient_info = df[df['Name'] == name].iloc[0]
        patient_id = patient_info['Patient_ID']

        # Increment visit count and update last visit time
        df.loc[df['Name'] == name, 'Total_Visits'] += 1
        df.loc[df['Name'] == name, 'Last_Visit'] = datetime.now().strftime("%Y-%m-%d %H:%M")
        df.to_excel(self.db_path, index=False)

        # --- Take Vitals ---
        print("\n" + "-"*50)
        hr, temp = self.read_vitals_from_arduino(duration=10)
        print("-"*50)

        # Log the new visit with vitals
        self.log_visit(patient_id, name, hr, temp, "Routine check-up.")
        
        print(f"\n✅ Visit and vitals have been logged for {name}.")
        print("="*50)
        input("   -> Press Enter to return to the main menu.")


def main_menu():
    """Display the main menu and handle user choices."""
    # First, ensure the database files exist.
    if not os.path.exists("patient_database/patients.xlsx"):
        # This is a placeholder call to a function you already have
        # from create_patient_database.py. Make sure that script is in the same folder.
        try:
            from create_patient_database import create_patient_database
            print("Database not found. Creating initial database files...")
            create_patient_database()
        except ImportError:
            print("ERROR: create_patient_database.py not found. Please run it first.")
            return
        except Exception as e:
            print(f"Error creating database: {e}")
            return


    system = HospitalRobotSystem()

    while True:
        print("\n\n" + "#"*60)
        print("🏥          HOSPITAL ROBOT MAIN MENU          🏥")
        print("#"*60)
        print("1. Start Patient Recognition")
        print("2. Register a New Patient")
        print("3. View Patient Database")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()

        if choice == '1':
            system.run_recognition_flow()
        elif choice == '2':
            system.register_new_patient()
        elif choice == '3':
            try:
                df = pd.read_excel(system.db_path)
                print("\n--- Registered Patients ---")
                print(df[['Patient_ID', 'Name', 'Age', 'Blood_Group', 'Total_Visits']].to_string(index=False))
                print("-------------------------")
            except FileNotFoundError:
                print("⚠️ No patients have been registered yet.")
        elif choice == '4':
            print("\n👋 Shutting down the system. Goodbye!")
            break
        else:
            print("❌ Invalid choice. Please try again.")

if __name__ == "__main__":
    main_menu()
