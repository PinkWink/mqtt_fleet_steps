#!/usr/bin/env python3
"""Print what the robots say: a subscriber in Python.

    python3 mqtt/listen.py                 connection, state and result of every robot
    python3 mqtt/listen.py robot2          of one robot
"""
import json
import sys

import paho.mqtt.client as mqtt

from topics import BROKER, PORT, QOS, parts, topic


def on_connect(client, userdata, flags, rc):
    """Called when the broker has answered. Subscribe here: again after a reconnect."""
    robot = userdata
    for what in ("connection", "state", "result"):
        client.subscribe(topic(robot, what), qos=QOS[what])
    print(f"connected to {BROKER}:{PORT}, listening to {topic(robot, '...')}",
          flush=True)


def on_message(client, userdata, msg):
    """Called for every message that arrives."""
    robot, what = parts(msg.topic)
    text = msg.payload.decode()
    if what == "state":
        s = json.loads(text)
        text = (f"x {s['x']:6.2f}  y {s['y']:6.2f}  "
                f"battery {s['battery']:5.1f} %  {s['status']}")
    mark = "   (retained)" if msg.retain else ""
    print(f"{robot:7s} {what:10s} {text}{mark}", flush=True)


def main():
    robot = sys.argv[1] if len(sys.argv) > 1 else "+"
    client = mqtt.Client(userdata=robot)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, PORT, keepalive=60)
    try:
        client.loop_forever()                       # handles the network until Ctrl + C
    except KeyboardInterrupt:
        client.disconnect()


if __name__ == "__main__":
    main()
