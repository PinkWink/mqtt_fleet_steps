"""The bridge node of one robot, first half: the state of the robot goes out to MQTT.

    ros2 run fleet_bridge state_bridge --ros-args -r __ns:=/robot1

    inside the robot: ROS 2              outside: MQTT
    amcl_pose   where the robot is  ->   fleet/robot1/state        once per second
    odom        how fast it moves   ->   fleet/robot1/state
                                         fleet/robot1/connection   online / offline

The name of the robot is the namespace of the node. The battery is computed: Gazebo does
not simulate one. Commands come in episode 8.
"""
import json
import math

import paho.mqtt.client as mqtt
import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy

from .topics import BROKER, PORT, QOS, topic

# AMCL keeps its last pose for late subscribers: ask for it, like a retained message
LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                     reliability=ReliabilityPolicy.RELIABLE)


class StateBridge(Node):
    def __init__(self):
        super().__init__("state_bridge")
        self.name = self.get_namespace().strip("/") or "robot1"
        self.pose = None                 # (x, y, yaw) on the map; None until AMCL says
        self.moving = False
        self.battery = 100.0
        self.goal = None                 # no commands yet: episode 8

        # ROS 2 side: relative names, the namespace makes them /robot1/amcl_pose, ...
        self.create_subscription(PoseWithCovarianceStamped, "amcl_pose", self.on_pose,
                                 LATCHED)
        self.create_subscription(Odometry, "odom", self.on_odom, 10)
        self.create_timer(1.0, self.publish_state)

        # MQTT side: the same four calls as the fake robot of episode 5
        self.mqtt = mqtt.Client(client_id=self.name, clean_session=False)
        self.mqtt.will_set(topic(self.name, "connection"), "offline", qos=1,
                           retain=True)
        self.mqtt.on_connect = self.on_connect
        try:
            self.mqtt.connect(BROKER, PORT, keepalive=5)
        except OSError:
            raise SystemExit(f"no MQTT broker at {BROKER}:{PORT} - start one first")
        self.mqtt.loop_start()           # the network gets a thread; ROS 2 spins here

    def on_connect(self, client, userdata, flags, rc):
        client.publish(topic(self.name, "connection"), "online", qos=1, retain=True)
        self.get_logger().info(f"{self.name} is online at the broker {BROKER}:{PORT}")

    def on_pose(self, msg):
        p, q = msg.pose.pose.position, msg.pose.pose.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        self.pose = (p.x, p.y, yaw)

    def on_odom(self, msg):
        v = msg.twist.twist
        self.moving = abs(v.linear.x) > 0.01 or abs(v.angular.z) > 0.05

    def publish_state(self):
        """Once per second: one JSON message with everything the fleet control sees."""
        self.battery = max(0.0, self.battery - (0.05 if self.moving else 0.01))
        if self.pose is None:
            return                       # no position yet: say nothing, do not guess
        x, y, yaw = self.pose
        state = {"x": round(x, 2), "y": round(y, 2), "yaw": round(yaw, 2),
                 "battery": round(self.battery), "goal": self.goal,
                 "status": "moving" if self.moving else "idle"}
        self.mqtt.publish(topic(self.name, "state"), json.dumps(state),
                          qos=QOS["state"])

    def goodbye(self):
        """A polite end: say offline ourselves; the last will is then not needed."""
        info = self.mqtt.publish(topic(self.name, "connection"), "offline", qos=1,
                                 retain=True)
        info.wait_for_publish(timeout=2.0)
        self.mqtt.disconnect()
        self.mqtt.loop_stop()


def main():
    rclpy.init()
    node = StateBridge()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.goodbye()


if __name__ == "__main__":
    main()
