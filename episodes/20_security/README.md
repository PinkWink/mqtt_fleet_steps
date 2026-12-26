# 20. Security

Until now anybody who could reach the broker could do anything: read every message, and
send a robot wherever they liked. In this episode the broker starts to ask who is there,
and decides what each one may do.

- an open broker: what a stranger can do
- user names and passwords
- an access list: every user only its own topics
- encryption (TLS), shown with the tools of Mosquitto only

Nothing to build. New: the folder `broker/`, and some lines at the end of the two
`topics.py` files.

```bash
cd ~/mqtt_fleet_steps
git pull
```

## 0. Where we were

- `mosquitto -d` without a file: Mosquitto 2 takes connections from the same computer
  only, and asks for no name. That was enough for one computer
- robots on their own computers need a broker that listens on the network. That is one
  line in a file, and from then on the questions of this episode matter

## 1. An open broker

Terminal 1:

```bash
cd ~/mqtt_fleet_steps
mosquitto -c broker/open.conf -d
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/setup.bash
ros2 launch pink_factory factory.launch.py n:=1
```

Terminal 2 (ROS 2 sourced):

```bash
ros2 launch fleet_bridge bridges.launch.py n:=1 bridge:=robot_bridge
```

Terminal 4 plays a stranger on the network. It uses the address of the computer, not
`localhost`:

```bash
hostname -i
mosquitto_sub -h 172.17.0.2 -t "fleet/#" -v -C 2
mosquitto_pub -h 172.17.0.2 -t fleet/robot1/cmd -m '{"id": 1, "goal": "ship"}'
```

- the stranger reads the state of the robot, and the robot drives to `ship`
- nothing was broken into: the broker did what it was told to do

## 2. User names and passwords

Stop the bridge (`Ctrl + C` in terminal 2) and the broker (`pkill mosquitto`). Terminal 3,
once:

```bash
mosquitto_passwd -c -b ~/fleet_passwords robot1 pw-robot1
mosquitto_passwd -b ~/fleet_passwords operator pw-operator
mosquitto_passwd -b ~/fleet_passwords viewer pw-viewer
mosquitto -c broker/password.conf -d
```

- `~/fleet_passwords` holds a hash of each password, for the broker
- the passwords here are for practice. Real ones are long and not typed into a terminal
  that keeps a history
- `broker/password.conf` names the file with its full path, `/home/student/...`: change
  it for another user

The stranger again, terminal 4:

```bash
mosquitto_pub -h 172.17.0.2 -t fleet/robot1/cmd -m '{"id": 2, "goal": "receive"}'
```

```
Connection error: Connection Refused: not authorised.
```

Our own programs need the passwords now. They read them from a file. Terminal 3:

```bash
printf "robot1 pw-robot1\noperator pw-operator\nviewer pw-viewer\n" > ~/fleet_secrets
chmod 600 ~/fleet_secrets
```

Terminals 2 and 4:

```bash
export FLEET_SECRETS=~/fleet_secrets
```

Terminal 2, the bridge again; terminal 4, a command as before:

```bash
ros2 launch fleet_bridge bridges.launch.py n:=1 bridge:=robot_bridge     # terminal 2
python3 mqtt/send_cmd.py robot1 receive                                   # terminal 4
```

| Who a program logs in as | |
|---|---|
| a program with a client ID that is in the file | that name: the bridge of `robot1` is `robot1`, `traffic_manager.py` is `traffic_manager` |
| any other program | `$FLEET_USER`, or `operator` |

- `~/fleet_secrets` holds the passwords as they are. Whoever can read that file is that
  user. It is not in the repository
- how it is done: the last lines of `mqtt/topics.py` and `fleet_bridge/topics.py`. With
  `FLEET_SECRETS` set they wrap the client class of paho so that it logs in. The straight
  way is one line, `username_pw_set()`, wherever a client is made. We did it in the one
  file every program imports so that the files of the earlier episodes stay as they are

## 3. Every user only its own topics

With passwords every user can still do everything. Terminal 3:

```bash
pkill mosquitto
mosquitto -c broker/acl.conf -d
```

- the bridge connects again by itself, as in episode 19

`broker/acl`, shortened:

```
pattern write fleet/%u/state        # a robot writes its own state (%u: the user name)
pattern read fleet/%u/cmd           # and reads its own commands

user operator
topic write fleet/+/cmd

user viewer
topic read fleet/#
```

Terminal 4:

```bash
mosquitto_sub -u viewer -P pw-viewer -t "fleet/+/state" -C 1
mosquitto_pub -u viewer -P pw-viewer -t fleet/robot1/cmd -m '{"id": 3, "goal": "ship"}'
python3 mqtt/send_cmd.py robot1 ship
```

- `viewer` reads the state
- the command of `viewer` goes nowhere: the robot does not move. The publisher is not
  told: `mosquitto_pub` ends without an error
- the command of `operator` (the last line) is carried out

| User | May write | May read |
|---|---|---|
| `robot1`, `robot2`, ... | its own `connection`, `state`, `result` | its own `cmd`, `order` |
| `traffic_manager` | every `order` | every `connection`, `state`, `order` |
| `task_manager` | every `order` | every `connection`, `state`, `fleet/tasks/new` |
| `operator` | every `order`, `cmd`, `fleet/tasks/new` | every `result` |
| `viewer` | nothing | everything under `fleet/` |

- a robot that is taken over can lie about itself, but it cannot command another robot

## 4. Encryption

User names and passwords travel as they are; so does every message. Anybody on the way
can read them. TLS encrypts the connection. Once:

```bash
mkdir ~/fleet_tls && cd ~/fleet_tls
openssl req -x509 -newkey rsa:2048 -nodes -days 365 -keyout ca.key -out ca.crt -subj "/CN=fleet course CA"
openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj "/CN=localhost"
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 365 -out server.crt
```

```bash
cd ~/mqtt_fleet_steps
pkill mosquitto
mosquitto -c broker/tls.conf -d
mosquitto_sub -h localhost -p 8883 --cafile ~/fleet_tls/ca.crt -u viewer -P pw-viewer -t "fleet/#" -v &
mosquitto_pub -h localhost -p 8883 --cafile ~/fleet_tls/ca.crt -u operator -P pw-operator -t fleet/robot1/cmd -m hello
```

- `ca.crt` says whom to trust; a client that has it knows it talks to the right broker
- the certificate is made for the name `localhost`: for a broker on another computer it
  has to carry that computer's name
- the programs of this course do not use TLS: with `tls.conf` they cannot connect

## What this does not do

| | |
|---|---|
| the programs do not speak TLS | passwords and messages of our programs travel unencrypted |
| passwords in a plain file | `~/fleet_secrets`; a robot that is stolen gives away its password |
| a refused program says nothing | our programs do not look at the answer of the broker when they connect: with a wrong password they just stay silent |
| no check of what a message says | a user that may write `order` may write any order |
| one certificate authority made by hand | no way to take a certificate back |
| the broker itself | whoever runs the broker can read and write everything |

## Words

| Word | Meaning |
|---|---|
| authentication | finding out who a client is: user name and password |
| authorization | deciding what that user may do: the access list |
| ACL | access control list |
| TLS | encryption of the connection, and a way for the client to check who the broker is |

## Code

- `broker/open.conf`, `broker/password.conf`, `broker/acl.conf`, `broker/acl`,
  `broker/tls.conf`
- the last lines of `mqtt/topics.py` and of
  `ros2_ws/src/fleet_bridge/fleet_bridge/topics.py`
