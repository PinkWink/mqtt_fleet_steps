#!/usr/bin/env python3
"""Pink Factory helper: runs the belts, keeps parcels moving on them, and loads and
unloads the cargo bin of a robot. The launch file starts it (ros2 run pink_factory factory_io).

Loading is an imitation: no gripper and no lift. A parcel is moved with the Gazebo service /world/pink_factory/set_pose
- load:   the parcel waiting at the end of the receiving belt jumps into the bin of the robot
- unload: the parcel in the bin jumps onto the start of the shipping belt, rides to the wall and goes back to the store

ROS side (std_msgs/String, data = robot name, e.g. "robot1"):
    /factory/load     /factory/unload      commands
    /factory/cargo                         JSON: where every parcel is, once per second
"""
import json
import math
import os
import threading
import time

import rclpy
import yaml
from gz.msgs10.boolean_pb2 import Boolean
from gz.msgs10.double_pb2 import Double
from gz.msgs10.pose_pb2 import Pose
from gz.msgs10.pose_v_pb2 import Pose_V
from gz.transport13 import Node as GzNode
from rclpy.node import Node
from std_msgs.msg import String

WORLD = "pink_factory"
BIN_X = -0.129            # center of the bin in the robot frame (base_footprint)
BIN_Z = 0.039             # top of the bin floor above the ground


class FactoryIO(Node):
    def __init__(self, layout):
        super().__init__("factory_io")
        self.cfg = yaml.safe_load(open(layout))
        self.half = self.cfg["parcel_size"] / 2
        self.pose, self.lock = {}, threading.Lock()
        self.where = {p: "store" for p in self.cfg["parcels"]}          # store | conveyor_in | conveyor_out | conveyor_sort | robotN
        self.moved = {}
        self.gz = GzNode()
        self.gz.subscribe(Pose_V, f"/world/{WORLD}/dynamic_pose/info", self.on_poses)
        self.belt_pub = {n: self.gz.advertise(b["cmd_topic"], Double) for n, b in self.cfg["belts"].items()}
        self.create_subscription(String, "/factory/load", lambda m: self.load(m.data), 10)
        self.create_subscription(String, "/factory/unload", lambda m: self.unload(m.data), 10)
        self.state_pub = self.create_publisher(String, "/factory/cargo", 10)
        self.create_timer(0.2, self.tick)
        self.create_timer(1.0, self.slow)

    def on_poses(self, msg):
        with self.lock:
            for p in msg.pose:
                q = p.orientation
                yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
                self.pose[p.name] = (p.position.x, p.position.y, p.position.z, yaw)

    def put(self, parcel, x, y, z, yaw=0.0, where=None):
        req = Pose()
        req.name = parcel
        req.position.x, req.position.y, req.position.z = x, y, z
        req.orientation.z, req.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
        ok, rep = self.gz.request(f"/world/{WORLD}/set_pose", req, Pose, Boolean, 1000)
        if ok and where:
            self.where[parcel] = where
            self.moved[parcel] = time.monotonic()
        return ok

    def on_belt_start(self, parcel, belt):
        b = self.cfg["belts"][belt]
        d = 1 if b["end_x"] > b["start_x"] else -1
        return self.put(parcel, b["start_x"] + d * 0.06, b["y"], b["top_z"] + self.half + 0.005, where=belt)

    def to_store(self, parcel):
        k = self.cfg["parcels"].index(parcel)
        sx, sy = self.cfg["parcel_store"]
        return self.put(parcel, sx, sy + (k - len(self.cfg["parcels"]) / 2) * 0.15, self.half + 0.005, where="store")

    def tick(self):
        with self.lock:
            pose = dict(self.pose)
        now = time.monotonic()
        on = lambda w: [p for p, v in self.where.items() if v == w]
        settled = lambda p: now - self.moved.get(p, 0) > 1.0
        for belt in ("conveyor_sort", "conveyor_out"):                 # at the end of the belt: back to the start / to the store
            b = self.cfg["belts"][belt]
            for p in on(belt):
                if p in pose and settled(p) and abs(pose[p][0] - b["end_x"]) < 0.10:
                    self.on_belt_start(p, belt) if belt == "conveyor_sort" else self.to_store(p)
        for belt, want in (("conveyor_in", 2), ("conveyor_sort", 2)):   # keep the belts stocked from the store
            b = self.cfg["belts"][belt]
            near_start = [p for p in on(belt) if p in pose and abs(pose[p][0] - b["start_x"]) < 0.22]
            if len(on(belt)) < want and not near_start and on("store") and all(settled(p) for p in on(belt)):
                self.on_belt_start(on("store")[0], belt)

    def slow(self):
        for n, pub in self.belt_pub.items():
            m = Double()
            m.data = self.cfg["belt_speed"]
            pub.publish(m)
        self.state_pub.publish(String(data=json.dumps(self.where)))

    def load(self, robot):
        with self.lock:
            pose = dict(self.pose)
        b = self.cfg["belts"]["conveyor_in"]
        waiting = sorted((abs(pose[p][0] - b["end_x"]), p) for p, w in self.where.items() if w == "conveyor_in" and p in pose)
        if robot not in pose or not waiting or robot in self.where.values():
            self.get_logger().warn(f"load {robot}: not possible (robot known: {robot in pose}, parcels waiting: {len(waiting)})")
            return False
        x, y, _, yaw = pose[robot]
        ok = self.put(waiting[0][1], x + BIN_X * math.cos(yaw), y + BIN_X * math.sin(yaw), BIN_Z + self.half + 0.01, yaw, where=robot)
        self.get_logger().info(f"load {robot}: {waiting[0][1]} {'ok' if ok else 'failed'}")
        return ok

    def unload(self, robot):
        mine = [p for p, w in self.where.items() if w == robot]
        if not mine:
            self.get_logger().warn(f"unload {robot}: its bin is empty")
            return False
        ok = self.on_belt_start(mine[0], "conveyor_out")
        self.get_logger().info(f"unload {robot}: {mine[0]} {'ok' if ok else 'failed'}")
        return ok


def main():
    rclpy.init()
    from ament_index_python.packages import get_package_share_directory
    node = FactoryIO(os.path.join(get_package_share_directory("pink_factory"), "config", "nodes.yaml"))
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
