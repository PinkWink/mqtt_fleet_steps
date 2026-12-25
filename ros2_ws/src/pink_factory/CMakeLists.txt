cmake_minimum_required(VERSION 3.8)
project(pink_factory)

find_package(ament_cmake REQUIRED)

install(
  DIRECTORY launch worlds maps config models
  DESTINATION share/${PROJECT_NAME}
)

# ros2 run pink_factory go robot1 receive   ·   ros2 run pink_factory factory_io
install(
  PROGRAMS scripts/go.py scripts/factory_io.py
  DESTINATION lib/${PROJECT_NAME}
)
install(
  PROGRAMS scripts/go.py
  DESTINATION lib/${PROJECT_NAME}
  RENAME go
)
install(
  PROGRAMS scripts/factory_io.py
  DESTINATION lib/${PROJECT_NAME}
  RENAME factory_io
)
install(
  PROGRAMS scripts/nav_up.py
  DESTINATION lib/${PROJECT_NAME}
  RENAME nav_up
)

ament_package()
