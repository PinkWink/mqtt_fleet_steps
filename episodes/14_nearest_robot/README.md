# 14. The Nearest Robot

The task manager of episode 13 gave a task to the first free robot by name, wherever it
stood. In this episode it chooses the nearest one. "Nearest" is asked twice: by the
straight line, and along the aisles.

- robots that start at different places
- the first free robot by name: the farthest one drives
- nearest by the straight line: one line of code, but it goes through a shelf
- nearest along the aisles: the factory as a graph, and the algorithm of Dijkstra

## 1. Get the code

```bash
cd ~/mqtt_fleet_steps
git pull
```

- new: `fleet/task_manager2.py`; nothing to build, the ROS 2 side is the one of episode 13

## 2. Three robots at three places

Terminal 1:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
mosquitto -d
ros2 launch pink_factory factory.launch.py n:=3 starts:=charge_1,shelf_c_east,wait_se
```

- `starts`: the stops where the robots begin. `robot1` in its charging bay on the left,
  `robot2` between two shelves, `robot3` in the lower right corner

Terminal 2, when `Nav2 is active for every robot` has come:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
ros2 launch fleet_bridge bridges.launch.py n:=3 bridge:=order_bridge
```

## 3. The first free robot by name

Terminal 3:

```bash
cd ~/mqtt_fleet_steps
python3 fleet/task_manager.py
```

Terminal 4:

```bash
cd ~/mqtt_fleet_steps
python3 fleet/task_manager.py add 1
```

Terminal 3:

```
15:00:09  T001 -> robot1   queue: -
```

- `robot1` drives across the whole factory while two robots stand much nearer
- wait until `T001 done (robot1)`, then `Ctrl + C` in terminal 3

## 4. Nearest by the straight line

Terminal 3:

```bash
python3 fleet/task_manager2.py straight
```

Terminal 4:

```bash
python3 fleet/task_manager.py add 1
```

Terminal 3:

```
15:02:43  T001: nearest by straight: robot2 2.0 m robot3 2.6 m robot1 4.6 m
15:02:43  T001 -> robot2   queue: -
```

- the distance from the position in the state to the stop `receive`: `math.dist`
- `robot2` is chosen. But the straight line from its place to `receive` goes through a
  shelf: the robot has to leave its aisle first
- wait until `T001 done (robot2)`, then `Ctrl + C` in terminal 3

## 5. Nearest along the aisles

`robot2` is in its charging bay now. To ask the same question again, send it back with a
command of episode 8. Terminal 4:

```bash
python3 mqtt/send_cmd.py robot2 shelf_c_east
```

Terminal 3, when the result has come:

```bash
python3 fleet/task_manager2.py
```

Terminal 4:

```bash
python3 fleet/task_manager.py add 1
```

Terminal 3:

```
15:04:44  T001: nearest by graph: robot3 2.6 m robot2 3.1 m robot1 5.5 m
15:04:44  T001 -> robot3   queue: -
```

- now `robot3` is chosen: along the aisles it is nearer than `robot2`
- your numbers differ a little: a robot does not stop exactly on a stop

## 6. The factory as a graph

`ros2_ws/src/pink_factory/config/nodes.yaml` has had it since episode 6:

| | |
|---|---|
| nodes | 26 places with a name and a position: stops, corners, entries of aisles |
| edges | 33 pieces of aisle, each between two nodes; a robot may drive there |

- the length of a way = the sum of the lengths of its edges
- the shortest way from one node to every other node: the algorithm of Dijkstra, in
  `ways_from()`, about ten lines with the `heapq` of Python
- every task begins at `receive`, so the manager computes the ways from `receive` once, at
  its start
- a robot between two nodes: the distance to the nearest node, plus the way from there

## What this does not do

| | |
|---|---|
| the gain is small here | the factory is small: the two ways of measuring differ by tens of centimeters, and in our runs the parcel was picked up after about 20 seconds either way. By name it took about 30 seconds. With longer shelves the difference grows |
| the robot does not drive along the graph yet | it still gets one Nav2 goal per stop and Nav2 finds its own way. From episode 15 the robots follow the edges; then the graph is the way they really drive |
| only the distance counts | not the battery, not robots in the way, not the task after this one |
| one robot at a time | the rule of episode 13 still holds: the next robot starts when the one before has dropped its parcel |

## Words

| Word | Meaning |
|---|---|
| graph | nodes, and edges that join two nodes each |
| Dijkstra | an algorithm that finds the shortest ways from one node of a graph to all others |

## Code

- `fleet/task_manager2.py`: `TaskManager2` extends the `TaskManager` of episode 13; it
  changes one thing, `free()`
