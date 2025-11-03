# Hospital Patient Recognition & Vitals Monitoring System

This project is a ROS 2-based system designed to automate patient identification and vital signs monitoring for a conceptual hospital robot. It uses OpenCV for face recognition and an Arduino with sensors to simulate vital readings.

## 📋 Features

- **Face Recognition:** Identifies pre-registered patients using a webcam.
- **Automated Registration:** If an unknown person is detected, the system provides a simple workflow to register them.
- **Vital Signs Monitoring:** Uses an Arduino and sensors (Ultrasonic/IR) to simulate and read heart rate and temperature.
- **ROS 2 Humble Integration:** The system is built on a modular, message-passing architecture with three main nodes.
- **Data Logging:** All patient information and visit logs (including vitals) are saved to Excel spreadsheets for record-keeping.
- **(Optional) IoT Dashboard:** Can be connected to the Blynk platform for remote monitoring of patient data.

## 🛠️ System Architecture

The system operates using three primary ROS 2 nodes:

1.  **`face_recognizer` (The Eyes):**
    -   Continuously watches the camera feed.
    -   If a known patient is seen, it publishes their name and shuts down.
    -   If an unknown person is seen, it provides instructions for registration and shuts down to free the camera.
2.  **`vitals_monitor` (The Nurse):**
    -   Constantly reads sensor data from the connected Arduino.
    -   Publishes the raw vital signs data to a ROS 2 topic.
3.  **`robot_manager` (The Brain):**
    -   Listens for a recognized patient's name.
    -   Once a name is received, it collects vital signs data for 10 seconds.
    -   Calculates the average vitals for a stable reading.
    -   Logs the visit and the vitals to `visit_log.xlsx`.
    -   Updates the patient's total visit count in `patients.xlsx`.

---

## 🚀 How to Run the Project

Follow these steps each time you want to run the full system.

### Step 0: Initial Setup (Only do this once)

If this is your first time running the project, you must build the ROS 2 workspace.

```bash
# Navigate to the ROS 2 workspace
cd ~/Hospital_Robot_Project/ros2_ws/

# Build the packages
colcon build


cd ~/Hospital_Robot_Project
source venv/bin/activate
source ros2_ws/install/setup.bash



terminal 1
cd ~/Hospital_Robot_Project
source venv/bin/activate
source ros2_ws/install/setup.bash
ros2 run hospital_robot robot_manager



terminal 2
cd ~/Hospital_Robot_Project
source venv/bin/activate
source ros2_ws/install/setup.bash
ros2 run hospital_robot vitals_monitor

terminal 3
cd ~/Hospital_Robot_Project
source venv/bin/activate
source ros2_ws/install/setup.bash
ros2 run hospital_robot face_recognizer

terminal 4
cd ~/Hospital_Robot_Project
source venv/bin/activate
source ros2_ws/install/setup.bash
python run_registration.py



thingspeak
https://thingspeak.mathworks.com/channels/3127856/private_show

