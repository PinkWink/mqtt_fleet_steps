#!/usr/bin/env python3
"""The traffic manager, third step: a way is reserved as a whole, or not at all.

    python3 fleet/traffic_manager3.py

Until now a robot learned at the last moment that it had to wait. Here the manager
looks ahead. From one stop of an order to the next it finds a way over nodes that
nobody else has reserved, reserves every node of it at once, and only then lets the
robot go. If the free way is much longer than the shortest one, or there is none, the
robot waits where it stands and holds nothing but that node. A robot without an order
counts too: the node it stands on is taken. No zones written by hand.
"""
import json
import math
import time

from traffic_manager import TrafficManager
from traffic_manager2 import TrafficManager2
from who import topic

LONGER = 1.3             # a way around may be this much longer than the shortest way


class TrafficManager3(TrafficManager2):
    def __init__(self):
        super().__init__({})                          # no zones: every node by itself

    # ---- the way, leg by leg
    def plan(self, name, order):
        """An order starts with the node the robot stands on; the legs come later."""
        state = self.robots[name]["state"]
        here = (state["x"], state["y"])
        start = min(self.nodes, key=lambda n: math.dist(here, self.nodes[n]))
        self.trips[name] = {"order": dict(order), "route": [start], "actions": {},
                            "stops": list(order["nodes"]), "at": 0, "released": -1,
                            "seen": False, "since": time.time(), "waits": None}
        self.held[start] = name

    def free_way(self, start, goal, blocked):
        """The shortest way that touches no blocked node, or None."""
        everything = self.next
        self.next = {n: [(m, d) for m, d in near if m not in blocked]
                     for n, near in everything.items()}
        try:
            return self.way(start, goal)              # Dijkstra of episode 15
        except KeyError:
            return None                               # the goal cannot be reached
        finally:
            self.next = everything

    def meters(self, way):
        pairs = zip(way, way[1:])
        return sum(math.dist(self.nodes[a], self.nodes[b]) for a, b in pairs)

    def parked(self, name):
        """The nodes where robots without an order stand."""
        nodes = set()
        for other, robot in self.robots.items():
            if other != name and other not in self.trips and robot["state"]:
                here = (robot["state"]["x"], robot["state"]["y"])
                nodes.add(min(self.nodes, key=lambda n: math.dist(here, self.nodes[n])))
        return nodes

    # ---- once per round, for every robot with an order
    def release(self, name, trip):
        """At the end of what is reserved: reserve the whole way to the next stop."""
        route = trip["route"]
        if not trip["stops"] or trip["at"] < len(route) - 1:
            return                                    # still driving, or nothing left
        stop = trip["stops"][0]
        taken = {n for n, who in self.held.items() if who != name} | self.parked(name)
        shortest = self.way(route[-1], stop["nodeId"])
        way = self.free_way(route[-1], stop["nodeId"], taken)
        if way is None or self.meters(way) > LONGER * self.meters(shortest):
            first = next(n for n in shortest if n in taken)
            if trip["waits"] != first:
                who = self.held.get(first, "a parked robot")
                self.say(f"{name} waits at {route[-1]}: {first} is taken by {who}")
            trip["waits"] = first
            return
        for node in way:
            self.held[node] = name                    # the whole way, at once
        trip["stops"].pop(0)
        route += way[1:]
        trip["actions"].setdefault(len(route) - 1, []).extend(stop.get("actions", []))
        trip["released"], trip["waits"] = len(route) - 1, None
        self.send(name, trip)
        longer = self.meters(way) > self.meters(shortest) + 0.01
        around = "   (a way around)" if longer else ""
        self.say(f"{name} reserves {' > '.join(way)}{around}")

    def send(self, name, trip):
        """The order so far: the reserved way, released; then the stops still to come."""
        route, order = trip["route"], trip["order"]
        nodes = [{"nodeId": n, "sequenceId": 2 * i, "released": True,
                  "actions": trip["actions"].get(i, [])} for i, n in enumerate(route)]
        nodes += [{"nodeId": s["nodeId"], "sequenceId": 2 * (len(route) + i),
                   "released": False, "actions": s.get("actions", [])}
                  for i, s in enumerate(trip["stops"])]
        edges = [{"edgeId": f"{a}--{b}", "sequenceId": 2 * i + 1, "released": True,
                  "startNodeId": a, "endNodeId": b}
                 for i, (a, b) in enumerate(zip(route, route[1:]))]
        order.update(orderUpdateId=order["orderUpdateId"] + 1, nodes=nodes, edges=edges)
        self.client.publish(topic(name, "order"), json.dumps(order), qos=1)

    def run(self):
        self.say("every node is for one robot at a time; a way is reserved as a whole")
        TrafficManager.run(self)


if __name__ == "__main__":
    TrafficManager3().run()
