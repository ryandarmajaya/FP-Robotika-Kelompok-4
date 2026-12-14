import math
import signal

from geometry_msgs.msg import Twist
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan


class ObstacleAvoider(Node):
    FORWARD = 'MAJU'
    TURN = 'BELOK'
    BACKUP = 'MUNDUR'

    def __init__(self):
        super().__init__('obstacle_avoider')

        self.declare_parameter('linear_speed', 0.3)
        self.declare_parameter('angular_speed', 0.8)
        self.declare_parameter('safe_distance', 0.7)
        self.declare_parameter('critical_distance', 0.3)
        self.declare_parameter('front_angle_deg', 30.0)
        self.declare_parameter('side_angle_deg', 90.0)
        self.declare_parameter('scan_timeout', 1.0)

        self.linear_speed = self.get_parameter('linear_speed').value
        self.angular_speed = self.get_parameter('angular_speed').value
        self.safe_distance = self.get_parameter('safe_distance').value
        self.critical_distance = self.get_parameter('critical_distance').value
        self.front_angle = math.radians(self.get_parameter('front_angle_deg').value)
        self.side_angle = math.radians(self.get_parameter('side_angle_deg').value)
        self.scan_timeout = self.get_parameter('scan_timeout').value

        self.cmd_pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.scan_sub = self.create_subscription(
            LaserScan, 'scan', self.scan_callback, qos_profile_sensor_data)

        self.state = self.FORWARD
        self.turn_direction = 1.0
        self.last_scan_time = None
        self.watchdog = self.create_timer(0.5, self.check_timeout)

        self.get_logger().info(
            f'Obstacle avoider siap: v={self.linear_speed} m/s, '
            f'safe={self.safe_distance} m, critical={self.critical_distance} m')

    @staticmethod
    def sector_min(msg, start, end):
        best = math.inf
        for i, r in enumerate(msg.ranges):
            angle = msg.angle_min + i * msg.angle_increment
            angle = math.atan2(math.sin(angle), math.cos(angle))
            if start <= angle <= end and math.isfinite(r) \
                    and msg.range_min <= r <= msg.range_max:
                best = min(best, r)
        return best

    def scan_callback(self, msg):
        self.last_scan_time = self.get_clock().now()

        front = self.sector_min(msg, -self.front_angle, self.front_angle)
        left = self.sector_min(msg, self.front_angle, self.side_angle)
        right = self.sector_min(msg, -self.side_angle, -self.front_angle)

        cmd = Twist()
        previous = self.state

        if front < self.critical_distance:
            self.state = self.BACKUP
            if previous == self.FORWARD:
                self.turn_direction = 1.0 if left >= right else -1.0
            cmd.linear.x = -0.1
            cmd.angular.z = self.turn_direction * self.angular_speed
        elif front < self.safe_distance:
            if self.state == self.FORWARD:
                self.turn_direction = 1.0 if left >= right else -1.0
            self.state = self.TURN
            cmd.linear.x = 0.05
            cmd.angular.z = self.turn_direction * self.angular_speed
        else:
            self.state = self.FORWARD
            scale = min(1.0, (front - self.safe_distance) / self.safe_distance + 0.5)
            cmd.linear.x = self.linear_speed * scale
            if left < self.safe_distance or right < self.safe_distance:
                cmd.angular.z = 0.4 * self.angular_speed * (1.0 if left > right else -1.0)

        if self.state != previous:
            self.get_logger().info(
                f'{previous} -> {self.state} | depan={front:.2f} '
                f'kiri={left:.2f} kanan={right:.2f}')

        self.cmd_pub.publish(cmd)

    def check_timeout(self):
        if self.last_scan_time is None:
            return
        dt = (self.get_clock().now() - self.last_scan_time).nanoseconds * 1e-9
        if dt > self.scan_timeout:
            self.get_logger().warn('Data /scan tidak diterima, robot dihentikan.',
                                   throttle_duration_sec=5.0)
            self.cmd_pub.publish(Twist())

    def stop(self):
        self.cmd_pub.publish(Twist())


def main(args=None):
    rclpy.init(args=args)
    node = ObstacleAvoider()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        if rclpy.ok():
            node.stop()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
