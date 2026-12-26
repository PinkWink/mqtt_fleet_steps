"""Two robots started WITHOUT namespaces: an example of what goes wrong.

    ros2 launch pink_factory no_namespace.launch.py names:=pinky,pinky
    ros2 launch pink_factory no_namespace.launch.py names:=robot1,robot2

Not how to do it: this file shows the problem that factory.launch.py solves. Every
robot gets the same node names, the same topics (/scan, /cmd_vel, /tf, ...) and the
same frames. names: the Gazebo model names; with the same name twice Gazebo keeps
only one robot. No Nav2 here.
"""
import os
import tempfile

import xacro
import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, OpaqueFunction,
                            SetEnvironmentVariable)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

BRIDGED = [("scan", "sensor_msgs/msg/LaserScan", "gz.msgs.LaserScan", "GZ_TO_ROS"),
           ("odom", "nav_msgs/msg/Odometry", "gz.msgs.Odometry", "GZ_TO_ROS"),
           ("tf", "tf2_msgs/msg/TFMessage", "gz.msgs.Pose_V", "GZ_TO_ROS"),
           ("joint_states", "sensor_msgs/msg/JointState", "gz.msgs.Model", "GZ_TO_ROS"),
           ("cmd_vel", "geometry_msgs/msg/Twist", "gz.msgs.Twist", "ROS_TO_GZ")]


def setup(context):
    names = LaunchConfiguration("names").perform(context).split(",")
    here, desc, models = (get_package_share_directory(p) for p in ("pink_factory", "pinky_description", "pinky_gz_sim"))
    stops = yaml.safe_load(open(os.path.join(here, "config", "nodes.yaml")))["nodes"]
    gz = os.path.join(get_package_share_directory("ros_gz_sim"), "launch", "gz_sim.launch.py")
    world = os.path.join(here, "worlds", "pink_factory.world")
    acts = [SetEnvironmentVariable("GZ_SIM_RESOURCE_PATH", f"{desc}/../:{models}/models:{here}/models"),
            IncludeLaunchDescription(PythonLaunchDescriptionSource(gz), launch_arguments={
                "gz_args": f"-r -s --headless-rendering -v2 {world}", "on_exit_shutdown": "true"}.items()),
            Node(package="ros_gz_bridge", executable="parameter_bridge", name="clock_bridge", output="screen",
                 arguments=["/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock"])]
    if LaunchConfiguration("gui").perform(context) == "true":
        layout = os.path.join(here, "config", "gui.config")
        acts.append(ExecuteProcess(cmd=["gz", "sim", "-g", "-v2", "--gui-config", layout], output="screen"))
    urdf = xacro.process_file(os.path.join(desc, "urdf", "robot.urdf.xacro"), mappings={
        "namespace": "", "topic_ns": "", "is_sim": "True", "camera": "false", "cargo_bin": "true", "cam_tilt_deg": "8"}).toxml()
    path = os.path.join(tempfile.gettempdir(), "bridge_no_namespace.yaml")
    yaml.safe_dump([{"ros_topic_name": f"/{t}", "gz_topic_name": f"/{t}", "ros_type_name": r, "gz_type_name": g, "direction": d}
                    for t, r, g, d in BRIDGED], open(path, "w"))
    for i, name in enumerate(names):
        s = stops[f"charge_{i + 1}"]
        acts.append(Node(package="robot_state_publisher", executable="robot_state_publisher", output="screen",
                         parameters=[{"use_sim_time": True, "robot_description": urdf}]))
        acts.append(Node(package="ros_gz_sim", executable="create", name=f"create_{i}", output="screen",
                         arguments=["-name", name, "-string", urdf, "-x", str(s["x"]), "-y", str(s["y"]), "-z", "0.1"]))
        acts.append(Node(package="ros_gz_bridge", executable="parameter_bridge", name="bridge", output="screen",
                         parameters=[{"config_file": path, "use_sim_time": True}]))
    return acts


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("names", default_value="robot1,robot2", description="Gazebo model names, one per robot"),
        DeclareLaunchArgument("gui", default_value="true", description="false: no Gazebo window"),
        OpaqueFunction(function=setup),
    ])
