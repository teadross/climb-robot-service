"""
多跳问答Pipeline

实现多跳推理问答流程，不使用langgraph，保持代码简单
核心流程：查询改写 -> 改写 -> 搜索 -> 思考 -> 规划 -> (循环) -> 回答
"""
import json
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from src.llm.chat_client import ChatClient
from src.rag.retriever import RAGRetriever
from src.pipeline.query_rewriter import QueryRewriter


@dataclass
class MultiHopState:
    """多跳问答状态"""
    original_query: str
    history: List[Dict[str, str]] = field(default_factory=list)

    # 思维链
    chain_of_thought: List[str] = field(default_factory=list)

    # 查询相关
    current_query: str = ""
    searched_queries: List[str] = field(default_factory=list)

    # 检索结果
    all_documents: List[Dict] = field(default_factory=list)
    current_documents: List[Dict] = field(default_factory=list)

    # 控制流程
    iteration: int = 0
    max_iteration: int = 5
    can_answer: bool = False

    # 答案
    answer: str = ""

    # 查询改写信息
    rewritten_query: str = ""
    rewrite_info: Dict = field(default_factory=dict)


class MultiHopPipeline:
    """
    多跳问答Pipeline

    处理需要多步推理的复杂问题，例如：
    "执导了电影《奥本海默》的导演的处女作是什么？"
    第1跳：找到《奥本海默》的导演 -> 诺兰
    第2跳：找到诺兰的处女作 -> 《追随》
    """

    def __init__(
        self,
        retriever: RAGRetriever,
        chat_client: ChatClient,
        max_iteration: int = 5
    ):
        """
        初始化多跳Pipeline

        Args:
            retriever: RAG检索器
            chat_client: 聊天客户端
            max_iteration: 最大迭代次数
        """
        self.retriever = retriever
        self.chat_client = chat_client
        self.max_iteration = max_iteration
        self.query_rewriter = QueryRewriter(chat_client)

    def query(
        self,
        question: str,
        history: List[Dict[str, str]] = None,
        stream: bool = False,
        top_k: int = None,
        rerank_top_n: int = None,
        rerank_threshold: float = None,
        embed_threshold: float = None
    ) -> Dict[str, Any]:
        """
        执行多跳问答

        Args:
            question: 用户问题
            history: 对话历史
            stream: 是否使用流式输出
            top_k: RRF召回数量
            rerank_top_n: 重排序后返回数量
            rerank_threshold: Reranker分数阈值
            embed_threshold: Embedding相似度阈值

        Returns:
            包含答案、思维链、迭代次数等信息的字典
        """
        # 使用config中的默认值
        from src.config import RAG_CONFIG
        self.search_params = {
            'top_k': top_k or RAG_CONFIG.get('top_k', 30),
            'rerank_top_n': rerank_top_n or RAG_CONFIG.get('rerank_top_n', 10),
            'rerank_threshold': rerank_threshold if rerank_threshold is not None else RAG_CONFIG.get('rerank_threshold', 0.5),
            'embed_threshold': embed_threshold if embed_threshold is not None else RAG_CONFIG.get('embed_threshold', 0.5)
        }

        if stream:
            # 流式模式：返回生成器
            return self._query_stream(question, history)
        else:
            # 非流式模式：直接返回结果
            return self._query_sync(question, history)

    def _query_sync(
        self,
        question: str,
        history: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """同步执行多跳问答（非流式）"""
        # 先进行查询改写
        print("[查询改写] 执行查询改写...")
        rewrite_result = self.query_rewriter.rewrite(question, history)
        rewritten_question = rewrite_result['rewritten_query']
        print(f"[查询改写] 原文: {question}")
        print(f"[查询改写] 改写: {rewritten_question}")
        print(f"[查询改写] 类型: {rewrite_result['rewrite_type']}")

        # 初始化状态
        state = MultiHopState(
            original_query=question,
            history=history or [],
            max_iteration=self.max_iteration,
            rewritten_query=rewritten_question,
            rewrite_info=rewrite_result
        )

        print(f"\n{'='*60}")
        print(f"多跳问答: {question}")
        print(f"改写后: {rewritten_question}")
        print(f"{'='*60}")

        # 第1步：改写查询（使用改写后的问题）
        state = self._rewrite(state)

        # 主循环
        while state.iteration < state.max_iteration and not state.can_answer:
            state.iteration += 1
            print(f"\n--- 迭代 {state.iteration}/{state.max_iteration} ---")

            # 第2步：搜索
            state = self._search(state)

            # 第3步：思考
            state = self._think(state)

            if state.can_answer:
                break

            # 第4步：规划下一步
            state = self._plan(state)

        # 第5步：生成答案
        state = self._answer(state, stream=False)

        return {
            'answer': state.answer,
            'chain_of_thought': state.chain_of_thought,
            'iterations': state.iteration,
            'documents': state.all_documents,
            'is_stream': False,
            'rewritten_query': state.rewritten_query,
            'rewrite_info': state.rewrite_info
        }

    def _query_stream(
        self,
        question: str,
        history: List[Dict[str, str]] = None
    ):
        """
        流式执行多跳问答
        生成中间过程信息和最终答案
        """
        # 先进行查询改写
        print("[查询改写] 执行查询改写...")
        rewrite_result = self.query_rewriter.rewrite(question, history)
        rewritten_question = rewrite_result['rewritten_query']
        print(f"[查询改写] 原文: {question}")
        print(f"[查询改写] 改写: {rewritten_question}")
        print(f"[查询改写] 类型: {rewrite_result['rewrite_type']}")

        # 初始化状态
        state = MultiHopState(
            original_query=question,
            history=history or [],
            max_iteration=self.max_iteration,
            rewritten_query=rewritten_question,
            rewrite_info=rewrite_result
        )

        yield {
            'type': 'start',
            'message': f'开始处理: {question}'
        }

        # 发送改写信息
        yield {
            'type': 'query_rewrite',
            'original_query': question,
            'rewritten_query': rewritten_question,
            'rewrite_type': rewrite_result['rewrite_type']
        }

        # 第1步：改写查询（使用改写后的问题）
        state = self._rewrite(state)
        yield {
            'type': 'rewrite',
            'query': state.current_query,
            'can_answer_directly': state.can_answer
        }

        if state.can_answer:
            # 可以直接回答，跳过搜索
            yield {
                'type': 'info',
                'message': '判断为可直接回答的问题'
            }
        else:
            # 主循环
            while state.iteration < state.max_iteration and not state.can_answer:
                state.iteration += 1

                yield {
                    'type': 'iteration_start',
                    'iteration': state.iteration,
                    'max_iteration': state.max_iteration
                }

                # 第2步：搜索
                state = self._search(state)
                yield {
                    'type': 'search',
                    'query': state.current_query,
                    'doc_count': len(state.current_documents),
                    'total_docs': len(state.all_documents)
                }

                # 第3步：思考
                state = self._think(state)
                # 获取最新的思考
                latest_thought = state.chain_of_thought[-1] if state.chain_of_thought else ""
                yield {
                    'type': 'think',
                    'thought': latest_thought,
                    'can_answer': state.can_answer,
                    'chain_of_thought': state.chain_of_thought.copy()
                }

                if state.can_answer:
                    break

                # 第4步：规划下一步
                state = self._plan(state)
                yield {
                    'type': 'plan',
                    'next_query': state.current_query,
                    'searched_queries': state.searched_queries.copy()
                }

        # 第5步：生成答案（流式）
        yield {
            'type': 'answer_start',
            'iterations': state.iteration,
            'total_documents': len(state.all_documents)
        }

        # 流式生成答案
        answer_generator = self._answer_stream(state)
        for chunk in answer_generator:
            yield {
                'type': 'answer_chunk',
                'chunk': chunk
            }

        # 最终状态
        yield {
            'type': 'complete',
            'answer': state.answer,
            'chain_of_thought': state.chain_of_thought,
            'iterations': state.iteration,
            'documents': state.all_documents,
            'rewritten_query': state.rewritten_query,
            'rewrite_info': state.rewrite_info
        }

    def _rewrite(self, state: MultiHopState) -> MultiHopState:
        """
        改写查询节点
        - 判断是否可以直接回答（闲聊、问候等）
        - 结合历史对话进行指代消解
        """
        print("[改写] 分析查询...")

        # 构建prompt
        history_str = self._format_history(state.history)

        prompt = f"""你是一个查询改写助手。请分析以下查询：

历史对话：
{history_str}

当前查询：{state.original_query}

请判断：
1. 这是否是闲聊/问候/常识问题（可以直接回答，无需检索）？
2. 如果需要检索，请改写查询（进行指代消解，使问题更清晰）

请按以下JSON格式输出：
{{"can_answer_directly": true/false, "rewritten_query": "改写后的查询"}}

注意：
- 如果是闲聊/问候/常识，can_answer_directly设为true，rewritten_query为空字符串
- 如果需要检索，can_answer_directly设为false，rewritten_query为改写后的查询
- 改写时要消解代词（他、她、它、这个、那个等），替换为具体实体
"""

        try:
            response = self.chat_client.chat(prompt, temperature=0.3)

            # 解析JSON
            json_match = re.search(r'\{[^}]+\}', response)
            if json_match:
                result = json.loads(json_match.group())
                can_answer_directly = result.get('can_answer_directly', False)
                rewritten_query = result.get('rewritten_query', state.original_query)

                if can_answer_directly:
                    state.can_answer = True
                    state.current_query = ""
                    print(f"[改写] 判断为直接回答类型")
                else:
                    state.current_query = rewritten_query or state.original_query
                    print(f"[改写] 改写后查询: {state.current_query}")
            else:
                state.current_query = state.original_query
                print(f"[改写] 使用原查询: {state.current_query}")

        except Exception as e:
            print(f"[改写] 出错: {e}，使用原查询")
            state.current_query = state.original_query

        return state

    def _search(self, state: MultiHopState) -> MultiHopState:
        """搜索节点：执行检索"""
        if not state.current_query:
            print("[搜索] 查询为空，跳过")
            return state

        print(f"[搜索] 查询: {state.current_query}")

        # 获取检索参数
        search_params = getattr(self, 'search_params', {})
        top_k = search_params.get('top_k', 30)
        rerank_top_n = search_params.get('rerank_top_n', 15)
        rerank_threshold = search_params.get('rerank_threshold', 0.5)
        embed_threshold = search_params.get('embed_threshold', 0.5)

        print(f"[搜索] 参数: top_k={top_k}, rerank_top_n={rerank_top_n}, rerank_threshold={rerank_threshold}, embed_threshold={embed_threshold}")

        # RRF召回
        retrieved_docs = self.retriever.rrf_bi_encoder_retrieve(
            state.current_query, top_k=top_k, embed_threshold=embed_threshold
        )

        # 重排序
        retrieved_docs = self.retriever.cross_encoder_retrieve(
            state.current_query, retrieved_docs, top_n=rerank_top_n, rerank_threshold=rerank_threshold
        )

        print(f"[搜索] 召回 {len(retrieved_docs)} 条文档")

        # 保存当前文档
        state.current_documents = retrieved_docs
        state.all_documents.extend(retrieved_docs)

        # 记录已搜索的查询
        state.searched_queries.append(state.current_query)

        return state

    def _think(self, state: MultiHopState) -> MultiHopState:
        """
        思考节点
        - 评估当前信息是否足够回答问题
        - 记录思考过程到思维链
        """
        print("[思考] 评估信息...")

        # 格式化当前文档
        context = self._format_documents(state.current_documents)

        # 格式化思维链历史
        cot_history = "\n".join([f"{i+1}. {thought}" for i, thought in enumerate(state.chain_of_thought)])

        prompt = f"""你是一个智能助手，专门解决多跳推理问题。

原始问题：{state.original_query}

之前的思考过程：
{cot_history if cot_history else "（无）"}

当前检索到的文档：
{context}

请分析：
1. 从当前文档中学到了什么关键信息？
2. 这些信息是否足以回答原始问题？
3. 如果不足，还缺少哪些信息？

请按以下JSON格式输出：
{{"current_thought": "本次思考内容（简洁）", "can_answer": true/false, "missing_info": "缺少的信息（如果can_answer为false）"}}
"""

        try:
            response = self.chat_client.chat(prompt, temperature=0.3)

            # 解析JSON
            json_match = re.search(r'\{[^}]+\}', response)
            if json_match:
                result = json.loads(json_match.group())
                current_thought = result.get('current_thought', '')
                can_answer = result.get('can_answer', False)
                missing_info = result.get('missing_info', '')

                # 添加到思维链
                if current_thought:
                    state.chain_of_thought.append(current_thought)

                state.can_answer = can_answer

                if can_answer:
                    print(f"[思考] 信息足够，可以回答")
                else:
                    print(f"[思考] 信息不足，缺少: {missing_info}")
            else:
                # 如果解析失败，假设信息不足继续搜索
                state.chain_of_thought.append("无法解析思考结果，继续搜索")
                print(f"[思考] 解析失败，继续搜索")

        except Exception as e:
            print(f"[思考] 出错: {e}")
            state.chain_of_thought.append(f"思考过程出错: {e}")

        return state

    def _plan(self, state: MultiHopState) -> MultiHopState:
        """
        规划节点
        - 基于思维链生成下一步查询
        """
        print("[规划] 生成下一步查询...")

        # 格式化思维链
        cot_str = "\n".join([f"{i+1}. {thought}" for i, thought in enumerate(state.chain_of_thought)])

        # 格式化已搜索的查询
        searched_str = "\n".join([f"- {q}" for q in state.searched_queries])

        prompt = f"""你是一个查询规划助手。

原始问题：{state.original_query}

思维链（已学到的信息）：
{cot_str}

已搜索过的查询：
{searched_str}

请基于思维链中的信息，生成下一步的搜索查询。
要求：
1. 查询必须是完整的、自然的问题
2. 不要重复已搜索过的查询
3. 如果上一个查询的结果不符合你的要求，你应该尝试彻底换一个查询方向
3. 对于一个可拆解查询，你应该生成多个查询，逐次拆解。例如，用户提问：挑战性、复杂性分别是什么？，你应该拆解为："挑战性是什么？”、“复杂性是什么？”
3. 基于已知线索继续追问
4. 如果信息足够，返回空列表

请按以下JSON格式输出：
{{"next_queries": ["查询1", "查询2"]}}

注意：
- 如果有多个独立问题需要查询，可以返回多个
- 如果信息足够，返回 {{"next_queries": []}}
"""

        try:
            response = self.chat_client.chat(prompt, temperature=0.3)

            # 解析JSON
            json_match = re.search(r'\{[^}]+\}', response)
            if json_match:
                result = json.loads(json_match.group())
                next_queries = result.get('next_queries', [])

                # 过滤已搜索的查询
                new_queries = [q for q in next_queries if q not in state.searched_queries]

                if new_queries:
                    state.current_query = new_queries[0]  # 初步设计：取第一个新查询，拆解出的多余查询依赖下一次拆解完成
                    print(f"[规划] 下一步查询: {state.current_query}")
                else:
                    # 没有新查询，结束搜索
                    state.can_answer = True
                    print(f"[规划] 无新查询，准备回答")
            else:
                # 解析失败，结束搜索
                state.can_answer = True
                print(f"[规划] 解析失败，准备回答")

        except Exception as e:
            print(f"[规划] 出错: {e}，准备回答")
            state.can_answer = True

        return state

    def _answer(self, state: MultiHopState, stream: bool = False) -> MultiHopState:
        """生成最终答案"""
        print(f"\n[回答] 生成最终答案...")

        # 格式化所有文档
        context = self._format_documents(state.all_documents, dedup=True)

        # 格式化思维链
        cot_str = "\n".join([f"{i+1}. {thought}" for i, thought in enumerate(state.chain_of_thought)])

        prompt = f"""请基于以下信息回答用户的问题。

原始问题：{state.original_query}

检索到的相关文档：
{context}

思维链（推理过程）：
{cot_str}

请给出完整、准确的答案。要求：
1. 首先给出直接答案
2. 然后简要说明推理过程
3. 基于检索到的文档内容回答，不要添加外部信息
"""

        try:
            if stream:
                # 流式生成（返回生成器）
                state.answer = self.chat_client.chat_stream(prompt, temperature=0.7)
            else:
                answer = self.chat_client.chat(prompt, temperature=0.7)
                state.answer = answer
                print(f"[回答] 答案生成完成")
        except Exception as e:
            state.answer = f"生成答案时出错: {e}"
            print(f"[回答] 出错: {e}")

        return state

    def _answer_stream(self, state: MultiHopState):
        """
        流式生成最终答案
        返回生成器，产生答案的每个chunk
        """
        print(f"\n[回答] 流式生成最终答案...")

        # 格式化所有文档
        context = self._format_documents(state.all_documents, dedup=True)

        # 格式化思维链
        cot_str = "\n".join([f"{i+1}. {thought}" for i, thought in enumerate(state.chain_of_thought)])

        prompt = f"""请基于以下信息回答用户的问题。

原始问题：{state.original_query}

检索到的相关文档：
{context}

思维链（推理过程）：
{cot_str}

请给出完整、准确的答案。要求：
1. 首先给出直接答案
2. 然后简要说明推理过程
3. 基于检索到的文档内容回答，不要添加外部信息
"""

        try:
            # 流式生成
            full_answer = ""
            for chunk in self.chat_client.chat_stream(prompt, temperature=0.7):
                full_answer += chunk
                yield chunk
            state.answer = full_answer
            print(f"[回答] 答案流式生成完成")
        except Exception as e:
            error_msg = f"生成答案时出错: {e}"
            state.answer = error_msg
            yield error_msg
            print(f"[回答] 出错: {e}")

    def _format_history(self, history: List[Dict[str, str]]) -> str:
        """格式化历史对话"""
        if not history:
            return "无"

        result = []
        for msg in history:
            role = "用户" if msg.get("role") == "user" else "助手"
            result.append(f"{role}: {msg.get('content', '')}")
        return "\n".join(result)

    def _format_documents(self, documents: List[Dict], dedup: bool = False) -> str:
        """格式化文档列表"""
        if not documents:
            return "无相关文档"

        # 去重
        if dedup:
            seen = set()
            unique_docs = []
            for doc in documents:
                text = doc.get('recalled_text', '')
                if text and text not in seen:
                    seen.add(text)
                    unique_docs.append(doc)
            documents = unique_docs

        result = []
        for i, doc in enumerate(documents[:10], 1):  # 最多取10条
            text = doc.get('recalled_text', '')
            score = doc.get('rerank_score', doc.get('rrf_score', 0))
            result.append(f"[{i}] (相关度: {score:.2f}) {text}")

        return "\n\n".join(result)
