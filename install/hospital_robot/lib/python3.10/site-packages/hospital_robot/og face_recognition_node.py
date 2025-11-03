#!/usr/bin/env python3
"""
Simple Face Recognition Node (V7 - Direct Shutdown Fix)

This version removes all delays after recognition to ensure a clean and
immediate shutdown, preventing the camera from staying on.
"""
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import cv2
import face_recognition
import os
import pickle
import time

class SimpleFaceRecognizerNode(Node):
    def __init__(self):
        super().__init__('simple_face_recognizer_node')
        
        self.publisher_ = self.create_publisher(String, 'recognized_patient', 10)
        
        project_root = os.path.expanduser('~/Hospital_Robot_Project')
        self.encodings_folder = os.path.join(project_root, "face_data/encodings")
        
        self.known_face_encodings = []
        self.known_face_names = []
        self.load_known_faces()

        self.unknown_detection_counter = 0
        self.UNKNOWN_DETECTION_THRESHOLD = 15 # Kept the faster detection

        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            self.get_logger().error("FATAL: Could not open camera.")
            return

        self.timer = self.create_timer(0.05, self.main_loop)
        self.get_logger().info('Direct Shutdown Face Recognizer started.')

    def load_known_faces(self):
        # ... (This function is correct and remains the same) ...
        self.get_logger().info('Loading known faces...')
        self.known_face_encodings.clear()
        self.known_face_names.clear()
        for file in os.listdir(self.encodings_folder):
            if file.endswith(".pkl"):
                name = os.path.splitext(file)[0].replace('_', ' ')
                with open(os.path.join(self.encodings_folder, file), 'rb') as f:
                    self.known_face_encodings.append(pickle.load(f))
                    self.known_face_names.append(name)
        self.get_logger().info(f'Loaded {len(self.known_face_names)} faces.')

    def main_loop(self):
        ret, frame = self.cap.read()
        if not ret: return

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_frame, model="hog")
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
        is_unknown_present = False

        for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
            matches = face_recognition.compare_faces(self.known_face_encodings, face_encoding, tolerance=0.55)
            name = "Unknown"
            if True in matches:
                name = self.known_face_names[matches.index(True)]
                
                # <<< THE CRITICAL FIX IS HERE >>>
                # No more sleeping. Publish and immediately shut down.
                self.get_logger().info(f'Recognized patient: {name}. Publishing and shutting down IMMEDIATELY.')
                self.publisher_.publish(String(data=name))
                self.shutdown_node("Patient recognized.")
                return # Stop the loop immediately
            else:
                is_unknown_present = True

            color = (0, 0, 255) if name == "Unknown" else (0, 255, 0)
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            cv2.putText(frame, name, (left + 6, bottom - 6), cv2.FONT_HERSHEY_DUPLEX, 0.7, (255, 255, 255), 1)

        cv2.imshow('Patient Recognizer', frame)
        cv2.waitKey(1)
        
        if is_unknown_present:
            self.unknown_detection_counter += 1
            if self.unknown_detection_counter > self.UNKNOWN_DETECTION_THRESHOLD:
                self.trigger_shutdown_for_registration()
        else:
            self.unknown_detection_counter = 0

    def shutdown_node(self, reason: str):
        """A single, reliable function to perform a clean shutdown."""
        self.get_logger().info(f"Shutdown triggered. Reason: {reason}")
        # Stop the timer to prevent the main_loop from running again
        self.timer.cancel()
        
        # Release hardware
        if self.cap.isOpened():
            self.cap.release()
            self.get_logger().info("Camera hardware has been released.")
        cv2.destroyAllWindows()
        cv2.waitKey(1)
        
        # Request ROS shutdown
        rclpy.shutdown()

    def trigger_shutdown_for_registration(self):
        # This function is now just a wrapper
        print("\n" + "="*70)
        print("ACTION REQUIRED: An unknown person was detected.")
        print("To register them, open a NEW terminal, activate the venv, and run:")
        print("\n    python ~/Hospital_Robot_Project/run_registration.py\n")
        print("After registration is complete, you can restart this node.")
        print("="*70)
        
        self.shutdown_node("Unknown person detected.")

def main(args=None):
    rclpy.init(args=args)
    node = SimpleFaceRecognizerNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        # Final safety net
        if node.cap.isOpened():
            node.cap.release()
        cv2.destroyAllWindows()
        node.destroy_node()

if __name__ == '__main__':
    main()
