"""
攀岩运动视觉分析 - Streamlit前端应用

支持摄像头实时分析和图像文件分析
使用固定文件方式进行实时显示解耦
"""
import sys
import os
import time
import json
from collections import deque

# 添加src到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import streamlit as st
import cv2
from PIL import Image

from src.pipeline.climbing_analyzer_pipeline import ClimbingAnalyzerPipeline

# 页面配置
st.set_page_config(
    page_title="攀岩运动视觉分析系统",
    page_icon="🧗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 固定文件路径
LATEST_FRAME_FILE = "./analysis_output/latest_frame.jpg"
LATEST_RESULT_FILE = "./analysis_output/latest_result.json"

# 自定义CSS样式
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #e65100;
        margin-bottom: 1rem;
        text-align: center;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        margin-bottom: 2rem;
        text-align: center;
    }
    .technique-badge {
        display: inline-block;
        padding: 0.4rem 1rem;
        border-radius: 0.5rem;
        font-size: 1rem;
        margin: 0.3rem;
        font-weight: bold;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        box-shadow: 0 2px 4px rgba(0,0,0,0.2);
    }
    .technique-desc {
        background-color: #f5f5f5;
        padding: 0.8rem;
        border-radius: 0.3rem;
        margin: 0.5rem 0;
        font-size: 0.95rem;
        color: #333;
    }
    .suggestion-box {
        background-color: #e8f5e9;
        border-left: 4px solid #4caf50;
        padding: 0.8rem;
        margin: 0.5rem 0;
        border-radius: 0 0.3rem 0.3rem 0;
    }
    .status-indicator {
        display: inline-block;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        margin-right: 8px;
    }
    .status-active {
        background-color: #4caf50;
        animation: pulse 2s infinite;
    }
    .status-inactive {
        background-color: #f44336;
    }
    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.5; }
        100% { opacity: 1; }
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """初始化session state"""
    if 'pipeline' not in st.session_state:
        st.session_state.pipeline = None
    if 'analysis_results' not in st.session_state:
        st.session_state.analysis_results = deque(maxlen=10)
    if 'is_analyzing' not in st.session_state:
        st.session_state.is_analyzing = False
    if 'frame_count' not in st.session_state:
        st.session_state.frame_count = 0


def load_latest_frame():
    """从固定文件加载最新帧"""
    if os.path.exists(LATEST_FRAME_FILE):
        try:
            image = Image.open(LATEST_FRAME_FILE)
            return image
        except Exception:
            return None
    return None


def load_latest_result():
    """从固定文件加载最新结果"""
    if os.path.exists(LATEST_RESULT_FILE):
        try:
            with open(LATEST_RESULT_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return None
    return None


def display_technique_card(tech):
    """显示技术动作卡片"""
    tech_name = tech.get('technique_name', '')
    tech_desc = tech.get('technique_description', '')

    if not tech_name:
        return

    st.markdown(f"<div class='technique-badge'>{tech_name}</div>", unsafe_allow_html=True)
    if tech_desc:
        st.markdown(f"<div class='technique-desc'>{tech_desc}</div>", unsafe_allow_html=True)


def display_analysis_result(result):
    """显示分析结果（适配新的JSON格式）"""
    if not result:
        return

    # 检测到的技术
    techniques = result.get('detected_techniques', [])

    if techniques:
        st.markdown("### 🎯 检测到的技术动作")
        for tech in techniques:
            display_technique_card(tech)
    else:
        st.info("未检测到明确的技术动作")

    # 教练建议
    suggestions = result.get('coaching_suggestions', [])
    if suggestions:
        st.markdown("### 💡 教练建议")
        for i, suggestion in enumerate(suggestions, 1):
            st.markdown(f"<div class='suggestion-box'>{i}. {suggestion}</div>", unsafe_allow_html=True)


def analyze_image_file(image_file, output_dir):
    """分析上传的图像文件"""
    os.makedirs(output_dir, exist_ok=True)
    
    temp_path = os.path.join(output_dir, f"uploaded_{int(time.time())}.jpg")
    with open(temp_path, "wb") as f:
        f.write(image_file.getbuffer())

    image = Image.open(temp_path)
    st.image(image, caption="待分析图像", use_container_width=True)

    with st.spinner("正在分析攀岩动作..."):
        pipeline = ClimbingAnalyzerPipeline(output_dir=output_dir)
        result = pipeline.analyze_image(temp_path)

    return result


def start_analysis(sample_rate, camera_id, output_dir, save_frames):
    """启动分析 - 在新进程中执行"""
    import subprocess
    import sys
    
    # 创建Pipeline（只用于启动，不阻塞）
    pipeline = ClimbingAnalyzerPipeline(
        sample_rate=sample_rate,
        camera_id=camera_id,
        output_dir=output_dir,
        save_frames=save_frames
    )
    
    st.session_state.pipeline = pipeline
    st.session_state.is_analyzing = True
    
    try:
        pipeline.start_camera_analysis()
        st.success("分析已启动！")
    except Exception as e:
        st.error(f"启动失败: {e}")
        st.session_state.is_analyzing = False


def stop_analysis():
    """停止分析"""
    if st.session_state.pipeline:
        st.session_state.pipeline.stop()
    st.session_state.is_analyzing = False


def main():
    """主函数"""
    st.markdown('<div class="main-header">🧗 攀岩运动视觉分析系统</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">AI驱动的攀岩技术动作识别与分析</div>', unsafe_allow_html=True)

    init_session_state()

    # 侧边栏配置
    with st.sidebar:
        st.header("⚙️ 配置")

        analysis_mode = st.radio(
            "分析模式",
            ["📷 摄像头实时分析", "🖼️ 图像文件分析"],
            index=1
        )

        st.divider()

        output_dir = st.text_input(
            "输出目录",
            value="./analysis_output",
            help="分析结果和帧图像的保存位置"
        )

        if analysis_mode == "📷 摄像头实时分析":
            sample_rate = st.slider(
                "采样率 (fps)",
                min_value=0.5,
                max_value=5.0,
                value=2.0,
                step=0.5,
                help="每秒采样的帧数"
            )

            camera_id = st.number_input(
                "摄像头ID",
                min_value=0,
                max_value=10,
                value=0,
                help="系统摄像头编号"
            )

            save_frames = st.checkbox(
                "保存帧图像",
                value=True,
                help="是否保存采样的原始帧"
            )

        st.divider()

        # 显示统计信息
        col1, col2 = st.columns(2)
        with col1:
            st.metric("已分析帧数", st.session_state.frame_count)
        with col2:
            st.metric("缓存结果", len(st.session_state.analysis_results))

        if st.button("清空历史", use_container_width=True):
            st.session_state.analysis_results.clear()
            st.session_state.frame_count = 0
            st.rerun()

    # 主内容区
    if analysis_mode == "🖼️ 图像文件分析":
        st.header("🖼️ 图像文件分析")

        uploaded_file = st.file_uploader(
            "上传攀岩图像",
            type=['jpg', 'jpeg', 'png'],
            help="支持 JPG, JPEG, PNG 格式"
        )

        if uploaded_file is not None:
            if st.button("开始分析", type="primary"):
                result = analyze_image_file(uploaded_file, output_dir)
                st.session_state.analysis_results.append(result)
                st.session_state.frame_count += 1

                st.success("分析完成！")
                display_analysis_result(result)

    else:  # 摄像头实时分析
        st.header("📷 摄像头实时分析")

        # 状态显示
        status_placeholder = st.empty()
        if st.session_state.is_analyzing:
            status_placeholder.markdown(
                "<span class='status-indicator status-active'></span> **分析中** - 摄像头正在采集和分析",
                unsafe_allow_html=True
            )
        else:
            status_placeholder.markdown(
                "<span class='status-indicator status-inactive'></span> **已停止** - 点击开始按钮启动分析",
                unsafe_allow_html=True
            )

        # 控制按钮
        col1, col2, col3 = st.columns([1, 1, 3])
        
        with col1:
            if not st.session_state.is_analyzing:
                if st.button("▶️ 开始分析", type="primary", use_container_width=True):
                    start_analysis(sample_rate, camera_id, output_dir, save_frames)
                    st.rerun()
        
        with col2:
            if st.session_state.is_analyzing:
                if st.button("⏹️ 停止分析", type="secondary", use_container_width=True):
                    stop_analysis()
                    st.rerun()

        # 创建两列布局显示视频和结果
        col_video, col_result = st.columns([3, 2])

        with col_video:
            st.subheader("📹 实时视频")
            
            # 从固定文件加载并显示最新帧
            latest_image = load_latest_frame()
            if latest_image:
                st.image(latest_image, use_container_width=True)
            else:
                st.info("等待视频流...\n\n点击「开始分析」按钮启动摄像头")

        with col_result:
            st.subheader("📊 实时判定结果")
            
            # 从固定文件加载并显示最新结果
            latest_result = load_latest_result()
            if latest_result:
                # 更新缓存
                if latest_result not in list(st.session_state.analysis_results):
                    st.session_state.analysis_results.append(latest_result)
                    metadata = latest_result.get('metadata', {})
                    st.session_state.frame_count = metadata.get('frame_number', 0)
                
                display_analysis_result(latest_result)
            else:
                st.info("等待分析结果...")

        # 如果正在分析，定期刷新
        if st.session_state.is_analyzing:
            # 检查pipeline是否还在运行
            if st.session_state.pipeline and st.session_state.pipeline.is_running:
                time.sleep(0.25)  # 每0.25秒刷新一次
                st.rerun()
            else:
                # Pipeline已停止，更新状态
                st.session_state.is_analyzing = False
                st.rerun()

        # 历史结果
        if st.session_state.analysis_results:
            st.divider()
            st.header("📜 历史分析结果")

            results_list = list(st.session_state.analysis_results)
            for i, result in enumerate(reversed(results_list[-5:]), 1):
                metadata = result.get('metadata', {})
                frame_num = metadata.get('frame_number', len(results_list) - i + 1)

                with st.expander(f"分析 #{frame_num} - {metadata.get('datetime', 'N/A')}"):
                    display_analysis_result(result)


if __name__ == '__main__':
    main()
