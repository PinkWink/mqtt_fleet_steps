#!/usr/bin/env python3
"""The task manager, third step: all robots work at the same time.

    python3 fleet/task_manager3.py
    python3 fleet/task_manager.py add 6       new tasks, as in episode 13

The manager of episode 13 sent the next robot only when the one before had dropped its
parcel: nobody kept the robots apart. Since episode 15 somebody does, the traffic
manager. So that rule can go. Everything else is the manager of episode 14: the task
goes to the nearest free robot, measured along the aisles.
"""
from task_manager2 import TaskManager2


class TaskManager3(TaskManager2):
    def stations_clear(self):
        """The traffic manager keeps the robots apart now: no need to hold them back."""
        return True


if __name__ == "__main__":
    TaskManager3().run()
