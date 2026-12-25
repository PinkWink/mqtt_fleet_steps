# 5. MQTT in Python

Until now every message was typed by hand. A robot and a fleet control program are programs,
so in this episode the same things are done from Python: connect, subscribe, publish, a last
will. At the end a robot that is only arithmetic takes a command and reports back.

- the Python client library paho-mqtt
- a subscriber: `mqtt/listen.py`
- a robot without a robot: `mqtt/fake_robot.py`
- a command and its result: `mqtt/send_cmd.py`

Needs: episodes 2 to 4.

## 1. Install and get the code

```bash
sudo apt install -y python3-paho-mqtt git
git clone https://github.com/PinkWink/mqtt_fleet_steps.git
cd mqtt_fleet_steps
```

- `python3-paho-mqtt`: the Eclipse Paho client, version 1.6.1 on Ubuntu 24.04
- the course uses this version from the package manager everywhere: ROS 2 uses the Python of the system, and so do we
- version 2 of the library, installed with pip, changed the callbacks; the code of this course is written for 1.6

## 2. The files

| File | What it is |
|---|---|
| `mqtt/topics.py` | the topic plan of episodes 3 and 4: names and QoS in one place |
| `mqtt/listen.py` | prints connection, state and result of every robot |
| `mqtt/fake_robot.py` | speaks the MQTT side of a robot; position and battery are computed |
| `mqtt/send_cmd.py` | sends one command and waits for its result |

## 3. Broker and a listener

Terminal 1, the broker in the background and the robot later:

```bash
mosquitto -d
```

- `-d`: daemon, the broker runs in the background and prints nothing
- nothing is printed even if the start fails: if a broker already runs as a service (episode 2, step 3), port 1883 is taken; `pgrep -a mosquitto` shows which one is running

Terminal 2:

```bash
cd ~/mqtt_fleet_steps
python3 mqtt/listen.py
```

```
connected to localhost:1883, listening to fleet/+/...
```

## 4. A robot without a robot

Terminal 1:

```bash
cd ~/mqtt_fleet_steps
python3 mqtt/fake_robot.py robot1
```

Terminal 2 shows:

```
robot1  connection online
robot1  state      x  -2.70  y   0.00  battery 100.0 %  idle
robot1  state      x  -2.70  y   0.00  battery 100.0 %  idle
```

- `connection` once, `state` once per second
- the position and the battery are computed in `fake_robot.py`; there is no simulator behind it
- from episode 7 on a ROS 2 robot in Gazebo takes this place and uses the same topics

## 5. A command and its result

Terminal 3:

```bash
cd ~/mqtt_fleet_steps
python3 mqtt/send_cmd.py robot1 receive
```

```
sent to robot1: {'id': 72924, 'goal': 'receive'}
result: {'id': 72924, 'goal': 'receive', 'ok': True}
```

| Where | What appears |
|---|---|
| terminal 1, the robot | `robot1 got cmd ...`, about 25 seconds later `robot1 result ...` |
| terminal 2, the listener | `status` changes to `moving`, `x` and `y` change, then the `result` |
| terminal 3 | waits until the result with the same `id` arrives |

- the `id` ties a result to its command
- the fake robot knows three goals: `charge`, `receive`, `ship`; it moves in a straight line at 0.2 m/s

A goal it does not know:

```bash
python3 mqtt/send_cmd.py robot1 nowhere
```

```
result: {'id': 72949, 'goal': 'nowhere', 'ok': False, 'error': 'unknown goal'}
```

## 6. The robot leaves

- terminal 1: `Ctrl + C`; terminal 2 shows `robot1  connection offline`: the robot said goodbye itself
- start it again and kill it from terminal 3:

```bash
pkill -9 -f fake_robot.py
```

- terminal 2 shows `offline` again: this time the broker published the last will

## 7. Stop

- `Ctrl + C` in terminal 2
- the broker runs in the background:

```bash
pkill mosquitto
```

## The paho-mqtt calls used

| Call | What it does |
|---|---|
| `mqtt.Client(client_id=..., clean_session=False)` | a client; with a fixed ID the broker keeps its session |
| `client.will_set(topic, payload, qos, retain)` | the last will; before `connect` |
| `client.connect(host, port, keepalive)` | connect to the broker |
| `client.on_connect`, `client.on_message` | functions the library calls: connected, a message arrived |
| `client.subscribe(topic, qos)` | in `on_connect`, so that it is repeated after a reconnect |
| `client.publish(topic, payload, qos, retain)` | send a message |
| `client.loop_forever()` | handle the network until the program ends |
| `client.loop_start()` | handle the network in a thread; the program does its own work |

Episode 5-1 reads the four files.
