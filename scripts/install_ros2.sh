#!/usr/bin/env bash
# Install ROS 2 Jazzy, Gazebo Harmonic, Nav2 and the build tools on Ubuntu 24.04.
# Adds the package source of ROS 2, then installs the packages this course needs.
#     ./scripts/install_ros2.sh
set -e
if [ "$(. /etc/os-release && echo "$VERSION_CODENAME")" != "noble" ]; then
  echo "This script is written for Ubuntu 24.04 (noble)."; exit 1
fi

echo "== 1/2  the package source of ROS 2"
sudo apt update
sudo apt install -y curl ca-certificates
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu noble main" \
  | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null
sudo apt update

# one command for all of it: the password is asked only once, at the start of the script
echo "== 2/2  ROS 2 Jazzy, Nav2, Gazebo and its bridge, the build tools"
sudo apt install -y \
  ros-jazzy-ros-base ros-jazzy-navigation2 ros-jazzy-nav2-bringup ros-jazzy-ros-gz \
  ros-jazzy-xacro ros-jazzy-robot-state-publisher ros-jazzy-rviz2 \
  python3-colcon-common-extensions python3-yaml python3-paho-mqtt build-essential cmake

echo
echo "Done. In every new terminal:   source /opt/ros/jazzy/setup.bash"
