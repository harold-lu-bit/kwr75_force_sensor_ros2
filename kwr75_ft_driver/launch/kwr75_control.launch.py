from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.substitutions import (
    Command,
    FindExecutable,
    LaunchConfiguration,
    PathJoinSubstitution,
)
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def sequencial_start(before, after):
    return RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=before,
            on_exit=after,
        )
    )


def generate_launch_description():
    # Declare arguments
    declared_arguments = []
    declared_arguments.append(
        DeclareLaunchArgument(
            "com_port",
            default_value="/dev/robot/kwr75_force_sensor",
            description="COM port of the gripper.",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "prefix",
            default_value='""',
            description="Prefix of the joint names, useful for \
        multi-robot setup. If changed than also joint names in the controllers' configuration \
        have to be updated.",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "use_mock_hardware",
            default_value="false",
            description="Start robot with mock hardware mirroring command to its states.",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "mock_sensor_commands",
            default_value="false",
            description="Enable mocked command interfaces for sensors used for simple simulations. \
            Used only if 'use_mock_hardware' parameter is true.",
        )
    )

    # Initialize Arguments
    com_port = LaunchConfiguration("com_port")
    prefix = LaunchConfiguration("prefix")
    use_mock_hardware = LaunchConfiguration("use_mock_hardware")
    mock_sensor_commands = LaunchConfiguration("mock_sensor_commands")
    calibration_file = PathJoinSubstitution(
        [
            FindPackageShare("kwr75_ft_driver"),
            "config",
            "calibration.yaml",
        ]
    )

    # Get URDF via xacro
    robot_description_content = Command(
        [
            PathJoinSubstitution([FindExecutable(name="xacro")]),
            " ",
            PathJoinSubstitution(
                [
                    FindPackageShare("kwr75_ft_description"),
                    "urdf",
                    "kwr75.urdf.xacro",
                ]
            ),
            " ",
            "com_port:=",
            com_port,
            " ",
            "prefix:=",
            prefix,
            " ",
            "calibration_file:=",
            calibration_file,
            " ",
            "use_mock_hardware:=",
            use_mock_hardware,
            " ",
            "mock_sensor_commands:=",
            mock_sensor_commands,
        ]
    )
    robot_description = {"robot_description": robot_description_content}

    # controller config file
    robot_controllers = PathJoinSubstitution(
        [
            FindPackageShare("kwr75_ft_driver"),
            "config",
            "kwr75_controllers.yaml",
        ]
    )
    # rqt perspective file
    rqt_perspective_file = PathJoinSubstitution(
        [
            FindPackageShare("kwr75_ft_driver"),
            "rqt",
            "plot.perspective",
        ]
    )

    # controller manager node
    control_node = Node(
        package="controller_manager",
        executable="ros2_control_node",
        parameters=[robot_description, robot_controllers],
        output="both",
        remappings=[
            ("controller_manager/robot_description", "robot_description"),
        ],
    )
    # robot state publisher node
    robot_state_pub_node = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="both",
        parameters=[robot_description],
    )
    # rqt node
    rqt_node = Node(
        package="rqt_gui",
        executable="rqt_gui",
        arguments=["--perspective-file", rqt_perspective_file],
    )

    # Controller spawner helper function
    def controller_spawner(name, *args):
        return Node(
            package="controller_manager",
            executable="spawner",
            output="screen",
            arguments=[name] + [a for a in args],
        )

    # Active controllers
    active_spawners: list[Node | RegisterEventHandler] = [
        controller_spawner("fts_broadcaster")
    ]
    filter_spawner = controller_spawner("fts_lowpass_filter")
    filter_broadcaster_spawner = controller_spawner("fts_filtered_broadcaster")
    delayed_filter_broadcaster_spawner = sequencial_start(
        filter_spawner, filter_broadcaster_spawner
    )
    active_spawners.append(filter_spawner)
    active_spawners.append(delayed_filter_broadcaster_spawner)

    # Inactive controllers
    inactive_list = []
    inactive_spawners = [
        controller_spawner(controller, "--inactive") for controller in inactive_list
    ]

    nodes = (
        [
            control_node,
            robot_state_pub_node,
            rqt_node,
        ]
        + active_spawners
        + inactive_spawners
    )

    return LaunchDescription(declared_arguments + nodes)
