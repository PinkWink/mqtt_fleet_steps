#!/usr/bin/env python3
"""The task manager, second step: a task goes to the nearest free robot.

    python3 fleet/task_manager2.py straight   nearest by the straight line
    python3 fleet/task_manager2.py            nearest along the aisles (the graph)
    python3 fleet/task_manager.py add 1       a new task, as in episode 13

Nearest to the stop receive, where every task begins. The straight line is one line
of code, but it goes through shelves. The aisles are the graph of the factory: the
nodes and edges of config/nodes.yaml. The shortest way through a graph is the
algorithm of Dijkstra. Everything else is the manager of episode 13.
"""
import heapq
import math
import os
import sys

import yaml

from task_manager import TaskManager
from who import HERE

FACTORY = os.path.join(HERE, "..", "ros2_ws", "src", "pink_factory", "config",
                       "nodes.yaml")
FIRST_STOP = "receive"                   # every task begins here


class TaskManager2(TaskManager):
    def __init__(self, by="graph"):
        super().__init__()
        self.by = by                     # "straight" or "graph"
        factory = yaml.safe_load(open(FACTORY))
        self.nodes = {n: (p["x"], p["y"]) for n, p in factory["nodes"].items()}
        self.next = {n: [] for n in self.nodes}       # node -> [(neighbor, meters)]
        for e in factory["edges"]:                    # every aisle goes both ways
            meters = math.dist(self.nodes[e["from"]], self.nodes[e["to"]])
            self.next[e["from"]].append((e["to"], meters))
            self.next[e["to"]].append((e["from"], meters))
        self.to_first = self.ways_from(FIRST_STOP)    # computed once, at the start

    def ways_from(self, start):
        """Dijkstra: the length of the shortest way from start to every node."""
        best = {start: 0.0}
        todo = [(0.0, start)]                         # a heap: the nearest node first
        while todo:
            so_far, node = heapq.heappop(todo)
            if so_far > best[node]:
                continue                              # a shorter way was found since
            for neighbor, meters in self.next[node]:
                if so_far + meters < best.get(neighbor, math.inf):
                    best[neighbor] = so_far + meters
                    heapq.heappush(todo, (best[neighbor], neighbor))
        return best

    def distance(self, name):
        """How far the robot is from the first stop, in meters."""
        state = self.robots[name]["state"]
        here = (state["x"], state["y"])
        if self.by == "straight":
            return math.dist(here, self.nodes[FIRST_STOP])
        near = min(self.nodes, key=lambda n: math.dist(here, self.nodes[n]))
        return math.dist(here, self.nodes[near]) + self.to_first[near]

    def candidates(self):
        """The free robots of episode 13, the nearest first."""
        free = [n for n in self.robots if TaskManager.free(self, n)]
        return sorted(free, key=self.distance)

    def free(self, name):
        """Free as in episode 13 - and nearer than every other free robot."""
        ranked = self.candidates()
        if ranked[:1] != [name]:
            return False
        self.why = " ".join(f"{n} {self.distance(n):.1f} m" for n in ranked)
        return True

    def order(self, task, name):
        """The order of episode 13; before it, say why this robot."""
        self.say(f"{task}: nearest by {self.by}: {self.why}")
        return super().order(task, name)


if __name__ == "__main__":
    TaskManager2(by="straight" if sys.argv[1:2] == ["straight"] else "graph").run()
