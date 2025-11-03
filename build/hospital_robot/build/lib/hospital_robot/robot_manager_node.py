#!/usr/bin/env python3
"""
Robot Manager Node (V3 - With ThingSpeak Integration)

This version uses a state machine and sends the final, averaged vitals
to a ThingSpeak channel for remote data logging and visualization.
"""

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import pandas as pd
import os
from datetime import datetime
import time
import requests # <-- NEW: Import the requests library

# --- Paste your ThingSpeak Write API Key here ---
THINGSPEAK_WRITE_API_KEY = 'Y94FAU7AICFT2VQK' # <--- IMPORTANT

class RobotManagerNode(Node):
    def __init__(self):
        super().__init__('robot_manager_node')
        
        self.subscription_patient = self.create_subscription(
            String, 'recognized_patient', self.patient_callback, 10)
        
        self.subscription_vitals = self.create_subscription(
            String, 'patient_vitals', self.vitals_callback, 10)
            
        project_root = os.path.expanduser('~/Hospital_Robot_Project')
        self.db_path = os.path.join(project_root, "patient_database/patients.xlsx")
        self.visit_log_path = os.path.join(project_root, "patient_database/visit_log.xlsx")
        
        self.current_patient_name = None
        self.vitals_readings = []
        self.state = 'IDLE'

        self.get_logger().info('Robot Manager with ThingSpeak is running and in IDLE state.')

    def patient_callback(self, msg):
        if self.state != 'IDLE':
            self.get_logger().warn(f"Ignoring recognition of '{msg.data}' because system is already processing.")
            return

        self.state = 'PROCESSING'
        self.current_patient_name = msg.data
        self.vitals_readings = []
        
        self.get_logger().info(f'Heard patient "{self.current_patient_name}" has arrived. State -> PROCESSING.')
        
        self.create_timer(10.0, self.process_vitals_and_log_visit)

    def vitals_callback(self, msg):
        if self.state == 'PROCESSING':
            try:
                hr, temp = map(float, msg.data.split(','))
                self.vitals_readings.append({'hr': hr, 'temp': temp})
                self.get_logger().info(f'Received vitals for {self.current_patient_name}: HR={hr}, Temp={temp}')
            except (ValueError, IndexError):
                pass

    def process_vitals_and_log_visit(self):
        if not self.current_patient_name:
            return
        
        self.get_logger().info(f'Finished measurement period for {self.current_patient_name}.')
        
        if not self.vitals_readings:
            self.get_logger().warn('No vitals were received. Logging visit with dummy data.')
            avg_hr, avg_temp = 75.0, 37.0
        else:
            avg_hr = round(sum(d['hr'] for d in self.vitals_readings) / len(self.vitals_readings), 1)
            avg_temp = round(sum(d['temp'] for d in self.vitals_readings) / len(self.vitals_readings), 1)

        self.get_logger().info(f'Average Vitals for {self.current_patient_name}: HR={avg_hr}, Temp={avg_temp}')
        
        # <<< --- NEW: Call the ThingSpeak update function --- >>>
        self.update_thingspeak_channel(self.current_patient_name, avg_hr, avg_temp)
        
        self.log_visit(self.current_patient_name, avg_hr, avg_temp)
        
        self.current_patient_name = None
        self.get_logger().info("="*60)
        self.get_logger().info("PATIENT PROCESSING COMPLETE. SYSTEM IS NOW IDLE.")
        self.get_logger().info("To check the next patient, run the 'face_recognizer' node again.")
        self.get_logger().info("="*60)
        self.state = 'IDLE'

    def update_thingspeak_channel(self, name, hr, temp):
        """Sends data to the ThingSpeak channel using an HTTP GET request."""
        self.get_logger().info(f'Updating ThingSpeak channel for {name}...')
        
        # The base URL for the ThingSpeak update API
        url = "https://api.thingspeak.com/update"
        
        # The data we want to send, formatted as a dictionary
        payload = {
            'api_key': THINGSPEAK_WRITE_API_KEY,
            'field1': hr,
            'field2': temp,
            'status': f"Processing patient: {name}" # Use the status field for the name
        }
        
        try:
            response = requests.get(url, params=payload)
            if response.status_code == 200:
                self.get_logger().info('ThingSpeak channel updated successfully.')
            else:
                self.get_logger().error(f'Failed to update ThingSpeak. Status Code: {response.status_code}, Response: {response.text}')
        except requests.exceptions.RequestException as e:
            self.get_logger().error(f'A network error occurred while trying to update ThingSpeak: {e}')


    def log_visit(self, name, hr, temp):
        # ... (This function remains exactly the same) ...
        df = pd.read_excel(self.db_path)
        patient_info = df[df['Name'] == name]
        if patient_info.empty: return
        patient_id = patient_info.iloc[0]['Patient_ID']
        df.loc[df['Name'] == name, 'Total_Visits'] += 1
        df.loc[df['Name'] == name, 'Last_Visit'] = datetime.now().strftime("%Y-%m-%d %H:%M")
        df.to_excel(self.db_path, index=False)
        visit_df = pd.read_excel(self.visit_log_path) if os.path.exists(self.visit_log_path) else pd.DataFrame()
        visit_data = {'Visit_ID': f"V{int(time.time())}", 'Patient_ID': patient_id, 'Patient_Name': name, 'Visit_DateTime': datetime.now().strftime("%Y-%m-%d %H:%M"), 'Heart_Rate': hr, 'Temperature': temp, 'Notes': "ROS2 Monitored Visit"}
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
