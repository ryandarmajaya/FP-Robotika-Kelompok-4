# Robot Penghindar Halangan dengan LiDAR

Robot differential drive yang dilengkapi LiDAR 360° dan bergerak otomatis
menghindari halangan di dalam arena Gazebo kustom.

Repo ini di-clone sebagai folder `src` di dalam workspace ROS 2 (`~/ros2_ws/src`).

```
~/ros2_ws/
├── build/ install/ log/                     # hasil colcon (di luar repo)
└── src/                                     # <- repo ini
    ├── README.md
    └── lidar_avoider/
        ├── package.xml, setup.py, setup.cfg
        ├── resource/lidar_avoider
        ├── lidar_avoider/obstacle_avoider.py    # node Python: /scan -> /cmd_vel
        ├── urdf/robot.urdf.xacro                # robot + plugin DiffDrive, JointStatePublisher, sensor gpu_lidar
        ├── worlds/obstacle_world.sdf            # arena 10x10 m: dinding, kotak, pilar
        ├── launch/sim.launch.py                 # Gazebo + spawn + bridge + RSP + avoider (+ RViz)
        ├── config/gz_bridge.yaml                # pemetaan topic Gazebo <-> ROS 2
        ├── config/avoider_params.yaml           # parameter algoritma
        ├── config/view.rviz                     # konfigurasi RViz
        └── test/                                # flake8 & pep257
```

## Dependensi

| Komponen | Versi / paket |
|---|---|
| OS | Ubuntu 24.04 |
| ROS 2 | Jazzy (`ros-jazzy-desktop`) |
| Simulator | Gazebo Harmonic (gz-sim 8), terpasang lewat `ros-jazzy-ros-gz` |
| Paket ROS | `ros_gz_sim`, `ros_gz_bridge`, `robot_state_publisher`, `xacro`, `rviz2`, `rclpy`, `sensor_msgs`, `geometry_msgs` |
| Build | `colcon` (`python3-colcon-common-extensions`) |

## Menjalankan

### 1. Clone repo ke workspace

```bash
mkdir -p ~/ros2_ws && cd ~/ros2_ws
git clone https://github.com/ryandarmajaya/FP-Robotika-Kelompok-4.git src
```

### 2. Build workspace

```bash
cd ~/ros2_ws
source /opt/ros/jazzy/setup.bash
colcon build
source install/setup.bash
```

### 3. Jalankan launch file

```bash
ros2 launch lidar_avoider sim.launch.py
```

## Screenshot

![alt text](assets/image-1.png)
![alt text](assets/image-2.png)

# Debug

Jika visualize lidar gazebo tidak menempel pada lidar robot, cukup jalankan launch file sekali lagi di terminal berbeda.