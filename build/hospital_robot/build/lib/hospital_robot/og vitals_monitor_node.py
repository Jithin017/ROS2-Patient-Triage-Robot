# In hospital_robot/vitals_monitor_node.py

import rclpy
from rclpy.node import Node
from std_msgs.msg import String # We'll use a string like "HR,TEMP"
import serial
import serial.tools.list_ports
import time

class VitalsMonitorNode(Node):
    def __init__(self):
        super().__init__('vitals_monitor_node')
        self.publisher_ = self.create_publisher(String, 'patient_vitals', 10)
        self.arduino = None
        self.connect_arduino()
        
        if self.arduino:
            self.timer = self.create_timer(2.0, self.read_and_publish_vitals) # Read every 2 seconds
            self.get_logger().info('Vitals Monitor Node started.')
        else:
            self.get_logger().error('Arduino not found. Vitals node will not publish.')

    def connect_arduino(self):
        # Same connection logic as before
        try:
            ports = serial.tools.list_ports.comports()
            arduino_port = next((p.device for p in ports if 'Arduino' in p.description or 'ACM' in p.device), None)
            if arduino_port:
                self.arduino = serial.Serial(arduino_port, 115200, timeout=2)
                time.sleep(2)
                self.get_logger().info(f'Arduino connected on {arduino_port}')
            else:
                self.get_logger().warn('Arduino not found!')
        except Exception as e:
            self.get_logger().error(f'Arduino connection failed: {e}')

    def read_and_publish_vitals(self):
        if self.arduino and self.arduino.in_waiting > 0:
            line = self.arduino.readline().decode('utf-8', errors='ignore').strip()
            if line.startswith("DATA:"):
                vitals_data = line.replace("DATA:", "")
                msg = String()
                msg.data = vitals_data # e.g., "75.2,36.8"
                self.publisher_.publish(msg)
                self.get_logger().info(f'Publishing vitals: {vitals_data}')

def main(args=None):
    rclpy.init(args=args)
    node = VitalsMonitorNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
