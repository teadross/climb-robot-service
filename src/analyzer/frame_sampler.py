"""
帧采样模块

按照指定采样率（每秒2帧）从视频流中提取帧。
"""

import time
import threading
from typing import Callable, Optional
from queue import Queue


class FrameSampler:
    """帧采样器 - 按固定频率采样视频帧"""

    def __init__(self, sample_rate: float = 2.0):
        """
        初始化帧采样器

        Args:
            sample_rate: 采样率（帧/秒），默认为2.0
        """
        self.sample_rate = sample_rate
        self.sample_interval = 1.0 / sample_rate
        self.is_running = False
        self.sampled_frames = Queue()
        self.sampler_thread = None
        self.frame_callback = None
        self.last_sample_time = 0
        self.total_sampled = 0

    def start(self, frame_source: Callable, callback: Optional[Callable] = None):
        """
        启动采样器

        Args:
            frame_source: 获取帧的回调函数
            callback: 采样后的回调函数
        """
        self.frame_source = frame_source
        self.frame_callback = callback
        self.is_running = True
        self.last_sample_time = time.time()

        self.sampler_thread = threading.Thread(target=self._sampling_loop)
        self.sampler_thread.daemon = True
        self.sampler_thread.start()

        print(f"帧采样器已启动 (采样率: {self.sample_rate} fps)")

    def _sampling_loop(self):
        """采样循环"""
        while self.is_running:
            current_time = time.time()
            elapsed = current_time - self.last_sample_time

            # 检查是否到达采样间隔
            if elapsed >= self.sample_interval:
                # 获取当前帧
                frame_data = self.frame_source()

                if frame_data is not None:
                    # 添加采样信息
                    frame_data['sample_time'] = current_time
                    frame_data['sample_number'] = self.total_sampled + 1

                    # 存储采样的帧
                    self.sampled_frames.put(frame_data)
                    self.total_sampled += 1
                    self.last_sample_time = current_time

                    # 执行回调
                    if self.frame_callback:
                        try:
                            self.frame_callback(frame_data)
                        except Exception as e:
                            print(f"采样回调错误: {e}")

                    print(f"已采样第 {self.total_sampled} 帧 (间隔: {elapsed:.3f}s)")

            # 短暂休眠以避免CPU占用过高
            time.sleep(0.01)

    def get_sampled_frame(self, timeout: float = 1.0) -> Optional[dict]:
        """
        获取采样的帧

        Args:
            timeout: 等待超时时间（秒）

        Returns:
            采样帧数据，或None
        """
        try:
            return self.sampled_frames.get(timeout=timeout)
        except:
            return None

    def get_stats(self) -> dict:
        """获取采样统计信息"""
        return {
            'total_sampled': self.total_sampled,
            'sample_rate': self.sample_rate,
            'sample_interval': self.sample_interval,
            'is_running': self.is_running
        }

    def stop(self):
        """停止采样器"""
        self.is_running = False

        if self.sampler_thread:
            self.sampler_thread.join(timeout=2.0)

        print(f"帧采样器已停止，共采样 {self.total_sampled} 帧")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
        return False
