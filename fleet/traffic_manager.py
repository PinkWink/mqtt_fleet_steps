#!/usr/bin/env python3
"""The traffic manager, first step: it gives every order its way, and guards one zone.

    python3 fleet/traffic_manager.py          one zone: the narrow aisle b
    python3 fleet/traffic_manager.py free     no zone: every node is released at once

An order that names only stops (from the task manager, or from send_order.py) is not
enough for a robot that follows edges. The traffic manager hears it on the same topic,
finds the way through the graph and sends the order again as an update: every node
and edge of the way, each with "released" true or false. A robot drives only over
released nodes. A zone is a set of nodes for one robot at a time: its nodes are
released only to the robot that holds the zone. No ROS 2 here, only MQTT.
"""
import heapq
import json
import math
import os
import sys
import time

import yaml

from who import BROKER, HERE, PORT, Roster, topic

FACTORY = os.path.join(HERE, "..", "ros2_ws", "src", "pink_factory", "config",
                       "nodes.yaml")
ZONES = {"aisle_b": ["aisle_b_west", "shelf_b_west", "aisle_b_cross", "shelf_b_east",
                     "aisle_b_east"]}


class TrafficManager(Roster):
    def __init__(self, zones):
        super().__init__(client_id="traffic_manager")
        factory = yaml.safe_load(open(FACTORY))
        self.nodes = {n: (p["x"], p["y"]) for n, p in factory["nodes"].items()}
        self.next = {n: [] for n in self.nodes}       # node -> [(neighbor, meters)]
        for e in factory["edges"]:
            meters = math.dist(self.nodes[e["from"]], self.nodes[e["to"]])
            self.next[e["from"]].append((e["to"], meters))
            self.next[e["to"]].append((e["from"], meters))
        self.zone_of = {n: zone for zone, nodes in zones.items() for n in nodes}
        self.held = {}                   # zone -> the robot that holds it
        self.fresh = []                  # (robot, order) that still need a way
        self.trips = {}                  # robot -> its order, and how far it is

    # ---- MQTT side
    def on_connect(self, client, userdata, flags, rc):
        super().on_connect(client, userdata, flags, rc)
        client.subscribe(topic("+", "order"), qos=1)

    def on_message(self, client, userdata, msg):
        if not msg.topic.endswith("/order"):
            return super().on_message(client, userdata, msg)
        order = json.loads(msg.payload)
        if not order.get("edges"):                    # only stops: it needs a way
            self.fresh.append((msg.topic.split("/")[1], order))

    # ---- the way
    def way(self, start, goal):
        """Dijkstra, as in episode 14; this time it remembers where it came from."""
        best, before = {start: 0.0}, {}
        todo = [(0.0, start)]
        while todo:
            so_far, node = heapq.heappop(todo)
            if node == goal:
                break
            for neighbor, meters in self.next[node]:
                if so_far + meters < best.get(neighbor, math.inf):
                    best[neighbor], before[neighbor] = so_far + meters, node
                    heapq.heappush(todo, (best[neighbor], neighbor))
        nodes = [goal]
        while nodes[0] != start:
            nodes.insert(0, before[nodes[0]])
        return nodes

    def plan(self, name, order):
        """From where the robot is, through every stop of the order: nodes and edges."""
        state = self.robots[name]["state"]
        here = (state["x"], state["y"])
        route = [min(self.nodes, key=lambda n: math.dist(here, self.nodes[n]))]
        actions = {}                                  # place in the route -> actions
        for stop in order["nodes"]:
            route += self.way(route[-1], stop["nodeId"])[1:]
            actions[len(route) - 1] = stop.get("actions", [])
        nodes = [{"nodeId": n, "sequenceId": 2 * i, "released": False,
                  "actions": actions.get(i, [])} for i, n in enumerate(route)]
        edges = [{"edgeId": f"{a}--{b}", "sequenceId": 2 * i + 1, "released": False,
                  "startNodeId": a, "endNodeId": b}
                 for i, (a, b) in enumerate(zip(route, route[1:]))]
        self.trips[name] = {"order": dict(order, nodes=nodes, edges=edges),
                            "route": route, "at": 0, "released": -1, "seen": False,
                            "since": time.time(), "waits": None}
        self.say(f"{name} {order['orderId']}: {' > '.join(route)}")

    # ---- once per round
    def step(self):
        while self.fresh:
            name, order = self.fresh.pop(0)
            if name in self.robots and self.robots[name]["state"]:
                self.plan(name, order)
        for name, trip in list(self.trips.items()):
            state = self.robots[name]["state"] or {}
            route, order_id = trip["route"], trip["order"]["orderId"]
            if state.get("orderId") == order_id:
                trip["seen"] = True
            elif trip["seen"] or time.time() - trip["since"] > 10:
                self.leave(name, set())               # finished, failed or refused
                del self.trips[name]
                continue
            if state.get("lastNodeId") in route[trip["at"]:trip["released"] + 1]:
                trip["at"] = route.index(state["lastNodeId"], trip["at"])
            self.leave(name, {self.zone_of.get(n) for n in route[trip["at"]:]})
            self.release(name, trip)

    def leave(self, name, needed):
        """Give back the zones of this robot that are not in front of it any more."""
        for zone in [z for z, who in self.held.items() if who == name]:
            if zone not in needed:
                del self.held[zone]
                self.say(f"{name} has left zone {zone}")

    def release(self, name, trip):
        """Release the nodes ahead, up to the first zone that another robot holds."""
        route, upto, waits = trip["route"], trip["released"], None
        while upto + 1 < len(route) and not waits:
            zone = self.zone_of.get(route[upto + 1])
            if zone and self.held.setdefault(zone, name) != name:
                waits = zone                          # another robot holds it
            else:
                upto += 1
        if upto > trip["released"]:
            order = trip["order"]
            order["orderUpdateId"] += 1
            for node in order["nodes"][:upto + 1]:
                node["released"] = True
            for edge in order["edges"][:upto]:
                edge["released"] = True
            self.client.publish(topic(name, "order"), json.dumps(order), qos=1)
            zones = sorted(z for z, who in self.held.items() if who == name)
            self.say(f"{name} may drive to {route[upto]}"
                     + (f"   holds {', '.join(zones)}" if zones else ""))
        if waits and waits != trip["waits"]:
            self.say(f"{name} waits at {route[upto]}: {self.held[waits]} is in {waits}")
        trip["released"], trip["waits"] = upto, waits

    def say(self, text):
        print(f"{time.strftime('%H:%M:%S')}  {text}", flush=True)

    def run(self):
        self.client.connect(BROKER, PORT, keepalive=60)
        self.client.loop_start()
        zones = ", ".join(sorted(set(self.zone_of.values()))) or "none"
        self.say(f"traffic manager: zones: {zones}")
        try:
            while True:
                time.sleep(0.5)
                self.step()
        except KeyboardInterrupt:
            self.client.disconnect()
            self.client.loop_stop()


if __name__ == "__main__":
    TrafficManager({} if sys.argv[1:2] == ["free"] else ZONES).run()
