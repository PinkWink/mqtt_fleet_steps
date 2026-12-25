# Pinky Pro for Gazebo

The three packages here are a reduced copy of PinkLAB's Pinky Pro repository,
<https://github.com/pinklab-art/pinky_pro> (Apache License 2.0, see `LICENSE`): only what the
simulation in Gazebo needs. The code for the real robot (motors, IMU, LED, display) is not here.

Changed for this course:

- `pinky_description`: a topic prefix separate from the frame prefix, an argument that leaves
  the camera out, an optional cargo bin (`cargo_bin.urdf.xacro`)
- `pinky_navigation`: `gz_bringup_launch.xml` works with a namespace
- `pinky_gz_sim`: only the shelf model
