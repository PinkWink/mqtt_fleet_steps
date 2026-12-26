# 21. Everything Together

The last episode: every program of the course runs at the same time. Three robots carry
parcels, a task manager gives out the tasks, a traffic manager keeps the robots apart, and
a dashboard shows it all. Nothing here speaks ROS 2 outside a robot.

## 1. Get the code and build

```bash
cd ~/mqtt_fleet_steps
git pull
source /opt/ros/jazzy/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

- new: `fleet/task_manager3.py`. It is the task manager of episode 14 without the rule
  "one robot at a time": the traffic manager keeps the robots apart now
- new: `fleet/traffic_manager4.py`. It is the traffic manager of episode 17, and it
  prefers the wide lanes: an edge in a narrow aisle counts as twice its length

## 2. Five terminals

| Terminal | Command | From episode |
|---|---|---|
| 1 | `mosquitto -d` and `ros2 launch pink_factory factory.launch.py n:=3 edge_mode:=true` | 2, 10, 15 |
| 2 | `ros2 launch fleet_bridge bridges.launch.py n:=3 bridge:=keep_bridge` | 7, 8, 13, 15, 19 |
| 3 | `python3 fleet/traffic_manager4.py` | 15, 16, 17, 21 |
| 4 | `python3 fleet/task_manager3.py` | 13, 14, 21 |
| 5 | `python3 fleet/dashboard.py &` | 11, 12 |

- terminals 1 and 2 in `ros2_ws` with ROS 2 sourced; terminals 3 to 5 in
  `~/mqtt_fleet_steps`, plain Python
- wait for `Nav2 is active for every robot` before terminal 2

## 3. Three tasks

Terminal 5:

```bash
python3 fleet/task_manager.py add 3
```

Terminal 4:

```
15:00:10  queue: T001 T002 T003
15:00:11  T001: nearest by graph: robot1 5.2 m robot2 5.8 m robot3 7.5 m
15:00:11  T001 -> robot1   queue: T002 T003
15:00:11  T002: nearest by graph: robot2 5.8 m robot3 7.5 m
15:00:11  T002 -> robot2   queue: T003
15:00:11  T003: nearest by graph: robot3 7.5 m
15:00:11  T003 -> robot3   queue: -
```

Terminal 3, some lines of many:

```
15:00:11  robot1 reserves charge_1 > wait_nw > cross_top > wait_ne > receive
15:02:21  robot2 waits at receive: aisle_a_east is taken by robot1
15:02:27  robot3 waits at charge_3: ship is taken by robot2
```

- all three robots have an order at once. A robot whose way is taken waits where it
  stands, and goes when the way is free
- in our run without a window the three tasks were finished after a little more than
  five minutes; no order failed and no deadlock was reported. With a window the
  simulation is slower

### Why the wide lanes

The first recording of this episode used the traffic manager of episode 17 as it was.
Two tasks were finished. The third robot drove home through a narrow aisle, came too
close to a shelf and stood there for the rest of the recording.

- in the aisles (0.45 m wide) the position a robot believes can be several centimeters
  off; we measured 6 to 10 cm against the simulation
- a robot that follows its path exactly then drives beside the middle of the aisle
- `traffic_manager4.py` does not cure that. It sends the robots through the aisles less
  often: with it they took the wide lanes for these tasks

## 4. What travels where

| From | To | Topic | What |
|---|---|---|---|
| a person | task manager | `fleet/tasks/new` | how many new tasks |
| task manager | robot, traffic manager | `fleet/<robot>/order` | the stops of an order |
| traffic manager | robot | `fleet/<robot>/order` | the order again: the way, released |
| robot | everybody | `fleet/<robot>/state` | position, order, last node, actions, load |
| robot | everybody | `fleet/<robot>/connection` | `online` / `offline` |
| a person | robot | `fleet/<robot>/cmd` | one stop to drive to (episode 8) |

- every arrow passes the broker. No robot talks to another robot, and no program of the
  fleet control talks to another one directly

## 5. With real robots

In this course the three robots are one simulation on one computer, and their ROS 2 names
are kept apart by namespaces: `/robot1/scan`, `/robot2/scan`.

| | Here | Real robots |
|---|---|---|
| computers | one | one per robot, and one for the fleet control |
| ROS 2 between robots | kept apart by namespaces | kept apart by `ROS_DOMAIN_ID`, or by not sharing a network for ROS 2 at all. Different IP addresses alone do not keep two robots apart |
| namespaces | needed to keep the robots apart | not needed for that; the bridge still takes the name of its robot from its namespace (`-r __ns:=/robot1`) |
| the broker | `localhost` | one address every robot and the fleet control can reach (episode 20) |
| position | AMCL in a simulated factory | the same Nav2, with a real map, and with errors of its own |
| `pick` and `drop` | the factory moves the parcel | a lift, a conveyor on the robot, or a person |

- what stays the same: the bridge node, the topics, the messages, and every program of
  the fleet control

## What this course did not build

| | |
|---|---|
| a VDA 5050 implementation | names and shape only (episode 18) |
| a product | a small implementation for learning. For real fleets look at projects such as Open-RMF and at commercial fleet managers |
| reservations in time | a reserved node is taken until the robot has passed it (episode 17) |
| a cure for deadlocks | they are reported, not resolved (episode 16) |
| a fleet control that survives its own restart | only the bridge keeps its order (episode 19) |
| encryption in our programs | shown with the tools of Mosquitto only (episode 20) |
| charging | the battery is a number we compute; nobody sends a robot to charge |
| driving that never fails | in a narrow aisle a robot can get stuck at a shelf (see above) |

## Code

- `fleet/task_manager3.py`, `fleet/traffic_manager4.py`
- everything else: the files of episodes 5 to 20
