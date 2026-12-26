#!/usr/bin/env python3
"""The traffic manager, last step: it prefers the wide lanes.

    python3 fleet/traffic_manager4.py

Everything is the traffic manager of episode 17. One thing is new: when it looks for a
way, an edge in a narrow aisle counts as twice as long as it is. So a way through an
aisle is taken only when the way around it is much longer, or taken by another robot.

Why: in the narrow aisles (0.45 m) the position a robot believes can be several
centimeters off, and a robot that drives a little beside the middle touches a shelf and
stops. That happened while this course was recorded. Fewer trips through the aisles is
not a cure for that; it makes it rare.
"""
import yaml

from traffic_manager import FACTORY
from traffic_manager3 import TrafficManager3

NARROW = 2.0             # how many times its length a narrow edge counts


class TrafficManager4(TrafficManager3):
    def __init__(self):
        super().__init__()
        narrow = {(e["from"], e["to"]) for e in yaml.safe_load(open(FACTORY))["edges"]
                  if e.get("narrow")}
        narrow |= {(b, a) for a, b in narrow}         # every edge goes both ways
        self.next = {a: [(b, d * NARROW if (a, b) in narrow else d) for b, d in near]
                     for a, near in self.next.items()}


if __name__ == "__main__":
    TrafficManager4().run()
