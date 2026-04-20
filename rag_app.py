"""
Streamlit前端应用

支持单跳（快速/直接回答）和多跳（深度/仔细思考）两种模式
"""
import sys
import os

# 添加src到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import streamlit as st
from rag_pipe import RAGPipeline
from src.config import RAG_CONFIG

# 页面配置
st.set_page_config(
    page_title="RAG问答系统",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .search-result {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
    }
    .result-title {
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }
    .result-content {
        color: #333;
        line-height: 1.6;
    }
    .score-badge {
        display: inline-block;
        padding: 0.2rem 0.5rem;
        border-radius: 0.3rem;
        font-size: 0.8rem;
        margin-right: 0.5rem;
    }
    .rrf-score {
        background-color: #e3f2fd;
        color: #1976d2;
    }
    .rerank-score {
        background-color: #f3e5f5;
        color: #7b1fa2;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
    }
    .user-message {
        background-color: #e3f2fd;
        margin-left: 2rem;
    }
    .assistant-message {
        background-color: #f5f5f5;
        margin-right: 2rem;
    }
    .source-box {
        background-color: #fff3e0;
        border-left: 4px solid #ff9800;
        padding: 0.8rem;
        margin: 0.5rem 0;
        border-radius: 0 0.3rem 0.3rem 0;
    }
    .mode-badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 1rem;
        font-size: 0.9rem;
        font-weight: bold;
        margin-bottom: 1rem;
    }
    .mode-fast {
        background-color: #e8f5e9;
        color: #2e7d32;
        border: 2px solid #4caf50;
    }
    .mode-deep {
        background-color: #fff3e0;
        color: #ef6c00;
        border: 2px solid #ff9800;
    }
    .thinking-box {
        background-color: #f3e5f5;
        border-left: 4px solid #9c27b0;
        padding: 1rem;
        margin: 1rem 0;
        border-radius: 0 0.3rem 0.3rem 0;
    }
    .thinking-title {
        font-weight: bold;
        color: #7b1fa2;
        margin-bottom: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)


def init_pipeline():
    """初始化RAG管道"""
    if 'pipeline' not in st.session_state:
        with st.spinner("正在初始化RAG系统..."):
            pipeline = RAGPipeline()
            pipeline.initialize()
            st.session_state.pipeline = pipeline
            st.session_state.chat_history = []
            st.session_state.current_mode = 'single'  # 默认单跳模式
        st.success("RAG系统初始化完成！")


def display_document_card(doc, index, is_multi_hop=False):
    """统一显示单个文档卡片
    
    Args:
        doc: 文档数据
        index: 文档序号
        is_multi_hop: 是否来自多跳模式（不同字段名）
    """
    with st.container():
        col1, col2 = st.columns([4, 1])

        with col1:
            st.markdown(f"**结果 {index}**")
            # 显示标题层级
            titles = []
            if is_multi_hop:
                # 多跳模式的字段名
                metadata = doc.get('metadata', {})
                if metadata.get('一级标题'):
                    titles.append(metadata['一级标题'])
                if metadata.get('二级标题'):
                    titles.append(metadata['二级标题'])
                if metadata.get('三级标题'):
                    titles.append(metadata['三级标题'])
                if metadata.get('四级标题'):
                    titles.append(metadata['四级标题'])
            else:
                # 单跳模式的字段名
                if doc.get('一级标题'):
                    titles.append(doc['一级标题'])
                if doc.get('二级标题'):
                    titles.append(doc['二级标题'])
                if doc.get('三级标题'):
                    titles.append(doc['三级标题'])
                if doc.get('四级标题'):
                    titles.append(doc['四级标题'])

            if titles:
                st.markdown(f"📑 {' > '.join(titles)}")

        with col2:
            rrf_score = doc.get('rrf_score', 0)
            rerank_score = doc.get('rerank_score', 0)
            st.markdown(
                f"<span class='score-badge rrf-score'>RRF: {rrf_score:.3f}</span>"
                f"<span class='score-badge rerank-score'>Rerank: {rerank_score:.3f}</span>",
                unsafe_allow_html=True
            )

        # 显示召回文段
        with st.expander("📄 查看召回文段"):
            if is_multi_hop:
                recalled_text = doc.get('recalled_text', '')
            else:
                recalled_text = doc.get('召回文段', '')
            st.markdown(recalled_text)

        st.divider()


def display_search_results(results, show_title=True):
    """显示搜索结果（单跳模式）"""
    if not results:
        return
        
    if show_title:
        st.markdown("### 📚 检索到的相关文档")

    for i, result in enumerate(results, 1):
        display_document_card(result, i, is_multi_hop=False)


def display_retrieved_documents(documents, title="📚 检索到的相关文档", is_multi_hop=False):
    """统一显示召回文档（支持单跳和多跳模式）
    
    Args:
        documents: 文档列表
        title: 标题
        is_multi_hop: 是否来自多跳模式
    """
    if not documents:
        return
    
    # 使用折叠框包装所有文档
    with st.expander(f"{title} ({len(documents)} 条)", expanded=False):
        for i, doc in enumerate(documents, 1):
            display_document_card(doc, i, is_multi_hop=is_multi_hop)


def stream_answer_single(pipeline, query, history=None, top_k=None, rerank_top_n=None, rerank_threshold=0.5, embed_threshold=0.5):
    """单跳模式流式显示答案"""
    full_answer = ""

    # 执行单跳问答（流式）
    result = pipeline.single_hop.query(
        query,
        history=history,
        stream=True,
        top_k=top_k,
        rerank_top_n=rerank_top_n,
        rerank_threshold=rerank_threshold,
        embed_threshold=embed_threshold
    )

    # 显示查询改写信息
    if result.get('rewritten_query'):
        with st.expander("📝 查看查询改写", expanded=False):
            st.markdown(f"**原始问题：** {query}")
            st.markdown(f"**改写后：** {result['rewritten_query']}")
            rewrite_info = result.get('rewrite_info', {})
            if rewrite_info.get('rewrite_type') == 'multi_turn':
                st.info("🔄 多轮对话指代消解")
            else:
                st.info("✨ 单轮对话优化")

    # 先显示标题
    st.markdown("### 💡 答案")
    # 再创建占位符（确保在标题之后）
    answer_placeholder = st.empty()

    # 流式获取回答
    try:
        for chunk in result['answer']:
            full_answer += chunk
            answer_placeholder.markdown(full_answer + "▌")
    except Exception as e:
        # 如果流式输出失败，使用非流式方式
        print(f"流式输出失败，切换到非流式: {e}")
        result = pipeline.single_hop.query(
            query,
            history=history,
            stream=False,
            top_k=top_k,
            rerank_top_n=rerank_top_n,
            rerank_threshold=rerank_threshold,
            embed_threshold=embed_threshold
        )
        full_answer = result['answer']
        answer_placeholder.markdown(full_answer)

    # 最终显示（移除光标）
    answer_placeholder.markdown(full_answer)

    return full_answer, result.get('results', [])


def display_multi_hop_result(result, stream=False):
    """显示多跳问答结果"""
    # 显示查询改写信息
    if result.get('rewritten_query'):
        with st.expander("📝 查看查询改写", expanded=False):
            original_query = result.get('original_query', '')
            if not original_query:
                # 尝试从rewrite_info获取
                rewrite_info = result.get('rewrite_info', {})
                original_query = rewrite_info.get('original_query', '')
            st.markdown(f"**原始问题：** {original_query}")
            st.markdown(f"**改写后：** {result['rewritten_query']}")
            rewrite_info = result.get('rewrite_info', {})
            if rewrite_info.get('rewrite_type') == 'multi_turn':
                st.info("🔄 多轮对话指代消解")
            else:
                st.info("✨ 单轮对话优化")

    # 显示思维链
    if result.get('chain_of_thought'):
        with st.expander("🧠 查看思考过程", expanded=True):
            # 使用st.container替代原始HTML，避免样式问题
            with st.container():
                st.markdown("**思维链（推理过程）**")
                for i, thought in enumerate(result['chain_of_thought'], 1):
                    st.markdown(f"**{i}.** {thought}")

    # 显示统计信息
    col1, col2 = st.columns(2)
    with col1:
        st.info(f"迭代次数: {result.get('iterations', 0)}")
    with col2:
        st.info(f"检索文档数: {len(result.get('documents', []))}")

    # 显示答案
    st.markdown("### 💡 答案")
    answer = result.get('answer', '')

    # 如果是流式输出，需要迭代生成器
    if stream and result.get('is_stream') and hasattr(answer, '__iter__') and not isinstance(answer, str):
        answer_placeholder = st.empty()
        full_answer = ""
        try:
            for chunk in answer:
                full_answer += chunk
                answer_placeholder.markdown(full_answer + "▌")
            answer_placeholder.markdown(full_answer)
            return full_answer
        except Exception as e:
            st.error(f"流式输出失败: {e}")
            return str(answer)
    else:
        st.markdown(answer)
        return answer


def process_single_mode(pipeline, query, history=None, top_k=None, rerank_top_n=None, rerank_threshold=0.5, embed_threshold=0.5, stream=False):
    """处理单跳模式"""
    st.markdown('<span class="mode-badge mode-fast">⚡ 快速（直接回答）</span>', unsafe_allow_html=True)

    if stream:
        # 流式模式
        full_answer, results = stream_answer_single(
            pipeline, query, history=history,
            top_k=top_k,
            rerank_top_n=rerank_top_n,
            rerank_threshold=rerank_threshold,
            embed_threshold=embed_threshold
        )
    else:
        # 非流式模式
        with st.spinner("🔍 正在检索并生成答案..."):
            result = pipeline.single_hop.query(
                query,
                history=history,
                stream=False,
                top_k=top_k,
                rerank_top_n=rerank_top_n,
                rerank_threshold=rerank_threshold,
                embed_threshold=embed_threshold
            )
            full_answer = result['answer']
            results = result.get('results', [])

            # 显示查询改写信息
            if result.get('rewritten_query'):
                with st.expander("📝 查看查询改写", expanded=False):
                    st.markdown(f"**原始问题：** {query}")
                    st.markdown(f"**改写后：** {result['rewritten_query']}")
                    rewrite_info = result.get('rewrite_info', {})
                    if rewrite_info.get('rewrite_type') == 'multi_turn':
                        st.info("🔄 多轮对话指代消解")
                    else:
                        st.info("✨ 单轮对话优化")

            st.markdown(f"### 💡 答案\n\n{full_answer}")

    # 显示搜索结果（使用统一的折叠框，单跳模式）
    display_retrieved_documents(results, title="📚 检索到的相关文档", is_multi_hop=False)

    return full_answer


def process_multi_mode(pipeline, query, history=None, max_iteration=None, stream=False, top_k=None, rerank_top_n=None, rerank_threshold=0.5, embed_threshold=0.5):
    """处理多跳模式"""
    st.markdown('<span class="mode-badge mode-deep">🔍 深度（仔细思考）</span>', unsafe_allow_html=True)

    # 更新多跳pipeline的迭代次数
    if max_iteration and hasattr(pipeline.multi_hop, 'max_iteration'):
        pipeline.multi_hop.max_iteration = max_iteration

    if stream:
        # 流式模式：实时显示中间过程
        return process_multi_mode_stream(pipeline, query, history=history, top_k=top_k, rerank_top_n=rerank_top_n, rerank_threshold=rerank_threshold, embed_threshold=embed_threshold)
    else:
        # 非流式模式
        with st.spinner("🧠 正在进行多跳推理..."):
            result = pipeline.multi_hop.query(query, history=history, stream=False, top_k=top_k, rerank_top_n=rerank_top_n, rerank_threshold=rerank_threshold, embed_threshold=embed_threshold)
        # 显示多跳结果
        answer = display_multi_hop_result(result, stream=False)
        # 显示召回文档（使用统一的折叠框）
        display_retrieved_documents(result.get('documents', []), title="📚 检索到的相关文档", is_multi_hop=True)
        return answer


def process_multi_mode_stream(pipeline, query, history=None, top_k=None, rerank_top_n=None, rerank_threshold=0.5, embed_threshold=0.5):
    """流式处理多跳模式，实时显示中间过程"""
    # 创建显示区域
    status_placeholder = st.empty()
    rewrite_placeholder = st.empty()
    query_placeholder = st.empty()
    docs_placeholder = st.empty()
    thought_placeholder = st.empty()
    answer_placeholder = st.empty()

    # 思维链容器
    thoughts = []

    # 查询改写信息
    rewritten_query_info = None

    # 执行流式查询
    result_generator = pipeline.multi_hop.query(
        query,
        history=history,
        stream=True,
        top_k=top_k,
        rerank_top_n=rerank_top_n,
        rerank_threshold=rerank_threshold,
        embed_threshold=embed_threshold
    )

    full_answer = ""
    final_result = None

    for event in result_generator:
        event_type = event.get('type')

        if event_type == 'start':
            status_placeholder.info(event.get('message', '开始处理...'))

        elif event_type == 'query_rewrite':
            # 查询改写信息
            rewritten_query_info = {
                'original': event.get('original_query', ''),
                'rewritten': event.get('rewritten_query', ''),
                'type': event.get('rewrite_type', '')
            }
            with rewrite_placeholder.container():
                with st.expander("📝 查看查询改写", expanded=False):
                    st.markdown(f"**原始问题：** {rewritten_query_info['original']}")
                    st.markdown(f"**改写后：** {rewritten_query_info['rewritten']}")
                    if rewritten_query_info['type'] == 'multi_turn':
                        st.info("🔄 多轮对话指代消解")
                    else:
                        st.info("✨ 单轮对话优化")

        elif event_type == 'rewrite':
            rewritten_query = event.get('query', '')
            if rewritten_query:
                query_placeholder.markdown(f"**改写后的查询:** {rewritten_query}")

        elif event_type == 'iteration_start':
            iteration = event.get('iteration', 0)
            max_iter = event.get('max_iteration', 5)
            status_placeholder.info(f"🔄 迭代 {iteration}/{max_iter}")

        elif event_type == 'search':
            current_query = event.get('query', '')
            doc_count = event.get('doc_count', 0)
            total_docs = event.get('total_docs', 0)
            query_placeholder.markdown(f"**当前查询:** {current_query}")
            docs_placeholder.markdown(f"📚 检索到 {doc_count} 条文档 (累计: {total_docs} 条)")

        elif event_type == 'think':
            thought = event.get('thought', '')
            can_answer = event.get('can_answer', False)
            chain = event.get('chain_of_thought', [])

            # 更新思维链
            thoughts = chain
            thought_text = "\n\n".join([f"{i+1}. {t}" for i, t in enumerate(thoughts)])
            thought_placeholder.markdown(f"**🧠 思考过程:**\n\n{thought_text}")

            if can_answer:
                status_placeholder.success("✅ 信息足够，准备生成答案")

        elif event_type == 'plan':
            next_query = event.get('next_query', '')
            if next_query:
                query_placeholder.markdown(f"**下一步查询:** {next_query}")

        elif event_type == 'answer_start':
            iterations = event.get('iterations', 0)
            total_documents = event.get('total_documents', 0)
            status_placeholder.success(f"✅ 完成 {iterations} 轮迭代，共检索 {total_documents} 条文档，正在生成答案...")

        elif event_type == 'answer_chunk':
            chunk = event.get('chunk', '')
            full_answer += chunk
            answer_placeholder.markdown(f"### 💡 答案\n\n{full_answer}▌")

        elif event_type == 'complete':
            final_result = event
            answer_placeholder.markdown(f"### 💡 答案\n\n{full_answer}")

    # 显示最终统计
    if final_result:
        col1, col2 = st.columns(2)
        with col1:
            st.info(f"迭代次数: {final_result.get('iterations', 0)}")
        with col2:
            st.info(f"检索文档数: {len(final_result.get('documents', []))}")

        # 显示思维链折叠面板
        if thoughts:
            with st.expander("🧠 查看完整思考过程", expanded=False):
                for i, thought in enumerate(thoughts, 1):
                    st.markdown(f"**{i}.** {thought}")

        # 显示召回文档（使用统一的折叠框）
        display_retrieved_documents(final_result.get('documents', []), title="📚 检索到的相关文档", is_multi_hop=True)

    return full_answer


def main():
    # 页面标题
    st.markdown('<div class="main-header">🤖 RAG智能问答系统</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">支持快速回答和深度思考两种模式</div>', unsafe_allow_html=True)

    # 初始化管道
    init_pipeline()

    pipeline = st.session_state.pipeline

    # 侧边栏配置
    with st.sidebar:
        st.markdown("### ⚙️ 问答模式")

        # 模式切换
        mode_options = {
            'single': '⚡ 快速（直接回答）',
            'multi': '🔍 深度（仔细思考）'
        }

        current_mode = st.session_state.get('current_mode', 'single')
        selected_mode = st.radio(
            "选择问答模式:",
            options=list(mode_options.keys()),
            format_func=lambda x: mode_options[x],
            index=0 if current_mode == 'single' else 1
        )

        # 更新当前模式
        if selected_mode != current_mode:
            st.session_state.current_mode = selected_mode
            st.rerun()

        st.divider()

        # 📊 检索参数（两种模式都显示）
        st.markdown("### 📊 检索参数")
        top_k = st.slider("RRF召回数量", min_value=5, max_value=50, value=st.session_state.get('top_k', RAG_CONFIG.get('top_k', 30)), step=5, key='top_k')
        rerank_top_n = st.slider("重排序后数量", min_value=3, max_value=20, value=st.session_state.get('rerank_top_n', RAG_CONFIG.get('rerank_top_n', 10)), step=1, key='rerank_top_n')

        # 🔍 阈值配置（两种模式都显示）
        st.markdown("### 🔍 阈值配置")
        rerank_threshold = st.slider("Reranker分数阈值", min_value=0.0, max_value=1.0, value=st.session_state.get('rerank_threshold', RAG_CONFIG.get('rerank_threshold', 0.5)), step=0.05, key='rerank_threshold')
        embed_threshold = st.slider("Embed相似度阈值", min_value=0.0, max_value=1.0, value=st.session_state.get('embed_threshold', RAG_CONFIG.get('embed_threshold', 0.5)), step=0.05, key='embed_threshold')

        # 📊 推理参数（仅深度模式可编辑）
        st.markdown("### 📊 推理参数")
        if selected_mode == 'multi':
            max_iter = st.slider("最大迭代次数", min_value=2, max_value=10, value=st.session_state.get('max_iter', RAG_CONFIG.get('max_iteration', 5)), step=1, key='max_iter')
            # 更新多跳pipeline的迭代次数
            pipeline.multi_hop.max_iteration = max_iter
        else:
            # 快速模式下显示但禁用
            max_iter = st.slider("最大迭代次数", min_value=2, max_value=10, value=st.session_state.get('max_iter', RAG_CONFIG.get('max_iteration', 5)), step=1, key='max_iter_disabled', disabled=True)
            st.caption("💡 快速模式固定为单轮迭代")

        # 🌊 输出选项（两种模式都支持）
        st.markdown("### 🌊 输出选项")
        use_stream = st.checkbox("流式生成答案", value=st.session_state.get('use_stream', False), key='use_stream')

        st.divider()

        st.markdown("### � 系统信息")
        if pipeline.content:
            st.info(f"已加载 {len(pipeline.content)} 个文档段落")

        # 模式说明
        st.divider()
        st.markdown("### ℹ️ 模式说明")
        if selected_mode == 'single':
            st.markdown("""
            **⚡ 快速模式**
            - 直接检索相关文档
            - 一次性生成答案
            - 适合简单、直接的问题
            """)
        else:
            st.markdown("""
            **🔍 深度模式**
            - 多步推理，逐步深入
            - 自动规划下一步查询
            - 适合复杂、多跳的问题
            """)

        st.divider()

        # 清空对话按钮
        if st.button("🗑️ 清空对话历史", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()

    # 主界面
    # 显示当前模式
    current_mode = st.session_state.get('current_mode', 'single')
    mode_display = {
        'single': '⚡ 快速（直接回答）',
        'multi': '🔍 深度（仔细思考）'
    }
    st.markdown(f"**当前模式:** {mode_display[current_mode]}")

    # 搜索框和提交按钮
    col1, col2 = st.columns([4, 1])

    with col1:
        query = st.text_input(
            "💭 请输入您的问题:",
            placeholder="例如：攀岩运动在中国的发展历程",
            key="query_input"
        )

    with col2:
        # 使用空标签来对齐按钮
        st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
        submit_clicked = st.button("🚀 提交问题", use_container_width=True, type="primary")

    # 检查是否应该触发RAG流程（点击按钮或按回车键）
    # 使用session_state来跟踪上一次的查询，避免重复触发
    if 'last_query' not in st.session_state:
        st.session_state.last_query = ""

    # 检测回车键：当query有值且与上次不同时，认为是新输入
    enter_pressed = False
    if query and query != st.session_state.last_query:
        # 检查是否是新输入（通过session_state标记）
        if 'query_submitted' not in st.session_state:
            st.session_state.query_submitted = False
        # 如果query变了且没有提交过，认为是回车触发
        if not st.session_state.query_submitted:
            enter_pressed = True

    # 触发RAG流程的条件：点击按钮或按回车
    should_trigger = submit_clicked or enter_pressed

    if should_trigger and query:
        # 标记已提交，防止重复触发
        st.session_state.query_submitted = True
        st.session_state.last_query = query

        # 添加用户消息到历史
        st.session_state.chat_history.append({"role": "user", "content": query})

        # 从session_state获取通用参数（使用config作为默认值）
        top_k = st.session_state.get('top_k', RAG_CONFIG.get('top_k', 30))
        rerank_top_n = st.session_state.get('rerank_top_n', RAG_CONFIG.get('rerank_top_n', 10))
        rerank_threshold = st.session_state.get('rerank_threshold', RAG_CONFIG.get('rerank_threshold', 0.5))
        embed_threshold = st.session_state.get('embed_threshold', RAG_CONFIG.get('embed_threshold', 0.5))
        use_stream = st.session_state.get('use_stream', False)

        # 获取对话历史（排除当前最新消息，因为当前消息是正在处理的）
        chat_history = st.session_state.chat_history[:-1] if st.session_state.chat_history else []

        # 根据模式处理，传递相应参数
        if current_mode == 'single':
            full_answer = process_single_mode(
                pipeline, query, history=chat_history,
                top_k=top_k,
                rerank_top_n=rerank_top_n,
                rerank_threshold=rerank_threshold,
                embed_threshold=embed_threshold,
                stream=use_stream
            )
        else:
            # 从session_state获取多跳参数
            max_iter = st.session_state.get('max_iter', RAG_CONFIG.get('max_iteration', 5))
            full_answer = process_multi_mode(
                pipeline, query, history=chat_history,
                max_iteration=max_iter,
                stream=use_stream,
                top_k=top_k,
                rerank_top_n=rerank_top_n,
                rerank_threshold=rerank_threshold,
                embed_threshold=embed_threshold
            )

        # 添加助手消息到历史
        st.session_state.chat_history.append({"role": "assistant", "content": full_answer})

        # 重置提交标记，允许下一次输入
        st.session_state.query_submitted = False

    # 如果query为空，重置提交状态
    if not query:
        st.session_state.query_submitted = False
        st.session_state.last_query = ""

    # 显示对话历史
    if st.session_state.chat_history:
        st.markdown("### 💬 对话历史")

        for message in st.session_state.chat_history:
            if message["role"] == "user":
                st.markdown(
                    f'<div class="chat-message user-message">'
                    f'<strong>👤 用户:</strong><br/>{message["content"]}</div>',
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f'<div class="chat-message assistant-message">'
                    f'<strong>🤖 助手:</strong><br/>{message["content"]}</div>',
                    unsafe_allow_html=True
                )


if __name__ == "__main__":
    main()
