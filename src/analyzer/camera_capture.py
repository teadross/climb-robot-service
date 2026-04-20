"""
摄像头视频捕获模块

负责从笔记本摄像头捕获视频流。
"""

import cv2
import threading
import time
import platform
from typing import Callable, Optional
from queue import Queue


class CameraCapture:
    """摄像头视频捕获类"""

    def __init__(self, camera_id: int = 0, buffer_size: int = 10):
        """
        初始化摄像头捕获器

        Args:
            camera_id: 摄像头ID，默认为0（笔记本内置摄像头）
            buffer_size: 帧缓冲区大小
        """
        self.camera_id = camera_id
        self.buffer_size = buffer_size
        self.cap = None
        self.is_running = False
        self.frame_queue = Queue(maxsize=buffer_size)
        self.capture_thread = None
        self.fps = 0
        self.frame_count = 0
        self.start_time = None
        self.backend = None

    def _try_open_camera(self) -> bool:
        """
        尝试使用不同后端打开摄像头

        Returns:
            是否成功打开
        """
        system = platform.system()
        print(f"当前操作系统: {system}")

        # 根据操作系统选择后端 - Windows优先使用DirectShow避免MSMF问题
        if system == "Windows":
            backends = [
                (cv2.CAP_DSHOW, "DirectShow"),
                (cv2.CAP_VFW, "Video For Windows"),
            ]
        elif system == "Darwin":  # macOS
            backends = [
                (cv2.CAP_AVFOUNDATION, "AVFoundation"),
            ]
        else:  # Linux
            backends = [
                (cv2.CAP_V4L2, "Video4Linux2"),
                (cv2.CAP_GSTREAMER, "GStreamer"),
            ]

        # 尝试特定后端（Windows下避免使用默认后端，因为可能使用MSMF导致问题）
        for backend_code, backend_name in backends:
            print(f"尝试后端: {backend_name}...")
            try:
                self.cap = cv2.VideoCapture(self.camera_id, backend_code)
                if self.cap.isOpened():
                    # 设置缓冲区大小为1，减少延迟
                    self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    # 读取一帧测试
                    ret, frame = self.cap.read()
                    if ret and frame is not None and frame.size > 0:
                        print(f"  [OK] 成功使用 {backend_name}")
                        self.backend = backend_name
                        return True
                    self.cap.release()
                else:
                    print(f"  [FAIL] 无法打开")
            except Exception as e:
                print(f"  [FAIL] 错误: {e}")

        # 最后尝试默认方式
        print(f"尝试默认方式打开摄像头 {self.camera_id}...")
        try:
            self.cap = cv2.VideoCapture(self.camera_id)
            if self.cap.isOpened():
                self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                ret, frame = self.cap.read()
                if ret and frame is not None and frame.size > 0:
                    print("  [OK] 成功使用默认后端")
                    self.backend = "Default"
                    return True
                self.cap.release()
        except Exception as e:
            print(f"  [FAIL] 错误: {e}")

        return False

    def start(self) -> bool:
        """
        启动摄像头捕获

        Returns:
            是否成功启动
        """
        if not self._try_open_camera():
            raise RuntimeError(
                f"无法打开摄像头 (ID: {self.camera_id})\n"
                "请检查:\n"
                "1. 摄像头是否被其他程序占用\n"
                "2. 摄像头驱动是否正常\n"
                "3. 摄像头权限是否开启（Windows隐私设置）"
            )

        # 先读取几帧让摄像头稳定
        print("等待摄像头稳定...")
        for i in range(5):
            ret, frame = self.cap.read()
            if ret and frame is not None and frame.size > 0:
                time.sleep(0.1)
            else:
                print(f"  警告: 第{i+1}帧读取失败")

        # 设置摄像头参数（使用较小的分辨率提高稳定性）
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)

        # 读取一帧测试
        ret, test_frame = self.cap.read()
        if not ret or test_frame is None or test_frame.size == 0:
            self.cap.release()
            raise RuntimeError("摄像头已打开但无法读取帧")

        actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        print(f"摄像头分辨率: {actual_width}x{actual_height}")

        self.is_running = True
        self.start_time = time.time()
        self.frame_count = 0

        # 启动捕获线程
        self.capture_thread = threading.Thread(target=self._capture_loop)
        self.capture_thread.daemon = True
        self.capture_thread.start()

        print(f"摄像头已启动 (ID: {self.camera_id}, 后端: {self.backend})")
        return True

    def _capture_loop(self):
        """捕获循环（在独立线程中运行）"""
        while self.is_running:
            try:
                ret, frame = self.cap.read()
                if not ret or frame is None or frame.size == 0:
                    time.sleep(0.001)
                    continue

                self.frame_count += 1

                # 计算实际FPS
                elapsed = time.time() - self.start_time
                if elapsed > 0:
                    self.fps = self.frame_count / elapsed

                # 如果队列已满，移除最旧的帧
                if self.frame_queue.full():
                    try:
                        self.frame_queue.get_nowait()
                    except:
                        pass

                try:
                    self.frame_queue.put_nowait({
                        'frame': frame,
                        'timestamp': time.time(),
                        'frame_number': self.frame_count
                    })
                except:
                    pass
            except Exception as e:
                print(f"捕获循环错误: {e}")
                time.sleep(0.001)

    def get_frame(self, timeout: float = 1.0) -> Optional[dict]:
        """
        获取一帧图像

        Args:
            timeout: 等待超时时间（秒）

        Returns:
            包含帧数据的字典，或None
        """
        try:
            return self.frame_queue.get(timeout=timeout)
        except:
            return None

    def get_current_fps(self) -> float:
        """获取当前FPS"""
        return self.fps

    def stop(self):
        """停止摄像头捕获"""
        self.is_running = False

        if self.capture_thread:
            self.capture_thread.join(timeout=2.0)

        if self.cap:
            self.cap.release()

        # 清空队列
        while not self.frame_queue.empty():
            try:
                self.frame_queue.get_nowait()
            except:
                pass

        print("摄像头已停止")

    def preview(self, callback: Optional[Callable] = None):
        """
        显示实时预览窗口

        Args:
            callback: 每帧的回调函数，接收frame作为参数
        """
        print("按 'q' 键退出预览")

        while True:
            try:
                frame_data = self.get_frame()
                if frame_data is None:
                    continue

                frame = frame_data['frame']
                if frame is None or frame.size == 0:
                    continue

                # 显示FPS
                fps_text = f"FPS: {self.fps:.1f}"
                cv2.putText(frame, fps_text, (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

                # 执行回调
                if callback:
                    callback(frame)

                cv2.imshow('Camera Preview', frame)

                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            except Exception as e:
                print(f"预览错误: {e}")
                break

        cv2.destroyAllWindows()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
        return False
