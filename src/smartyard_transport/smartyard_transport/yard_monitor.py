import rclpy
from rclpy.node import Node
from smartyard_interfaces.msg import PlateStatus

class YardMonitor(Node):
    def __init__(self):
        super().__init__('yard_monitor')
        self.subscription = self.create_subscription(
            PlateStatus, '/smartyard/plate_status', self.receive, 10)

    def receive(self, msg):
        self.get_logger().info(
            f'{msg.plate_id} | location={msg.location} | progress={msg.progress:.0%}'
            f' | moving={msg.moving} | stop={msg.emergency_stop}')

def main(args=None):
    rclpy.init(args=args)
    node = YardMonitor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
