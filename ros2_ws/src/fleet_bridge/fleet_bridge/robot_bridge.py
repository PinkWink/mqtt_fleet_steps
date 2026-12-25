"""The bridge node of one robot, both halves: its state goes out, commands come in.

    ros2 run fleet_bridge robot_bridge --ros-args -r __ns:=/robot1

    outside: MQTT                                   inside the robot: ROS 2
    fleet/robot1/cmd     {"id": 7, "goal": "receive"}   ->  Nav2 action navigate_to_pose
    fleet/robot1/result  {"id": 7, "goal": "receive", "ok": true}   <-  how it ended

Everything of state_bridge.py stays: this class adds the way in. A command names a stop
of the Pink Factory; the robot looks up where that is. One command at a time.
"""
import json
import math
import os
import queue
import sys

import rclpy
import yaml
from action_msgs.msg import GoalStatus
from ament_index_python.packages import get_package_share_directory
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.executors import ExternalShutdownException

from .state_bridge import StateBridge
from .topics import QOS, topic


class RobotBridge(StateBridge):
    def __init__(self):
        self.inbox = queue.Queue()       # commands on their way from MQTT to ROS 2
        self.cmd = None                  # the command being carried out
        nodes = os.path.join(get_package_share_directory("pink_factory"), "config",
                             "nodes.yaml")
        self.stops = yaml.safe_load(open(nodes))["nodes"]
        super().__init__()               # state_bridge.py: ROS 2 side, MQTT side
        self.nav = ActionClient(self, NavigateToPose, "navigate_to_pose")
        self.create_timer(0.2, self.work)

    # ---- MQTT side: these two run in the thread of the MQTT client
    def on_connect(self, client, userdata, flags, rc):
        client.on_message = self.on_cmd
        client.subscribe(topic(self.name, "cmd"), qos=QOS["cmd"])
        super().on_connect(client, userdata, flags, rc)

    def on_cmd(self, client, userdata, msg):
        """Only hand the message over: ROS 2 is used in its own thread."""
        self.inbox.put(msg.payload)

    # ---- ROS 2 side: the timer and the action callbacks run in the ROS 2 thread
    def work(self):
        """Five times per second: look into the inbox."""
        while not self.inbox.empty():
            try:
                cmd = json.loads(self.inbox.get())
            except ValueError:
                self.get_logger().warn("a command that is not JSON: ignored")
                continue
            self.get_logger().info(f"cmd {cmd}")
            if cmd.get("goal") not in self.stops:
                self.report(cmd, ok=False, error="unknown goal")
            elif self.cmd:
                self.report(cmd, ok=False, error="busy")
            elif not self.nav.server_is_ready():
                self.report(cmd, ok=False, error="Nav2 is not ready")
            else:
                self.start(cmd)

    def start(self, cmd):
        """Ask Nav2 to drive to the stop the command names."""
        stop = self.stops[cmd["goal"]]
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = "map"
        goal.pose.pose.position.x = float(stop["x"])
        goal.pose.pose.position.y = float(stop["y"])
        goal.pose.pose.orientation.z = math.sin(stop["yaw"] / 2)
        goal.pose.pose.orientation.w = math.cos(stop["yaw"] / 2)
        self.cmd, self.goal = cmd, cmd["goal"]       # goal: shown in the state
        self.nav.send_goal_async(goal).add_done_callback(self.on_accepted)

    def on_accepted(self, future):
        handle = future.result()
        if not handle.accepted:
            self.finish(ok=False, error="Nav2 did not accept the goal")
            return
        handle.get_result_async().add_done_callback(self.on_done)

    def on_done(self, future):
        if future.result().status == GoalStatus.STATUS_SUCCEEDED:
            self.finish(ok=True)
        else:
            self.finish(ok=False, error="Nav2 gave up")

    def finish(self, ok, **more):
        cmd, self.cmd, self.goal = self.cmd, None, None
        self.report(cmd, ok, **more)

    def report(self, cmd, ok, **more):
        result = {"id": cmd.get("id"), "goal": cmd.get("goal"), "ok": ok, **more}
        self.mqtt.publish(topic(self.name, "result"), json.dumps(result),
                          qos=QOS["result"])
        self.get_logger().info(f"result {result}")


def main():
    # the node is created by the class of episode 7: give it its own name here
    rclpy.init(args=[*sys.argv, "--ros-args", "-r", "__node:=robot_bridge"])
    node = RobotBridge()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.goodbye()


if __name__ == "__main__":
    main()
