"""Two robots kept apart the other way: a prefix in the frame names, one /tf for all.

    ros2 launch pink_factory frame_prefix.launch.py

An example to compare with factory.launch.py, which keeps the frame names and gives
every robot its own tf topic. Here it is the other way round:

    frames   robot1/odom, robot1/base_footprint, ...   robot2/odom, ...
    tf       one topic /tf, one tree for all robots

Two things put the prefix there. robot_state_publisher has the parameter frame_prefix
for the frames it publishes (one per link). The frames that the Gazebo plugins write
(odom and base_footprint of the drive, the frame of the scan) are in the robot
description, so this launch file writes the prefix into those three tags. The xacro
argument "namespace" is left empty: in this robot it prefixes the joints and these
frames but not the links, and with it set the lidar gave no scan when this was tried.
The topics are still apart: /robot1/scan, /robot2/scan. A static transform
ties each odom frame to a common frame "world", where the robot starts; with Nav2 the
frame map and AMCL would do that. No Nav2 here: its parameters would need the frame
names of each robot (robot1/odom, robot1/base_footprint, ...).
"""
import os
import re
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
    n = int(LaunchConfiguration("n").perform(context))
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
    for i in range(n):
        ns = f"robot{i + 1}"
        s = stops[f"charge_{i + 1}"]
        urdf = xacro.process_file(os.path.join(desc, "urdf", "robot.urdf.xacro"), mappings={
            "namespace": "", "topic_ns": ns + "/", "is_sim": "True", "camera": "false",
            "cargo_bin": "true", "cam_tilt_deg": "8"}).toxml()
        # the frames the Gazebo plugins write: odom -> base_footprint, and the frame of the scan
        for tag in ("frame_id", "child_frame_id", "gz_frame_id"):
            urdf = re.sub(rf"<{tag}>([^<]+)</{tag}>", rf"<{tag}>{ns}/\1</{tag}>", urdf)
        # the frames of the links get the prefix here; no remapping of /tf, all robots share it
        acts.append(Node(package="robot_state_publisher", executable="robot_state_publisher", namespace=ns,
                         output="screen", parameters=[{"use_sim_time": True, "robot_description": urdf,
                                                      "frame_prefix": ns + "/"}]))
        acts.append(Node(package="ros_gz_sim", executable="create", name=f"create_{ns}", output="screen",
                         arguments=["-name", ns, "-topic", f"/{ns}/robot_description",
                                    "-x", str(s["x"]), "-y", str(s["y"]), "-z", "0.1", "-Y", str(s["yaw"])]))
        bridge = [{"ros_topic_name": "/tf" if t == "tf" else f"/{ns}/{t}", "gz_topic_name": f"/{ns}/{t}",
                   "ros_type_name": r, "gz_type_name": g, "direction": d} for t, r, g, d in BRIDGED]
        path = os.path.join(tempfile.gettempdir(), f"bridge_prefix_{ns}.yaml")
        yaml.safe_dump(bridge, open(path, "w"))
        acts.append(Node(package="ros_gz_bridge", executable="parameter_bridge", name="bridge", namespace=ns,
                         output="screen", parameters=[{"config_file": path, "use_sim_time": True}]))
        # where this robot's odom frame is in the common frame "world"
        acts.append(Node(package="tf2_ros", executable="static_transform_publisher", name="world_to_odom", namespace=ns,
                         arguments=["--x", str(s["x"]), "--y", str(s["y"]), "--yaw", str(s["yaw"]),
                                    "--frame-id", "world", "--child-frame-id", f"{ns}/odom"]))
    return acts


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("n", default_value="2", description="how many robots"),
        DeclareLaunchArgument("gui", default_value="true", description="false: no Gazebo window"),
        OpaqueFunction(function=setup),
    ])
