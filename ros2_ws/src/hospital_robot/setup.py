from setuptools import find_packages, setup

package_name = 'hospital_robot'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='jithin',
    maintainer_email='jithin.rbb2226@saintgits.org',
    description='TODO: Package description',
    license='TODO: License declaration',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            # The executable ROS 2 nodes are defined here
            'face_recognizer = hospital_robot.face_recognition_node:main',
            'vitals_monitor = hospital_robot.vitals_monitor_node:main',
            'robot_manager = hospital_robot.robot_manager_node:main',
        ],
    },
)
