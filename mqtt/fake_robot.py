#!/usr/bin/env python3
"""A robot without a robot: it speaks the MQTT side of a robot, and behind it there is only arithmetic.

    python3 mqtt/fake_robot.py robot1

- says "online" (retained) and leaves "offline" as its last will
- publishes its state once per second
- takes a command {"id": 1, "goal": "receive"}, moves in a straight line at 0.2 m/s and reports the result
No ROS 2, no simulator, no map: the position and the battery are computed. From episode 7 on a real ROS 2 robot
in Gazebo takes this place, with the same topics.
"""
import json
import math
import sys
import time

import paho.mqtt.client as mqtt

from topics import BROKER, PORT, QOS, topic

STOPS = {"charge": (-2.7, 0.0), "receive": (2.05, 1.0), "ship": (2.05, -1.0)}      # meters
SPEED = 0.2                                                                         # meters per second


class FakeRobot:
    def __init__(self, name):
        self.name = name
        self.x, self.y = STOPS["charge"]
        self.battery = 100.0
        self.cmd = None                              # the command being carried out
        self.client = mqtt.Client(client_id=name, clean_session=False)
        self.client.will_set(topic(name, "connection"), "offline", qos=QOS["connection"], retain=True)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def on_connect(self, client, userdata, flags, rc):
        client.subscribe(topic(self.name, "cmd"), qos=QOS["cmd"])
        client.publish(topic(self.name, "connection"), "online", qos=QOS["connection"], retain=True)
        print(f"{self.name} is online", flush=True)

    def on_message(self, client, userdata, msg):
        cmd = json.loads(msg.payload)
        print(f"{self.name} got cmd {cmd}", flush=True)
        if cmd.get("goal") in STOPS:
            self.cmd = cmd
        else:
            self.report(cmd, ok=False, error="unknown goal")

    def report(self, cmd, ok, **more):
        result = {"id": cmd.get("id"), "goal": cmd.get("goal"), "ok": ok, **more}
        self.client.publish(topic(self.name, "result"), json.dumps(result), qos=QOS["result"])
        print(f"{self.name} result {result}", flush=True)

    def step(self, dt):
        """Move toward the goal of the command; the battery loses a little all the time, more while moving."""
        self.battery = max(0.0, self.battery - (0.05 if self.cmd else 0.01) * dt)
        if not self.cmd:
            return
        gx, gy = STOPS[self.cmd["goal"]]
        dist = math.hypot(gx - self.x, gy - self.y)
        if dist <= SPEED * dt:
            self.x, self.y = gx, gy
            done, self.cmd = self.cmd, None
            self.report(done, ok=True)
        else:
            self.x += (gx - self.x) / dist * SPEED * dt
            self.y += (gy - self.y) / dist * SPEED * dt

    def state(self):
        return {"x": round(self.x, 2), "y": round(self.y, 2), "battery": round(self.battery, 1),
                "status": "moving" if self.cmd else "idle", "goal": self.cmd["goal"] if self.cmd else None}

    def run(self):
        self.client.connect(BROKER, PORT, keepalive=10)
        self.client.loop_start()                     # the network runs in a thread of its own
        try:
            while True:
                time.sleep(1.0)
                self.step(1.0)
                self.client.publish(topic(self.name, "state"), json.dumps(self.state()), qos=QOS["state"])
        except KeyboardInterrupt:                    # a polite goodbye: no last will, so say "offline" ourselves
            self.client.publish(topic(self.name, "connection"), "offline", qos=QOS["connection"], retain=True).wait_for_publish()
            self.client.disconnect()
            self.client.loop_stop()                  # wait until the goodbye is really sent: otherwise the broker adds the last will


if __name__ == "__main__":
    FakeRobot(sys.argv[1] if len(sys.argv) > 1 else "robot1").run()
