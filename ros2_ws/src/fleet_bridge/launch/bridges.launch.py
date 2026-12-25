"""One bridge node per robot, in the namespaces /robot1 ... /robotN.

    ros2 launch fleet_bridge bridges.launch.py n:=3
    ros2 launch fleet_bridge bridges.launch.py n:=3 bridge:=order_bridge     (from episode 13)
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def bridges(context):
    n = int(LaunchConfiguration("n").perform(context))
    bridge = LaunchConfiguration("bridge").perform(context)
    return [Node(package="fleet_bridge", executable=bridge, namespace=f"robot{i}",
                 output="screen") for i in range(1, n + 1)]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("n", default_value="3", description="how many robots"),
        DeclareLaunchArgument("bridge", default_value="robot_bridge",
                              description="robot_bridge (commands) or order_bridge (orders)"),
        OpaqueFunction(function=bridges),
    ])
