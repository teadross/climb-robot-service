"""
攀岩运动视觉分析Pipeline

整合摄像头捕获、帧采样和大模型分析功能。
"""

import os
import sys
import json
import time
import signal
from datetime import datetime
from typing import Optional, Callable, List, Dict, Any

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.analyzer.camera_capture import CameraCapture
from src.analyzer.frame_sampler import FrameSampler
from src.analyzer.climbing_analyzer import ClimbingAnalyzer
from src.llm import ChatClient


class ClimbingAnalyzerPipeline:
    """攀岩分析Pipeline"""

    def __init__(self, sample_rate: float = 2.0, camera_id: int = 0,
                 output_dir: str = None, save_frames: bool = False,
                 chat_client: ChatClient = None):
        """
        初始化Pipeline

        Args:
            sample_rate: 采样率（帧/秒）
            camera_id: 摄像头ID
            output_dir: 输出目录
            save_frames: 是否保存帧图像
            chat_client: ChatClient实例
        """
        self.sample_rate = sample_rate
        self.camera_id = camera_id
        self.save_frames = save_frames
        self.output_dir = output_dir or os.path.join(project_root, 'analysis_output')
        self.is_running = False
        self.on_analysis_complete: Optional[Callable] = None
        self.on_frame_ready: Optional[Callable] = None  # 帧就绪回调

        # 创建输出目录
        os.makedirs(self.output_dir, exist_ok=True)

        # 固定文件名用于实时显示
        self.latest_frame_path = os.path.join(self.output_dir, 'latest_frame.jpg')
        self.latest_result_path = os.path.join(self.output_dir, 'latest_result.json')

        # 初始化组件
        self.camera = CameraCapture(camera_id=camera_id)
        self.sampler = FrameSampler(sample_rate=sample_rate)
        self.analyzer = ClimbingAnalyzer(chat_client=chat_client)

        # 分析结果
        self.analysis_results: List[Dict[str, Any]] = []
        self.latest_frame = None  # 最新帧

    def set_analysis_callback(self, callback: Callable):
        """
        设置分析完成回调函数

        Args:
            callback: 回调函数，接收分析结果字典作为参数
        """
        self.on_analysis_complete = callback

    def set_frame_callback(self, callback: Callable):
        """
        设置帧就绪回调函数

        Args:
            callback: 回调函数，接收帧数据作为参数
        """
        self.on_frame_ready = callback

    def _on_frame_sampled(self, frame_data: dict):
        """
        帧采样回调函数

        Args:
            frame_data: 帧数据
        """
        frame = frame_data['frame']
        frame_number = frame_data['sample_number']
        timestamp = frame_data['sample_time']

        # 保存最新帧到固定文件（用于实时显示）
        self.latest_frame = frame.copy()
        import cv2
        cv2.imwrite(self.latest_frame_path, frame)

        # 帧就绪回调（用于实时显示）
        if self.on_frame_ready:
            try:
                self.on_frame_ready(frame_data)
            except Exception as e:
                print(f"帧回调错误: {e}")

        print(f"\n{'='*60}")
        print(f"正在分析第 {frame_number} 帧...")
        print(f"{'='*60}")

        # 保存帧图像（可选）
        frame_path = None
        if self.save_frames:
            frame_path = os.path.join(
                self.output_dir,
                f"frame_{frame_number:04d}_{int(timestamp)}.jpg"
            )
            cv2.imwrite(frame_path, frame)
            print(f"帧已保存: {frame_path}")

        # 分析帧
        result = self.analyzer.analyze_frame(frame, frame_number)

        # 添加元数据
        result['metadata'] = {
            'frame_number': frame_number,
            'timestamp': timestamp,
            'datetime': datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S'),
            'frame_path': frame_path
        }

        # 保存结果
        self.analysis_results.append(result)

        # 保存到文件
        self._save_result(result, frame_number)

        # 保存最新结果到固定文件（用于实时显示）
        with open(self.latest_result_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        # 打印简化结果
        self._print_summary(result)

        # 执行回调
        if self.on_analysis_complete:
            try:
                self.on_analysis_complete(result)
            except Exception as e:
                print(f"分析回调错误: {e}")

    def _save_result(self, result: dict, frame_number: int):
        """保存分析结果到文件"""
        result_path = os.path.join(
            self.output_dir,
            f"analysis_{frame_number:04d}.json"
        )
        with open(result_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"分析结果已保存: {result_path}")

    def _print_summary(self, result: dict):
        """打印分析摘要（适配新的JSON格式）"""
        print("\n--- 分析摘要 ---")

        # 检测到的技术
        techniques = result.get('detected_techniques', [])
        if techniques:
            print(f"\n检测到的技术动作 ({len(techniques)}个):")
            for tech in techniques:
                tech_name = tech.get('technique_name', '')
                tech_desc = tech.get('technique_description', '')
                if tech_name:
                    print(f"  - {tech_name}")
                    if tech_desc:
                        print(f"    描述: {tech_desc}")
        else:
            print("\n未检测到明确的技术动作")

        # 教练建议
        suggestions = result.get('coaching_suggestions', [])
        if suggestions:
            print(f"\n改进建议:")
            for i, suggestion in enumerate(suggestions, 1):
                print(f"  {i}. {suggestion}")

        print(f"\n{'='*60}\n")

    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        """
        分析单张图像文件

        Args:
            image_path: 图像文件路径

        Returns:
            分析结果
        """
        print(f"\n分析图像: {image_path}")
        result = self.analyzer.analyze_image_file(image_path)

        # 添加元数据
        result['metadata'] = {
            'image_path': image_path,
            'timestamp': time.time(),
            'datetime': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }

        # 保存结果
        self.analysis_results.append(result)
        self._save_result(result, len(self.analysis_results))
        self._print_summary(result)

        return result

    def start_camera_analysis(self):
        """启动摄像头实时分析"""
        print("\n" + "="*60)
        print("  攀岩运动视觉分析系统")
        print("="*60)
        print(f"采样率: {self.sample_rate} fps")
        print(f"摄像头: {self.camera_id}")
        print(f"输出目录: {self.output_dir}")
        print("="*60 + "\n")

        # 启动摄像头
        self.camera.start()

        # 等待摄像头稳定
        time.sleep(1)

        # 启动采样器
        self.sampler.start(
            frame_source=self.camera.get_frame,
            callback=self._on_frame_sampled
        )

        self.is_running = True

        print("\n系统运行中... 按 Ctrl+C 停止\n")

    def stop(self):
        """停止Pipeline"""
        self.is_running = False

        # 停止采样器
        if hasattr(self, 'sampler'):
            self.sampler.stop()

        # 停止摄像头
        if hasattr(self, 'camera'):
            self.camera.stop()

        # 保存完整分析历史
        self._save_full_history()

        print("\n系统已停止")
        print(f"共分析 {len(self.analysis_results)} 帧")
        print(f"结果保存在: {self.output_dir}")

    def _save_full_history(self):
        """保存完整分析历史"""
        if self.analysis_results:
            history_path = os.path.join(
                self.output_dir,
                f"full_analysis_{int(time.time())}.json"
            )
            with open(history_path, 'w', encoding='utf-8') as f:
                json.dump({
                    'total_frames': len(self.analysis_results),
                    'sample_rate': self.sample_rate,
                    'analysis_results': self.analysis_results
                }, f, ensure_ascii=False, indent=2)
            print(f"\n完整分析历史已保存: {history_path}")

    def get_analysis_results(self) -> List[Dict[str, Any]]:
        """获取所有分析结果"""
        return self.analysis_results

    def get_latest_result(self) -> Optional[Dict[str, Any]]:
        """获取最新分析结果"""
        if self.analysis_results:
            return self.analysis_results[-1]
        return None

    def get_latest_frame(self):
        """获取最新帧"""
        return self.latest_frame

    def clear_results(self):
        """清空分析结果"""
        self.analysis_results = []
        self.analyzer.clear_history()
