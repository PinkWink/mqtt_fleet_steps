#!/usr/bin/env python3
"""Send one command to a robot and wait for its result.

    python3 mqtt/send_cmd.py robot1 receive
"""
import json
import sys
import threading
import time

import paho.mqtt.client as mqtt

from topics import BROKER, PORT, QOS, topic


def main():
    robot, goal = sys.argv[1], sys.argv[2]
    cmd = {"id": int(time.time()) % 100000, "goal": goal}
    done = threading.Event()

    def on_connect(client, userdata, flags, rc):
        client.subscribe(topic(robot, "result"), qos=QOS["result"])      # listen first, then send

    def on_subscribe(client, userdata, mid, granted_qos):
        client.publish(topic(robot, "cmd"), json.dumps(cmd), qos=QOS["cmd"])
        print(f"sent to {robot}: {cmd}", flush=True)

    def on_message(client, userdata, msg):
        result = json.loads(msg.payload)
        if result.get("id") == cmd["id"]:                                 # the answer to our command, not to another one
            print(f"result: {result}", flush=True)
            done.set()

    client = mqtt.Client()
    client.on_connect, client.on_subscribe, client.on_message = on_connect, on_subscribe, on_message
    client.connect(BROKER, PORT)
    client.loop_start()
    if not done.wait(timeout=120):
        print("no result within 120 s")
    client.loop_stop()
    client.disconnect()


if __name__ == "__main__":
    main()
