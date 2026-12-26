"""The bridge node of one robot, fifth step: it does not forget its order.

    ros2 run fleet_bridge keep_bridge --ros-args -r __ns:=/robot1

A bridge that is started again knows nothing: the order it was carrying out is gone, and
the fleet control cannot tell that from an order that is finished. This bridge writes
down where it is in its order, once per second, in a small file. When it starts it
reads the file and goes on from there. To the fleet control it looks as if the robot
had been silent for a while.

    /tmp/fleet_bridge_robot1.json   the order, its next node, the action states, ...

Everything else is edge_bridge.py. The connection to the broker needs nothing new:
the MQTT client connects again by itself and on_connect subscribes again.
"""
import json
import os
import sys
import tempfile

import rclpy
from rclpy.executors import ExternalShutdownException

from .edge_bridge import EdgeBridge


class KeepBridge(EdgeBridge):
    def __init__(self):
        super().__init__()               # edge_bridge.py: orders, edges, actions
        self.file = os.path.join(tempfile.gettempdir(),
                                 f"fleet_bridge_{self.name}.json")
        self.kept = None                 # what is in the file now
        self.remember()

    def remember(self):
        """At the start: is there an order we were in the middle of?"""
        if not os.path.exists(self.file):
            return
        with open(self.file) as f:
            kept = json.load(f)
        self.order, self.actions = kept["order"], kept["actions"]
        self.last_node, self.errors = kept["lastNode"], kept["errors"]
        self.left = [n for n in self.order["nodes"] if n["sequenceId"] >= kept["next"]]
        for action in self.actions:      # an action that was running: watch it again
            if action["actionStatus"] == "RUNNING":
                self.running = (action, self.now())
        self.get_logger().info(f"order {self.order['orderId']} remembered: "
                               f"going on at {self.left[0]['nodeId']}")

    def publish_state(self):
        """The state as before; then write down how far the order is."""
        super().publish_state()
        if not (self.order and self.left):
            keep = None
        else:
            keep = {"order": self.order, "next": self.left[0]["sequenceId"],
                    "actions": self.actions, "lastNode": self.last_node,
                    "errors": self.errors}
        if keep == self.kept:
            return                       # nothing new: do not write
        self.kept = json.loads(json.dumps(keep))      # a copy: the order goes on
        if keep is None:
            if os.path.exists(self.file):
                os.remove(self.file)     # no order: nothing to remember
            return
        with open(self.file + ".new", "w") as f:
            json.dump(keep, f)
        os.replace(self.file + ".new", self.file)     # never a half-written file


def main():
    rclpy.init(args=[*sys.argv, "--ros-args", "-r", "__node:=keep_bridge"])
    node = KeepBridge()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.goodbye()


if __name__ == "__main__":
    main()
