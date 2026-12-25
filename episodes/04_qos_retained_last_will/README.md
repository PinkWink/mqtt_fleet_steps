# 4. QoS, Retained Messages and the Last Will

In episode 2 a message nobody listened to was gone, and the publisher never knew. A fleet has
three versions of this problem, and MQTT has one tool for each.

| Problem | Tool | Used for |
|---|---|---|
| a program starts late and has to know the present | retained message | `connection` |
| a robot vanishes without saying goodbye | last will | `connection` |
| a robot is away for a moment when a command is sent | QoS 1 and a session the broker keeps | `cmd`, `result` |

Needs: episodes 2 and 3.

## 1. Run the broker

Terminal 1:

```bash
mosquitto
```

In this episode terminal 2 is the fleet control side and terminal 3 is the robot.

## 2. A retained message

Terminal 3, the robot says that it is there:

```bash
mosquitto_pub -t fleet/robot1/connection -m online
```

Terminal 2, the fleet control starts a moment later:

```bash
mosquitto_sub -t "fleet/+/connection" -v
```

- nothing arrives: the message was sent before the subscriber came

Terminal 3, once more with `-r`:

```bash
mosquitto_pub -t fleet/robot1/connection -m online -r
```

Terminal 2: `Ctrl + C`, then the same subscriber again:

```
fleet/robot1/connection online
```

- `-r`: retained; the broker keeps the last retained message of each topic
- every new subscriber gets it at once
- right for a state that stays true until it changes; wrong for an event such as "arrived"

## 3. The last will

Terminal 2 keeps listening. Terminal 3, a robot that stays connected, in the background:

```bash
mosquitto_sub -i robot1 -t fleet/robot1/cmd -v --will-topic fleet/robot1/connection --will-payload offline --will-retain --will-qos 1 &
```

| Option | Meaning |
|---|---|
| `--will-topic`, `--will-payload` | the message the broker shall publish if this client vanishes |
| `--will-retain` | the will is retained: it replaces `online` |
| `--will-qos 1` | the will is sent with QoS 1 |

Kill the robot without a goodbye:

```bash
kill -9 %1
```

Terminal 2:

```
fleet/robot1/connection offline
```

- the client gave the will to the broker when it connected; the broker published it when the connection broke
- after a normal disconnect the will is not sent
- a cable that is pulled is noticed later: after one and a half times the keep alive interval, 90 seconds with the default of 60

## 4. QoS

| QoS | Promise | Cost |
|---|---|---|
| 0 | at most once: sent and forgotten | nothing |
| 1 | at least once: repeated until confirmed; can arrive twice | one confirmation |
| 2 | exactly once | four packets |

Terminal 2: `Ctrl + C`. Terminal 3, the robot subscribes to its commands with QoS 1 and asks the broker to keep its session:

```bash
mosquitto_sub -i robot1 -t fleet/robot1/cmd -q 1 -c -v
```

- `-q 1`: QoS 1
- `-c`: do not start with a clean session; the broker remembers the client ID `robot1` and its subscriptions

`Ctrl + C`: the robot is away. Terminal 2 sends two commands:

```bash
mosquitto_pub -t fleet/robot1/cmd -m '{"goal": "receive"}' -q 1
mosquitto_pub -t fleet/robot1/cmd -m '{"goal": "ship"}'
```

Terminal 3, the robot comes back with the same command:

```
fleet/robot1/cmd {"goal": "receive"}
```

- the QoS 1 command waited at the broker; the QoS 0 command is gone
- a message is delivered with the lower of the two QoS: that of the publisher and that of the subscriber
- QoS is between a client and the broker, not from end to end: it does not say that the robot acted

## 5. The plan for our topics

| Topic | QoS | Retained | Why |
|---|---|---|---|
| `fleet/<robot>/connection` | 1 | yes, with a last will | the present state; must be known at any time |
| `fleet/<robot>/state` | 0 | no | sent every second; an old state is worthless |
| `fleet/<robot>/cmd` | 1 | no | must not be lost; an old command must not come back |
| `fleet/<robot>/result` | 1 | no | must not be lost |

- a retained command would be carried out again by every robot that reconnects: commands are never retained

## 6. Clean up and stop

```bash
mosquitto_pub -t fleet/robot1/connection -r -n
```

- `-n`: an empty message; retained and empty removes the retained message of the topic
- `Ctrl + C` in terminal 3 and in terminal 1
- this broker keeps nothing on disk: what it remembered is gone when it stops

## Words

| Word | Meaning |
|---|---|
| retained | the last message of a topic that the broker keeps for new subscribers |
| last will | a message a client leaves at the broker, to be published if the client vanishes |
| QoS | quality of service: how hard client and broker try to get one message across |
| session | what the broker remembers of a client ID: subscriptions and waiting QoS 1 and 2 messages |
| keep alive | the longest silence a client allows itself; the broker gives up after one and a half times of it |
