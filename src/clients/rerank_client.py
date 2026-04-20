"""
Rerank客户端模块
"""
import requests
from typing import List
from src.config import API_CONFIG


class RerankClient:
    """Rerank客户端：用于对文档进行重排序"""

    def __init__(self, api_key: str = None, base_url: str = None, model_id: str = None):
        self.api_key = api_key or API_CONFIG['api_key']
        self.base_url = base_url or API_CONFIG['base_url']
        self.model_id = model_id or API_CONFIG['rerank_model_id']

    def rerank(self, query: str, documents: List[str], top_n: int, batch_size: int = None) -> List[float]:
        """
        对文档进行重排序（支持分批处理）

        Args:
            query: 查询文本
            documents: 待排序的文档列表
            top_n: 返回前n个结果的分数
            batch_size: 每批处理的文档数量，默认为None（不分批，一次性处理）

        Returns:
            相关性分数列表
        """
        if not documents:
            return []

        # 如果不分批或文档数量小于batch_size，直接处理
        if batch_size is None or len(documents) <= batch_size:
            return self._rerank_batch(query, documents, top_n)

        # 分批处理
        all_scores = []
        total = len(documents)

        for i in range(0, total, batch_size):
            batch = documents[i:i + batch_size]
            # 每批的top_n应该是这批的大小，但最后取前top_n个
            batch_top_n = min(len(batch), top_n)
            batch_scores = self._rerank_batch(query, batch, batch_top_n)
            all_scores.extend(batch_scores)

            # 打印进度
            processed = min(i + batch_size, total)
            print(f"Rerank进度: {processed}/{total} ({processed / total * 100:.1f}%)")

        return all_scores

    def _rerank_batch(self, query: str, documents: List[str], top_n: int) -> List[float]:
        """
        对一批文档进行重排序

        Args:
            query: 查询文本
            documents: 待排序的文档列表
            top_n: 返回前n个结果的分数

        Returns:
            相关性分数列表
        """
        url = f'{self.base_url}/rerank'
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        }
        data = {
            "model": self.model_id,
            "query": query,
            "top_n": top_n,
            "documents": documents,
            "return_documents": True
        }

        response = requests.post(url, headers=headers, json=data)
        results = response.json()['results']
        scores = [res['relevance_score'] for res in results]
        return scores
