#!/usr/bin/env python3
"""
Vitals Monitor Node (MOCK DATA VERSION)

This version does NOT require an Arduino. It generates random, realistic-looking
vital signs data and publishes it, simulating a real hardware sensor.
"""

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import random # <-- NEW: Import the random library

# NOTE: We have removed all 'serial' library imports as they are not needed.

class VitalsMonitorNode(Node):
    def __init__(self):
        super().__init__('vitals_monitor_node')
        self.publisher_ = self.create_publisher(String, 'patient_vitals', 10)
        
        # In mock mode, we don't need to connect to an Arduino.
        # We just start the timer that will generate our fake data.
        self.timer = self.create_timer(2.0, self.publish_mock_vitals) # Read every 2 seconds
        
        self.get_logger().info('='*50)
        self.get_logger().info('Vitals Monitor Node started in MOCK DATA MODE.')
        self.get_logger().info('NO ARDUINO IS REQUIRED.')
        self.get_logger().info('='*50)

    def publish_mock_vitals(self):
        """
        Generates and publishes fake vital signs data.
        """
        # Generate a realistic-looking heart rate (e.g., base of 75 bpm with some variance)
        mock_hr = 75.0 + (random.random() - 0.5) * 10  # Fluctuation of +/- 5 bpm
        
        # Generate a realistic-looking temperature (e.g., base of 36.8°C with small variance)
        #mock_temp = 36.8 + (random.random() - 0.5) * 0.7  # Fluctuation of +/- 0.35°C
        mock_temp = 38.0 # Force a high temperature
        
        # Format the data into the "HR,TEMP" string, same as the real Arduino
        vitals_data = f"{mock_hr:.1f},{mock_temp:.1f}"
        
        # Create a ROS 2 message and publish it
        msg = String()
        msg.data = vitals_data
        self.publisher_.publish(msg)
        
        # Log to the console so we know what's happening
        self.get_logger().info(f'Publishing MOCK vitals: {vitals_data}')

# The main function remains the same
def main(args=None):
    rclpy.init(args=args)
    node = VitalsMonitorNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
