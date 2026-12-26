#!/usr/bin/env python3
"""Send one order by hand: the stops a robot has to visit, in this order.

    python3 fleet/send_order.py robot1 aisle_b_west aisle_b_east wait_ne

The order has the shape of episode 13, without actions: only stops. The way between
the stops is not in it; the traffic manager adds that.
"""
import json
import sys
import time

import paho.mqtt.client as mqtt

from who import BROKER, PORT, topic


def main():
    robot, stops = sys.argv[1], sys.argv[2:]
    order = {"orderId": f"M{int(time.time()) % 1000}-{robot[-1]}", "orderUpdateId": 0,
             "nodes": [{"nodeId": stop, "sequenceId": 2 * i, "actions": []}
                       for i, stop in enumerate(stops)], "edges": []}
    client = mqtt.Client()
    client.connect(BROKER, PORT)
    client.loop_start()
    client.publish(topic(robot, "order"), json.dumps(order), qos=1).wait_for_publish()
    client.disconnect()
    print(f"{order['orderId']} -> {robot}: {' '.join(stops)}")


if __name__ == "__main__":
    main()
