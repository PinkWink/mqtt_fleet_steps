"""The MQTT topic plan, for the ROS 2 side. The same names as in mqtt/topics.py.

    fleet/<robot>/connection   robot -> control   online / offline   QoS 1, retained
    fleet/<robot>/state        robot -> control   JSON               QoS 0
    fleet/<robot>/cmd          control -> robot   JSON               QoS 1
    fleet/<robot>/result       robot -> control   JSON               QoS 1
    fleet/<robot>/order        control -> robot   JSON               QoS 1   (from episode 13)
"""
ROOT = "fleet"
QOS = {"connection": 1, "state": 0, "cmd": 1, "result": 1, "order": 1}
BROKER, PORT = "localhost", 1883


def topic(robot, what):
    """topic("robot1", "state") -> "fleet/robot1/state" """
    return f"{ROOT}/{robot}/{what}"
