# 10. Three Robots

Part 3: more than one robot. The factory gets three robots, each with its own Nav2 and its
own bridge node. Nothing in the code changes: the names do the work. This episode also
looks at how ROS 2 keeps robots apart, here and on real robots.

- start the factory with three robots
- namespaces: three copies of everything, side by side
- one bridge node per robot
- three states in one listener, three commands at once
- two clients with the same name

## 1. Get the code and build

```bash
cd ~/mqtt_fleet_steps
git pull
source /opt/ros/jazzy/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

- new: `fleet_bridge/launch/bridges.launch.py`, one `robot_bridge` per robot

## 2. Three robots

Terminal 1, in `ros2_ws`:

```bash
mosquitto -d
ros2 launch pink_factory factory.launch.py n:=3
```

- `n:=3`: three robots, `robot1`, `robot2`, `robot3`, one in each charging bay
- three times Nav2: wait until `Managed nodes are active` has come from the navigation of
  all three; that takes about half a minute
- a small node, `nav_up`, starts the three Nav2 one after the other and says
  `Nav2 is active for every robot` at the end. If one does not come up it tries again:
  when many ROS 2 nodes start in the same moment, a service response sometimes gets lost
- needs more of the computer than one robot: without a GPU the simulation runs slower
  than real time

## 3. Namespaces

Terminal 2:

```bash
source /opt/ros/jazzy/setup.bash
ros2 topic list | grep scan
ros2 node list | grep -c robot2
```

```
/robot1/scan
/robot2/scan
/robot3/scan
20
```

- every robot has its own lidar topic, its own `tf`, its own Nav2: 20 nodes each
- the programs are the same three times; only the namespace in front of the names differs

### Namespace, and real robots

| | This course, in Gazebo | Real robots |
|---|---|---|
| computers | one, for all robots | one in every robot |
| ROS 2 network | one | usually one Wi-Fi for all |
| kept apart by | a namespace per robot | usually a `ROS_DOMAIN_ID` per robot |
| robots see each other in ROS 2 | yes, under different names | no |

- without either, three robots would all publish `/scan` and `/tf` into one network: each
  Nav2 would hear three lidars
- `ROS_DOMAIN_ID` is a number, set as an environment variable before ROS 2 starts; programs
  with different numbers do not find each other
- different IP addresses alone do not separate ROS 2 robots: with the same domain ID on
  the same network they find each other
- with separate domains the robots cannot talk to each other over ROS 2 at all. That is
  fine here: they never do. Everything between robots goes through the broker.
- our bridge takes the robot name from the namespace. On a real robot with its own domain
  the node would still be started with `-r __ns:=/robot1`, or get the name another way.

## 4. One bridge per robot

Terminal 2:

```bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
ros2 launch fleet_bridge bridges.launch.py n:=3
```

```
[robot_bridge-1] [INFO] [...] [robot1.robot_bridge]: robot1 is online at the broker localhost:1883
[robot_bridge-2] [INFO] [...] [robot2.robot_bridge]: robot2 is online at the broker localhost:1883
[robot_bridge-3] [INFO] [...] [robot3.robot_bridge]: robot3 is online at the broker localhost:1883
```

- the same program three times, in three namespaces
- three MQTT clients with the client IDs `robot1`, `robot2`, `robot3`

## 5. Three states

Terminal 3:

```bash
cd ~/mqtt_fleet_steps
python3 mqtt/listen.py
```

```
robot1  connection online   (retained)
robot2  connection online   (retained)
robot3  connection online   (retained)
robot1  state      x  -2.70  y   1.20  battery 100.0 %  idle
robot2  state      x  -2.70  y   0.00  battery 100.0 %  idle
robot3  state      x  -2.70  y  -1.20  battery 100.0 %  idle
```

- the listener subscribes to `fleet/+/...`: the wildcard of episode 3 now matches three robots
- `python3 mqtt/listen.py robot2` would show only one of them

## 6. Three commands at once

Terminal 4:

```bash
cd ~/mqtt_fleet_steps
python3 mqtt/send_cmd.py robot1 receive &
python3 mqtt/send_cmd.py robot2 ship &
python3 mqtt/send_cmd.py robot3 shelf_b_east &
```

- `&`: the shell does not wait for the program; three senders run at the same time
- three robots drive at once, each with its own Nav2
- about half a minute later three results, each with the `id` of its command

Nobody coordinates them. Each Nav2 sees the other robots only as obstacles in its lidar.
That is enough here, where the three ways do not cross; part 4 is about what happens when
they do.

## 7. Two clients with the same name

Terminal 4, while the three bridges run:

```bash
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/setup.bash
ros2 run fleet_bridge robot_bridge --ros-args -r __ns:=/robot1
```

- a fourth bridge, with the namespace of `robot1`: a second MQTT client with the ID `robot1`
- terminal 3: `robot1  connection online`, again and again; the battery in the state jumps
  between two values, because two programs now send it
- the broker allows one connection per client ID: the newcomer pushes the old client out,
  the old client connects again and pushes the newcomer out, and so on
- `Ctrl + C` in terminal 4 ends it

One name, one robot: the name is the namespace, the client ID and the level in the topic.

## 8. Stop

- `Ctrl + C` in terminals 3, 2 and 1, `pkill mosquitto`

## Words

| Word | Meaning |
|---|---|
| namespace | a prefix for the ROS 2 names of one robot, here `/robot1` |
| `ROS_DOMAIN_ID` | a number that separates ROS 2 networks: different numbers do not find each other |
| client ID | the name of an MQTT client at the broker; it must be unique |
