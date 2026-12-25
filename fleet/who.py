#!/usr/bin/env python3
"""Who is alive? The first program of the fleet control: a list of the robots it hears.

    python3 fleet/who.py

No ROS 2 here, only MQTT. Two signs of life per robot:
- connection   online / offline, retained, with a last will   (the broker tells)
- state        once per second                                (the robot tells)
A robot is  ok       connection online, a state within the last 3 seconds
            silent   connection online, but no state for more than 3 seconds
            offline  connection offline
"""
import json
import os
import sys
import time

import paho.mqtt.client as mqtt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "mqtt"))      # the plan in mqtt/topics.py
from topics import BROKER, PORT, QOS, parts, topic  # noqa: E402

SILENT_AFTER = 3.0          # seconds without a state before a robot counts as silent


class Roster:
    def __init__(self, client_id="who"):
        self.robots = {}    # name -> {"connection": ..., "state": {...}, "heard": time}
        self.client = mqtt.Client(client_id=client_id)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def on_connect(self, client, userdata, flags, rc):
        client.subscribe(topic("+", "connection"), qos=QOS["connection"])
        client.subscribe(topic("+", "state"), qos=QOS["state"])

    def on_message(self, client, userdata, msg):
        name, what = parts(msg.topic)
        robot = self.robots.setdefault(name, {"connection": "?", "state": None,
                                              "heard": None})
        if what == "connection":
            robot["connection"] = msg.payload.decode()
        else:
            robot["state"] = json.loads(msg.payload)
            robot["heard"] = time.time()

    def health(self, robot):
        if robot["connection"] != "online":
            return "offline"
        if robot["heard"] is None or time.time() - robot["heard"] > SILENT_AFTER:
            return "silent"
        return "ok"

    def table(self):
        lines = [f"--- {time.strftime('%H:%M:%S')}   robots: {len(self.robots)}"]
        for name in sorted(self.robots):
            robot = self.robots[name]
            heard = robot["heard"]
            age = "  -  " if heard is None else f"{time.time() - heard:4.1f}s"
            s = robot["state"] or {}
            where = f"x {s['x']:6.2f}  y {s['y']:6.2f}" if s else " " * 18
            lines.append(f"{name:7s} {self.health(robot):8s} "
                         f"connection {robot['connection']:8s} last state {age}   "
                         f"{where}  {s.get('status', '')}")
        return "\n".join(lines)

    def run(self):
        self.client.connect(BROKER, PORT, keepalive=60)
        self.client.loop_start()
        try:
            while True:
                time.sleep(1.0)
                print(self.table(), flush=True)
        except KeyboardInterrupt:
            self.client.disconnect()
            self.client.loop_stop()


if __name__ == "__main__":
    Roster().run()
