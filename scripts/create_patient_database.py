#!/usr/bin/env python3
"""
Creates the initial patient database Excel file
Run this once to set up the database structure
"""

import pandas as pd
from datetime import datetime
import os

def create_patient_database():
    """Create empty patient database with proper structure"""
    
    # Define the folder path
    db_folder = "patient_database"
    db_path = os.path.join(db_folder, "patients.xlsx")
    
    # Create folder if it doesn't exist
    os.makedirs(db_folder, exist_ok=True)
    
    # Check if database already exists
    if os.path.exists(db_path):
        response = input(f"⚠️ Database already exists at {db_path}\nOverwrite? (yes/no): ")
        if response.lower() != 'yes':
            print("❌ Cancelled. Existing database preserved.")
            return
    
    # Create DataFrame with columns
    columns = [
        'Patient_ID',           # Unique ID (auto-generated)
        'Name',                 # Patient name
        'Age',                  # Age in years
        'Blood_Group',          # Blood type (A+, B+, O-, etc.)
        'Medical_History',      # Any existing conditions
        'Registration_Date',    # When first registered
        'Last_Visit',          # Last time they visited
        'Total_Visits',        # Number of visits
        'Face_Encoding_Path'   # Path to face encoding file
    ]
    
    # Create empty DataFrame
    df = pd.DataFrame(columns=columns)
    
    # Save to Excel
    df.to_excel(db_path, index=False, engine='openpyxl')
    
    print(f"✅ Patient database created successfully!")
    print(f"📁 Location: {os.path.abspath(db_path)}")
    print(f"\n📊 Database structure:")
    print(f"   - Patient ID (auto-generated)")
    print(f"   - Name")
    print(f"   - Age")
    print(f"   - Blood Group")
    print(f"   - Medical History")
    print(f"   - Registration Date")
    print(f"   - Last Visit Date")
    print(f"   - Total Visits")
    print(f"   - Face Encoding Path")
    
    # Also create a visit log file
    visit_log_path = os.path.join(db_folder, "visit_log.xlsx")
    visit_columns = [
        'Visit_ID',
        'Patient_ID',
        'Patient_Name',
        'Visit_DateTime',
        'Heart_Rate',
        'Temperature',
        'Notes'
    ]
    
    visit_df = pd.DataFrame(columns=visit_columns)
    visit_df.to_excel(visit_log_path, index=False, engine='openpyxl')
    
    print(f"\n✅ Visit log created successfully!")
    print(f"📁 Location: {os.path.abspath(visit_log_path)}")
    
    return db_path, visit_log_path

if __name__ == "__main__":
    print("🏥 Hospital Patient Database Setup")
    print("=" * 50)
    print()
    
    create_patient_database()
    
    print("\n✨ Database setup complete!")
    print("You can now start registering patients.")
