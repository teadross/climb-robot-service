"""
攀岩运动视觉分析模块

该模块用于从摄像头捕获视频流，实时分析攀岩技术动作。
"""

from .camera_capture import CameraCapture
from .frame_sampler import FrameSampler
from .climbing_analyzer import ClimbingAnalyzer

__all__ = ['CameraCapture', 'FrameSampler', 'ClimbingAnalyzer']
