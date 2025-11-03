#!/usr/bin/env python3
"""
Simple camera test script
Tests if your webcam is working properly
"""

import cv2
import sys

def test_camera():
    """Test if camera is accessible"""
    print("🎥 Testing camera...")
    print("Press 'q' to quit")
    
    # Try to open camera (0 is usually the default webcam)
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ ERROR: Cannot access camera!")
        print("Troubleshooting:")
        print("1. Check if camera is connected")
        print("2. Check if another app is using it")
        print("3. Try changing camera index to 1 or 2")
        return False
    
    print("✅ Camera opened successfully!")
    print("Displaying video feed...")
    
    while True:
        # Read frame from camera
        ret, frame = cap.read()
        
        if not ret:
            print("❌ Failed to grab frame")
            break
        
        # Add text to frame
        cv2.putText(frame, "Camera Test - Press 'q' to quit", 
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                    0.7, (0, 255, 0), 2)
        
        # Display the frame
        cv2.imshow('Camera Test', frame)
        
        # Wait for 'q' key to quit
        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("✅ Test completed successfully!")
            break
    
    # Release camera and close windows
    cap.release()
    cv2.destroyAllWindows()
    return True

if __name__ == "__main__":
    success = test_camera()
    if success:
        print("\n🎉 Your camera is working perfectly!")
        print("Ready to move to face detection!")
    else:
        print("\n⚠️ Please fix camera issues before continuing")
        sys.exit(1)
