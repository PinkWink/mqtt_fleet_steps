"""The bridge node of one robot, third step: it carries out an order.

    ros2 run fleet_bridge order_bridge --ros-args -r __ns:=/robot1

An order is a list of stops with actions, in the shape of a VDA 5050 order (a small part
of it: this is not a certified implementation):

    fleet/robot1/order   {"orderId": "T1", "orderUpdateId": 0, "edges": [], "nodes":
                          [{"nodeId": "receive", "sequenceId": 0, "actions":
                            [{"actionId": "T1-pick", "actionType": "pick"}]}, ...]}

The robot drives to each node with one Nav2 goal and carries out the actions there. No
result message: the state tells how far the order is (orderId, lastNodeId, nodeStates,
actionStates, load). Loading is an imitation: the factory moves a parcel into the bin.
"""
import json
import queue
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from std_msgs.msg import String

from .robot_bridge import RobotBridge
from .topics import QOS, topic

ACTION_TIME = 8.0        # seconds an action may take before it counts as failed
FACTORY = {"pick": "/factory/load", "drop": "/factory/unload"}


class OrderBridge(RobotBridge):
    def __init__(self):
        self.orders = queue.Queue()      # orders on their way from MQTT to ROS 2
        self.order = None                # the order being carried out
        self.left = []                   # its nodes that are still to do
        self.actions = []                # states of all its actions, for the state
        self.running = None              # (action state, start time) of the action now
        self.last_node = None
        self.load = None                 # the parcel in the bin
        self.errors = []
        super().__init__()               # robot_bridge.py: state, cmd, Nav2
        self.factory = {kind: self.create_publisher(String, name, 10)
                        for kind, name in FACTORY.items()}
        self.create_subscription(String, "/factory/cargo", self.on_cargo, 10)

    # ---- MQTT side
    def on_connect(self, client, userdata, flags, rc):
        order = topic(self.name, "order")
        client.message_callback_add(order, self.on_order)
        client.subscribe(order, qos=QOS["order"])
        super().on_connect(client, userdata, flags, rc)

    def on_order(self, client, userdata, msg):
        self.orders.put(msg.payload)     # as with commands: only hand it over

    # ---- ROS 2 side
    def on_cargo(self, msg):
        """The factory says where every parcel is; ours is the one in our bin."""
        mine = [p for p, where in json.loads(msg.data).items() if where == self.name]
        self.load = mine[0] if mine else None

    def work(self):
        """Five times per second: commands (robot_bridge.py), new orders, the action."""
        if self.order and not self.cmd:  # between two drives: still busy for commands
            while not self.inbox.empty():
                self.report(json.loads(self.inbox.get()), ok=False, error="busy")
        super().work()
        while not self.orders.empty():
            self.accept(json.loads(self.orders.get()))
        if self.running:
            self.watch_action()
        elif self.order and not self.cmd:
            self.next_step()

    def accept(self, order):
        if self.order or self.cmd:
            self.errors = [f"order {order.get('orderId')} refused: busy"]
            return
        unknown = [n["nodeId"] for n in order["nodes"] if n["nodeId"] not in self.stops]
        if unknown:
            self.errors = [f"order {order.get('orderId')} refused: "
                           f"unknown node {unknown[0]}"]
            return
        self.order, self.left, self.errors = order, list(order["nodes"]), []
        self.actions = [dict(a, actionStatus="WAITING")
                        for n in order["nodes"] for a in n.get("actions", [])]
        self.get_logger().info(f"order {order['orderId']}: "
                               f"{' -> '.join(n['nodeId'] for n in self.left)}")

    def next_step(self):
        """Drive to the next node; there, start its next action; then drop the node."""
        if not self.left:
            self.get_logger().info(f"order {self.order['orderId']} finished")
            self.order = None
            return
        node = self.left[0]
        if self.last_node != node["nodeId"]:
            self.start({"goal": node["nodeId"], "order": True})   # one Nav2 goal
            return
        here = [a["actionId"] for a in node.get("actions", [])]
        waiting = [a for a in self.actions
                   if a["actionStatus"] == "WAITING" and a["actionId"] in here]
        if waiting:
            self.start_action(waiting[0])
        else:
            self.left.pop(0)

    def finish(self, ok, **more):
        """Nav2 is done. A command gets its result; an order goes on."""
        goal, by_order = self.cmd["goal"], self.cmd.get("order")
        if ok:
            self.last_node = goal
        if not by_order:
            return super().finish(ok, **more)
        self.cmd, self.goal = None, None
        if not ok:
            self.fail(f"could not reach {goal}")

    def start_action(self, action):
        action["actionStatus"] = "RUNNING"
        self.running = (action, self.get_clock().now().nanoseconds / 1e9)
        self.factory[action["actionType"]].publish(String(data=self.name))

    def watch_action(self):
        """pick is done when a parcel is in the bin, drop when the bin is empty."""
        action, since = self.running
        done = (self.load is not None) == (action["actionType"] == "pick")
        if done:
            action["actionStatus"], self.running = "FINISHED", None
        elif self.get_clock().now().nanoseconds / 1e9 - since > ACTION_TIME:
            action["actionStatus"], self.running = "FAILED", None
            self.fail(f"{action['actionType']} failed")

    def fail(self, why):
        self.errors = [f"order {self.order['orderId']}: {why}"]
        self.get_logger().warn(self.errors[0])
        self.order, self.left = None, []

    def publish_state(self):
        """The state of episode 7, plus the progress of the order."""
        self.battery = max(0.0, self.battery - (0.05 if self.moving else 0.01))
        if self.pose is None:
            return
        x, y, yaw = self.pose
        state = {"x": round(x, 2), "y": round(y, 2), "yaw": round(yaw, 2),
                 "battery": round(self.battery), "goal": self.goal,
                 "status": "moving" if self.moving else "idle",
                 "orderId": self.order["orderId"] if self.order else None,
                 "lastNodeId": self.last_node,
                 "nodeStates": [n["nodeId"] for n in self.left],
                 "actionStates": self.actions, "load": self.load,
                 "errors": self.errors}
        self.mqtt.publish(topic(self.name, "state"), json.dumps(state),
                          qos=QOS["state"])


def main():
    rclpy.init(args=[*sys.argv, "--ros-args", "-r", "__node:=order_bridge"])
    node = OrderBridge()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.goodbye()


if __name__ == "__main__":
    main()
