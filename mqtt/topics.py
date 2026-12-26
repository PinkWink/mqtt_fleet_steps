"""The topic plan of the course in one place (episodes 3 and 4).

    fleet/<robot>/connection   robot -> control   online / offline   QoS 1, retained
    fleet/<robot>/state        robot -> control   JSON               QoS 0
    fleet/<robot>/cmd          control -> robot   JSON               QoS 1
    fleet/<robot>/result       robot -> control   JSON               QoS 1
"""
ROOT = "fleet"
QOS = {"connection": 1, "state": 0, "cmd": 1, "result": 1}
BROKER, PORT = "localhost", 1883


def topic(robot, what):
    """topic("robot1", "state") -> "fleet/robot1/state"; robot "+" means every robot"""
    return f"{ROOT}/{robot}/{what}"


def parts(name):
    """"fleet/robot1/state" -> ("robot1", "state")"""
    _, robot, what = name.split("/")
    return robot, what


# ---- from episode 20: a user name and a password for the broker, when asked for
#
#     export FLEET_SECRETS=~/fleet_secrets      a file with lines "user password"
#
# Every program of the course makes its client with paho.mqtt.client.Client. With
# FLEET_SECRETS set, that class is wrapped here, in the one file they all import:
# a client logs in as the user named like its client ID (robot1, traffic_manager,
# ...), else as $FLEET_USER, else as operator. Without FLEET_SECRETS nothing changes.
import os

import paho.mqtt.client as _paho

if os.environ.get("FLEET_SECRETS"):
    with open(os.path.expanduser(os.environ["FLEET_SECRETS"])) as _file:
        _SECRETS = dict(line.split() for line in _file if line.strip())

    class _Client(_paho.Client):
        def __init__(self, client_id="", *args, **kwargs):
            super().__init__(client_id, *args, **kwargs)
            user = os.environ.get("FLEET_USER", "operator")
            if client_id in _SECRETS:
                user = client_id
            self.username_pw_set(user, _SECRETS.get(user))

    _paho.Client = _Client
