# 9. A Ready-Made Bridge

We wrote our bridge node ourselves. There is a ready-made one: the ROS 2 package
`mqtt_client`. In this episode we try it on the same robot and see what it does well, and
why this course still goes on with its own bridge.

- install `ros-jazzy-mqtt-client`
- bridge two ROS 2 topics of `robot1` to MQTT: one as it is, one as JSON
- look at what arrives at the broker
- send a velocity from outside, straight to the wheels
- compare with our bridge

## 1. Install and get the settings

```bash
sudo apt install -y ros-jazzy-mqtt-client
cd ~/mqtt_fleet_steps
git pull
```

- `mqtt_client` is made by the Institute for Automotive Engineering of RWTH Aachen University
- new in the repository: `ros2_ws/src/fleet_bridge/config/mqtt_client_robot1.yaml`

## 2. Broker and factory

Terminal 1:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
mosquitto -d
ros2 launch pink_factory factory.launch.py
```

## 3. Start mqtt_client

Terminal 2:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
ros2 launch mqtt_client standalone.launch.xml params_file:=src/fleet_bridge/config/mqtt_client_robot1.yaml
```

```
[mqtt_client]: Bridging ROS topic '/robot1/odom' to MQTT topic 'ros/robot1/odom'
[mqtt_client]: Bridging ROS topic '/robot1/amcl_pose' to MQTT topic 'ros/robot1/amcl_pose' as json string
[mqtt_client]: Bridging MQTT topic 'ros/robot1/cmd_vel' containing json messages to ROS topic '/robot1/cmd_vel'
[mqtt_client]: Connected to broker at 'tcp://localhost:1883'
```

- no code: the settings file says which ROS 2 topic goes to which MQTT topic, and back

| In the settings | ROS 2 topic | MQTT topic | How |
|---|---|---|---|
| `ros2mqtt` | `/robot1/odom` | `ros/robot1/odom` | as it is |
| `ros2mqtt` | `/robot1/amcl_pose` | `ros/robot1/amcl_pose` | as JSON, retained |
| `mqtt2ros` | `/robot1/cmd_vel` | `ros/robot1/cmd_vel` | from JSON |

## 4. What arrives at the broker

Terminal 3:

```bash
mosquitto_sub -t "ros/#" -F "%t %l bytes" -W 3 | sort | uniq -c
```

```
Timed out
      1 ros/robot1/amcl_pose 453 bytes
    150 ros/robot1/odom 724 bytes
```

- `-F "%t %l bytes"`: print the topic and the length of the payload, not the payload
- `-W 3`: stop after three seconds; `sort | uniq -c` counts equal lines
- `odom`: about 150 messages in three seconds, 50 per second, as often as ROS 2 publishes it;
  fewer if the simulation runs slower than real time

The odometry message itself:

```bash
mosquitto_sub -t ros/robot1/odom -C 1 | od -c | head -4
```

```
0000000  \0 001  \0  \0 034  \0  \0  \0  \0 354   `   ! 005  \0  \0  \0
0000020   o   d   o   m  \0  \0  \0  \0 017  \0  \0  \0   b   a   s   e
0000040   _   f   o   o   t   p   r   i   n   t  \0  \0   }   b 203   X
```

- `od -c` prints bytes one by one
- the bytes of the ROS 2 message, as ROS 2 puts them on its own network; the words `odom`
  and `base_footprint` are the frame names inside
- only a program that knows the ROS 2 type `nav_msgs/msg/Odometry` can read this: in
  practice a second `mqtt_client` on another ROS 2 computer

The pose, bridged as JSON:

```bash
mosquitto_sub -t ros/robot1/amcl_pose -C 1
```

```
{"header":{"stamp":{"sec":6,"nanosec":400000000},"frame_id":"map"},"pose":{"pose":{"position":{"x":-2.7,"y":1.2,"z":0.0},"orientation":{"x":0.0,"y":0.0,"z":0.0,"w":1.0}},"covariance":[...36 numbers...]}}
```

- readable without ROS 2, but still the ROS 2 message: header, quaternion, covariance
- our state says the same in one short line: `{"x": -2.7, "y": 1.2, "yaw": 0.0, ...}`

## 5. A velocity from outside

Terminal 3:

```bash
mosquitto_pub -t ros/robot1/cmd_vel -m '{"linear": {"x": 0.1}}'
```

- the robot drives forward at 0.1 m/s, and keeps driving
- `cmd_vel` is a velocity, not a goal: nothing says when to stop, Nav2 is not asked, and
  nobody watches for obstacles

Stop it after a few seconds. After about ten seconds the robot reaches the first shelf and
runs into it: nothing stops it.

```bash
mosquitto_pub -t ros/robot1/cmd_vel -m '{"linear": {"x": 0.0}}'
```

## 6. Two bridges compared

| | `mqtt_client` | our `robot_bridge` |
|---|---|---|
| what travels | ROS 2 messages, as they are or as JSON | our own small messages |
| set up with | a settings file | Python code |
| the other side needs | ROS 2 knowledge, or ROS 2 itself | an MQTT client and JSON |
| how often | as often as the ROS 2 topic | once per second |
| a command | any ROS 2 topic, such as a velocity | a stop name; an answer with `ok` or `error` |
| online / offline | only if a last will is set up in the settings | `connection`, with a last will |

- `mqtt_client` is the right tool to connect ROS 2 with ROS 2 across networks: robots
  to a ROS 2 control room, or two sites
- this course builds a fleet control that knows nothing about ROS 2: it needs a small
  vocabulary, the same for every robot, so we go on with our own bridge

## 7. Stop

- `Ctrl + C` in terminals 2 and 1, `pkill mosquitto`

## Words

| Word | Meaning |
|---|---|
| `mqtt_client` | a ROS 2 package that copies ROS 2 topics to MQTT topics and back |
| serialized message | a ROS 2 message as a row of bytes, the form in which it travels |
| `cmd_vel` | the velocity command of a mobile robot: forward speed and turning speed |
