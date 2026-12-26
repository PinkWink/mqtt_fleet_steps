"""The Pink Factory in Gazebo with one to three Pinky Pro robots, each with its own Nav2.

    ros2 launch pink_factory factory.launch.py              one robot, with the Gazebo window
    ros2 launch pink_factory factory.launch.py n:=3         three robots
    ros2 launch pink_factory factory.launch.py gui:=false   no window (less load)

One Gazebo, one /clock. Each robot lives in a namespace (robot1, robot2, robot3): its own tf
(/robot1/tf) with plain frame names (map, odom, base_footprint), its own bridge to Gazebo
and its own Nav2.
"""
import os
import tempfile

import xacro
import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription,
                            OpaqueFunction, SetEnvironmentVariable, TimerAction)
from launch.launch_description_sources import AnyLaunchDescriptionSource, PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

TF = [("/tf", "tf"), ("/tf_static", "tf_static")]
# with the cargo bin the robot reaches 0.19 m behind its wheel axis
FOOTPRINT = "[[0.05, 0.055], [0.05, -0.055], [-0.19, -0.055], [-0.19, 0.055]]"
BRIDGED = [("scan", "sensor_msgs/msg/LaserScan", "gz.msgs.LaserScan", "GZ_TO_ROS"),
           ("odom", "nav_msgs/msg/Odometry", "gz.msgs.Odometry", "GZ_TO_ROS"),
           ("tf", "tf2_msgs/msg/TFMessage", "gz.msgs.Pose_V", "GZ_TO_ROS"),
           ("joint_states", "sensor_msgs/msg/JointState", "gz.msgs.Model", "GZ_TO_ROS"),
           ("cmd_vel", "geometry_msgs/msg/Twist", "gz.msgs.Twist", "ROS_TO_GZ")]


def write(name, data):
    path = os.path.join(tempfile.gettempdir(), name)
    with open(path, "w") as f:
        yaml.safe_dump(data, f)
    return path


def setup(context):
    arg = lambda name: LaunchConfiguration(name).perform(context)
    n, gui, nav = int(arg("n")), arg("gui") == "true", arg("nav") == "true"
    here, desc, models, navp = (get_package_share_directory(p) for p in (
        "pink_factory", "pinky_description", "pinky_gz_sim", "pinky_navigation"))
    stops = yaml.safe_load(open(os.path.join(here, "config", "nodes.yaml")))["nodes"]
    starts = (arg("starts") or "charge_1,charge_2,charge_3").split(",")
    world = arg("world") or os.path.join(here, "worlds", "pink_factory.world")
    gz = os.path.join(get_package_share_directory("ros_gz_sim"), "launch", "gz_sim.launch.py")
    acts = [
        SetEnvironmentVariable("GZ_SIM_RESOURCE_PATH", f"{desc}/../:{models}/models:{here}/models"),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(gz), launch_arguments={
            "gz_args": f"-r -s --headless-rendering -v2 {world}", "on_exit_shutdown": "true"}.items()),
        Node(package="ros_gz_bridge", executable="parameter_bridge", name="clock_bridge", output="screen",
             arguments=["/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock"]),
        # belts and parcels
        TimerAction(period=5.0, actions=[Node(package="pink_factory", executable="factory_io", output="screen")]),
    ]
    if gui:
        layout = os.path.join(here, "config", "gui.config")           # the 3D view from above, few panels
        acts.append(ExecuteProcess(cmd=["gz", "sim", "-g", "-v2", "--gui-config", layout], output="screen"))
    with open(os.path.join(navp, "params", "nav2_params.yaml")) as f:
        base = f.read()
    for i in range(n):
        ns = f"robot{i + 1}"
        s = stops[starts[i]]
        urdf = xacro.process_file(os.path.join(desc, "urdf", "robot.urdf.xacro"), mappings={
            "namespace": "", "topic_ns": ns + "/", "is_sim": "True", "camera": "false",
            "cargo_bin": "true", "cam_tilt_deg": "8"}).toxml()
        acts.append(Node(package="robot_state_publisher", executable="robot_state_publisher", namespace=ns,
                         output="screen", parameters=[{"use_sim_time": True, "robot_description": urdf}],
                         remappings=TF))
        acts.append(Node(package="ros_gz_sim", executable="create", name=f"create_{ns}", output="screen",
                         arguments=["-name", ns, "-topic", f"/{ns}/robot_description",
                                    "-x", str(s["x"]), "-y", str(s["y"]), "-z", "0.1", "-Y", str(s["yaw"])]))
        bridge = [{"ros_topic_name": f"/{ns}/{t}", "gz_topic_name": f"/{ns}/{t}", "ros_type_name": r,
                   "gz_type_name": g, "direction": d} for t, r, g, d in BRIDGED]
        acts.append(Node(package="ros_gz_bridge", executable="parameter_bridge", name="bridge", namespace=ns,
                         output="screen", parameters=[{"config_file": write(f"bridge_{ns}.yaml", bridge),
                                                       "use_sim_time": True}]))
        if not nav:
            continue
        p = yaml.safe_load(base)
        p["amcl"]["ros__parameters"]["initial_pose"] = {"x": s["x"], "y": s["y"], "z": 0.0, "yaw": s["yaw"]}
        p["amcl"]["ros__parameters"]["set_initial_pose"] = True
        for cm in ("local_costmap", "global_costmap"):
            params = p[cm][cm]["ros__parameters"]
            params["footprint"] = FOOTPRINT
            for layer in params.values():
                if isinstance(layer, dict) and "scan" in layer:
                    # the full name: a relative "scan" would become /robotN/local_costmap/scan
                    layer["scan"]["topic"] = f"/{ns}/scan"
        if arg("edge_mode") == "true":                       # robots that follow given edges (part 4)
            ctrl = p["controller_server"]["ros__parameters"]
            ctrl["general_goal_checker"]["xy_goal_tolerance"] = 0.05
            ctrl["progress_checker"].update(movement_time_allowance=3.0, required_movement_radius=0.1)
            # narrow aisles: look less far ahead for a collision, turn on the spot before driving, a finer costmap
            ctrl["FollowPath"].update(max_allowed_time_to_collision_up_to_carrot=0.7, rotate_to_heading_min_angle=0.15)
            p["local_costmap"]["local_costmap"]["ros__parameters"]["resolution"] = 0.025
        # the parameter file needs the namespace as its root key: the nodes are /robotN/amcl, ...
        acts.append(TimerAction(period=8.0 + 2.0 * i, actions=[IncludeLaunchDescription(
            AnyLaunchDescriptionSource(os.path.join(navp, "launch", "gz_bringup_launch.xml")),
            launch_arguments={"namespace": ns, "params_file": write(f"nav2_{ns}.yaml", {ns: p}),
                              "map": os.path.join(here, "maps", "pink_factory.yaml"),
                              # Every Nav2 node is its own process and none starts by itself: with three
                              # robots a service response sometimes got lost at startup and one Nav2 never
                              # became active. scripts/nav_up.py starts them one after the other instead.
                              "use_composition": "False", "autostart": "False"}.items())]))
    if nav:      # starts the Nav2 of every robot, one after the other, and tries again if needed
        acts.append(Node(package="pink_factory", executable="nav_up", output="screen",
                         arguments=[f"robot{i + 1}" for i in range(n)],
                         parameters=[{"use_sim_time": False}]))
    return acts


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("n", default_value="1", description="number of robots, 1 to 3"),
        DeclareLaunchArgument("gui", default_value="true", description="open the Gazebo window"),
        DeclareLaunchArgument("nav", default_value="true", description="start Nav2 for each robot"),
        DeclareLaunchArgument("starts", default_value="", description="stop names where the robots start"),
        DeclareLaunchArgument("edge_mode", default_value="false", description="settings for following edges"),
        DeclareLaunchArgument("world", default_value="", description="another world file"),
        OpaqueFunction(function=setup),
    ])
