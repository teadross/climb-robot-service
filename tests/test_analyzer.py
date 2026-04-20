"""
攀岩分析器测试脚本

用于测试analyzer模块的各个功能。
"""

import os
import sys

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.analyzer.camera_capture import CameraCapture
from src.analyzer.frame_sampler import FrameSampler
from src.analyzer.climbing_analyzer import ClimbingAnalyzer


def test_camera():
    """测试摄像头捕获"""
    print("\n" + "="*60)
    print("测试摄像头捕获")
    print("="*60)

    try:
        with CameraCapture(camera_id=0) as camera:
            print("摄像头已启动，显示预览窗口...")
            print("按 'q' 键退出预览")
            camera.preview()
        print("摄像头测试完成")
        return True
    except Exception as e:
        print(f"摄像头测试失败: {e}")
        return False


def test_sampler():
    """测试帧采样"""
    print("\n" + "="*60)
    print("测试帧采样 (采样率: 2 fps, 持续5秒)")
    print("="*60)

    try:
        camera = CameraCapture(camera_id=0)
        camera.start()

        sampler = FrameSampler(sample_rate=2.0)

        sampled_count = [0]

        def on_sample(frame_data):
            sampled_count[0] += 1
            print(f"采样 #{sampled_count[0]}: 帧 #{frame_data['sample_number']}")

        sampler.start(
            frame_source=camera.get_frame,
            callback=on_sample
        )

        import time
        time.sleep(5)

        sampler.stop()
        camera.stop()

        print(f"\n共采样 {sampled_count[0]} 帧")
        print("帧采样测试完成")
        return True
    except Exception as e:
        print(f"帧采样测试失败: {e}")
        return False


def test_analyzer_with_image(image_path: str = None):
    """测试分析器（使用图像文件）"""
    print("\n" + "="*60)
    print("测试攀岩分析器")
    print("="*60)

    analyzer = ClimbingAnalyzer()

    if image_path and os.path.exists(image_path):
        print(f"分析图像: {image_path}")
        result = analyzer.analyze_image_file(image_path)
    else:
        print("未提供图像路径，测试摄像头实时分析...")
        print("请确保摄像头前有一张攀岩图片")

        try:
            with CameraCapture(camera_id=0) as camera:
                import time
                time.sleep(2)  # 等待摄像头稳定

                frame_data = camera.get_frame()
                if frame_data is None:
                    print("无法获取帧")
                    return False

                print("获取到帧，开始分析...")
                result = analyzer.analyze_frame(frame_data['frame'], 1)
        except Exception as e:
            print(f"实时分析失败: {e}")
            return False

    # 打印结果
    import json
    print("\n分析结果:")
    print(json.dumps(result, ensure_ascii=False, indent=2))

    return True


def test_full_pipeline():
    """测试完整流程（简化版）"""
    print("\n" + "="*60)
    print("测试完整流程 (10秒)")
    print("="*60)

    from src.analyzer.main import ClimbingAnalyzerApp

    app = ClimbingAnalyzerApp(
        sample_rate=2.0,
        camera_id=0,
        save_frames=True
    )

    import threading
    import time

    # 在另一个线程中运行
    def run_app():
        try:
            app.start()
        except KeyboardInterrupt:
            pass

    thread = threading.Thread(target=run_app)
    thread.daemon = True
    thread.start()

    # 运行10秒后停止
    time.sleep(10)
    app.stop()

    print("\n完整流程测试完成")
    return True


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='攀岩分析器测试')
    parser.add_argument('--test', '-t', type=str,
                       choices=['camera', 'sampler', 'analyzer', 'full', 'all'],
                       default='all',
                       help='选择测试项目')
    parser.add_argument('--image', '-i', type=str,
                       help='测试分析器时使用的图像路径')

    args = parser.parse_args()

    tests = {
        'camera': test_camera,
        'sampler': test_sampler,
        'analyzer': lambda: test_analyzer_with_image(args.image),
        'full': test_full_pipeline
    }

    if args.test == 'all':
        print("\n运行所有测试...\n")
        for name, test_func in tests.items():
            try:
                test_func()
            except Exception as e:
                print(f"测试 '{name}' 失败: {e}")
    else:
        tests[args.test]()


if __name__ == '__main__':
    main()
