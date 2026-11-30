import sys
import time
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from action_msgs.msg import GoalStatus
from smartyard_interfaces.action import MovePlate

def main(args=None):
    rclpy.init(args=args)
    node = Node('move_client')
    for name, value in [('plate_id', 'PLATE_001'), ('destination', 'CUTTING'),
                        ('duration_sec', 8.0), ('cancel_after', 0.0)]:
        node.declare_parameter(name, value)
    client = ActionClient(node, MovePlate, '/smartyard/move_plate')
    code = 1
    try:
        if not client.wait_for_server(timeout_sec=10.0):
            raise RuntimeError('Start yard_manager first; action server unavailable')
        goal = MovePlate.Goal()
        goal.plate_id = node.get_parameter('plate_id').value
        goal.destination = node.get_parameter('destination').value
        goal.duration_sec = float(node.get_parameter('duration_sec').value)
        def feedback(message):
            f = message.feedback
            node.get_logger().info(f'FEEDBACK | progress={f.progress:.0%} | {f.phase}')
        future = client.send_goal_async(goal, feedback_callback=feedback)
        rclpy.spin_until_future_complete(node, future, timeout_sec=10.0)
        if not future.done():
            raise RuntimeError('Goal response timed out')
        handle = future.result()
        if not handle.accepted:
            raise RuntimeError('Goal rejected; check plate, destination, busy or stop state')
        node.get_logger().info('GOAL ACCEPTED')
        result_future = handle.get_result_async()
        started = time.monotonic()
        cancel_after = float(node.get_parameter('cancel_after').value)
        cancel_sent = False
        while rclpy.ok() and not result_future.done():
            rclpy.spin_once(node, timeout_sec=0.1)
            elapsed = time.monotonic() - started
            if cancel_after > 0 and elapsed >= cancel_after and not cancel_sent:
                handle.cancel_goal_async()
                cancel_sent = True
                node.get_logger().info('CANCEL REQUEST SENT')
            if elapsed > 75:
                handle.cancel_goal_async()
                raise RuntimeError('Action result timed out; cancellation requested')
        wrapped = result_future.result()
        node.get_logger().info(
            f'RESULT | status={wrapped.status} | success={wrapped.result.success}'
            f' | {wrapped.result.message}')
        code = 0 if wrapped.status == GoalStatus.STATUS_SUCCEEDED and wrapped.result.success else 1
    except Exception as exc:
        node.get_logger().error(str(exc))
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    if code:
        sys.exit(code)
