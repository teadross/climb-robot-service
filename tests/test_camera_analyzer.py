"""测试完整流程"""
import sys
import os
import time
sys.path.insert(0, '.')

from src.analyzer.camera_capture import CameraCapture
from src.analyzer.frame_sampler import FrameSampler
from src.analyzer.climbing_analyzer import ClimbingAnalyzer

print('测试完整流程...')
print('='*60)

# 创建输出目录
output_dir = os.path.join('.', 'test_output')
os.makedirs(output_dir, exist_ok=True)
print(f'输出目录: {output_dir}')

callback_count = [0]

def on_frame_sampled(frame_data):
    """采样回调"""
    callback_count[0] += 1
    frame = frame_data['frame']
    frame_number = frame_data['sample_number']
    timestamp = frame_data['sample_time']

    print(f"\n{'='*60}")
    print(f"回调触发 #{callback_count[0]} - 帧 #{frame_number}")
    print(f"帧形状: {frame.shape}")
    print(f"{'='*60}")

    # 保存帧
    import cv2
    frame_path = os.path.join(output_dir, f"frame_{frame_number:04d}.jpg")
    cv2.imwrite(frame_path, frame)
    print(f"帧已保存: {frame_path}")

    # 分析帧
    print("开始分析...")
    analyzer = ClimbingAnalyzer()
    result = analyzer.analyze_frame(frame, frame_number)

    # 保存结果
    import json
    result_path = os.path.join(output_dir, f"analysis_{frame_number:04d}.json")
    with open(result_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"分析结果已保存: {result_path}")

    # 打印摘要
    scene = result.get('scene_analysis', {})
    print(f"\n分析摘要:")
    print(f"  岩壁角度: {scene.get('wall_angle', '未知')}")
    print(f"  难度: {scene.get('difficulty_estimate', '未知')}")
    techniques = result.get('detected_techniques', [])
    print(f"  检测技术: {len(techniques)} 个")

try:
    # 启动摄像头
    camera = CameraCapture(camera_id=0)
    camera.start()

    # 等待稳定
    time.sleep(1)

    # 启动采样器
    sampler = FrameSampler(sample_rate=0.5)  # 每2秒采样一次用于测试
    sampler.start(
        frame_source=camera.get_frame,
        callback=on_frame_sampled
    )

    print("\n系统运行中... 按 Ctrl+C 停止\n")

    # 运行10秒
    time.sleep(10)

    print(f"\n测试完成，回调触发次数: {callback_count[0]}")

except KeyboardInterrupt:
    print("\n用户中断")
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()
finally:
    print("\n清理资源...")
    if 'sampler' in locals():
        sampler.stop()
    if 'camera' in locals():
        camera.stop()
    print(f"输出文件在: {output_dir}")
