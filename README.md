# 스마트야드 강판 운송 시스템

선박생산공학기초및실습 과제2, DAIXINDONG (따이신동).

스마트야드에서 강판을 STORAGE(보관장)에서 CUTTING(절단장) 또는
ASSEMBLY(조립장)로 운송하는 과정을 ROS 2로 모의 구현한다.
실물 크레인이나 AGV를 제어하지 않으며, 위치와 진행률을 소프트웨어 상태로 표현한다.

## 환경

- Windows WSL, Ubuntu 22.04.5 LTS, ROS 2 Humble, Python 3.10.
- ROS 2 Humble, colcon 및 rosidl 기본 생성기가 설치되어 있어야 한다.
- 외부 Python 패키지, Gazebo 및 실제 장비는 필요하지 않다.

## 과제 요구사항과 구현

| 요구사항 | 구현 |
|---|---|
| Publisher | yard_manager: /smartyard/plate_status, 0.5초 주기 |
| Subscriber | yard_monitor: 강판 상태 수신 및 터미널 출력 |
| Service | CheckPlate: 운송 가능 여부 및 위치 조회 |
| 추가 Service | std_srvs/SetBool: 비상 정지 설정 및 해제 |
| Action | MovePlate: 운송 목표, 진행률 피드백, 결과 및 취소 |
| Interface | PlateStatus.msg, CheckPlate.srv, MovePlate.action |
| Python 노드 | yard_manager, yard_monitor, check_client, move_client |

`smartyard_interfaces`는 인터페이스 생성을 위한 ament_cmake 패키지이고,
`smartyard_transport`는 실행 노드를 위한 ament_python 패키지이다.

## 빌드

이 README와 src 디렉터리가 있는 작업 공간의 루트에서 실행한다.

```bash
source /opt/ros/humble/setup.bash
colcon build --symlink-install --packages-select smartyard_interfaces smartyard_transport
source install/setup.bash
```

## 실행 및 캡처

각 새 터미널에서 작업 공간으로 이동하고 두 환경 설정 파일을 불러온다.

```bash
cd ~/daixindong_hw2_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
```

터미널 1 (서버와 상태 발행):

```bash
ros2 run smartyard_transport yard_manager
```

터미널 2 (상태 구독):

```bash
ros2 run smartyard_transport yard_monitor
```

터미널 3 (운송 전 서비스 조회):

```bash
ros2 run smartyard_transport check_client
```

터미널 4 (운송 Action):

```bash
ros2 run smartyard_transport move_client
```

기본 운송은 PLATE_001을 STORAGE에서 CUTTING으로 약 8초 동안 이동시킨다.
피드백은 0~100%로 증가하며 성공한 결과의 success 값은 True이다.
성공 후 터미널 3에서 check_client를 다시 실행하면 위치가 CUTTING으로 바뀐다.
yard_monitor의 progress는 현재 운송 중인 작업에 대해서만 표시하며, 대기 중에는 0%이다.
작업 완료 여부는 위치, moving=False 및 Action 결과로 판단한다.
같은 위치로 다시 보내면 목표가 거절되므로 재실행할 때는 아래처럼 목적지를 바꾼다.

```bash
ros2 run smartyard_transport move_client --ros-args -p destination:=ASSEMBLY
```

서버를 종료하고 다시 시작하면 모든 모의 강판 위치가 STORAGE로 초기화된다.

인터페이스 확인 (별도 터미널):

```bash
ros2 interface show smartyard_interfaces/msg/PlateStatus
ros2 interface show smartyard_interfaces/srv/CheckPlate
ros2 interface show smartyard_interfaces/action/MovePlate
ros2 topic list -t
ros2 service list -t
ros2 action list -t
```

## 추가 기능 검증

취소 예시 (PLATE_002가 STORAGE에 있을 때):

```bash
ros2 run smartyard_transport move_client --ros-args -p plate_id:=PLATE_002 -p cancel_after:=2.0
```

취소 결과는 status=5, success=False이며 위치는 STORAGE로 유지된다.
move_client는 성공한 운송만 종료 코드 0으로 처리하므로 취소 및 거절 시 종료 코드 1은 의도된 동작이다.

비상 정지 설정 및 해제:

```bash
ros2 service call /smartyard/emergency_stop std_srvs/srv/SetBool "{data: true}"
ros2 service call /smartyard/emergency_stop std_srvs/srv/SetBool "{data: false}"
```

운송 중 정지 신호를 유지하면 작업이 중단되고 source 위치가 유지된다.
새 운송도 정지 신호 해제 전에는 거절된다. 정지 명령은 취소와 달리 Action을 ABORTED(status=6)로 종료한다.
동시 운송 요청, 알 수 없는 강판 및 위치, 같은 출발/도착지,
1~60초 범위를 벗어나거나 유한하지 않은 운송 시간도 거절한다.

## 상태 모델 단위 테스트

```bash
python3 -m unittest discover -s tests -v
```

이 테스트는 ROS 미들웨어 없이 상태 모델만 검증한다.
실제 ROS 빌드 및 노드 간 통신 검증과는 별개이다.

## 보고서 및 GitHub

- 보고서에 사용 LLM, 실제 프롬프트 및 각 터미널의 실제 실행 캡처를 포함한다.
- 빌드 완료 화면, 서버, 구독자, 서비스 응답, Action 피드백/결과와 인터페이스 확인 화면을 보관한다.
- GitHub에는 src, README.md, LICENSE, LLM_PROMPTS.md, tests를 공개한다.
- build, install, log 디렉터리는 업로드하지 않는다.
- GitHub 저장소 생성과 업로드 이후에 실제 URL을 이클래스 본문에 기재한다.
- 이 소스 코드에는 실행 결과를 대신하는 가짜 캡처를 포함하지 않는다.

## 참고 자료

- https://docs.ros.org/en/humble/Tutorials/Beginner-Client-Libraries/Custom-ROS2-Interfaces.html
- https://docs.ros.org/en/humble/Tutorials/Intermediate/Writing-an-Action-Server-Client/Py.html
- https://github.com/ros2/examples/tree/humble/rclpy/actions

코드는 ChatGPT의 도움으로 작성하였으며 LLM_PROMPTS.md에 실제 사용자 입력을 기록하였다.
