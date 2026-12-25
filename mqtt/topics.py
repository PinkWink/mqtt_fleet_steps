"""The topic plan of the course in one place (episodes 3 and 4).

    fleet/<robot>/connection   robot -> fleet control   online / offline   QoS 1, retained, last will
    fleet/<robot>/state        robot -> fleet control   JSON               QoS 0
    fleet/<robot>/cmd          fleet control -> robot   JSON               QoS 1
    fleet/<robot>/result       robot -> fleet control   JSON               QoS 1
"""
ROOT = "fleet"
QOS = {"connection": 1, "state": 0, "cmd": 1, "result": 1}
BROKER, PORT = "localhost", 1883


def topic(robot, what):
    """topic("robot1", "state") -> "fleet/robot1/state";  topic("+", "state") -> the state of every robot"""
    return f"{ROOT}/{robot}/{what}"


def parts(name):
    """"fleet/robot1/state" -> ("robot1", "state")"""
    _, robot, what = name.split("/")
    return robot, what
