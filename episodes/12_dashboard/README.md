# 12. A Dashboard

The list of episode 11 says who is alive. A person watching a fleet wants a picture: the
map, the robots on it, where each one is going. In this episode the fleet control gets a
window. It still knows nothing about ROS 2: everything it draws arrived over MQTT.

- start the dashboard
- three robots on the map, moving
- send a robot by clicking
- what a frozen bridge looks like

## 1. Get the code and build

```bash
cd ~/mqtt_fleet_steps
git pull
source /opt/ros/jazzy/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

- new: `fleet/dashboard.py`
- the build is needed once more because the launch file of the factory changed: it now
  starts the three Nav2 one after the other (see episode 10)
- the dashboard uses Tk, the window toolkit that comes with Python:
  `sudo apt install -y python3-tk` if `python3 -c "import tkinter"` fails

## 2. Three robots and their bridges

Terminal 1, in `ros2_ws`:

```bash
mosquitto -d
ros2 launch pink_factory factory.launch.py n:=3
```

- wait for `Nav2 is active for every robot`

Terminal 2:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
ros2 launch fleet_bridge bridges.launch.py n:=3
```

## 3. The dashboard

Terminal 3:

```bash
cd ~/mqtt_fleet_steps
python3 fleet/dashboard.py
```

A window opens.

| In the window | What it is |
|---|---|
| the map | `maps/pink_factory.pgm`, the same map Nav2 uses: black is a shelf, a wall or a conveyor |
| small pink squares | the stops of `config/nodes.yaml` |
| a green circle with a name | a robot, at the position of its last state; the short line shows its heading |
| the list on the right | every robot: `ok`, `silent` or `offline`, status, battery, goal |
| the lines at the bottom | the last commands and results |

- the map and the stops are files; everything about the robots comes from
  `fleet/+/connection`, `fleet/+/state` and `fleet/+/result`
- the Gazebo window and the dashboard show the same factory: Gazebo is the world, the
  dashboard is what the fleet control knows about it

## 4. Robots on the move

Terminal 4:

```bash
cd ~/mqtt_fleet_steps
python3 mqtt/send_cmd.py robot1 receive &
python3 mqtt/send_cmd.py robot3 ship &
```

- on the dashboard: two robots move, a dashed line leads to the stop each one is going to
- the circles move in small jumps: a state once per second, and a new pose from AMCL
  only after every 0.15 m
- in the list: `moving`, and the goal

## 5. Send a robot by clicking

- click `robot2` on the map: a white ring, and `>` in front of its name in the list
- click the stop `shelf_b_east`
- at the bottom: `robot2 shelf_b_east: sent`, and when it has arrived `robot2 shelf_b_east: ok`

The click publishes the same message as `send_cmd.py`: `fleet/robot2/cmd` with an `id` and
a `goal`.

## 6. A frozen bridge

Terminal 4:

```bash
pkill -STOP -f "robot_bridge.*ns:=/robot3"
```

- `robot3` turns yellow after 3 seconds: `silent`
- some seconds later gray: `offline`
- the circle stays where the last state put it: the dashboard cannot know where the robot
  really is now

```bash
pkill -CONT -f "robot_bridge.*ns:=/robot3"
```

- green again

## 7. Stop

- close the dashboard window, or `Ctrl + C` in terminal 3
- `Ctrl + C` in terminals 2 and 1, `pkill mosquitto`

## What the dashboard does not know

- it draws the last position it was told, not the true one: up to a second and 0.15 m old,
  and older when a robot is silent
- the battery is the computed one of the bridge
- it has no idea of walls: a click on a stop is just a command, the robot's Nav2 finds the way

## Code

- `fleet/dashboard.py`: the window and the class `Fleet`
- `fleet/who.py`: the class `Roster`, which `Fleet` extends

Episode 12-1 reads this code.
