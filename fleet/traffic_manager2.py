#!/usr/bin/env python3
"""The traffic manager, second step: every node is guarded - and robots get stuck.

    python3 fleet/traffic_manager2.py nodes   every node is a zone of its own
    python3 fleet/traffic_manager2.py         the same, and each narrow aisle is a zone

The manager of episode 15 guarded one zone and took it as soon as an order came. Here
every node is a zone, and a robot gets only the next two nodes of its way: it holds
little, and only for a short time. That is enough where robots can wait for each other.
In a narrow aisle it is not: two robots that come from both ends each hold what
the other one needs. Nobody can move, and nobody will: a deadlock. The manager finds
it by following who waits for whom. The cure used here: a place where robots cannot
pass each other is taken as a whole, or not entered at all.
"""
import json
import sys

from traffic_manager import TrafficManager
from who import topic

AHEAD = 2                # a robot holds its node and this many nodes in front of it
AISLES = {f"aisle_{k}": [f"aisle_{k}_west", f"shelf_{k}_west", f"aisle_{k}_cross",
                         f"shelf_{k}_east", f"aisle_{k}_east"] for k in "abc"}


class TrafficManager2(TrafficManager):
    def __init__(self, zones):
        super().__init__(zones)
        self.told = None                              # the deadlock we reported last

    def zone(self, node):
        """The aisle a node belongs to; every other node is a zone of its own."""
        return self.zone_of.get(node, node)

    def leave(self, name, needed):
        """Give back what is behind the robot - also when it comes back there later."""
        trip = self.trips.get(name)
        if trip and needed:
            mine = trip["route"][trip["at"]:trip["released"] + 1]
            needed = {self.zone(n) for n in mine}
        for zone in [z for z, who in self.held.items() if who == name]:
            if zone not in needed:
                del self.held[zone]
                if zone in AISLES:
                    self.say(f"{name} has left zone {zone}")

    def release(self, name, trip):
        """Release at most AHEAD nodes in front of the robot, each only if free."""
        route, upto, waits = trip["route"], trip["released"], None
        while upto + 1 < len(route) and upto < trip["at"] + AHEAD and not waits:
            zone = self.zone(route[upto + 1])
            if self.held.setdefault(zone, name) != name:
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
        if waits and waits != trip["waits"]:
            self.say(f"{name} waits at {route[upto]}: {self.held[waits]} holds {waits}")
        trip["released"], trip["waits"] = upto, waits

    def step(self):
        super().step()
        self.look_for_deadlock()

    def run(self):
        self.say(f"every node is for one robot at a time, {AHEAD} nodes ahead")
        super().run()

    def look_for_deadlock(self):
        """Follow who waits for whom. Back at the start: these robots wait forever."""
        for start in self.trips:
            chain = [start]
            while True:
                waits = self.trips.get(chain[-1], {}).get("waits")
                holder = self.held.get(waits)
                if holder is None or holder == chain[-1]:
                    break                             # the last one is not waiting
                if holder in chain:
                    ring = chain[chain.index(holder):]
                    if set(ring) != self.told:
                        self.told = set(ring)
                        self.say("DEADLOCK: " + " waits for ".join(ring + [holder]))
                    return
                chain.append(holder)
        self.told = None


if __name__ == "__main__":
    TrafficManager2({} if sys.argv[1:2] == ["nodes"] else AISLES).run()
