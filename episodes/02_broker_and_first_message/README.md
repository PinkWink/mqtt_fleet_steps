# 2. A Broker and the First Message

One robot can be watched by hand. Three robots and a fleet control program need a place where
their messages meet. In this episode that place is installed and started, and the first message
goes through it.

- MQTT: publishers, subscribers and a broker between them
- install the broker Mosquitto and its command line clients
- run the broker by hand and read its log
- subscribe to a topic, publish to it
- what happens to a message nobody listens to

Needs: Ubuntu 24.04. No ROS 2 and no robot yet.

## 1. Three roles

| Role | What it does | Today |
|---|---|---|
| Broker | takes every message and passes it on to whoever asked for it | `mosquitto` |
| Subscriber | tells the broker which topics it wants | `mosquitto_sub` |
| Publisher | sends a message to a topic | `mosquitto_pub` |

- a publisher and a subscriber never talk to each other: each knows only the address of the broker
- a topic is a name with slashes, for example `fleet/robot1/battery`
- MQTT is an OASIS standard (ISO/IEC 20922); the broker listens on TCP port 1883

## 2. Install

```bash
sudo apt update
sudo apt install -y mosquitto mosquitto-clients
```

- `mosquitto`: the broker, version 2.0.18 on Ubuntu 24.04
- `mosquitto-clients`: `mosquitto_sub` and `mosquitto_pub`

## 3. Stop the service

On an installed Ubuntu the package starts the broker as a service right away. We want to start
it by hand, to read its log:

```bash
sudo systemctl disable --now mosquitto
```

- `disable --now` stops the service and keeps it from starting at the next boot
- to get the service back later: `sudo systemctl enable --now mosquitto`
- in a container without systemd no service was started: skip this step (the video is recorded in such a container)

## 4. Run the broker

Terminal 1:

```bash
mosquitto -v
```

```
mosquitto version 2.0.18 starting
Using default config.
Starting in local only mode. Connections will only be possible from clients running on this machine.
Opening ipv4 listen socket on port 1883.
mosquitto version 2.0.18 running
```

- `-v`: verbose, the broker prints every packet it receives and sends
- local only mode: without a configuration file the broker accepts clients of this computer only
- the number in front of each line is the time in seconds since 1970
- `Error: Address already in use`: another broker already has port 1883, see step 3

## 5. Subscribe

Terminal 2:

```bash
mosquitto_sub -i listener -t fleet/robot1/battery -v
```

| Option | Meaning |
|---|---|
| `-i listener` | the client ID: the name of this client at the broker |
| `-t fleet/robot1/battery` | the topic |
| `-v` | print the topic in front of each message |

The log of the broker in terminal 1:

```
New client connected from ::1:46636 as listener (p2, c1, k60).
Received SUBSCRIBE from listener
	fleet/robot1/battery (QoS 0)
```

- the subscriber prints nothing yet: it waits
- `::1` is this computer (IPv6); the address `127.0.0.1` means the same in IPv4

## 6. Publish

Terminal 3:

```bash
mosquitto_pub -i robot1 -t fleet/robot1/battery -m 87
mosquitto_pub -i robot1 -t fleet/robot1/battery -m 86
```

| Where | What appears |
|---|---|
| terminal 2, the subscriber | `fleet/robot1/battery 87`, then `fleet/robot1/battery 86` |
| terminal 1, the broker | `Received PUBLISH from robot1`, then `Sending PUBLISH to listener` |

- `-m` is the message, the payload: here two bytes, the characters `8` and `7`
- `mosquitto_pub` connects, publishes one message and disconnects
- nobody created the topic beforehand: a topic exists as soon as someone uses its name

## 7. A message nobody listens to

- terminal 2: `Ctrl + C` stops the subscriber
- terminal 3: publish once more

```bash
mosquitto_pub -i robot1 -t fleet/robot1/battery -m 85
```

- terminal 2: start the subscriber again

```bash
mosquitto_sub -i listener -t fleet/robot1/battery -v
```

- nothing arrives: the broker passed `85` on to nobody and did not keep it
- the publisher got no error: it cannot tell whether anyone listened
- episode 4 shows the three tools against this: retained messages, QoS and the last will

## 8. Stop

- `Ctrl + C` in terminal 2, then in terminal 1
- with the broker gone, a client says so:

```bash
mosquitto_pub -i robot1 -t fleet/robot1/battery -m 84
```

```
Error: Connection refused
```

## Words

| Word | Meaning |
|---|---|
| broker | the program in the middle that passes messages on |
| topic | the name a message is published to |
| payload | the content of a message; for the broker just bytes |
| client ID | the name of a client at the broker; two clients with the same ID cannot be connected at once |
