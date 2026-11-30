"""State publisher, custom service and cancellable transport action server."""
import time
import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from std_srvs.srv import SetBool
from smartyard_interfaces.msg import PlateStatus
from smartyard_interfaces.srv import CheckPlate
from smartyard_interfaces.action import MovePlate
from .core import YardState

class YardManager(Node):
    def __init__(self):
        super().__init__('yard_manager')
        self.state = YardState()
        self.group = ReentrantCallbackGroup()
        self.publisher = self.create_publisher(PlateStatus, '/smartyard/plate_status', 10)
        self.timer = self.create_timer(0.5, self.publish_status, callback_group=self.group)
        self.check_service = self.create_service(
            CheckPlate, '/smartyard/check_plate', self.check_plate, callback_group=self.group)
        self.stop_service = self.create_service(
            SetBool, '/smartyard/emergency_stop', self.emergency_stop,
            callback_group=self.group)
        self.server = ActionServer(
            self, MovePlate, '/smartyard/move_plate', self.execute,
            goal_callback=self.goal, cancel_callback=self.cancel,
            callback_group=self.group)
        self.get_logger().info('READY | topic=plate_status | service=check_plate | action=move_plate')

    def publish_status(self):
        for plate, location, progress, moving, emergency in self.state.snapshot():
            msg = PlateStatus()
            msg.plate_id, msg.location, msg.progress = plate, location, float(progress)
            msg.moving, msg.emergency_stop = moving, emergency
            self.publisher.publish(msg)

    def check_plate(self, request, response):
        response.available, response.location, response.message = self.state.check(request.plate_id)
        self.get_logger().info(f'SERVICE | {request.plate_id} | {response.message}')
        return response

    def emergency_stop(self, request, response):
        self.state.set_emergency(request.data)
        response.success = True
        response.message = 'Emergency stop ON' if request.data else 'Emergency stop OFF'
        self.get_logger().info(response.message)
        return response

    def goal(self, request):
        accepted, message = self.state.reserve(
            request.plate_id, request.destination, request.duration_sec)
        self.get_logger().info(f'GOAL | {message}')
        return GoalResponse.ACCEPT if accepted else GoalResponse.REJECT

    def cancel(self, goal_handle):
        self.get_logger().info('CANCEL requested')
        return CancelResponse.ACCEPT

    def execute(self, handle):
        result = MovePlate.Result()
        completed = False
        started = time.monotonic()
        try:
            while rclpy.ok():
                if handle.is_cancel_requested:
                    handle.canceled()
                    result.message = 'Canceled; plate remains at source'
                    return result
                fraction = min(1.0, (time.monotonic() - started) / handle.request.duration_sec)
                self.state.advance(fraction)
                feedback = MovePlate.Feedback()
                feedback.progress = float(fraction)
                feedback.phase = 'TRANSPORTING'
                handle.publish_feedback(feedback)
                if fraction >= 1.0:
                    # Commit position and terminal state together with respect to stop requests.
                    with self.state.lock:
                        if handle.is_cancel_requested:
                            handle.canceled()
                            result.message = 'Canceled; plate remains at source'
                            return result
                        if self.state.emergency:
                            raise RuntimeError('Emergency stop activated')
                        self.state.finish(True)
                        completed = True
                        handle.succeed()
                    result.success = True
                    result.message = f'{handle.request.plate_id} arrived at {handle.request.destination}'
                    self.get_logger().info('RESULT | ' + result.message)
                    return result
                time.sleep(0.1)
            result.message = 'ROS shutdown'
            if handle.is_active:
                handle.abort()
            return result
        except Exception as exc:
            result.message = str(exc)
            self.get_logger().error('ABORT | ' + result.message)
            if handle.is_active:
                handle.abort()
            return result
        finally:
            if not completed:
                self.state.finish(False)

def main(args=None):
    rclpy.init(args=args)
    node = YardManager()
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    try:
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        executor.shutdown()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
