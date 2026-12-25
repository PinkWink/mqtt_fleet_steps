#!/usr/bin/env python3
"""Send one robot to a stop of the Pink Factory with Nav2 and wait until it is there.

    ros2 run pink_factory go robot1 receive

The stop names are in config/nodes.yaml (charge_1, receive, ship, shelf_b_east, ...).
"""
import math
import os
import sys

import rclpy
import yaml
from action_msgs.msg import GoalStatus
from ament_index_python.packages import get_package_share_directory
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node


def main():
    if len(sys.argv) < 3:
        sys.exit("usage: ros2 run pink_factory go <robot> <stop>")
    robot, stop = sys.argv[1], sys.argv[2]
    share = get_package_share_directory("pink_factory")
    stops = yaml.safe_load(open(os.path.join(share, "config", "nodes.yaml")))["nodes"]
    if stop not in stops:
        sys.exit(f"no stop named {stop}; the stops are: {', '.join(stops)}")
    s = stops[stop]

    rclpy.init()
    node = Node("go")
    client = ActionClient(node, NavigateToPose, f"/{robot}/navigate_to_pose")
    if not client.wait_for_server(timeout_sec=10.0):
        sys.exit(f"no action server /{robot}/navigate_to_pose: is the robot running?")
    goal = NavigateToPose.Goal()
    goal.pose.header.frame_id = "map"
    goal.pose.pose.position.x, goal.pose.pose.position.y = float(s["x"]), float(s["y"])
    goal.pose.pose.orientation.z = math.sin(s["yaw"] / 2)
    goal.pose.pose.orientation.w = math.cos(s["yaw"] / 2)
    print(f"{robot} -> {stop} (x {s['x']}, y {s['y']})", flush=True)

    last = [None]

    def feedback(msg):
        d = round(msg.feedback.distance_remaining, 1)
        if d != last[0]:
            last[0] = d
            print(f"  {d:4.1f} m to go", flush=True)

    send = client.send_goal_async(goal, feedback_callback=feedback)
    rclpy.spin_until_future_complete(node, send)
    handle = send.result()
    if not handle.accepted:
        sys.exit("the goal was rejected")
    result = handle.get_result_async()
    rclpy.spin_until_future_complete(node, result)
    ok = result.result().status == GoalStatus.STATUS_SUCCEEDED
    print("arrived" if ok else "failed", flush=True)
    rclpy.shutdown()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
