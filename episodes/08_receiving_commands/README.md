# 8. Receiving Commands

In episode 7 the state of the robot went out over MQTT. Now the other direction: a command
arrives over MQTT, the bridge node hands it to Nav2, and the result goes back. After this
episode nobody outside the robot needs ROS 2 to send it somewhere.

- build: the second node of `fleet_bridge`, `robot_bridge`
- start the broker, the factory, the listener and the bridge
- send a command with `send_cmd.py` of episode 5
- a goal the robot does not know, and a command while it is busy
- the state now carries the goal

## 1. Get the code and build

```bash
cd ~/mqtt_fleet_steps
git pull
source /opt/ros/jazzy/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

- new: `fleet_bridge/robot_bridge.py`: everything of `state_bridge.py`, plus commands
- changed: the Nav2 settings of the robot keep a little more distance to the shelves;
  in the narrow aisles the robot hesitated too often

## 2. Broker, factory, listener

Terminal 1, in `ros2_ws`:

```bash
mosquitto -d
ros2 launch pink_factory factory.launch.py
```

Terminal 2:

```bash
cd ~/mqtt_fleet_steps
python3 mqtt/listen.py
```

## 3. The bridge, both halves

Terminal 3:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
ros2 run fleet_bridge robot_bridge --ros-args -r __ns:=/robot1
```

```
[INFO] [...] [robot1.robot_bridge]: robot1 is online at the broker localhost:1883
```

- terminal 2: `connection online` and the state, as in episode 7
- new: the node subscribes to `fleet/robot1/cmd`

## 4. A command

Terminal 4:

```bash
cd ~/mqtt_fleet_steps
python3 mqtt/send_cmd.py robot1 receive
```

```
sent to robot1: {'id': 93204, 'goal': 'receive'}
result: {'id': 93204, 'goal': 'receive', 'ok': True}
```

- `send_cmd.py` is the program of episode 5, unchanged: it publishes the command and waits
  for the result with the same `id`
- between the two lines the robot drives to `receive`: about half a minute
- terminal 3 shows both ends: `cmd {...}` when it arrives, `result {...}` when Nav2 is done

| Step | Where | What |
|---|---|---|
| 1 | MQTT | `fleet/robot1/cmd` `{"id": 93204, "goal": "receive"}` |
| 2 | bridge | looks up the stop `receive` in `nodes.yaml`: x 2.05, y 1.0 |
| 3 | ROS 2 | the Nav2 action `navigate_to_pose`, the one `go` used in episode 6 |
| 4 | ROS 2 | Nav2 reports: succeeded |
| 5 | MQTT | `fleet/robot1/result` `{"id": 93204, "goal": "receive", "ok": true}` |

## 5. A goal the robot does not know

```bash
python3 mqtt/send_cmd.py robot1 nowhere
```

```
sent to robot1: {'id': 93260, 'goal': 'nowhere'}
result: {'id': 93260, 'goal': 'nowhere', 'ok': False, 'error': 'unknown goal'}
```

- the answer comes at once; the robot does not move
- the stops the robot knows are the nodes of `pink_factory/config/nodes.yaml`

## 6. A command is a message

Terminal 4:

```bash
mosquitto_pub -t fleet/robot1/cmd -q 1 -m '{"id": 1, "goal": "ship"}'
mosquitto_sub -t fleet/robot1/state -C 1
```

```
{"x": 1.97, "y": 0.52, "yaw": -1.56, "battery": 98, "goal": "ship", "status": "moving"}
```

- no program of ours on the sending side: any MQTT client can command the robot
- the state now says where the robot is going: `"goal": "ship"`

While it drives:

```bash
python3 mqtt/send_cmd.py robot1 charge_1
```

```
sent to robot1: {'id': 93301, 'goal': 'charge_1'}
result: {'id': 93301, 'goal': 'charge_1', 'ok': False, 'error': 'busy'}
```

- one command at a time: a second one is refused, the first one goes on
- terminal 2, a little later: `result {"id": 1, "goal": "ship", "ok": true}`

Send the robot home when it has arrived:

```bash
python3 mqtt/send_cmd.py robot1 charge_1
```

## 7. Stop

- `Ctrl + C` in terminals 3 and 2, then in terminal 1
- `pkill mosquitto`

## What the results mean

| Result | Meaning |
|---|---|
| `"ok": true` | Nav2 reported that the robot is at the stop, within 0.25 m |
| `"error": "unknown goal"` | no stop with that name |
| `"error": "busy"` | another command is being carried out |
| `"error": "Nav2 is not ready"` | the navigation has not started yet |
| `"error": "Nav2 gave up"` | the way is blocked, or the robot is stuck |

## What is missing

- no way to cancel a command, and no queue: the fleet control of part 4 will send orders
- anybody who reaches the broker can send a command: security is episode 20

## Words

| Word | Meaning |
|---|---|
| action | a ROS 2 request that takes time: goal, feedback, result |
| `navigate_to_pose` | the Nav2 action "drive to this pose on the map" |
| inbox | here: a queue between the thread of the MQTT client and the thread of ROS 2 |

## Code

- `ros2_ws/src/fleet_bridge/fleet_bridge/robot_bridge.py`

Episode 8-1 reads this code.
