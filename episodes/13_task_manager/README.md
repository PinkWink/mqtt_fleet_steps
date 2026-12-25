# 13. A Task Manager

Part 4: the fleet control starts to decide. Until now a person sent every command. In this
episode a program does it: it takes transport tasks, picks a robot for each and sends it
an order. And for the first time the robots carry something.

- the bridge node learns to carry out an order: stops with actions
- the task manager: a queue, a free robot, an order
- three tasks, three parcels from `receive` to `ship`
- the state tells how far an order is

## 1. Get the code and build

```bash
cd ~/mqtt_fleet_steps
git pull
source /opt/ros/jazzy/setup.bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

- new: `fleet_bridge/order_bridge.py`, the bridge node that carries out orders
- new: `fleet/task_manager.py`

## 2. Robots, and bridges that take orders

Terminal 1, in `ros2_ws`:

```bash
mosquitto -d
ros2 launch pink_factory factory.launch.py n:=3
```

Terminal 2, when `Nav2 is active for every robot` has come:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/mqtt_fleet_steps/ros2_ws
source install/setup.bash
ros2 launch fleet_bridge bridges.launch.py n:=3 bridge:=order_bridge
```

- `bridge:=order_bridge`: the third bridge node; it still sends the state and takes
  commands, and now it takes orders too

In the Gazebo window: two parcels wait on the receiving belt on the right.

## 3. The task manager

Terminal 3:

```bash
cd ~/mqtt_fleet_steps
python3 fleet/task_manager.py
```

```
15:00:01  task manager: waiting for tasks
```

Terminal 4:

```bash
cd ~/mqtt_fleet_steps
mosquitto_sub -t "fleet/+/order" -C 1 > order.json &
python3 fleet/task_manager.py add 3
```

- the first line keeps the next order in a file, to look at it in a moment
- `add 3`: three tasks; they travel over MQTT too, on the topic `fleet/tasks/new`

Terminal 3:

```
15:00:10  queue: T001 T002 T003
15:00:11  T001 -> robot1   queue: T002 T003
```

In the Gazebo window `robot1` drives to `receive`, a parcel appears in its bin, it drives to
`ship`, the parcel is on the shipping belt and rides out, and the robot drives home.

## 4. The order

Terminal 4:

```bash
python3 -m json.tool order.json
```

```
{
    "orderId": "T001",
    "orderUpdateId": 0,
    "nodes": [
        {
            "nodeId": "receive",
            "sequenceId": 0,
            "actions": [
                {
                    "actionId": "T001-pick",
                    "actionType": "pick"
                }
            ]
        },
        ...
```

| In the order | Meaning |
|---|---|
| `orderId` | the name of the order; here the name of the task |
| `nodes` | the stops, in the order in which the robot visits them |
| `actions` | what to do at a stop: `pick`, `drop`, or nothing |
| `edges` | the ways between the nodes; empty for now, the robot finds its own way |

- one message for the whole trip, instead of three commands
- the names and the shape follow VDA 5050, a standard for the talk between a fleet control
  and its vehicles. We use a small part of it: this is not a VDA 5050 implementation.
  Episode 18 compares the two.

## 5. The state of an order

Terminal 4, while a robot is on its way:

```bash
mosquitto_sub -t fleet/robot1/state -C 1 | python3 -m json.tool
```

| New in the state | Meaning |
|---|---|
| `orderId` | the order the robot is carrying out, or `null` |
| `lastNodeId` | the stop it reached last |
| `nodeStates` | the stops still to do |
| `actionStates` | every action of the order: `WAITING`, `RUNNING`, `FINISHED` or `FAILED` |
| `load` | the parcel in the bin, or `null` |
| `errors` | why an order was refused or failed |

- there is no `result` for an order: the fleet control reads the progress from the state
- the task manager counts a task as done when the robot no longer shows its `orderId`

## 6. Who gets the next task

Terminal 3, after a while:

```
15:00:58  T002 -> robot2   queue: T003
15:02:10  T001 done (robot1)
15:02:35  T003 -> robot1   queue: -
```

| Rule of this task manager | Why |
|---|---|
| a robot must be `ok` and without an order | it can be reached and has nothing to do |
| the first free robot, by name | simple; episode 14 chooses the nearest |
| the next robot starts only when the one before has dropped its parcel | nobody keeps the robots apart yet: two of them at `receive` block each other. That is episodes 15 to 17 |
| a task whose order failed goes back into the queue | another try, with any robot |

- with these rules `robot3` may never get a task: `robot1` is free again before it is
  needed

## 7. Stop

- `Ctrl + C` in terminals 3, 2 and 1, `pkill mosquitto`

## What is real and what is not

| | |
|---|---|
| driving | simulated: Nav2 and Gazebo, one Nav2 goal per stop |
| the belts | simulated: parcels ride on them |
| `pick` and `drop` | not simulated: the factory moves the parcel into the bin and out of it in one jump; a real robot would need a lift, a gripper or a person |
| VDA 5050 | the shape of order and state only, and only a part: no edges yet, no order updates, no instant actions |

## Words

| Word | Meaning |
|---|---|
| task | what has to be done: one parcel from `receive` to `ship` |
| order | what one robot is told: stops and actions |
| action | something a robot does at a stop: `pick`, `drop` |
| VDA 5050 | a standard interface between a fleet control and automated guided vehicles, over MQTT with JSON |

## Code

- `fleet/task_manager.py`
- `ros2_ws/src/fleet_bridge/fleet_bridge/order_bridge.py`

Episode 13-1 reads this code.
