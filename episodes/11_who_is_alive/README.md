# 11. Who Is Alive?

Three robots are out there. Before a fleet control can give any of them work, it must know
which robots exist and whether they can be reached. In this episode we write the first
program of the fleet control: a list of robots and their health, from MQTT alone.

- two signs of life: `connection` and `state`
- the program `fleet/who.py`
- a bridge that dies, and a bridge that hangs
- `ok`, `silent`, `offline`

## 1. Get the code

```bash
cd ~/mqtt_fleet_steps
git pull
```

- new: the folder `fleet/` for the programs of the fleet control, and in it `who.py`
- nothing to build: the fleet control is plain Python, no ROS 2

## 2. Three robots and their bridges

Terminal 1:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
mosquitto -d
ros2 launch pink_factory factory.launch.py n:=3
```

Terminal 2, when the navigation of all three is active:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
ros2 launch fleet_bridge bridges.launch.py n:=3
```

## 3. The list

Terminal 3:

```bash
cd ~/mqtt_fleet_steps
python3 fleet/who.py
```

```
--- 12:09:49   robots: 3
robot1  ok       connection online   last state  0.3s   x  -2.70  y   1.20  idle
robot2  ok       connection online   last state  0.3s   x  -2.70  y   0.00  idle
robot3  ok       connection online   last state  0.3s   x  -2.70  y  -1.20  idle
```

- printed again every second
- nobody told the program that there are three robots: it learns a robot when the first
  message with its name arrives

| Column | From | Meaning |
|---|---|---|
| `connection` | `fleet/<robot>/connection`, retained | what the robot, or the broker for it, said last |
| `last state` | `fleet/<robot>/state` | how long ago the last state arrived |
| `ok` / `silent` / `offline` | both | the verdict of this program |

| Verdict | When |
|---|---|
| `ok` | connection `online`, and a state within the last 3 seconds |
| `silent` | connection `online`, but no state for more than 3 seconds |
| `offline` | connection `offline` |

## 4. A bridge dies

Terminal 4:

```bash
pkill -9 -f "robot_bridge.*ns:=/robot2"
```

- `pkill -9 -f`: kill the process whose command line matches; here the bridge of `robot2`
- terminal 3: `robot2  offline`, at once

Why at once: the operating system closes the network connection of a killed program. The
broker sees the connection close without a goodbye and publishes the last will, `offline`.

The robot itself is fine: Nav2 still runs, and Gazebo shows it in its bay. The fleet control
cannot know that. To the fleet control a robot without a bridge is gone.

## 5. A bridge hangs

```bash
pkill -STOP -f "robot_bridge.*ns:=/robot3"
```

- `-STOP` freezes the process: it is still there, its connection is still open, but it does
  nothing
- this is what a program stuck in a loop looks like from outside, or a robot that drove
  out of Wi-Fi range

Terminal 3, second by second:

```
robot3  ok       connection online   last state  2.3s
robot3  silent   connection online   last state  3.3s
robot3  silent   connection online   last state  7.3s
robot3  offline  connection offline  last state 12.3s
```

- after 3 seconds without a state our program says `silent`: the broker still believes
  the robot is there
- some seconds later the broker gives up: the bridge promised a sign of life every 5
  seconds (its keepalive), and the broker waits at least one and a half times that, 7.5
  seconds. It does not cut the connection at that very moment: here it took about 12
  seconds, in another run about 8
- then the last will: `offline`

Let it go on:

```bash
pkill -CONT -f "robot_bridge.*ns:=/robot3"
```

- the bridge notices that its connection is gone, connects again, says `online`: `ok`

## 6. Bring robot2 back

Terminal 4:

```bash
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/setup.bash
ros2 run fleet_bridge robot_bridge --ros-args -r __ns:=/robot2
```

- terminal 3: `robot2  ok`

## 7. Stop

- `Ctrl + C` in terminals 4, 3, 2 and 1, `pkill mosquitto`

## Three ways to disappear

| What happens | Connection closed? | The fleet control sees |
|---|---|---|
| the bridge ends politely (`Ctrl + C`) | yes, with a goodbye | `offline` at once, sent by the bridge |
| the bridge is killed | yes, by the operating system | `offline` at once, sent by the broker |
| the bridge hangs, or the network is gone | no | `silent` after 3 s, `offline` after about 10 s |

- `offline` comes from the broker's view of the connection; `silent` comes from our own
  clock. A fleet control needs both.
- the numbers are choices: a state every second, silent after 3 seconds, a keepalive of 5
  seconds. Shorter is quicker to notice and quicker to raise a false alarm on a bad network.

## Words

| Word | Meaning |
|---|---|
| keepalive | the time within which an MQTT client promises to send something; the broker waits 1.5 times as long |
| heartbeat | a message sent regularly only to show that the sender is alive; here the state does that job |

## Code

- `fleet/who.py`
