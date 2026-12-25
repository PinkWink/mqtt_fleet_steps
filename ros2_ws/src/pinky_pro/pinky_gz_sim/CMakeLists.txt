cmake_minimum_required(VERSION 3.8)
project(pinky_gz_sim)

find_package(ament_cmake REQUIRED)

# models used by the worlds: the shelf
install(
  DIRECTORY
    models
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
