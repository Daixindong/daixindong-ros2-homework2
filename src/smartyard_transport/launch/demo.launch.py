from launch import LaunchDescription
from launch_ros.actions import Node
def generate_launch_description():
    return LaunchDescription([
        Node(package='smartyard_transport', executable='yard_manager', output='screen'),
        Node(package='smartyard_transport', executable='yard_monitor', output='screen'),
    ])
