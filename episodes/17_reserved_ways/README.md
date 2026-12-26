# 17. Reserved Ways

Zones had to be written by hand, and a robot learned at the last moment that it had to
wait. In this episode the traffic manager looks ahead: from one stop to the next it
reserves the whole way, on nodes that nobody else has reserved. If that way is taken it
looks for another one, or lets the robot wait where it stands.

- a way is reserved as a whole, or not at all
- other robots' reservations are holes in the graph: the shortest way around them
- a robot without an order counts too
- the order grows leg by leg

## 1. Get the code and build

```bash
cd ~/mqtt_fleet_steps
git pull
source /opt/ros/jazzy/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

- new: `fleet/traffic_manager3.py`
- changed: more settings for `edge_mode:=true` in `factory.launch.py`: the robot turns on
  the spot until it points along its path (within 0.15 rad) before it drives, and the
  local costmap has cells of 2.5 cm. Both help in the narrow aisles

## 2. Two robots that follow edges

As in episodes 15 and 16. Terminal 1, in `ros2_ws`:

```bash
mosquitto -d
ros2 launch pink_factory factory.launch.py n:=2 edge_mode:=true starts:=wait_nw,wait_se
```

Terminal 2:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
ros2 launch fleet_bridge bridges.launch.py n:=2 bridge:=edge_bridge
```

## 3. Two robots into the same aisle

Terminal 3:

```bash
cd ~/mqtt_fleet_steps
python3 fleet/traffic_manager3.py
```

```
15:00:01  every node is for one robot at a time; a way is reserved as a whole
15:00:01  traffic manager: zones: none
```

Terminal 4. Each robot drives to a shelf in aisle b, from its own end, and then on to
the far corner:

```bash
cd ~/mqtt_fleet_steps
mosquitto_sub -t fleet/robot2/order -C 2 > orders.json &
python3 fleet/send_order.py robot1 shelf_b_west wait_ne
python3 fleet/send_order.py robot2 shelf_b_east wait_sw
```

Terminal 3:

```
15:00:10  robot1 reserves wait_nw > aisle_a_west > aisle_b_west > shelf_b_west
15:00:11  robot2 reserves wait_se > ship > aisle_c_east > aisle_b_east > shelf_b_east
15:00:39  robot1 reserves shelf_b_west > aisle_b_cross > aisle_a_cross > cross_top > wait_ne
15:00:40  robot2 waits at shelf_b_east: aisle_b_cross is taken by robot1
15:01:04  robot2 reserves shelf_b_east > aisle_b_cross > aisle_c_cross > cross_bottom > wait_sw
```

In the Gazebo window both robots stop at their shelves, facing each other. `robot1`
turns into the cross aisle and leaves upwards. `robot2` waits a little, then turns into
the cross aisle and leaves downwards. This is the aisle where episode 16 ended in a
deadlock.

| Rule of this traffic manager | |
|---|---|
| leg by leg | a way is found only from where the robot stands to its next stop |
| all or nothing | every node of that way is reserved at once; only then the robot gets it |
| around the others | nodes that others have reserved are left out of the graph; Dijkstra finds the shortest way through what is left |
| not too far around | a way more than 1.3 times as long as the shortest is not taken: the robot waits |
| a waiting robot holds one node | the one it stands on |
| given back | node by node, as the robot passes |

## 4. The order grows

Terminal 4:

```bash
tail -1 orders.json | python3 -m json.tool | grep -E "UpdateId|nodeId|released" | head -13
```

```
    "orderUpdateId": 1,
            "nodeId": "wait_se",
            "released": true,
            ...
            "nodeId": "shelf_b_east",
            "released": true,
            "nodeId": "wait_sw",
            "released": false,
```

- the way to the first stop is there, and released. The second stop is there too, not
  released, and without a way: the way to it is found when the robot is at the first stop
- the next update has the same nodes up to `shelf_b_east`, and then the second leg

## 5. A robot that only stands there

Both robots stand in their corners now and have no order. Terminal 4:

```bash
python3 fleet/send_order.py robot1 wait_sw
```

Terminal 3:

```
15:02:00  robot1 waits at wait_ne: wait_sw is taken by a parked robot
```

- `robot2` stands on `wait_sw`. It has no order, but the traffic manager reads its
  position in the state: the node nearest to it counts as taken

Give `robot2` something to do:

```bash
python3 fleet/send_order.py robot2 charge_3
```

```
15:02:12  robot2 reserves wait_sw > charge_3
15:02:24  robot1 reserves wait_ne > receive > aisle_a_east > aisle_b_east > aisle_c_east > ship > wait_se > cross_bottom > wait_sw
```

## 6. With the task manager

Three robots, terminals 1 and 2 with `n:=3` and without `starts`:

```bash
python3 fleet/traffic_manager3.py       # terminal 3
python3 fleet/task_manager2.py          # terminal 4
python3 fleet/task_manager.py add 3     # terminal 5
```

- the task manager still sends one robot at a time to the stations (its rule of episode
  13). In our run three tasks took about six and a half minutes

## 7. Stop

- `Ctrl + C` in terminals 3, 2 and 1, `pkill mosquitto`

## What this does not do

| | |
|---|---|
| no time | a reserved node is taken until the robot has passed it, however far away the robot still is. Reserving a node for a time window would let others use it before |
| a whole leg at once | long legs keep many nodes taken |
| deadlock is still possible | two robots that each want the node the other one stands on wait forever. The two orders of episode 16 do exactly that: with this traffic manager they end in a deadlock too, after the first leg. `look_for_deadlock()` of episode 16 reports it |
| nobody makes room | a parked robot is not sent away; somebody has to give it an order |
| first come, first served | no priorities: an urgent order waits like any other |

## Words

| Word | Meaning |
|---|---|
| reservation | nodes that are kept for one robot before it gets there |
| leg | the part of an order from one stop to the next |

## Code

- `fleet/traffic_manager3.py`: `TrafficManager3` extends `TrafficManager2`; new are
  `plan()`, `free_way()`, `parked()`, `release()` and `send()`

Episode 17-1 reads this code.
