# 18. Our Messages and VDA 5050

Since episode 13 our order and our state have borrowed names from VDA 5050. This
episode puts the two side by side: what is the same, what is simpler here, what is
missing. Nothing new to run.

Compared with: the document and the JSON schemas in the repository
`github.com/VDA5050/VDA5050`, branch `main`, which states version 3.0.1 (read in
December 2026). Older versions differ in names and fields.

## What VDA 5050 is

- an interface between a fleet control and mobile robots of different makers: MQTT topics
  and JSON messages
- the document says what it leaves out: the logic of traffic management, with routing,
  priorities and resolving deadlocks. That is the part episodes 13 to 17 built

## Topics

| | Here | VDA 5050 |
|---|---|---|
| name of a topic | `fleet/<robot>/<what>` | `<interface>/<major version>/<manufacturer>/<serial number>/<topic>`, for example `vda5050/v3/KIT/0001/order` |
| `order` | yes | yes |
| `state` | yes | yes |
| `connection` | yes | yes |
| `instantActions` | no | yes: actions outside an order, such as `cancelOrder` |
| `factsheet` | no | yes: what the robot is and can do |
| `visualization` | no | optional: position at a high rate |
| `cmd`, `result`, `fleet/tasks/new` | ours | not part of it |

## QoS, retained, timing

| | Here | VDA 5050 |
|---|---|---|
| `order` | QoS 1 | QoS 0 |
| `state` | QoS 0, once per second | QoS 0, when something relevant changes and at least every 30 seconds |
| `connection` | QoS 1, retained, text `online` / `offline` | QoS 1, retained, JSON with `connectionState`: `ONLINE`, `OFFLINE`, `HIBERNATING`, `CONNECTION_BROKEN` |
| last will | `offline` | `CONNECTION_BROKEN`: a lost robot and a robot that said goodbye can be told apart |

## The order

| Field | Here | VDA 5050 |
|---|---|---|
| `orderId`, `orderUpdateId` | yes | required |
| `headerId`, `timestamp`, `version`, `manufacturer`, `serialNumber` | no | required in every message |
| `nodes`: `nodeId`, `sequenceId`, `released`, `actions` | yes (the first order from the task manager has no `released`) | all four required |
| `nodePosition` (`x`, `y`, `mapId`) | no: the robot looks the node up in its own file | optional; needed when the robot does not know the node |
| `edges`: `edgeId`, `sequenceId`, `released` | yes | required, with `actions` |
| `edges`: `startNodeId`, `endNodeId` | ours | not in the schema of 3.0.1: the `sequenceId` tells which nodes an edge joins |
| `sequenceId` | nodes even, edges odd | the same rule |
| action: `actionId`, `actionType` | yes | required, with `blockingType` (`NONE`, `SOFT`, `SINGLE`, `HARD`) |
| `actionType` `pick`, `drop` | yes | predefined names |

## The order update

| | Here | VDA 5050 |
|---|---|---|
| what an update is | the same `orderId`, a higher `orderUpdateId` | the same |
| released and not released | `released` true / false | the same: base and horizon |
| what an update carries | the whole order, every time | only what is new: it starts with the last released node of the order before and goes on from there |
| after a node that is not released | episode 17 lists later stops without the way to them | nodes and edges in one unbroken row; nothing released after something not released |
| an update with a lower `orderUpdateId` | ignored without a word | rejected, with an error in the state |
| who sends | task manager and traffic manager, on the same topic | one fleet control |

## The state

| Field | Here | VDA 5050 |
|---|---|---|
| `orderId`, `lastNodeId` | yes | required, with `orderUpdateId` and `lastNodeSequenceId` |
| `nodeStates` | a list of names | a list of objects: `nodeId`, `sequenceId`, `released` |
| `edgeStates` | no | required |
| `actionStates`: `actionId`, `actionStatus` | yes: `WAITING`, `RUNNING`, `FINISHED`, `FAILED` | required; three more values: `INITIALIZING`, `PAUSED`, `RETRIABLE` |
| position | `x`, `y`, `yaw` | `mobileRobotPosition`, optional |
| battery | `battery`, a number we compute | `powerSupply`: `stateOfCharge`, `charging` required |
| moving | `status`: `moving` / `idle` | `driving`: true / false, required |
| `errors` | a list of sentences | a list of objects: `errorType`, `errorLevel` (`WARNING`, `URGENT`, `CRITICAL`, `FATAL`) |
| `operatingMode`, `safetyState`, `instantActionStates` | no | required |
| `load` | the name of one parcel | `loads`: a list of objects |
| `goal` | ours | not part of it |

## What a robot here cannot do

- an order cannot be cancelled. VDA 5050 asks every robot to support `cancelOrder`,
  `startPause` and `stopPause`
- no factsheet: the fleet control cannot ask what a robot is
- no emergency stop and no operating mode in the state

## So

- the shape is borrowed: `order`, `state`, `connection`, nodes and edges with `released`,
  `sequenceId`, `orderUpdateId`, action states
- it is not an implementation: a fleet control that speaks VDA 5050 could not drive these
  robots, and these programs could not drive a VDA 5050 robot
- what is the same is the idea: the fleet control knows the graph and sends the way piece
  by piece; the robot reports where it is and what it has done; how robots are kept apart
  is left to the fleet control
