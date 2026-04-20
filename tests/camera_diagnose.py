"""
摄像头诊断脚本

用于排查摄像头无法开启的问题。
"""

import cv2
import sys


def list_cameras(max_check=10):
    """列出所有可用的摄像头"""
    print("正在检测可用摄像头...")
    available_cameras = []

    for i in range(max_check):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)  # Windows下使用DirectShow
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = cap.get(cv2.CAP_PROP_FPS)
                print(f"  ✓ 摄像头 ID {i}: {width}x{height} @ {fps}fps")
                available_cameras.append(i)
            else:
                print(f"  ✗ 摄像头 ID {i}: 可打开但无法读取帧")
            cap.release()
        else:
            print(f"  ✗ 摄像头 ID {i}: 无法打开")

    return available_cameras


def test_camera(camera_id=0, backend=None):
    """测试指定摄像头"""
    print(f"\n测试摄像头 ID: {camera_id}")

    # 尝试不同的后端
    backends = [backend] if backend else [
        cv2.CAP_DSHOW,      # Windows DirectShow
        cv2.CAP_MSMF,       # Windows Media Foundation
        cv2.CAP_VFW,        # Video For Windows
        cv2.CAP_ANY,        # 自动选择
    ]

    for be in backends:
        backend_name = {
            cv2.CAP_DSHOW: "DirectShow",
            cv2.CAP_MSMF: "Media Foundation",
            cv2.CAP_VFW: "Video For Windows",
            cv2.CAP_ANY: "Auto",
        }.get(be, f"Unknown({be})")

        print(f"  尝试后端: {backend_name}")

        try:
            cap = cv2.VideoCapture(camera_id, be)

            if not cap.isOpened():
                print(f"    ✗ 无法打开")
                continue

            # 读取一帧测试
            ret, frame = cap.read()
            if not ret:
                print(f"    ✗ 无法读取帧")
                cap.release()
                continue

            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            print(f"    ✓ 成功! 分辨率: {width}x{height}")

            cap.release()
            return be

        except Exception as e:
            print(f"    ✗ 错误: {e}")

    return None


def show_preview(camera_id=0, backend=cv2.CAP_DSHOW):
    """显示摄像头预览"""
    print(f"\n启动预览 (按 'q' 退出)...")

    cap = cv2.VideoCapture(camera_id, backend)

    if not cap.isOpened():
        print("无法打开摄像头!")
        return False

    while True:
        ret, frame = cap.read()
        if not ret:
            print("无法读取帧")
            break

        cv2.imshow('Camera Preview', frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    return True


def main():
    print("="*60)
    print("摄像头诊断工具")
    print("="*60)

    # 列出所有摄像头
    cameras = list_cameras()

    if not cameras:
        print("\n未检测到可用摄像头!")
        print("\n可能的解决方案:")
        print("1. 检查摄像头是否被其他程序占用")
        print("2. 检查摄像头驱动是否正常")
        print("3. 检查摄像头权限设置（Windows隐私设置）")
        print("4. 尝试重新插拔摄像头")
        return

    print(f"\n检测到 {len(cameras)} 个摄像头: {cameras}")

    # 测试第一个可用摄像头
    camera_id = cameras[0]
    working_backend = test_camera(camera_id)

    if working_backend is None:
        print("\n所有后端都无法打开摄像头")
        return

    # 询问是否显示预览
    print("\n是否显示预览? (y/n): ", end="")
    response = input().strip().lower()
    if response == 'y':
        show_preview(camera_id, working_backend)


if __name__ == '__main__':
    main()
