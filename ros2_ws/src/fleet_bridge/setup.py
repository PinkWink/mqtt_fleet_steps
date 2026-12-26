from setuptools import setup

package_name = "fleet_bridge"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", ["launch/bridges.launch.py"]),
        ("share/" + package_name + "/config", ["config/mqtt_client_robot1.yaml"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="PinkLAB",
    maintainer_email="todo@todo.todo",
    description="The bridge node of one robot: ROS 2 inside, MQTT to the fleet control.",
    license="PolyForm-Noncommercial-1.0.0",
    entry_points={
        "console_scripts": [
            "state_bridge = fleet_bridge.state_bridge:main",
            "robot_bridge = fleet_bridge.robot_bridge:main",
            "order_bridge = fleet_bridge.order_bridge:main",
            "edge_bridge = fleet_bridge.edge_bridge:main",
            "keep_bridge = fleet_bridge.keep_bridge:main",
        ],
    },
)
