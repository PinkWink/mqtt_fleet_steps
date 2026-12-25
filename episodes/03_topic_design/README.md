# 3. Topic Design

A topic is only a name, and the broker accepts any name. With three robots and a fleet control
program the names need a plan: who sends what, and under which name. In this episode the plan
is made and tried out by hand.

- the levels of a topic and the two wildcards, `+` and `#`
- the topic tree of this course: `fleet/<robot>/<what>`
- JSON as the payload
- three mistakes that produce no error message

Needs: episode 2 (the broker Mosquitto and its clients).

## 1. The topic tree of this course

```
fleet
├── robot1
│   ├── connection      online / offline
│   ├── state           where the robot is, how it is doing
│   ├── cmd             a command for the robot
│   └── result          how a command ended
├── robot2
│   └── ...
└── robot3
    └── ...
```

| Topic | From | To | Payload |
|---|---|---|---|
| `fleet/<robot>/connection` | robot | fleet control | `online` or `offline` |
| `fleet/<robot>/state` | robot | fleet control | JSON: position, battery, status |
| `fleet/<robot>/cmd` | fleet control | robot | JSON: where to go |
| `fleet/<robot>/result` | robot | fleet control | JSON: the command and how it ended |

- level 1 `fleet`: everything of this system; other systems can use the same broker
- level 2: the robot; the same place in every topic
- level 3: what the message is; the name also tells the direction
- part 4 of the course adds `order` and the topics of the traffic manager

## 2. Rules for the names

| Rule | Example | Not |
|---|---|---|
| lower case, no spaces | `fleet/robot1/state` | `Fleet/Robot 1/State` |
| no slash in front | `fleet/robot1/state` | `/fleet/robot1/state` |
| the ID of the robot is one level | `fleet/robot1/state` | `fleet/state/robot1/x` |
| one meaning per topic | `state` and `cmd` | one topic for both directions |
| a value is not part of the name | payload `{"battery": 87}` | `fleet/robot1/battery/87` |

## 3. Run the broker

Terminal 1:

```bash
mosquitto
```

- without `-v` the broker prints only its start

## 4. One level: `+`

Terminal 2:

```bash
mosquitto_sub -t "fleet/+/state" -v
```

Terminal 3:

```bash
mosquitto_pub -t fleet/robot1/state -m '{"x": 1.2, "y": 0.5, "battery": 87}'
mosquitto_pub -t fleet/robot2/state -m '{"x": -2.7, "y": 0.0, "battery": 64}'
mosquitto_pub -t fleet/robot2/cmd -m '{"goal": "receive"}'
```

Terminal 2 shows two of the three:

```
fleet/robot1/state {"x": 1.2, "y": 0.5, "battery": 87}
fleet/robot2/state {"x": -2.7, "y": 0.0, "battery": 64}
```

- `+` stands for exactly one level: the state of every robot, and nothing else
- the quotes keep the shell from touching `+` and `#`
- the payload is JSON: text with names, so a program can pick `battery` out of it

## 5. Everything below: `#`

Terminal 2: `Ctrl + C`, then

```bash
mosquitto_sub -t "fleet/robot2/#" -v
```

Terminal 3: the same three messages again. Terminal 2 shows:

```
fleet/robot2/state {"x": -2.7, "y": 0.0, "battery": 64}
fleet/robot2/cmd {"goal": "receive"}
```

- `#` stands for every level below, and it must be the last character
- `fleet/#` is everything of the system: good for watching, too much for a program

| Filter | Matches |
|---|---|
| `fleet/+/state` | the state of every robot |
| `fleet/robot2/#` | everything of robot2 |
| `fleet/#` | everything |
| `fleet/+/cmd` | every command, to any robot |

## 6. Three mistakes without an error

Terminal 2: `Ctrl + C`, then the filter a program would use for the states:

```bash
mosquitto_sub -t "fleet/+/state" -v
```

Terminal 3:

```bash
mosquitto_pub -t /fleet/robot1/state -m lost
mosquitto_pub -t Fleet/robot1/state -m lost
mosquitto_pub -t fleet/robot1/State -m lost
```

- nothing arrives in terminal 2, and no command reports an error
- `/fleet/...` has an empty first level; `Fleet` and `State` are other names: topics are case sensitive
- a wrong topic is silent: the first thing to check when a message does not arrive

A publisher cannot use a wildcard:

```bash
mosquitto_pub -t "fleet/+/state" -m 1
```

```
Error: Invalid publish topic 'fleet/+/state', does it contain '+' or '#'?
```

## 7. Stop

- `Ctrl + C` in terminal 2 and in terminal 1

## Words

| Word | Meaning |
|---|---|
| level | one part of a topic between two slashes |
| topic filter | what a subscriber asks for: a topic, possibly with wildcards |
| `+` | wildcard for one level |
| `#` | wildcard for all levels below; only at the end |
| JSON | text format for values with names: `{"x": 1.2, "battery": 87}` |
