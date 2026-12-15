import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, \
    RegisterEventHandler, SetEnvironmentVariable, Shutdown, TimerAction
from launch.conditions import IfCondition, UnlessCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, NotEqualsSubstitution, \
    PathJoinSubstitution, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg = get_package_share_directory('lidar_avoider')
    ros_gz_sim = get_package_share_directory('ros_gz_sim')

    world = LaunchConfiguration('world')
    headless = LaunchConfiguration('headless')
    rviz = LaunchConfiguration('rviz')
    avoider = LaunchConfiguration('avoider')
    x = LaunchConfiguration('x')
    y = LaunchConfiguration('y')
    yaw = LaunchConfiguration('yaw')

    declare_args = [
        DeclareLaunchArgument(
            'world', default_value=os.path.join(pkg, 'worlds', 'obstacle_world.sdf'),
            description='Path file world SDF'),
        DeclareLaunchArgument(
            'headless', default_value='false',
            description='true = jalankan Gazebo tanpa GUI (server saja)'),
        DeclareLaunchArgument('rviz', default_value='false', description='Buka RViz2'),
        DeclareLaunchArgument(
            'avoider', default_value='true',
            description='Jalankan node obstacle_avoider'),
        DeclareLaunchArgument(
            'gz_ip', default_value='',
            description='Paksa interface gz-transport (mis. 127.0.0.1) jika discovery gagal'),
        DeclareLaunchArgument('x', default_value='0.0'),
        DeclareLaunchArgument('y', default_value='0.0'),
        DeclareLaunchArgument('yaw', default_value='0.0'),
    ]

    robot_description = ParameterValue(
        Command(['xacro ', os.path.join(pkg, 'urdf', 'robot.urdf.xacro')]),
        value_type=str)

    gz_args = PythonExpression(["'-r -v 3 -s ' + '", world, "'"])

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim, 'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': gz_args, 'on_exit_shutdown': 'true'}.items())

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robot_description, 'use_sim_time': True}])

    spawn = Node(
        package='ros_gz_sim',
        executable='create',
        output='screen',
        arguments=['-name', 'lidar_bot', '-topic', 'robot_description',
                   '-x', x, '-y', y, '-z', '0.05', '-Y', yaw])

    wait_for_scan = ExecuteProcess(
        cmd=['timeout', '30', 'gz', 'topic', '-e', '-t', '/scan', '-n', '1'],
        output='log',
        condition=UnlessCondition(headless))

    gz_gui = ExecuteProcess(
        cmd=['gz', 'sim', '-g', '-v', '3'],
        output='screen',
        condition=UnlessCondition(headless),
        on_exit=[Shutdown(reason='GUI Gazebo ditutup')])

    wait_scan_after_spawn = RegisterEventHandler(
        OnProcessExit(target_action=spawn, on_exit=[wait_for_scan]))
    open_gui_after_spawn = RegisterEventHandler(
        OnProcessExit(target_action=spawn, on_exit=[gz_gui]))

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        output='screen',
        parameters=[{
            'config_file': os.path.join(pkg, 'config', 'gz_bridge.yaml'),
            'use_sim_time': True,
        }])

    avoider_node = Node(
        package='lidar_avoider',
        executable='obstacle_avoider',
        output='screen',
        condition=IfCondition(avoider),
        parameters=[os.path.join(pkg, 'config', 'avoider_params.yaml'),
                    {'use_sim_time': True}])

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        output='screen',
        condition=IfCondition(rviz),
        arguments=['-d', PathJoinSubstitution([pkg, 'config', 'view.rviz'])],
        parameters=[{'use_sim_time': True}])

    set_gz_ip = SetEnvironmentVariable(
        'GZ_IP', LaunchConfiguration('gz_ip'),
        condition=IfCondition(NotEqualsSubstitution(LaunchConfiguration('gz_ip'), '')))

    return LaunchDescription(declare_args + [
        set_gz_ip,
        gazebo,
        robot_state_publisher,
        spawn,
        wait_scan_after_spawn,
        open_gui_after_spawn,
        bridge,
        TimerAction(period=3.0, actions=[avoider_node]),
        rviz_node,
    ])
