# 7. Sending State

The robot of episode 6 lives in ROS 2. The fleet control of this course will speak only
MQTT. In this episode a small ROS 2 node stands between the two: the bridge node. Its first
half sends the state of the robot out: where it is, whether it moves, its battery.

- build the new package `fleet_bridge`
- start the broker, the factory and the listener of episode 5
- start the bridge node of `robot1`
- drive the robot and watch its state arrive over MQTT
- stop the bridge: `offline`

No commands yet: the robot is still sent with the ROS 2 tool `go`. Commands over MQTT are
episode 8.

## 1. Get the code and build

```bash
cd ~/mqtt_fleet_steps
git pull
source /opt/ros/jazzy/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

- new: `ros2_ws/src/fleet_bridge`, a Python package with one node, `state_bridge`
- `colcon build` now ends with `Summary: 5 packages finished`

## 2. Broker and factory

Terminal 1, still in `ros2_ws`:

```bash
mosquitto -d
ros2 launch pink_factory factory.launch.py
```

- `mosquitto -d`: the broker in the background, as in episode 5
- wait for `Managed nodes are active` from the navigation, as in episode 6

## 3. The listener

Terminal 2:

```bash
cd ~/mqtt_fleet_steps
python3 mqtt/listen.py
```

```
connected to localhost:1883, listening to fleet/+/...
```

- the listener of episode 5, unchanged: it knows nothing about ROS 2
- nothing arrives: the robot drives in Gazebo, but nobody tells the broker

## 4. The bridge node

Terminal 3:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
ros2 run fleet_bridge state_bridge --ros-args -r __ns:=/robot1
```

```
[INFO] [...] [robot1.state_bridge]: robot1 is online at the broker localhost:1883
```

- `--ros-args -r __ns:=/robot1`: the node runs in the namespace of the robot
- the node takes its robot name from that namespace: its MQTT topics are `fleet/robot1/...`

In terminal 2:

```
robot1  connection online
robot1  state      x  -2.70  y   1.20  battery 100.0 %  idle
robot1  state      x  -2.70  y   1.20  battery 100.0 %  idle
```

| In the state | Where it comes from |
|---|---|
| `x`, `y`, `yaw` | the ROS 2 topic `/robot1/amcl_pose`: the pose on the map |
| `status` | the ROS 2 topic `/robot1/odom`: `moving` if the robot has speed, else `idle` |
| `battery` | computed in the bridge: Gazebo does not simulate a battery |
| `goal` | empty until episode 8 |

## 5. Two kinds of bridge

Terminal 4:

```bash
source /opt/ros/jazzy/setup.bash
ros2 node list | grep bridge
```

```
/clock_bridge
/robot1/bridge
/robot1/state_bridge
```

| Node | Between |
|---|---|
| `/clock_bridge`, `/robot1/bridge` | Gazebo and ROS 2: the package `ros_gz_bridge` |
| `/robot1/state_bridge` | ROS 2 and MQTT: ours |

- to ROS 2 our bridge is one more node of the robot
- an empty list on the first try: the ROS 2 daemon had just started, run the command again

## 6. Drive, and watch the state

Terminal 4:

```bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
ros2 run pink_factory go robot1 receive
```

Terminal 2 while the robot drives:

```
robot1  state      x  -2.54  y   1.19  battery 100.0 %  moving
robot1  state      x  -2.25  y   1.19  battery 100.0 %  moving
robot1  state      x  -2.07  y   1.24  battery 100.0 %  moving
...
robot1  state      x   1.92  y   1.19  battery  98.0 %  idle
```

- one state per second, as the fake robot of episode 5 did; this time the numbers are measured
- the position moves in steps: AMCL sends a new pose after every 0.15 m or 0.1 rad
- the robot stops within 0.25 m of the stop: the goal tolerance of Nav2 in this workspace

The message itself, in terminal 4:

```bash
mosquitto_sub -t fleet/robot1/state -C 1
```

```
{"x": 1.92, "y": 1.19, "yaw": 0.05, "battery": 98, "goal": null, "status": "idle"}
```

- `-C 1`: print one message and end

## 7. Stop the bridge

- `Ctrl + C` in terminal 3
- terminal 2: `robot1  connection offline`: the bridge said goodbye itself
- if the bridge is killed or the robot loses its network, the broker sends `offline` for
  it: the last will of episode 4, set with a keepalive of 5 seconds
- the robot in Gazebo does not care: ROS 2 and Nav2 keep running without the bridge

Start it again with the command of section 4: `online`, and the state is back.

## 8. Stop everything

- `Ctrl + C` in terminals 3 and 2, then in terminal 1
- `pkill mosquitto` stops the broker

## What is real and what is not

| | |
|---|---|
| position, heading, moving or not | from the simulated robot: AMCL and odometry |
| battery | computed: 100 % at the start, slowly down, faster while moving |
| the network | one computer: the robot and the broker are both on `localhost` |

## Words

| Word | Meaning |
|---|---|
| bridge node | a ROS 2 node that is also an MQTT client: it translates between the two |
| `amcl_pose` | the pose AMCL estimates on the map, with its uncertainty |
| `odom` | odometry: pose and speed from the wheels |
| transient local | a ROS 2 QoS setting: a late subscriber still gets the last message, like MQTT retained |

## Code

- `ros2_ws/src/fleet_bridge/fleet_bridge/state_bridge.py`: the node
- `ros2_ws/src/fleet_bridge/fleet_bridge/topics.py`: the topic names, the same as `mqtt/topics.py`

Episode 7-1 reads this code.
