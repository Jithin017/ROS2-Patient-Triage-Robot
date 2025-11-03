#!/usr/bin/env python3
"""
Arduino Vitals Reader
Reads heart rate and temperature data from Arduino
Updates patient database with vital signs
"""

import serial
import serial.tools.list_ports
import time
import pandas as pd
from datetime import datetime
import os

class ArduinoVitalsReader:
    def __init__(self, port=None, baudrate=115200):
        """Initialize Arduino connection"""
        self.port = port
        self.baudrate = baudrate
        self.serial_conn = None
        self.db_path = "patient_database/patients.xlsx"
        self.visit_log_path = "patient_database/visit_log.xlsx"
        
        # Find Arduino if port not specified
        if self.port is None:
            self.port = self.find_arduino()
        
        # Connect to Arduino
        self.connect()
    
    def find_arduino(self):
        """Automatically find Arduino port"""
        print("🔍 Searching for Arduino...")
        
        ports = serial.tools.list_ports.comports()
        
        for port in ports:
            # Arduino R4 Minima usually appears as these
            if 'Arduino' in port.description or 'ttyACM' in port.device or 'ttyUSB' in port.device:
                print(f"✅ Found Arduino on {port.device}")
                return port.device
        
        print("\n⚠️ Arduino not found automatically!")
        print("Available ports:")
        for port in ports:
            print(f"  - {port.device}: {port.description}")
        
        manual_port = input("\nEnter port manually (e.g., /dev/ttyACM0): ").strip()
        return manual_port
    
    def connect(self):
        """Connect to Arduino"""
        try:
            print(f"🔌 Connecting to Arduino on {self.port}...")
            self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=2)
            time.sleep(2)  # Wait for Arduino to reset
            
            # Wait for Arduino ready message
            start_time = time.time()
            while time.time() - start_time < 5:
                if self.serial_conn.in_waiting:
                    line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()
                    if "ARDUINO_READY" in line:
                        print("✅ Arduino connected and ready!")
                        return
            
            print("✅ Arduino connected (no ready message received)")
        
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            print("\nTroubleshooting:")
            print("1. Check if Arduino is plugged in")
            print("2. Check if correct port is selected")
            print("3. Close Arduino IDE Serial Monitor if open")
            print("4. Try running: sudo chmod 666 " + self.port)
            raise
    
    def read_vitals(self, duration=10):
        """
        Read vitals for specified duration (seconds)
        Returns average heart rate and temperature
        """
        print(f"\n📊 Reading vitals for {duration} seconds...")
        
        heart_rates = []
        temperatures = []
        start_time = time.time()
        
        while time.time() - start_time < duration:
            if self.serial_conn.in_waiting:
                line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()
                
                # Parse data line (format: DATA:HR,TEMP)
                if line.startswith("DATA:"):
                    try:
                        data = line.replace("DATA:", "").split(",")
                        hr = float(data[0])
                        temp = float(data[1])
                        
                        heart_rates.append(hr)
                        temperatures.append(temp)
                        
                        print(f"  ♥️  HR: {hr:.1f} bpm | 🌡️  Temp: {temp:.1f}°C")
                    
                    except Exception as e:
                        pass  # Skip invalid lines
                
                # Print other messages (debug info)
                elif line and not line.startswith("HR:"):
                    print(f"  📟 {line}")
        
        # Calculate averages
        if len(heart_rates) == 0:
            print("⚠️ No valid data received!")
            return None, None
        
        avg_hr = sum(heart_rates) / len(heart_rates)
        avg_temp = sum(temperatures) / len(temperatures)
        
        print(f"\n📈 Average Readings:")
        print(f"  ♥️  Heart Rate: {avg_hr:.1f} bpm")
        print(f"  🌡️  Temperature: {avg_temp:.1f}°C")
        
        return avg_hr, avg_temp
    
    def update_patient_vitals(self, patient_name, heart_rate, temperature):
        """Update patient's latest vitals in visit log"""
        
        if not os.path.exists(self.db_path):
            print("⚠️ Patient database not found!")
            return
        
        # Get patient ID
        df = pd.read_excel(self.db_path)
        patient_row = df[df['Name'] == patient_name]
        
        if patient_row.empty:
            print(f"⚠️ Patient '{patient_name}' not found in database!")
            return
        
        patient_id = patient_row.iloc[0]['Patient_ID']
        
        # Create visit log entry
        visit_data = {
            'Visit_ID': f"V{int(time.time())}",
            'Patient_ID': patient_id,
            'Patient_Name': patient_name,
            'Visit_DateTime': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'Heart_Rate': round(heart_rate, 1),
            'Temperature': round(temperature, 1),
            'Notes': 'Vitals measured with Arduino sensors'
        }
        
        # Update visit log
        if os.path.exists(self.visit_log_path):
            visit_df = pd.read_excel(self.visit_log_path)
            visit_df = pd.concat([visit_df, pd.DataFrame([visit_data])], ignore_index=True)
        else:
            visit_df = pd.DataFrame([visit_data])
        
        visit_df.to_excel(self.visit_log_path, index=False)
        
        print(f"\n✅ Vitals saved for {patient_name}")
        print(f"   Patient ID: {patient_id}")
        print(f"   Heart Rate: {heart_rate:.1f} bpm")
        print(f"   Temperature: {temperature:.1f}°C")
    
    def test_connection(self):
        """Test if Arduino is sending data"""
        print("\n🧪 Testing Arduino connection...")
        print("Reading data for 5 seconds...\n")
        
        start_time = time.time()
        data_received = False
        
        while time.time() - start_time < 5:
            if self.serial_conn.in_waiting:
                line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()
                if line:
                    print(f"📟 {line}")
                    data_received = True
        
        if data_received:
            print("\n✅ Arduino is sending data correctly!")
            return True
        else:
            print("\n❌ No data received from Arduino!")
            print("Troubleshooting:")
            print("1. Check wiring connections")
            print("2. Verify Arduino code is uploaded")
            print("3. Open Arduino Serial Monitor to see raw output")
            return False
    
    def close(self):
        """Close serial connection"""
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            print("🔌 Arduino connection closed")

def main():
    """Main program"""
    print("\n🏥 ARDUINO VITALS READER")
    print("="*60)
    
    try:
        # Initialize Arduino reader
        reader = ArduinoVitalsReader()
        
        while True:
            print("\n📋 VITALS MENU")
            print("1. Test Arduino Connection")
            print("2. Read Vitals (10 seconds)")
            print("3. Read Vitals and Save to Patient")
            print("4. Continuous Monitor")
            print("5. Exit")
            
            choice = input("\nEnter choice (1-5): ").strip()
            
            if choice == '1':
                reader.test_connection()
            
            elif choice == '2':
                hr, temp = reader.read_vitals(duration=10)
            
            elif choice == '3':
                patient_name = input("Enter patient name: ").strip()
                hr, temp = reader.read_vitals(duration=10)
                
                if hr is not None and temp is not None:
                    reader.update_patient_vitals(patient_name, hr, temp)
            
            elif choice == '4':
                print("\n📊 Continuous monitoring mode")
                print("Press Ctrl+C to stop\n")
                try:
                    while True:
                        hr, temp = reader.read_vitals(duration=5)
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\n⏸️ Monitoring stopped")
            
            elif choice == '5':
                reader.close()
                print("\n👋 Goodbye!")
                break
            
            else:
                print("❌ Invalid choice!")
    
    except KeyboardInterrupt:
        print("\n\n⏸️ Program interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        if 'reader' in locals():
            reader.close()

if __name__ == "__main__":
    main()
