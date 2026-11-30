# 스마트야드 강판 운송 시스템

선박생산공학기초및실습 과제2 — DAIXINDONG (따이신동).

WSL Ubuntu 22.04.5 LTS, ROS 2 Humble, Python 기반 강판 운송 시뮬레이션.

- smartyard_interfaces: PlateStatus.msg, CheckPlate.srv, MovePlate.action
- smartyard_transport: 상태 발행/구독, 서비스 조회, 운송 액션 및 진행률 피드백
- 취소, 비상 정지 및 잘못된 목표 거절 기능 포함

## 빌드

```bash
source /opt/ros/humble/setup.bash
colcon build --symlink-install --packages-select smartyard_interfaces smartyard_transport
source install/setup.bash
```

## 실행

환경을 설정한 별도 터미널에서 각 명령을 실행합니다.

```bash
ros2 run smartyard_transport yard_manager
ros2 run smartyard_transport yard_monitor
ros2 run smartyard_transport check_client
ros2 run smartyard_transport move_client
```

기본 운송: PLATE_001, STORAGE -> CUTTING.

## 검증

Ubuntu에서 두 패키지의 빌드, 발행/구독, 서비스 응답, 액션 성공 및 인터페이스 생성을 확인했습니다.
상태 모델 단위 테스트 11개를 통과했습니다. 실제 실행 캡처는 과제 보고서에 포함합니다.

코드 작성에 OpenAI ChatGPT를 사용했습니다. LLM_PROMPTS.md에 사용 기록을 정리합니다.
