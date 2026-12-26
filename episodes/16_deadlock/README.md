# 16. Deadlock

The traffic manager of episode 15 guarded one zone, and took it early. In this episode
it guards every node and gives a robot only the next two. That works well, until two
robots enter a narrow aisle from both ends. Then each of them holds what the other one
needs: a deadlock. The traffic manager can see it, and one rule prevents it.

- every node is a zone of its own; a robot holds two nodes ahead
- two robots in one aisle: both wait, forever
- finding a deadlock: who waits for whom
- the cure used here: an aisle is taken as a whole

## 1. Get the code and build

```bash
cd ~/mqtt_fleet_steps
git pull
source /opt/ros/jazzy/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

- new: `fleet/traffic_manager2.py`
- changed: `edge_bridge.py` starts a path on the line of the edges, not where the robot
  stands (`beside()`, at the end of the file). Before, a robot could enter a narrow aisle
  a few centimeters off its middle and hesitate at the shelf ends
- changed: with `edge_mode:=true` a robot now stops within 5 cm of a node
- changed: with `edge_mode:=true` the controller looks 0.7 s ahead for a collision instead
  of 1 s. In a 45 cm aisle the longer look made a robot stop for the shelves beside it.
  Shorter than that is not safe: at 0.4 s two robots did not stop for each other

## 2. Two robots that follow edges

As in episode 15. Terminal 1, in `ros2_ws`:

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

## 3. Every node is guarded

Terminal 3:

```bash
cd ~/mqtt_fleet_steps
python3 fleet/traffic_manager2.py nodes
```

```
15:00:01  every node is for one robot at a time, 2 nodes ahead
15:00:01  traffic manager: zones: none
```

| | Episode 15 | Now |
|---|---|---|
| what is guarded | one zone: aisle b | every node |
| when a robot gets it | when its order comes | when it is two nodes away |
| how long it holds it | until it has left the zone | until the node is behind it |

Terminal 4, the two orders of episode 15:

```bash
cd ~/mqtt_fleet_steps
python3 fleet/send_order.py robot1 aisle_b_west aisle_b_east wait_ne
python3 fleet/send_order.py robot2 aisle_b_east aisle_b_west wait_sw
```

Terminal 3, after about half a minute:

```
15:00:42  robot2 waits at shelf_b_east: robot1 holds aisle_b_cross
15:00:52  robot1 waits at aisle_b_cross: robot2 holds shelf_b_east
15:00:52  DEADLOCK: robot1 waits for robot2 waits for robot1
```

In the Gazebo window both robots stand in aisle b, about one meter apart. This time they
do not stand because they met: each waits for a node the other one holds.

## 4. Why nobody moves

| A deadlock needs all four | Here |
|---|---|
| a thing is for one at a time | a node |
| holding one thing while waiting for another | `robot1` holds `aisle_b_cross` and waits for `shelf_b_east` |
| nobody takes a thing away | the traffic manager never takes a node back |
| waiting in a ring | `robot1` waits for `robot2`, `robot2` waits for `robot1` |

- break one of the four and there is no deadlock
- finding it: for every waiting robot, follow who holds what it waits for. Back at the
  start: a ring. `look_for_deadlock()` does that every half second
- finding is not curing: this traffic manager only reports. Somebody would have to drive
  a robot back

## 5. The cure used here: an aisle as a whole

Stop everything (`Ctrl + C` in terminals 3, 2 and 1) and start section 2 again.
Terminal 3:

```bash
python3 fleet/traffic_manager2.py
```

```
15:05:01  every node is for one robot at a time, 2 nodes ahead
15:05:01  traffic manager: zones: aisle_a, aisle_b, aisle_c
```

Terminal 4, the same two orders. Terminal 3:

```
15:05:26  robot2 waits at aisle_c_east: robot1 holds aisle_b
15:06:40  robot1 has left zone aisle_b
15:07:51  robot2 has left zone aisle_b
```

- the five nodes of an aisle are one zone again: a robot gets the whole aisle or does not
  enter it. Inside an aisle nobody can wait for anybody: no ring
- different from episode 15: the zone is taken when the robot is two nodes away, not when
  its order comes

## What this does not do

| | |
|---|---|
| zones by hand | somebody has to know where robots cannot pass each other and write the zones down |
| the entries | the entries of an aisle belong to its zone and lie on the wide lanes: a robot that only passes waits too |
| the cross aisle | the narrow aisle from top to bottom crosses the three aisles and is in no zone: a deadlock is still possible there |
| no cure for a deadlock that happened | it is reported, nothing more |
| waiting instead of planning | a robot learns at the last moment that it has to wait. Episode 17 reserves the way ahead |

## Words

| Word | Meaning |
|---|---|
| deadlock | robots that wait for each other in a ring; none of them will ever move |
| horizon | how far ahead a robot gets its nodes; here two |

## Code

- `fleet/traffic_manager2.py`: `TrafficManager2` extends the `TrafficManager` of episode
  15; new are `release()` with the limit of two nodes, and `look_for_deadlock()`
