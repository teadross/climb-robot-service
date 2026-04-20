"""
攀岩运动视觉分析CLI工具

支持摄像头实时分析和图像文件分析
"""
import sys
import os
import argparse
import time

# 添加src到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.pipeline.climbing_analyzer_pipeline import ClimbingAnalyzerPipeline
from src.llm import ChatClient


def run_camera_analysis(sample_rate: float = 2.0, camera_id: int = 0,
                       output_dir: str = None, save_frames: bool = False,
                       duration: int = None):
    """
    运行摄像头实时分析

    Args:
        sample_rate: 采样率（帧/秒）
        camera_id: 摄像头ID
        output_dir: 输出目录
        save_frames: 是否保存帧图像
        duration: 运行时长（秒），None表示一直运行直到Ctrl+C
    """
    pipeline = ClimbingAnalyzerPipeline(
        sample_rate=sample_rate,
        camera_id=camera_id,
        output_dir=output_dir,
        save_frames=save_frames
    )

    try:
        pipeline.start_camera_analysis()

        if duration:
            print(f"将在 {duration} 秒后自动停止...")
            time.sleep(duration)
        else:
            # 一直运行直到Ctrl+C
            while pipeline.is_running:
                time.sleep(0.1)

    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        pipeline.stop()


def run_image_analysis(image_path: str, output_dir: str = None):
    """
    分析单张图像

    Args:
        image_path: 图像文件路径
        output_dir: 输出目录
    """
    if not os.path.exists(image_path):
        print(f"错误: 图像文件不存在: {image_path}")
        return

    pipeline = ClimbingAnalyzerPipeline(output_dir=output_dir)
    result = pipeline.analyze_image(image_path)

    print(f"\n分析完成!")
    print(f"结果保存在: {pipeline.output_dir}")


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(
        description='攀岩运动视觉分析系统 - CLI工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 摄像头实时分析（默认配置）
  python ana_pipe.py camera

  # 摄像头分析，每秒2帧，保存帧图像
  python ana_pipe.py camera -r 2 -s

  # 分析图像文件
  python ana_pipe.py image path/to/image.jpg

  # 指定输出目录
  python ana_pipe.py camera -o ./my_output -s
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='可用命令')

    # camera 命令
    camera_parser = subparsers.add_parser('camera', help='摄像头实时分析')
    camera_parser.add_argument('--sample-rate', '-r', type=float, default=2.0,
                              help='采样率（帧/秒），默认2.0')
    camera_parser.add_argument('--camera', '-c', type=int, default=0,
                              help='摄像头ID，默认0')
    camera_parser.add_argument('--output', '-o', type=str, default=None,
                              help='输出目录')
    camera_parser.add_argument('--save-frames', '-s', action='store_true',
                              help='保存帧图像')
    camera_parser.add_argument('--duration', '-d', type=int, default=None,
                              help='运行时长（秒），默认一直运行')

    # image 命令
    image_parser = subparsers.add_parser('image', help='分析图像文件')
    image_parser.add_argument('path', type=str, help='图像文件路径')
    image_parser.add_argument('--output', '-o', type=str, default=None,
                             help='输出目录')

    args = parser.parse_args()

    if args.command == 'camera':
        run_camera_analysis(
            sample_rate=args.sample_rate,
            camera_id=args.camera,
            output_dir=args.output,
            save_frames=args.save_frames,
            duration=args.duration
        )
    elif args.command == 'image':
        run_image_analysis(
            image_path=args.path,
            output_dir=args.output
        )
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
