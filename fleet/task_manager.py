#!/usr/bin/env python3
"""The task manager: it turns transport tasks into orders and gives them to robots.

    python3 fleet/task_manager.py          the manager; it prints what it decides
    python3 fleet/task_manager.py add 3    three new tasks (from another terminal)

A task: take one parcel from the stop receive to the stop ship. The manager keeps a
queue, picks a robot that is alive and has nothing to do, and sends it an order: drive
to receive and pick, drive to ship and drop, drive home. Which robot: the first free
one, by name. Episode 14 chooses better. One robot at a time between receive and ship:
nobody keeps robots apart yet. No ROS 2 here, only MQTT.
"""
import json
import sys
import time

import paho.mqtt.client as mqtt

from who import BROKER, PORT, Roster, topic

NEW_TASKS = "fleet/tasks/new"            # {"count": 3}
HOME = {"robot1": "charge_1", "robot2": "charge_2", "robot3": "charge_3"}


class TaskManager(Roster):
    def __init__(self):
        super().__init__(client_id="task_manager")
        self.queue = []                  # task names, oldest first
        self.given = {}                  # robot -> the task it is carrying out
        self.count = 0

    def on_connect(self, client, userdata, flags, rc):
        super().on_connect(client, userdata, flags, rc)
        client.subscribe(NEW_TASKS, qos=1)

    def on_message(self, client, userdata, msg):
        if msg.topic == NEW_TASKS:
            for _ in range(json.loads(msg.payload).get("count", 1)):
                self.count += 1
                self.queue.append(f"T{self.count:03d}")
            self.say(f"queue: {' '.join(self.queue)}")
        else:
            super().on_message(client, userdata, msg)

    def free(self, name):
        """Alive, with a state, no order of its own, and none from us on its way."""
        robot = self.robots[name]
        state = robot["state"] or {}
        return (self.health(robot) == "ok" and state.get("orderId", "?") is None
                and name not in self.given)

    def stations_clear(self):
        """True when no robot of ours is between receive and ship. Nobody keeps the
        robots apart yet (that is episode 15), so only one of them works at a time."""
        for name, g in self.given.items():
            actions = (self.robots[name]["state"] or {}).get("actionStates", [])
            dropped = [a for a in actions if a["actionId"] == g["task"] + "-drop"
                       and a["actionStatus"] == "FINISHED"]
            if not dropped:
                return False
        return True

    def order(self, task, name):
        """One task as an order in the shape of VDA 5050: nodes with actions."""
        stops = [("receive", "pick"), ("ship", "drop"), (HOME[name], None)]
        nodes = [{"nodeId": stop, "sequenceId": 2 * i,
                  "actions": [{"actionId": f"{task}-{act}", "actionType": act}] if act
                  else []} for i, (stop, act) in enumerate(stops)]
        return {"orderId": task, "orderUpdateId": 0, "nodes": nodes, "edges": []}

    def step(self):
        """Once per second: who has finished, and who can take the next task."""
        for name, g in list(self.given.items()):
            state = self.robots[name]["state"] or {}
            failed = [e for e in state.get("errors", []) if g["task"] in e]
            if state.get("orderId") == g["task"]:
                g["seen"] = True                   # the robot has accepted the order
            elif g["seen"] or failed or time.time() - g["at"] > 10:
                if g["seen"] and not failed:
                    self.say(f"{g['task']} done ({name})")
                else:                              # refused, failed, or never accepted
                    self.say(f"{g['task']} FAILED ({name}): back into the queue")
                    self.queue.insert(0, g["task"])
                del self.given[name]
        for name in sorted(self.robots):
            if self.queue and self.free(name) and self.stations_clear():
                task = self.queue.pop(0)
                self.given[name] = {"task": task, "seen": False, "at": time.time()}
                self.client.publish(topic(name, "order"),
                                    json.dumps(self.order(task, name)), qos=1)
                self.say(f"{task} -> {name}   queue: {' '.join(self.queue) or '-'}")

    def say(self, text):
        print(f"{time.strftime('%H:%M:%S')}  {text}", flush=True)

    def run(self):
        self.client.connect(BROKER, PORT, keepalive=60)
        self.client.loop_start()
        self.say("task manager: waiting for tasks")
        try:
            while True:
                time.sleep(1.0)
                self.step()
        except KeyboardInterrupt:
            self.client.disconnect()
            self.client.loop_stop()


def add(count):
    """Publish new tasks and leave: the manager can be anywhere on the broker."""
    client = mqtt.Client()
    client.connect(BROKER, PORT)
    client.loop_start()
    client.publish(NEW_TASKS, json.dumps({"count": count}), qos=1).wait_for_publish()
    client.disconnect()
    print(f"{count} new tasks")


if __name__ == "__main__":
    if sys.argv[1:2] == ["add"]:
        add(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    else:
        TaskManager().run()
