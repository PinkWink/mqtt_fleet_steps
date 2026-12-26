# 15. A Traffic Manager

Two robots, one narrow aisle, opposite directions. Nothing so far keeps them apart. In
this episode the robots stop finding their own way: the fleet control gives each of them
its way, node by node, and decides how far it may drive. Then one zone is enough to get
both robots through the aisle.

- the robots follow edges: no planner on the robot any more
- an order with its whole way: nodes, edges, and `released`
- without traffic control: two robots meet in the aisle and stand
- one zone: one robot at a time in aisle b

## 1. Get the code and build

```bash
cd ~/mqtt_fleet_steps
git pull
source /opt/ros/jazzy/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

- new: `fleet_bridge/edge_bridge.py`, the bridge node that drives along edges
- new: `fleet/traffic_manager.py`, `fleet/send_order.py`

## 2. Two robots that follow edges

Terminal 1, in `ros2_ws`:

```bash
mosquitto -d
ros2 launch pink_factory factory.launch.py n:=2 edge_mode:=true starts:=wait_nw,wait_se
```

- `edge_mode:=true`: settings of the Nav2 controller for short straight paths (it has to
  stop within 10 cm of a node)
- `robot1` starts in the upper left corner, `robot2` in the lower right corner

Terminal 2, when `Nav2 is active for every robot` has come:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
ros2 launch fleet_bridge bridges.launch.py n:=2 bridge:=edge_bridge
```

- `bridge:=edge_bridge`: the fourth bridge node. State, commands and actions are the ones
  of episode 13. New: it does not ask Nav2 for a way. It drives in straight lines from
  node to node, and only over nodes that are released

## 3. Without traffic control

Terminal 3:

```bash
cd ~/mqtt_fleet_steps
python3 fleet/traffic_manager.py free
```

```
15:00:01  traffic manager: zones: none
```

- `free`: the traffic manager finds the ways, but it releases every node at once

Terminal 4, two orders through aisle b in opposite directions:

```bash
cd ~/mqtt_fleet_steps
python3 fleet/send_order.py robot1 aisle_b_west aisle_b_east wait_ne
python3 fleet/send_order.py robot2 aisle_b_east aisle_b_west wait_sw
```

Terminal 3:

```
15:00:20  robot1 M551-1: wait_nw > aisle_a_west > aisle_b_west > shelf_b_west > aisle_b_cross > shelf_b_east > aisle_b_east > aisle_a_east > receive > wait_ne
15:00:20  robot1 may drive to wait_ne
15:00:21  robot2 M551-2: wait_se > ship > aisle_c_east > aisle_b_east > shelf_b_east > aisle_b_cross > shelf_b_west > aisle_b_west > aisle_c_west > wait_sw
15:00:21  robot2 may drive to wait_sw
```

In the Gazebo window the two robots enter aisle b from both ends, meet in the middle and
stand. The aisle is too narrow to pass, and a robot that follows edges does not drive
around. They stand until somebody helps.

- stop everything: `Ctrl + C` in terminals 3, 2 and 1; then start section 2 again

## 4. One zone

Terminal 3:

```bash
python3 fleet/traffic_manager.py
```

```
15:05:01  traffic manager: zones: aisle_b
```

Terminal 4, the same two orders:

```bash
python3 fleet/send_order.py robot1 aisle_b_west aisle_b_east wait_ne
python3 fleet/send_order.py robot2 aisle_b_east aisle_b_west wait_sw
```

Terminal 3:

```
15:05:20  robot1 M341-1: wait_nw > aisle_a_west > aisle_b_west > ... > wait_ne
15:05:20  robot1 may drive to wait_ne   holds aisle_b
15:05:21  robot2 M341-2: wait_se > ship > aisle_c_east > aisle_b_east > ... > wait_sw
15:05:21  robot2 may drive to aisle_c_east
15:05:21  robot2 waits at aisle_c_east: robot1 is in aisle_b
15:06:40  robot1 has left zone aisle_b
15:06:40  robot2 may drive to wait_sw   holds aisle_b
15:07:42  robot2 has left zone aisle_b
```

In the Gazebo window `robot2` drives to the node before the aisle and waits there.
`robot1` drives through. When it has left the aisle, `robot2` goes on.

| Rule of this traffic manager | |
|---|---|
| a zone is a set of nodes | here: the five nodes of aisle b, with both entries |
| one robot per zone | the nodes of a zone are released only to the robot that holds it |
| first come, first served | the robot whose order comes first gets the zone, even when it is still far away |
| a zone is given back | when no node of it is in front of the robot any more |

## 5. The order and its update

Terminal 4, before the two orders of section 4 (or with new ones):

```bash
mosquitto_sub -t fleet/robot2/order -C 2 > orders.json &
```

After the orders:

```bash
tail -1 orders.json | python3 -m json.tool | grep -E "UpdateId|nodeId|released" | head -12
```

```
    "orderUpdateId": 1,
            "nodeId": "wait_se",
            "released": true,
            "nodeId": "ship",
            "released": true,
            "nodeId": "aisle_c_east",
            "released": true,
            "nodeId": "aisle_b_east",
            "released": false,
```

| | |
|---|---|
| `orderUpdateId` 0 | the order as it was sent: only stops, `edges` empty |
| `orderUpdateId` 1, 2, ... | the same order from the traffic manager: every node and edge of the way |
| `released` | `true`: the robot may drive there. `false`: it is on the way, but not yet allowed |

- both travel on the same topic `fleet/<robot>/order`. The robot starts with the update:
  an order without released nodes moves nothing
- the traffic manager reads `lastNodeId` in the state to know where a robot is
- base and horizon: VDA 5050 calls the released part of an order the base and the rest
  the horizon. We use the idea and the names `released`, `edges`, `orderUpdateId`; this is
  not a VDA 5050 implementation (episode 18)

## 6. With the task manager

The task manager of episodes 13 and 14 works as before: its orders name stops, and the
traffic manager adds the way. Three robots, terminals 1 and 2 with `n:=3` and without
`starts`:

```bash
python3 fleet/traffic_manager.py        # terminal 3
python3 fleet/task_manager2.py          # terminal 4
python3 fleet/task_manager.py add 2     # terminal 5
```

## 7. Stop

- `Ctrl + C` in terminals 3, 2 and 1, `pkill mosquitto`

## What this does not do

| | |
|---|---|
| one zone only | outside aisle b nothing keeps robots apart: two robots can still meet anywhere else |
| the entries belong to the zone | the two entry nodes lie on the wide lanes: a robot that only passes an entry needs the zone too, and waits |
| the zone is taken early | a robot holds the zone from its order on, even while it is far away; others wait longer than needed |
| no way around | a waiting robot waits; nobody looks for another way |
| a robot that stands in the way | a robot without an order is not seen by the traffic manager |
| deadlock | with more zones, robots can wait for each other forever. That is episode 16 |

## What is real and what is not

| | |
|---|---|
| driving | simulated: the controller of Nav2 follows straight paths; the planner of Nav2 is not used for orders |
| position | from AMCL; it is a few centimeters off and comes in steps, so "at a node" means within 13 cm |
| VDA 5050 | the shape only, a part of it: `nodes`, `edges`, `released`, `orderUpdateId`. Every update carries the whole order |

## Words

| Word | Meaning |
|---|---|
| edge | a piece of aisle between two nodes |
| released | allowed to drive there now |
| order update | the same order again, with a higher `orderUpdateId` and more released nodes |
| zone | a set of nodes for one robot at a time |

## Code

- `ros2_ws/src/fleet_bridge/fleet_bridge/edge_bridge.py`
- `fleet/traffic_manager.py`
- `fleet/send_order.py`

Episode 15-1 reads this code.
