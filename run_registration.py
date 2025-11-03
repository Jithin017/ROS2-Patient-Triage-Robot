#!/usr/bin/env python3
"""
Simple, Standalone Patient Registration Tool (V2 - With Bounding Box Guide)
"""

import cv2
import face_recognition
import numpy as np
import pandas as pd
import os
import pickle
from datetime import datetime
import time
import sys

# --- Configuration ---
DB_PATH = "patient_database/patients.xlsx"
ENCODINGS_FOLDER = "face_data/encodings"
PHOTOS_FOLDER = "face_data/known_faces"

def capture_training_photos(name, cap):
    """Capture 25 photos of a new patient using the provided camera object."""
    print(f"\n📸 Starting photo capture for {name}. Press 'q' to stop.")
    photos = []
    target_photos = 25
    
    patient_folder = os.path.join(PHOTOS_FOLDER, name.replace(" ", "_"))
    os.makedirs(patient_folder, exist_ok=True)
    
    while len(photos) < target_photos:
        ret, frame = cap.read()
        if not ret: break
        
        # <<< --- NEW CODE FOR BOUNDING BOX --- >>>
        # Get frame dimensions
        h, w, _ = frame.shape
        
        # Define the box dimensions (you can adjust these)
        box_width = 250
        box_height = 350
        
        # Calculate top-left corner coordinates to center the box
        x = (w - box_width) // 2
        y = (h - box_height) // 2
        
        # Draw the bounding box on the frame
        # It's a green rectangle with a thickness of 2
        cv2.rectangle(frame, (x, y), (x + box_width, y + box_height), (0, 255, 0), 2)
        
        # Add instructional text above the box
        cv2.putText(frame, "Please fit your face in the box", (x, y - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        # <<< --- END OF NEW CODE --- >>>

        # Display the progress text
        progress_text = f"Photos: {len(photos)}/{target_photos}"
        cv2.putText(frame, progress_text, (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        # Show the frame with the new guide
        cv2.imshow(f'Capturing for {name}', frame)
        
        # The saved image will be the original, clean frame WITHOUT the box drawn on it
        photo_path = os.path.join(patient_folder, f"photo_{len(photos):02d}.jpg")
        cv2.imwrite(photo_path, frame) # We save the original frame before drawing on it
        photos.append(photo_path)
        
        time.sleep(0.3)
        if cv2.waitKey(1) & 0xFF == ord('q'): break
    
    cv2.destroyAllWindows()
    return photos

# The rest of the file (train_face_model, main) remains exactly the same.
def train_face_model(name, photo_paths):
    """Create and save a face encoding from photos."""
    print(f"\n🧠 Training model for {name}...")
    encodings = []
    for path in photo_paths:
        image = face_recognition.load_image_file(path)
        face_encodings = face_recognition.face_encodings(image)
        if face_encodings:
            encodings.append(face_encodings[0])
    
    if not encodings:
        print("❌ Training failed: No faces found in photos.")
        return None
    
    avg_encoding = np.mean(encodings, axis=0)
    encoding_path = os.path.join(ENCODINGS_FOLDER, f"{name.replace(' ', '_')}.pkl")
    with open(encoding_path, 'wb') as f:
        pickle.dump(avg_encoding, f)
    return encoding_path

def main():
    """Main registration function."""
    print("\n" + "="*50)
    print("🆕 HOSPITAL NEW PATIENT REGISTRATION")
    print("="*50)
    
    if len(sys.argv) > 1:
        name = " ".join(sys.argv[1:])
        print(f"   -> Patient Name: {name} (from argument)")
    else:
        name = input("   -> Patient Name: ").strip()

    if not name:
        print("❌ Name cannot be empty. Aborting.")
        return

    age = input("   -> Age: ").strip()
    blood_group = input("   -> Blood Group (e.g., O+): ").strip().upper()
    medical_history = input("   -> Medical History (or Enter for None): ").strip() or "None"
    
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ FATAL: Cannot open camera.")
        return

    photos = capture_training_photos(name, cap)
    
    cap.release()
    cv2.destroyAllWindows()
    
    if len(photos) < 5:
        print("❌ Not enough photos were taken. Aborting.")
        return

    encoding_path = train_face_model(name, photos)
    if not encoding_path:
        return

    # Update Database
    df = pd.read_excel(DB_PATH) if os.path.exists(DB_PATH) else pd.DataFrame()
    patient_id = f"P{len(df) + 1:04d}"
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M")

    new_patient_data = {
        'Patient_ID': patient_id, 'Name': name, 'Age': age, 'Blood_Group': blood_group,
        'Medical_History': medical_history, 'Registration_Date': current_time,
        'Last_Visit': current_time, 'Total_Visits': 0, 'Face_Encoding_Path': encoding_path
    }
    
    df = pd.concat([df, pd.DataFrame([new_patient_data])], ignore_index=True)
    df.to_excel(DB_PATH, index=False)
    
    print("\n" + "="*50)
    print(f"✅ REGISTRATION SUCCESSFUL for {name.upper()}!")
    print("   You can now restart the main 'face_recognizer' node.")
    print("="*50)

if __name__ == "__main__":
    main()
