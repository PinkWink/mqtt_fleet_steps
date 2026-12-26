"""The bridge node of one robot, fourth step: it drives along the edges it is given.

    ros2 run fleet_bridge edge_bridge --ros-args -r __ns:=/robot1

Until now the robot got a stop and Nav2 found a way. Now the fleet control gives the
way: the order names every node of it, and the robot drives from node to node in
straight lines. It goes only as far as the nodes are released:

    fleet/robot1/order   {"orderId": "T1", "orderUpdateId": 2, "nodes":
                          [{"nodeId": "aisle_b_west", "sequenceId": 0, "released": true,
                            "actions": []}, ...], "edges": [...]}

An order with the same orderId and a higher orderUpdateId is an update: it releases
more nodes. No planner of Nav2 is used: the path goes to its controller (FollowPath).
When the controller gives up - another robot stands ahead - the robot waits and tries
again. It never drives around. In the shape of VDA 5050, a small part of it.
"""
import math
import sys

import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_msgs.action import FollowPath
from nav_msgs.msg import Path
from rclpy.action import ActionClient
from rclpy.executors import ExternalShutdownException

from .order_bridge import OrderBridge

NEAR = 0.13              # meters: this close to a node counts as there
AGAIN = 1.0              # seconds to wait before a path is sent again
STEP = 0.05              # meters between two points of a path


class EdgeBridge(OrderBridge):
    def __init__(self):
        self.again_at = 0.0              # not before this time: the next try
        super().__init__()               # order_bridge.py: orders, actions, state
        self.follow = ActionClient(self, FollowPath, "follow_path")

    def now(self):
        return self.get_clock().now().nanoseconds / 1e9

    def where(self, node_id):
        stop = self.stops[node_id]
        return float(stop["x"]), float(stop["y"])

    def near(self, node_id):
        x, y = self.where(node_id)
        return math.hypot(self.pose[0] - x, self.pose[1] - y) < NEAR

    # ---- orders and their updates
    def accept(self, order):
        """A new order as in episode 13; an update only replaces what is still to do."""
        mine = self.order and order.get("orderId") == self.order["orderId"]
        if not mine:
            return super().accept(order)
        if order["orderUpdateId"] > self.order["orderUpdateId"] and self.left:
            first = self.left[0]["sequenceId"]
            self.order = order
            self.left = [n for n in order["nodes"] if n["sequenceId"] >= first]

    def next_step(self):
        """Nothing without a release. At a node: its actions. Else: drive on."""
        if not self.left:
            return super().next_step()               # the order is finished
        node = self.left[0]
        if not node.get("released") or self.pose is None:
            return                                   # wait for the traffic manager
        if self.near(node["nodeId"]):
            self.last_node = node["nodeId"]          # we stand on it already
        if self.last_node == node["nodeId"]:
            return super().next_step()               # actions, then drop the node
        if self.now() >= self.again_at and self.follow.server_is_ready():
            self.drive()

    # ---- driving
    def ahead(self):
        """The released nodes in front of us that lie on one straight line."""
        line = [self.left[0]]
        first = self.heading(self.pose[:2], self.where(line[0]["nodeId"]))
        for node in self.left[1:]:
            turn = self.heading(self.where(line[-1]["nodeId"]),
                                self.where(node["nodeId"])) - first
            straight = abs(math.atan2(math.sin(turn), math.cos(turn))) < 0.1
            if not node.get("released") or line[-1].get("actions") or not straight:
                break
            line.append(node)
        return line

    @staticmethod
    def heading(a, b):
        return math.atan2(b[1] - a[1], b[0] - a[0])

    def drive(self):
        """One straight path on the edges, from beside the robot to the last node."""
        target = self.ahead()[-1]["nodeId"]
        (x0, y0), (x1, y1) = self.beside(target), self.where(target)
        yaw = self.heading((x0, y0), (x1, y1))
        count = max(2, int(math.hypot(x1 - x0, y1 - y0) / STEP))
        path = Path()
        path.header.frame_id = "map"             # no time stamp: "the newest transform"
        for k in range(count + 1):
            p = PoseStamped()
            p.header = path.header
            p.pose.position.x = x0 + (x1 - x0) * k / count
            p.pose.position.y = y0 + (y1 - y0) * k / count
            p.pose.orientation.z = math.sin(yaw / 2)
            p.pose.orientation.w = math.cos(yaw / 2)
            path.poses.append(p)
        goal = FollowPath.Goal()
        goal.path = path
        goal.controller_id = "FollowPath"
        goal.goal_checker_id = "general_goal_checker"
        self.cmd, self.goal = {"goal": target, "order": True, "edge": True}, target
        self.follow.send_goal_async(goal).add_done_callback(self.on_accepted)

    def work(self):
        """As before; and while driving: which nodes are behind us already."""
        super().work()
        if self.cmd and self.cmd.get("edge") and self.pose and len(self.left) > 1:
            node = self.left[0]["nodeId"]
            if self.near(node) and node != self.cmd["goal"]:
                self.last_node = node                # the traffic manager reads this
                self.left.pop(0)

    def finish(self, ok, **more):
        """The controller is done. Not at the node: wait and try again, do not fail."""
        if not self.cmd.get("edge"):
            return super().finish(ok, **more)        # a command, or a goal of Nav2
        target = self.cmd["goal"]
        self.cmd, self.goal = None, None
        if ok or self.near(target):
            self.last_node = target
            while self.left and self.left[0]["nodeId"] != target:
                self.left.pop(0)                     # nodes on the way, all behind us
        else:
            self.again_at = self.now() + AGAIN       # somebody is in the way: wait

    def beside(self, target):
        """Where a path starts: the point next to the robot on the line of the edges,
        from the node behind us to the target. A robot never stands exactly on that
        line; a path that starts on it brings the robot back to the middle of the
        aisle. Far from the line (no node behind us yet): where the robot is."""
        if not self.last_node or self.last_node == target:
            return self.pose[:2]
        (ax, ay), (bx, by) = self.where(self.last_node), self.where(target)
        length = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / length, (by - ay) / length
        along = (self.pose[0] - ax) * ux + (self.pose[1] - ay) * uy
        beside = abs((self.pose[0] - ax) * uy - (self.pose[1] - ay) * ux)
        if beside > 0.3:
            return self.pose[:2]
        along = max(0.0, min(length - STEP, along))
        return ax + ux * along, ay + uy * along


def main():
    rclpy.init(args=[*sys.argv, "--ros-args", "-r", "__node:=edge_bridge"])
    node = EdgeBridge()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.goodbye()


if __name__ == "__main__":
    main()
