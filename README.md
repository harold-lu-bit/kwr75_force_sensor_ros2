# KWR75 Force Sensor ROS2

This repository contains ROS2 packages for the Six Axis Force/Torque Sensor KWR75 Series integrated with ros2_control.

- `kwr75_ft_driver`: ros2_control hardware plugin, controller config, calibration config, and runtime launch files.
- `kwr75_ft_description`: URDF/Xacro, mesh, RViz config, and visualization launch files.

Currently tested on Ubuntu 22.04 and ROS2 Humble only.

## Installation

1. Source ROS2 Humble:
   ```bash
   source /opt/ros/humble/setup.bash
   ```

2. Clone the repository into your ROS2 workspace:
   ```bash
   cd /path/to/your_ros2_ws/src
   git clone -b humble https://github.com/harold-lu-bit/kwr75_force_sensor_ros2.git
   ```

3. Install dependencies using rosdep:
   ```bash
   rosdep install -i --from-path . --rosdistro humble -y
   ```

4. Build the packages:
   ```bash
   colcon build
   ```

5. Source the setup files:
   ```bash
   source /path/to/your_ros2_ws/install/local_setup.bash
   ```

## Configuration

1. Find the port that the sensor is currently binding to, e.g., `ttyUSB0`.
2. Run the following command to obtain the serial number:
   ```bash
   udevadm info --name=/dev/ttyUSB0 --attribute-walk | grep serial
   ```
   Use the first serial number that shows up; the format should look similar to `FT6S4DSP`.

3. Edit the udev rules file:
   ```bash
   sudo nano /etc/udev/rules.d/99-kwr75-force-sensor.rules
   ```
   Add the following line, replacing `<serial number here>` with your sensor's serial number:
   ```bash
   SUBSYSTEM=="tty", ATTRS{serial}=="<serial number here>", ENV{ID_MM_DEVICE_IGNORE}="1", ATTR{device/latency_timer}="1", SYMLINK+="robot/kwr75_force_sensor"
   ```

4. Apply the changes:
   ```bash
   sudo udevadm control --reload && sudo udevadm trigger
   ```

## Usage

Launch the driver with the following command:
```bash
ros2 launch kwr75_ft_driver kwr75_control.launch.py com_port:=/dev/robot/kwr75_force_sensor
```

To view the URDF, use:
```bash
ros2 launch kwr75_ft_description view_robot.launch.py
```

## Sensor Calibration (Bias Removal)

This driver supports zero-bias **removal** for the force/torque sensor. You can provide a calibration file containing the sensor's bias values, and the driver will automatically subtract these from the raw readings.

1. Create a calibration YAML file (see `kwr75_ft_driver/config/calibration.yaml` for format):
   ```yaml
   force_bias:
     - 10.284862912558268   # X-axis force bias (N)
     - 0.2708796006098044   # Y-axis force bias (N)
     - 1.7474068573272128   # Z-axis force bias (N)
   torque_bias:
     - -0.021352942969205597  # X-axis torque bias (Nm)
     - -0.35545900726083224   # Y-axis torque bias (Nm)
     - 0.01094880998814536    # Z-axis torque bias (Nm)
   ```

2. In your URDF/Xacro, add the `calibration_file` parameter:
   ```xml
   <xacro:kwr75_force_sensor_ros2_control 
     name="kwr75_force_sensor"
     prefix="ft_"
     com_port="/dev/ttyUSB0"
     calibration_file="$(find kwr75_ft_driver)/config/calibration.yaml"
   />
   ```

## How it Works

This driver utilizes the serial_driver package from [ros-drivers](https://github.com/ros-drivers/transport_drivers) to interface with the sensor via serial communication. The code follows the datasheet in `kwr75_ft_driver/KWR75-RS422.pdf`. It starts by sending the start command `0x48 AA 0D 0A`, which commands the sensor to send data at 1 kHz. Then, it starts a thread to continuously read data from the sensor and convert it into force-torque values as specified in the datasheet.
