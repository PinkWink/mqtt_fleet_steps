# 19. When the Connection Breaks

Part 5: when things go wrong. So far the broker was always there and no program ever
died. In this episode we break things on purpose, twice, and look at what the robots do.

- the broker dies and comes back: nothing has to be repaired
- the bridge node of a robot dies and comes back: it has forgotten its order
- a bridge that writes its order down

## 1. Get the code and build

```bash
cd ~/mqtt_fleet_steps
git pull
source /opt/ros/jazzy/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

- new: `fleet_bridge/keep_bridge.py`

## 2. Two robots, the traffic manager of episode 17

Terminal 1, in `ros2_ws`:

```bash
mosquitto -d
ros2 launch pink_factory factory.launch.py n:=2 edge_mode:=true starts:=wait_nw,wait_se
```

Terminal 2 (ROS 2 sourced, in `ros2_ws`):

```bash
ros2 launch fleet_bridge bridges.launch.py n:=2 bridge:=edge_bridge
```

Terminal 3:

```bash
cd ~/mqtt_fleet_steps
python3 fleet/traffic_manager3.py
```

Terminal 4 (ROS 2 sourced too, we start a bridge from here later):

```bash
source /opt/ros/jazzy/setup.bash
source ~/mqtt_fleet_steps/ros2_ws/install/setup.bash
cd ~/mqtt_fleet_steps
```

## 3. The broker dies

Terminal 4, two orders, and a few seconds later the broker is gone:

```bash
python3 fleet/send_order.py robot1 shelf_b_west wait_ne
python3 fleet/send_order.py robot2 shelf_b_east wait_sw
pkill mosquitto
```

In the Gazebo window the robots do not stop at once. Each drives to the end of the way it
has reserved, its first stop, and stands there. No program prints an error.

About 20 seconds later:

```bash
mosquitto -d
```

Within a few seconds the robots go on, and both orders are finished.

| Why nothing had to be repaired | |
|---|---|
| a robot drives only over released nodes | without the fleet control it comes to a stop by itself, at a place that was reserved for it |
| the MQTT client connects again | `loop_start()` of paho keeps trying, in every program |
| `on_connect` runs again | every program subscribes there, and a bridge says `online` there: so after a new connection both are done again |
| the traffic manager kept its memory | it was never stopped: it still knew who had reserved what |

- this broker keeps nothing on disk: retained messages and waiting QoS 1 messages are lost
  when it dies. The `online` of the bridges came back only because they say it again

## 4. The bridge of a robot dies

Both robots stand in their corners. Terminal 4, an order for `robot1`, and a few seconds
later its bridge node is killed:

```bash
python3 fleet/send_order.py robot1 shelf_a_east wait_nw
pkill -9 -f "edge_bridge.*robot1"
```

- the robot drives on to the end of the path the controller of Nav2 already has, and
  stands. Nobody is there to send the next path
- the fleet control sees `offline` at once: the broker publishes the last will

Start the bridge again and look at its state:

```bash
ros2 run fleet_bridge edge_bridge --ros-args -r __ns:=/robot1 > bridge1.log 2>&1 &
mosquitto_sub -t fleet/robot1/state -C 1 | python3 -m json.tool | grep -E "orderId|lastNodeId"
```

```
    "orderId": null,
    "lastNodeId": null,
```

- the new bridge knows nothing of the order. The robot stands where it stopped, for good
- worse: the traffic manager says nothing. An `orderId` that disappears from the state is
  what a finished order looks like

## 5. A bridge that writes its order down

Stop the bridge started by hand, stop terminal 2 (`Ctrl + C`), and start the bridges
again, this time `keep_bridge`:

```bash
pkill -f "edge_bridge.*robot1"                                           # terminal 4
ros2 launch fleet_bridge bridges.launch.py n:=2 bridge:=keep_bridge      # terminal 2
```

Terminal 4, the same experiment:

```bash
python3 fleet/send_order.py robot1 shelf_a_west wait_nw
pkill -9 -f "keep_bridge.*robot1"
python3 -m json.tool /tmp/fleet_bridge_robot1.json | grep -E "orderId|next|lastNode"
```

```
        "orderId": "M717-1",
    "next": 2,
    "lastNode": "aisle_a_east",
```

- the bridge is dead, the file is there: the order, the next node, the node passed last

```bash
ros2 run fleet_bridge keep_bridge --ros-args -r __ns:=/robot1 > bridge1.log 2>&1 &
grep remembered bridge1.log
```

```
[INFO] [robot1.keep_bridge]: order M717-1 remembered: going on at shelf_a_east
```

The robot drives on and finishes its order. To the traffic manager the robot was silent
for a while, nothing more: the nodes it had reserved stayed reserved.

## What this does not do

| | |
|---|---|
| the fleet control forgets too | a traffic manager that is started again knows no orders and no reservations; robots in the middle of an order stand at the end of what was released. Not cured here |
| a lost order is not noticed | with `edge_bridge` the fleet control still cannot tell a forgotten order from a finished one |
| one robot without network | not shown. For the fleet control it looks like a dead bridge; the robot itself drives to the end of what is released and waits |
| the file is on the same computer | a robot whose computer is replaced has no file |
| the broker is one program | when it is down, nobody can talk. Episode 20 says more about the broker |

## Words

| Word | Meaning |
|---|---|
| reconnect | a client that lost its broker connects again by itself |
| persistence | what a program keeps on disk so that it survives its own restart |

## Code

- `ros2_ws/src/fleet_bridge/fleet_bridge/keep_bridge.py`: `KeepBridge` extends
  `EdgeBridge`; new are `remember()` and what `publish_state()` writes

Episode 19-1 reads this code, and the lines of the earlier files that made the
reconnection work.
