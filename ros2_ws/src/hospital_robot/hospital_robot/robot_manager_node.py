

#!/usr/bin/env python3


import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import pandas as pd
import os
from datetime import datetime
import time
import requests

# --- Paste your ThingSpeak Write API Key here ---
THINGSPEAK_WRITE_API_KEY = 'Y94FAU7AICFT2VQK' # <--- IMPORTANT

# <<< --- NEW: Triage Thresholds --- >>>
# These values are examples. They should be set by a medical professional.
HR_THRESHOLD_LOW = 60      # Heart Rate below this is abnormal
HR_THRESHOLD_HIGH = 100    # Heart Rate above this is abnormal
TEMP_THRESHOLD_HIGH = 37.5   # Temperature above this indicates a potential fever (Celsius)
# SPO2_THRESHOLD_LOW = 94    # For future use when you add an SpO2 sensor

class RobotManagerNode(Node):
    def __init__(self):
        super().__init__('robot_manager_node')
        
        # ... (Subscriptions and paths remain the same) ...
        self.subscription_patient = self.create_subscription(String, 'recognized_patient', self.patient_callback, 10)
        self.subscription_vitals = self.create_subscription(String, 'patient_vitals', self.vitals_callback, 10)
        project_root = os.path.expanduser('~/Hospital_Robot_Project')
        self.db_path = os.path.join(project_root, "patient_database/patients.xlsx")
        self.visit_log_path = os.path.join(project_root, "patient_database/visit_log.xlsx")
        
        self.current_patient_name = None
        self.vitals_readings = []
        self.state = 'IDLE'

        self.get_logger().info('Robot Manager with Triage Logic is running and in IDLE state.')

    # ... (patient_callback and vitals_callback remain the same) ...
    def patient_callback(self, msg):
        if self.state != 'IDLE':
            self.get_logger().warn(f"Ignoring recognition of '{msg.data}' because system is already processing.")
            return
        self.state = 'PROCESSING'; self.current_patient_name = msg.data; self.vitals_readings = []
        self.get_logger().info(f'Heard patient "{self.current_patient_name}" has arrived. State -> PROCESSING.')
        self.create_timer(10.0, self.process_vitals_and_log_visit)

    def vitals_callback(self, msg):
        if self.state == 'PROCESSING':
            try:
                hr, temp = map(float, msg.data.split(','))
                self.vitals_readings.append({'hr': hr, 'temp': temp})
                self.get_logger().info(f'Received vitals for {self.current_patient_name}: HR={hr}, Temp={temp}')
            except (ValueError, IndexError): pass

    def perform_triage(self, hr, temp):
        """
        Analyzes vitals and returns a triage code and message.
        - Code 1: Normal (Nurse)
        - Code 2: Abnormal (Doctor)
        """
        self.get_logger().info(f"Performing triage for HR: {hr}, Temp: {temp}")
        
        # Check for abnormal conditions
        if temp > TEMP_THRESHOLD_HIGH:
            message = f"Abnormal: High Temperature ({temp}°C). Escalate to DOCTOR."
            return 2, message
            
        if hr < HR_THRESHOLD_LOW:
            message = f"Abnormal: Low Heart Rate ({hr} bpm). Escalate to DOCTOR."
            return 2, message
            
        if hr > HR_THRESHOLD_HIGH:
            message = f"Abnormal: High Heart Rate ({hr} bpm). Escalate to DOCTOR."
            return 2, message
        
        # TODO: When you have an SpO2 sensor, add this check:
        # if spo2 < SPO2_THRESHOLD_LOW:
        #     message = f"Abnormal: Low SpO2 ({spo2}%). Escalate to DOCTOR."
        #     return 2, message
            
        # If no abnormal conditions are found, the patient is normal.
        message = "Vitals are normal. Assign to NURSE for routine check."
        return 1, message

    def process_vitals_and_log_visit(self):
        if not self.current_patient_name: return
        self.get_logger().info(f'Finished measurement period for {self.current_patient_name}.')
        
        if not self.vitals_readings:
            self.get_logger().warn('No vitals were received. Using dummy data.')
            avg_hr, avg_temp = 75.0, 36.8
        else:
            avg_hr = round(sum(d['hr'] for d in self.vitals_readings) / len(self.vitals_readings), 1)
            avg_temp = round(sum(d['temp'] for d in self.vitals_readings) / len(self.vitals_readings), 1)

        self.get_logger().info(f'Average Vitals for {self.current_patient_name}: HR={avg_hr}, Temp={avg_temp}')
        
        # <<< --- NEW: Perform triage and get the decision --- >>>
        triage_code, triage_message = self.perform_triage(avg_hr, avg_temp)
        self.get_logger().info(f'TRIAGE RESULT: {triage_message}')
        
        # Send everything to ThingSpeak
        self.update_thingspeak_channel(self.current_patient_name, avg_hr, avg_temp, triage_code, triage_message)
        
        self.log_visit(self.current_patient_name, avg_hr, avg_temp, triage_message)
        
        self.current_patient_name = None
        self.get_logger().info("="*60); self.get_logger().info("PATIENT PROCESSING COMPLETE. SYSTEM IS NOW IDLE."); self.get_logger().info("="*60)
        self.state = 'IDLE'

    def update_thingspeak_channel(self, name, hr, temp, triage_code, triage_message):
        """Sends data and the triage decision to the ThingSpeak channel."""
        self.get_logger().info(f'Updating ThingSpeak channel for {name}...')
        url = "https://api.thingspeak.com/update"
        payload = {
            'api_key': THINGSPEAK_WRITE_API_KEY,
            'field1': hr,
            'field2': temp,
            'field3': triage_code,  # <-- Send the triage code to Field 3
            'status': triage_message # <-- Send the full decision message as the status
        }
        try:
            response = requests.get(url, params=payload)
            if response.status_code == 200:
                self.get_logger().info('ThingSpeak channel updated successfully.')
            else:
                self.get_logger().error(f'Failed to update ThingSpeak. Status Code: {response.status_code}')
        except requests.exceptions.RequestException as e:
            self.get_logger().error(f'A network error occurred while updating ThingSpeak: {e}')

    def log_visit(self, name, hr, temp, triage_notes):
        """Logs the visit to Excel, now including the triage notes."""
        df = pd.read_excel(self.db_path)
        patient_info = df[df['Name'] == name]
        if patient_info.empty: return
        patient_id = patient_info.iloc[0]['Patient_ID']
        df.loc[df['Name'] == name, 'Total_Visits'] += 1
        df.loc[df['Name'] == name, 'Last_Visit'] = datetime.now().strftime("%Y-%m-%d %H:%M")
        df.to_excel(self.db_path, index=False)
        
        visit_df = pd.read_excel(self.visit_log_path) if os.path.exists(self.visit_log_path) else pd.DataFrame()
        visit_data = {'Visit_ID': f"V{int(time.time())}", 'Patient_ID': patient_id, 'Patient_Name': name, 
                      'Visit_DateTime': datetime.now().strftime("%Y-%m-%d %H:%M"), 'Heart_Rate': hr, 
                      'Temperature': temp, 'Notes': triage_notes} # <-- Save triage message to notes
        visit_df = pd.concat([visit_df, pd.DataFrame([visit_data])], ignore_index=True)
        visit_df.to_excel(self.visit_log_path, index=False)
        self.get_logger().info(f'Successfully logged visit for {name}.')

def main(args=None):
    rclpy.init(args=args)
    node = RobotManagerNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
