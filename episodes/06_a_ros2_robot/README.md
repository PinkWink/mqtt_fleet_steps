# 6. A ROS 2 Robot, Ready

Part 1 was MQTT without a robot. Part 2 connects one robot. In this episode the robot is set
up: ROS 2, the simulator Gazebo, the navigation stack Nav2, and a small logistics center to
drive in. No MQTT today: first we look at what a robot is like on the inside.

- install ROS 2 Jazzy, Gazebo and Nav2
- build the workspace of the course
- start the Pink Factory with one Pinky Pro robot
- the topics of the robot, and its namespace
- send the robot to a stop

Needs: Ubuntu 24.04, about 4 GB of disk space. A GPU is not required: without one Gazebo
draws with the CPU and the window is slower.

## 1. Get the code

```bash
cd ~/mqtt_fleet_steps
git pull
```

New in the repository:

| Folder | What it is |
|---|---|
| `scripts/install_ros2.sh` | installs ROS 2 Jazzy, Nav2, Gazebo and the build tools |
| `ros2_ws/src/pinky_pro` | the robot Pinky Pro for Gazebo: description, Nav2 settings |
| `ros2_ws/src/pink_factory` | the Pink Factory: world, map, stops, launch file |

## 2. Install ROS 2

```bash
./scripts/install_ros2.sh
```

- asks for the password once; about 1,500 packages, a download of 0.9 GB, 10 to 20 minutes
- it adds the package source of ROS 2 and installs:

| Package | What it is |
|---|---|
| `ros-jazzy-ros-base` | ROS 2 Jazzy without the desktop tools |
| `ros-jazzy-navigation2`, `ros-jazzy-nav2-bringup` | Nav2: localization, planning, driving |
| `ros-jazzy-ros-gz` | Gazebo Harmonic and the bridge between Gazebo and ROS 2 |
| `ros-jazzy-xacro`, `ros-jazzy-robot-state-publisher` | the description of the robot |
| `python3-colcon-common-extensions` | the build tool colcon |

- already have ROS 2 Jazzy: the script only adds what is missing

## 3. Build the workspace

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
colcon build --symlink-install
source install/setup.bash
```

- `source /opt/ros/jazzy/setup.bash`: ROS 2 for this terminal; needed in every new terminal
- `colcon build`: four packages, a few seconds; nothing is compiled, files are put in place
- `source install/setup.bash`: our packages for this terminal

## 4. Start the factory with one robot

```bash
ros2 launch pink_factory factory.launch.py
```

- a Gazebo window opens: the Pink Factory seen from the south
- `robot1` stands in the first charging bay on the left
- wait until the terminal has printed `Managed nodes are active` twice: Nav2 is ready

| In the window | What it is |
|---|---|
| eight shelves in four rows | three narrow aisles between the rows, one crossing them in the middle |
| conveyor on the right, top | `receive`: parcels come in |
| conveyor on the right, bottom | `ship`: parcels go out |
| conveyor at the top wall | a sorting line, scenery only |
| green squares on the left | three charging bays |

What is simulated and what is not:

| | |
|---|---|
| wheels, lidar, collisions | simulated by Gazebo |
| the belts | move, parcels ride on them |
| loading and unloading | not simulated: later a parcel will jump into the bin of a robot |
| camera of the robot | switched off, the course does not use it |

## 5. Inside the robot

Terminal 2:

```bash
source /opt/ros/jazzy/setup.bash
ros2 topic list | grep -c robot1
ros2 topic list | grep -E "robot1/(scan|odom|tf|cmd_vel|amcl_pose)$"
```

```
63
/robot1/amcl_pose
/robot1/cmd_vel
/robot1/odom
/robot1/scan
/robot1/tf
```

- more than sixty topics for one robot: most of them are the inside of Nav2
- a much smaller number on the first try: the ROS 2 daemon, which answers `ros2 topic list`, had just started; run the command again
- five of them carry what happens between the simulator and Nav2:

| Topic | From | To |
|---|---|---|
| `/robot1/scan` | Gazebo: the lidar | Nav2 |
| `/robot1/odom` | Gazebo: the wheels | Nav2 |
| `/robot1/tf` | Gazebo and Nav2 | everybody who needs positions |
| `/robot1/cmd_vel` | Nav2 | Gazebo: the wheels |
| `/robot1/amcl_pose` | Nav2: where the robot is on the map | us, from episode 7 on |

- every name starts with `/robot1`: the namespace of this robot
- with three robots there will be `/robot2/...` and `/robot3/...`

## 6. Namespace, and real robots

- here all robots run on one computer, in one ROS 2 network: the namespace keeps them apart
- a real robot has its own computer; robots that share a network are usually kept apart with `ROS_DOMAIN_ID`
- different IP addresses alone do not separate ROS 2 robots: with the same domain ID they see each other
- for our fleet control the difference does not matter: it will only see MQTT topics, `fleet/robot1/...`

## 7. Send the robot to a stop

Terminal 2:

```bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
ros2 run pink_factory go robot1 receive
```

```
robot1 -> receive (x 2.05, y 1.0)
   4.9 m to go
   ...
arrived
```

- `go` asks Nav2 of `robot1` to drive to the stop `receive`: the Nav2 action `navigate_to_pose`
- Nav2 finds a way on the map, follows it, and watches the lidar on the way
- the names of the stops are in `ros2_ws/src/pink_factory/config/nodes.yaml`: `charge_1`, `receive`, `ship`, `shelf_b_east`, ...

Back to the charging bay:

```bash
ros2 run pink_factory go robot1 charge_1
```

## 8. Stop

- `Ctrl + C` in terminal 1; the Gazebo window closes
- Nav2 may print an error line while it shuts down (`process has died`); nothing is left running

## Words

| Word | Meaning |
|---|---|
| ROS 2 | the software framework inside the robot: programs (nodes) that exchange messages |
| Gazebo | the simulator: it computes wheels, lidar and collisions |
| Nav2 | the navigation stack of ROS 2: localization (AMCL), planner, controller |
| namespace | a prefix for the names of one robot, here `/robot1` |
| `ROS_DOMAIN_ID` | a number that separates ROS 2 networks |
| action | a ROS 2 request that takes time and reports progress, such as `navigate_to_pose` |
