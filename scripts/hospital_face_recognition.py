#!/usr/bin/env python3
"""
Hospital Patient Face Recognition System
Recognizes patients, registers new ones, and manages patient database
"""

import cv2
import face_recognition
import numpy as np
import pandas as pd
import os
import pickle
from datetime import datetime
import time

class HospitalFaceRecognition:
    def __init__(self):
        """Initialize the face recognition system"""
        self.db_path = "patient_database/patients.xlsx"
        self.visit_log_path = "patient_database/visit_log.xlsx"
        self.encodings_folder = "face_data/encodings"
        self.photos_folder = "face_data/known_faces"
        
        # Create folders if they don't exist
        os.makedirs(self.encodings_folder, exist_ok=True)
        os.makedirs(self.photos_folder, exist_ok=True)
        
        # Load known faces
        self.known_face_encodings = []
        self.known_face_names = []
        self.load_known_faces()
        
        print("✅ Face Recognition System initialized")
    
    def load_known_faces(self):
        """Load all registered patient faces"""
        print("📂 Loading known patient faces...")
        
        if not os.path.exists(self.db_path):
            print("⚠️ No patient database found. Will create on first registration.")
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
            
            print(f"✅ Loaded {len(self.known_face_names)} registered patients")
        except Exception as e:
            print(f"⚠️ Error loading faces: {e}")
    
    def capture_training_photos(self, name):
        """Capture 20-30 photos of a new patient for training"""
        print(f"\n📸 Starting photo capture for {name}")
        print("Instructions:")
        print("  - Look at the camera")
        print("  - Move your head slightly (left, right, up, down)")
        print("  - Change expressions slightly")
        print("  - Press 'q' to finish early")
        print("\nCapturing in 3 seconds...")
        time.sleep(3)
        
        cap = cv2.VideoCapture(0)
        photos = []
        target_photos = 25
        photo_count = 0
        
        # Create patient folder
        patient_folder = os.path.join(self.photos_folder, name.replace(" ", "_"))
        os.makedirs(patient_folder, exist_ok=True)
        
        while photo_count < target_photos:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Display frame
            display_frame = frame.copy()
            cv2.putText(display_frame, f"Photos: {photo_count}/{target_photos}", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.putText(display_frame, "Move your head slightly", 
                       (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            # Find faces in frame
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            
            # Draw boxes around faces
            for (top, right, bottom, left) in face_locations:
                cv2.rectangle(display_frame, (left, top), (right, bottom), (0, 255, 0), 2)
            
            cv2.imshow('Capture Training Photos', display_frame)
            
            # Capture photo every 10 frames if face detected
            if len(face_locations) > 0 and photo_count % 1 == 0:
                photo_path = os.path.join(patient_folder, f"photo_{photo_count:03d}.jpg")
                cv2.imwrite(photo_path, frame)
                photos.append(photo_path)
                photo_count += 1
                print(f"  📸 Captured photo {photo_count}/{target_photos}")
                time.sleep(0.3)  # Small delay between captures
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        print(f"✅ Captured {len(photos)} photos")
        return photos
    
    def train_face_model(self, name, photos):
        """Train face recognition model with captured photos"""
        print(f"\n🧠 Training face model for {name}...")
        
        encodings = []
        
        for photo_path in photos:
            image = face_recognition.load_image_file(photo_path)
            face_encodings = face_recognition.face_encodings(image)
            
            if len(face_encodings) > 0:
                encodings.append(face_encodings[0])
        
        if len(encodings) == 0:
            print("❌ No faces found in photos!")
            return None
        
        # Average all encodings for better accuracy
        avg_encoding = np.mean(encodings, axis=0)
        
        # Save encoding
        encoding_path = os.path.join(self.encodings_folder, f"{name.replace(' ', '_')}.pkl")
        with open(encoding_path, 'wb') as f:
            pickle.dump(avg_encoding, f)
        
        print(f"✅ Model trained with {len(encodings)} face samples")
        return encoding_path
    
    def register_new_patient(self):
        """Register a completely new patient"""
        print("\n" + "="*60)
        print("🆕 NEW PATIENT REGISTRATION")
        print("="*60)
        
        # Collect patient information
        name = input("👤 Patient Name: ").strip()
        if not name:
            print("❌ Name cannot be empty!")
            return
        
        age = input("🎂 Patient Age: ").strip()
        blood_group = input("🩸 Blood Group (e.g., A+, B-, O+): ").strip().upper()
        medical_history = input("📋 Medical History (press Enter if none): ").strip()
        
        if not medical_history:
            medical_history = "None"
        
        # Capture training photos
        print(f"\n📸 We need to capture photos of {name} for face recognition")
        input("Press Enter when ready...")
        
        photos = self.capture_training_photos(name)
        
        if len(photos) < 10:
            print("❌ Not enough photos captured. Need at least 10.")
            return
        
        # Train face model
        encoding_path = self.train_face_model(name, photos)
        
        if encoding_path is None:
            print("❌ Failed to train face model")
            return
        
        # Generate Patient ID
        if os.path.exists(self.db_path):
            df = pd.read_excel(self.db_path)
            patient_id = f"P{len(df) + 1:04d}"
        else:
            df = pd.DataFrame()
            patient_id = "P0001"
        
        # Create patient record
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        new_patient = {
            'Patient_ID': patient_id,
            'Name': name,
            'Age': age,
            'Blood_Group': blood_group,
            'Medical_History': medical_history,
            'Registration_Date': current_time,
            'Last_Visit': current_time,
            'Total_Visits': 1,
            'Face_Encoding_Path': encoding_path
        }
        
        # Add to database
        df = pd.concat([df, pd.DataFrame([new_patient])], ignore_index=True)
        df.to_excel(self.db_path, index=False)
        
        # Add to known faces
        with open(encoding_path, 'rb') as f:
            encoding = pickle.load(f)
            self.known_face_encodings.append(encoding)
            self.known_face_names.append(name)
        
        # Log the visit
        self.log_visit(patient_id, name, 0, 0)
        
        print("\n" + "="*60)
        print("✅ REGISTRATION SUCCESSFUL!")
        print("="*60)
        print(f"Patient ID: {patient_id}")
        print(f"Name: {name}")
        print(f"Age: {age}")
        print(f"Blood Group: {blood_group}")
        print(f"Medical History: {medical_history}")
        print("="*60)
    
    def recognize_patient(self):
        """Recognize patient from camera"""
        print("\n👁️ Starting patient recognition...")
        print("Press 'q' to quit, 'r' to register new patient")
        
        cap = cv2.VideoCapture(0)
        recognized_patient = None
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Find faces
            face_locations = face_recognition.face_locations(rgb_frame)
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
            
            for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                # Compare with known faces
                matches = face_recognition.compare_faces(self.known_face_encodings, face_encoding, tolerance=0.6)
                name = "Unknown"
                
                if True in matches:
                    face_distances = face_recognition.face_distance(self.known_face_encodings, face_encoding)
                    best_match_index = np.argmin(face_distances)
                    if matches[best_match_index]:
                        name = self.known_face_names[best_match_index]
                        recognized_patient = name
                
                # Draw rectangle and name
                color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                cv2.rectangle(frame, (left, bottom - 35), (right, bottom), color, cv2.FILLED)
                cv2.putText(frame, name, (left + 6, bottom - 6), cv2.FONT_HERSHEY_DUPLEX, 0.8, (255, 255, 255), 1)
            
            cv2.imshow('Patient Recognition', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r'):
                cap.release()
                cv2.destroyAllWindows()
                self.register_new_patient()
                cap = cv2.VideoCapture(0)
        
        cap.release()
        cv2.destroyAllWindows()
        
        return recognized_patient
    
    def welcome_patient(self, name):
        """Welcome returning patient and update database"""
        print("\n" + "="*60)
        print(f"👋 WELCOME BACK, {name.upper()}!")
        print("="*60)
        
        # Load patient data
        df = pd.read_excel(self.db_path)
        patient_row = df[df['Name'] == name].iloc[0]
        
        print(f"Patient ID: {patient_row['Patient_ID']}")
        print(f"Age: {patient_row['Age']}")
        print(f"Blood Group: {patient_row['Blood_Group']}")
        print(f"Medical History: {patient_row['Medical_History']}")
        print(f"Total Visits: {patient_row['Total_Visits']}")
        print(f"Last Visit: {patient_row['Last_Visit']}")
        print("="*60)
        
        # Update visit count and last visit
        df.loc[df['Name'] == name, 'Total_Visits'] += 1
        df.loc[df['Name'] == name, 'Last_Visit'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        df.to_excel(self.db_path, index=False)
        
        # Log visit
        self.log_visit(patient_row['Patient_ID'], name, 0, 0)
        
        return patient_row
    
    def log_visit(self, patient_id, patient_name, heart_rate, temperature):
        """Log patient visit to visit log"""
        visit_data = {
            'Visit_ID': f"V{int(time.time())}",
            'Patient_ID': patient_id,
            'Patient_Name': patient_name,
            'Visit_DateTime': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'Heart_Rate': heart_rate,
            'Temperature': temperature,
            'Notes': 'Simulated vitals' if heart_rate == 0 else 'Actual vitals'
        }
        
        if os.path.exists(self.visit_log_path):
            df = pd.read_excel(self.visit_log_path)
            df = pd.concat([df, pd.DataFrame([visit_data])], ignore_index=True)
        else:
            df = pd.DataFrame([visit_data])
        
        df.to_excel(self.visit_log_path, index=False)

def main():
    """Main program loop"""
    print("\n🏥 HOSPITAL PATIENT RECOGNITION SYSTEM")
    print("="*60)
    
    system = HospitalFaceRecognition()
    
    while True:
        print("\n📋 MAIN MENU")
        print("1. Recognize Patient")
        print("2. Register New Patient")
        print("3. View All Patients")
        print("4. Exit")
        
        choice = input("\nEnter choice (1-4): ").strip()
        
        if choice == '1':
            recognized = system.recognize_patient()
            if recognized and recognized != "Unknown":
                system.welcome_patient(recognized)
        
        elif choice == '2':
            system.register_new_patient()
        
        elif choice == '3':
            if os.path.exists(system.db_path):
                df = pd.read_excel(system.db_path)
                print("\n📊 REGISTERED PATIENTS")
                print("="*60)
                print(df[['Patient_ID', 'Name', 'Age', 'Blood_Group', 'Total_Visits']].to_string(index=False))
                print("="*60)
            else:
                print("⚠️ No patients registered yet")
        
        elif choice == '4':
            print("\n👋 Thank you! Goodbye!")
            break
        
        else:
            print("❌ Invalid choice!")

if __name__ == "__main__":
    main()
