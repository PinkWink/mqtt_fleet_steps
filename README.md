# Fleet Control for ROS 2 Robots with MQTT, Step by Step

Code for the PinkLAB video course **Fleet Control for ROS 2 Robots with MQTT, Step by Step**:
three small ROS 2 robots drive in a simulated logistics center, and a fleet control program
gives them their work. Each robot runs ROS 2 inside. Between the robots and the fleet control
there is only MQTT.

The repository grows with the episodes.

## What this is, and what it is not

- a small implementation for learning: every part is short enough to read in one sitting
- not a fleet management product; for real fleets look at tools such as Open-RMF
- the robots are simulated in Gazebo; no real robot is needed

## Needs

- Ubuntu 24.04
- from part 2 on: ROS 2 Jazzy and Gazebo (installed in episode 6); a GPU is not required

## Episodes

Each episode has a guide with its commands and tables.

| Episode | Guide |
|---|---|
| 2 | [A Broker and the First Message](episodes/02_broker_and_first_message/README.md) |
| 3 | [Topic Design](episodes/03_topic_design/README.md) |
| 4 | [QoS, Retained Messages and the Last Will](episodes/04_qos_retained_last_will/README.md) |
| 5 | [MQTT in Python](episodes/05_mqtt_in_python/README.md) |
| 6 | [A ROS 2 Robot, Ready](episodes/06_a_ros2_robot/README.md) |
| 7 | [Sending State](episodes/07_sending_state/README.md) |
| 8 | [Receiving Commands](episodes/08_receiving_commands/README.md) |
| 9 | [A Ready-Made Bridge](episodes/09_a_ready_made_bridge/README.md) |
| 10 | [Three Robots](episodes/10_three_robots/README.md) |
| 11 | [Who Is Alive?](episodes/11_who_is_alive/README.md) |
| 12 | [A Dashboard](episodes/12_dashboard/README.md) |
| 13 | [A Task Manager](episodes/13_task_manager/README.md) |
| 14 | [The Nearest Robot](episodes/14_nearest_robot/README.md) |
| 15 | [A Traffic Manager](episodes/15_traffic_manager/README.md) |
| 16 | [Deadlock](episodes/16_deadlock/README.md) |
| 17 | [Reserved Ways](episodes/17_reserved_ways/README.md) |
| 18 | [Our Messages and VDA 5050](episodes/18_vda5050/README.md) |
| 19 | [When the Connection Breaks](episodes/19_when_the_connection_breaks/README.md) |
| 20 | [Security](episodes/20_security/README.md) |
| 21 | [Everything Together](episodes/21_everything_together/README.md) |

## License

- code: [PolyForm Noncommercial License 1.0.0](LICENSE)
- guides (`README.md`, `episodes/`): [CC BY-NC 4.0](LICENSE-docs.md)
- `ros2_ws/src/pinky_pro`: a reduced copy of PinkLAB's Pinky Pro packages, Apache License 2.0 (see its `README.md`)
