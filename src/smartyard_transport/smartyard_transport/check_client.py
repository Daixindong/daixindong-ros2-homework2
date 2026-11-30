import sys
import rclpy
from rclpy.node import Node
from smartyard_interfaces.srv import CheckPlate

def main(args=None):
    rclpy.init(args=args)
    node = Node('check_client')
    node.declare_parameter('plate_id', 'PLATE_001')
    client = node.create_client(CheckPlate, '/smartyard/check_plate')
    code = 1
    try:
        if not client.wait_for_service(timeout_sec=10.0):
            raise RuntimeError('Start yard_manager first; service unavailable')
        request = CheckPlate.Request()
        request.plate_id = node.get_parameter('plate_id').value
        future = client.call_async(request)
        rclpy.spin_until_future_complete(node, future, timeout_sec=10.0)
        if not future.done():
            raise RuntimeError('Service response timed out')
        response = future.result()
        node.get_logger().info(
            f'SERVICE RESPONSE | available={response.available} | location={response.location}'
            f' | {response.message}')
        code = 0
    except Exception as exc:
        node.get_logger().error(str(exc))
    finally:
        node.destroy_node()
        rclpy.shutdown()
    if code:
        sys.exit(code)
