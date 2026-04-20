"""
单跳问答Pipeline

实现基础的RAG问答流程：查询改写 -> 检索 -> 回答
适用于直接可以回答的简单问题
"""
from typing import List, Dict, Any, Optional
from src.config import RAG_CONFIG
from src.rag.retriever import RAGRetriever
from src.llm.chat_client import ChatClient
from src.pipeline.query_rewriter import QueryRewriter


class SingleHopPipeline:
    """
    单跳问答Pipeline

    流程：用户问题 -> 查询改写 -> RAG检索 -> LLM回答
    适用于可以直接回答的简单问题
    """

    def __init__(
        self,
        retriever: RAGRetriever,
        chat_client: ChatClient
    ):
        """
        初始化单跳Pipeline

        Args:
            retriever: RAG检索器
            chat_client: 聊天客户端
        """
        self.retriever = retriever
        self.chat_client = chat_client
        self.query_rewriter = QueryRewriter(chat_client)

    def query(
        self,
        question: str,
        history: List[Dict[str, str]] = None,
        top_k: int = None,
        rerank_top_n: int = None,
        rerank_threshold: float = None,
        embed_threshold: float = None,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        执行单跳问答

        Args:
            question: 用户问题
            history: 对话历史
            top_k: RRF召回数量
            rerank_top_n: 重排序后返回数量
            rerank_threshold: Reranker分数阈值
            embed_threshold: Embedding相似度阈值
            stream: 是否使用流式输出

        Returns:
            包含答案和检索结果的字典
        """
        # 使用config中的默认值
        top_k = top_k or RAG_CONFIG.get('top_k', 30)
        rerank_top_n = rerank_top_n or RAG_CONFIG.get('rerank_top_n', 10)
        rerank_threshold = rerank_threshold if rerank_threshold is not None else RAG_CONFIG.get('rerank_threshold', 0.5)
        embed_threshold = embed_threshold if embed_threshold is not None else RAG_CONFIG.get('embed_threshold', 0.5)

        print(f"\n{'='*60}")
        print(f"单跳问答: {question}")
        print(f"参数: top_k={top_k}, rerank_top_n={rerank_top_n}, rerank_threshold={rerank_threshold}, embed_threshold={embed_threshold}")
        print(f"{'='*60}")

        # 1. 查询改写
        print("[改写] 执行查询改写...")
        rewrite_result = self.query_rewriter.rewrite(question, history)
        rewritten_question = rewrite_result['rewritten_query']
        print(f"[改写] 原文: {question}")
        print(f"[改写] 改写: {rewritten_question}")
        print(f"[改写] 类型: {rewrite_result['rewrite_type']}")

        # 2. RAG检索（使用改写后的查询）
        print("[检索] 执行RAG检索...")
        retrieved_docs = self.retriever.rrf_bi_encoder_retrieve(
            rewritten_question, top_k=top_k, embed_threshold=embed_threshold
        )
        print(f"[检索] RRF召回 {len(retrieved_docs)} 条文档")

        # 2. 重排序
        retrieved_docs = self.retriever.cross_encoder_retrieve(
            question, retrieved_docs, top_n=rerank_top_n, rerank_threshold=rerank_threshold
        )
        print(f"[检索] 重排序后返回 {len(retrieved_docs)} 条文档")

        # 3. 格式化结果
        from src.rag.formatter import ResultFormatter
        results = ResultFormatter.format_results(
            retrieved_docs, self.retriever.content_data
        )

        # 4. 生成答案（使用改写后的查询作为问题上下文）
        print("[回答] 生成答案...")
        if stream:
            answer_generator = self.chat_client.chat_with_rag_stream(rewritten_question, results)
            return {
                'answer': answer_generator,
                'results': results,
                'is_stream': True,
                'rewritten_query': rewritten_question,
                'rewrite_info': rewrite_result
            }
        else:
            answer = self.chat_client.chat_with_rag(rewritten_question, results)
            print("[回答] 答案生成完成")

            return {
                'answer': answer,
                'results': results,
                'is_stream': False,
                'rewritten_query': rewritten_question,
                'rewrite_info': rewrite_result
            }

    def query_stream(
        self,
        question: str,
        history: List[Dict[str, str]] = None,
        top_k: int = None,
        rerank_top_n: int = None,
        rerank_threshold: float = None,
        embed_threshold: float = None
    ):
        """
        流式执行单跳问答

        Args:
            question: 用户问题
            history: 对话历史
            top_k: RRF召回数量
            rerank_top_n: 重排序后返回数量
            rerank_threshold: Reranker分数阈值
            embed_threshold: Embedding相似度阈值

        Yields:
            流式输出的文本片段
        """
        result = self.query(
            question=question,
            history=history,
            top_k=top_k,
            rerank_top_n=rerank_top_n,
            rerank_threshold=rerank_threshold,
            embed_threshold=embed_threshold,
            stream=True
        )

        if result['is_stream']:
            yield from result['answer']
        else:
            yield result['answer']
