#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import cv2
import face_recognition
import os
import pickle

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
        self.UNKNOWN_DETECTION_THRESHOLD = 10 

        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            self.get_logger().error("FATAL: Could not open camera.")
            return

        # <<< --- NEW: Variables for FPS Optimization --- >>>
        self.face_locations = []
        self.face_encodings = []
        self.face_names = []
        self.process_this_frame = True # A toggle to process every other frame

        self.timer = self.create_timer(0.033, self.main_loop) # Target ~30 FPS for the display loop
        self.get_logger().info('High-FPS Face Recognizer started.')

    def load_known_faces(self):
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

        # Only process every other frame to save time
        if self.process_this_frame:
            # <<< --- MODIFIED: Process a smaller frame --- >>>
            # Resize frame of video to 1/2 size for faster face recognition processing
            small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
            rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            
            # Find all the faces and face encodings in the current frame of video
            self.face_locations = face_recognition.face_locations(rgb_small_frame, model="hog")
            self.face_encodings = face_recognition.face_encodings(rgb_small_frame, self.face_locations)
            self.face_names = []
            
            is_unknown_present = False
            for face_encoding in self.face_encodings:
                matches = face_recognition.compare_faces(self.known_face_encodings, face_encoding, tolerance=0.55)
                name = "Unknown"
                if True in matches:
                    name = self.known_face_names[matches.index(True)]
                    self.get_logger().info(f'Recognized patient: {name}. Publishing and shutting down.')
                    self.publisher_.publish(String(data=name))
                    self.shutdown_node("Patient recognized.")
                    return
                else:
                    is_unknown_present = True
                
                self.face_names.append(name)
            
            # Unknown person detection logic
            if is_unknown_present:
                self.unknown_detection_counter += 1
                if self.unknown_detection_counter > self.UNKNOWN_DETECTION_THRESHOLD:
                    self.trigger_shutdown_for_registration()
                    return
            else:
                self.unknown_detection_counter = 0

        # <<< --- MODIFIED: Toggle for next frame --- >>>
        self.process_this_frame = not self.process_this_frame

        # Display the results
        for (top, right, bottom, left), name in zip(self.face_locations, self.face_names):
            # <<< --- MODIFIED: Scale results back up --- >>>
            # Scale back up face locations since the frame we detected in was scaled to 1/2 size
            top *= 2
            right *= 2
            bottom *= 2
            left *= 2

            # Draw a box around the face
            color = (0, 0, 255) if name == "Unknown" else (0, 255, 0)
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            cv2.putText(frame, name, (left + 6, bottom - 6), cv2.FONT_HERSHEY_DUPLEX, 0.7, (255, 255, 255), 1)

        # Display the resulting image
        cv2.imshow('Patient Recognizer', frame)
        cv2.waitKey(1)

    # The shutdown functions remain the same
    def shutdown_node(self, reason: str):
        self.get_logger().info(f"Shutdown triggered. Reason: {reason}")
        self.timer.cancel()
        if self.cap.isOpened():
            self.cap.release()
            self.get_logger().info("Camera hardware has been released.")
        cv2.destroyAllWindows()
        cv2.waitKey(1)
        rclpy.shutdown()

    def trigger_shutdown_for_registration(self):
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
        if node.cap.isOpened():
            node.cap.release()
        cv2.destroyAllWindows()
        node.destroy_node()

if __name__ == '__main__':
    main()


