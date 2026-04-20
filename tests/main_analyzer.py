"""
攀岩运动视觉分析主程序

整合摄像头捕获、帧采样和大模型分析功能。
"""

import os
import sys
import json
import time
import signal
import argparse
from datetime import datetime
from typing import Optional

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 确保当前目录是项目根目录
os.chdir(project_root)

from src.analyzer.camera_capture import CameraCapture
from src.analyzer.frame_sampler import FrameSampler
from src.analyzer.climbing_analyzer import ClimbingAnalyzer


class ClimbingAnalyzerApp:
    """攀岩分析应用程序"""

    def __init__(self, sample_rate: float = 2.0, camera_id: int = 0,
                 output_dir: str = None, save_frames: bool = False):
        """
        初始化应用程序

        Args:
            sample_rate: 采样率（帧/秒）
            camera_id: 摄像头ID
            output_dir: 输出目录
            save_frames: 是否保存帧图像
        """
        self.sample_rate = sample_rate
        self.camera_id = camera_id
        self.save_frames = save_frames
        self.output_dir = output_dir or os.path.join(project_root, 'analysis_output')
        self.is_running = False

        # 创建输出目录
        os.makedirs(self.output_dir, exist_ok=True)

        # 初始化组件
        self.camera = CameraCapture(camera_id=camera_id)
        self.sampler = FrameSampler(sample_rate=sample_rate)
        self.analyzer = ClimbingAnalyzer()

        # 分析结果
        self.analysis_results = []

        # 设置信号处理
        signal.signal(signal.SIGINT, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """处理中断信号"""
        print("\n接收到中断信号，正在停止...")
        self.stop()

    def _on_frame_sampled(self, frame_data: dict):
        """
        帧采样回调函数

        Args:
            frame_data: 帧数据
        """
        frame = frame_data['frame']
        frame_number = frame_data['sample_number']
        timestamp = frame_data['sample_time']

        print(f"\n{'='*60}")
        print(f"正在分析第 {frame_number} 帧...")
        print(f"{'='*60}")

        # 保存帧图像（可选）
        if self.save_frames:
            frame_path = os.path.join(
                self.output_dir,
                f"frame_{frame_number:04d}_{int(timestamp)}.jpg"
            )
            import cv2
            cv2.imwrite(frame_path, frame)
            print(f"帧已保存: {frame_path}")

        # 分析帧
        result = self.analyzer.analyze_frame(frame, frame_number)

        # 添加元数据
        result['metadata'] = {
            'frame_number': frame_number,
            'timestamp': timestamp,
            'datetime': datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
        }

        # 保存结果
        self.analysis_results.append(result)

        # 保存到文件
        self._save_result(result, frame_number)

        # 打印简化结果
        self._print_summary(result)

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
        """打印分析摘要"""
        print("\n--- 分析摘要 ---")

        # 场景分析
        scene = result.get('scene_analysis', {})
        print(f"岩壁角度: {scene.get('wall_angle', '未知')}")
        print(f"难度估计: {scene.get('difficulty_estimate', '未知')}")

        # 检测到的技术
        techniques = result.get('detected_techniques', [])
        if techniques:
            print(f"\n检测到的技术动作 ({len(techniques)}个):")
            for tech in techniques:
                print(f"  - [{tech.get('technique_id', '?')}] {tech.get('technique_name', '未知')} "
                      f"({tech.get('body_part', '未知')}) 置信度: {tech.get('confidence', 0):.2f}")
        else:
            print("\n未检测到明确的技术动作")

        # 安全评估
        safety = result.get('safety_assessment', {})
        print(f"\n坠落风险: {safety.get('fall_risk', '未知')}")

        # 教练建议
        suggestions = result.get('coaching_suggestions', [])
        if suggestions:
            print(f"\n改进建议:")
            for i, suggestion in enumerate(suggestions, 1):
                print(f"  {i}. {suggestion}")

        print(f"\n{'='*60}\n")

    def start(self):
        """启动应用程序"""
        print("\n" + "="*60)
        print("  攀岩运动视觉分析系统")
        print("="*60)
        print(f"采样率: {self.sample_rate} fps")
        print(f"摄像头: {self.camera_id}")
        print(f"输出目录: {self.output_dir}")
        print("="*60 + "\n")

        try:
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

            # 主循环
            while self.is_running:
                time.sleep(0.1)

        except Exception as e:
            print(f"运行时错误: {e}")
            self.stop()
            raise

    def stop(self):
        """停止应用程序"""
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


def run_analyzer(sample_rate: float = 2.0, camera_id: int = 0,
                 output_dir: str = None, save_frames: bool = False):
    """
    运行攀岩分析器

    Args:
        sample_rate: 采样率（帧/秒）
        camera_id: 摄像头ID
        output_dir: 输出目录
        save_frames: 是否保存帧图像
    """
    app = ClimbingAnalyzerApp(
        sample_rate=sample_rate,
        camera_id=camera_id,
        output_dir=output_dir,
        save_frames=save_frames
    )

    try:
        app.start()
    except KeyboardInterrupt:
        pass
    finally:
        app.stop()


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description='攀岩运动视觉分析系统')
    parser.add_argument('--sample-rate', '-r', type=float, default=2.0,
                       help='采样率（帧/秒），默认2.0')
    parser.add_argument('--camera', '-c', type=int, default=0,
                       help='摄像头ID，默认0')
    parser.add_argument('--output', '-o', type=str, default=None,
                       help='输出目录')
    parser.add_argument('--save-frames', '-s', action='store_true',
                       help='保存帧图像')

    args = parser.parse_args()

    run_analyzer(
        sample_rate=args.sample_rate,
        camera_id=args.camera,
        output_dir=args.output,
        save_frames=args.save_frames
    )


if __name__ == '__main__':
    main()
