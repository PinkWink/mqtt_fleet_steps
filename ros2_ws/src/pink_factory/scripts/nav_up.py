#!/usr/bin/env python3
"""Start the Nav2 of every robot, one after the other; try again if one fails.

    ros2 run pink_factory nav_up robot1 robot2 robot3     (started by factory.launch.py)

The lifecycle managers of Nav2 are launched with autostart off. This node tells them to
start: localization, then navigation, robot by robot. Why not let them start themselves:
when the nodes of several robots start in the same moment, a service response sometimes
gets lost, and the Nav2 of one robot then never becomes active.
"""
import sys

import rclpy
import rclpy.utilities
from nav2_msgs.srv import ManageLifecycleNodes
from rclpy.node import Node
from std_srvs.srv import Trigger

PATIENCE = 30.0      # seconds to wait for one answer before asking again
STARTUP = ManageLifecycleNodes.Request.STARTUP
RESET = ManageLifecycleNodes.Request.RESET


class NavUp(Node):
    def __init__(self, robots):
        super().__init__("nav_up")
        self.todo = [(r, m) for r in robots for m in ("localization", "navigation")]
        self.manage = {k: self.create_client(ManageLifecycleNodes,
                                             self.name(k) + "/manage_nodes")
                       for k in self.todo}
        self.active = {k: self.create_client(Trigger, self.name(k) + "/is_active")
                       for k in self.todo}
        self.step, self.since, self.tries = "start", self.now(), 0
        self.create_timer(0.5, self.work)

    @staticmethod
    def name(key):
        return f"/{key[0]}/lifecycle_manager_{key[1]}"

    def now(self):
        return self.get_clock().now().nanoseconds / 1e9

    def go(self, step):
        self.step, self.since = step, self.now()

    def work(self):
        """Twice per second: one manager at a time, one question at a time."""
        if not self.todo:
            self.get_logger().info("Nav2 is active for every robot")
            raise SystemExit
        key = self.todo[0]
        if self.step == "start":                 # tell the manager to start its nodes
            if self.manage[key].service_is_ready():
                self.tries += 1
                request = ManageLifecycleNodes.Request(command=STARTUP)
                self.call(self.manage[key], request, "check")
        elif self.step == "check":               # whatever the answer: is it active?
            if self.active[key].service_is_ready():
                self.call(self.active[key], Trigger.Request(), "verdict")
        elif self.step == "reset":               # not active: back to the beginning
            request = ManageLifecycleNodes.Request(command=RESET)
            self.call(self.manage[key], request, "start")
        elif self.now() - self.since > PATIENCE:  # an answer that never came
            self.get_logger().warn(f"{self.name(key)}: no answer, asking again")
            self.go("check")

    def call(self, client, request, then):
        """Send a request; when the answer is there, go on with the step `then`."""
        self.go("waiting")
        client.call_async(request).add_done_callback(
            lambda future: self.answer(then, future.result()))

    def answer(self, then, reply):
        if self.step != "waiting":
            return                               # an answer that came after we gave up
        if then != "verdict":
            self.go(then)
        elif reply is not None and reply.success:
            self.get_logger().info(f"{self.name(self.todo[0])} is active")
            self.todo.pop(0)
            self.tries = 0
            self.go("start")
        else:
            self.get_logger().warn(f"{self.name(self.todo[0])} is not active "
                                   f"(try {self.tries}): starting it again")
            self.go("reset")


def main():
    rclpy.init()
    robots = rclpy.utilities.remove_ros_args(sys.argv)[1:]      # launch adds --ros-args
    node = NavUp(robots or ["robot1"])
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, SystemExit):
        pass


if __name__ == "__main__":
    main()
