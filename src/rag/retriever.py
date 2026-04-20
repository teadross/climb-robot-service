"""
RAG检索核心模块

支持从多个chunk文件加载数据并构建索引
"""
import os
import json
import numpy as np
import jieba
from rank_bm25 import BM25Okapi
from collections import defaultdict
from typing import List, Dict, Any, Optional
from src.clients import EmbedClient, RerankClient
from src.rag.faiss_index_manager import FaissIndexManager
from src.config import DATA_PATHS, RAG_CONFIG


class RAGRetriever:
    """RAG检索器：支持稠密向量+BM25混合召回，支持多文件数据加载"""

    def __init__(
        self,
        embed_client: EmbedClient,
        rerank_client: RerankClient,
        content_data: List[Dict] = None,
        chunk_dir: str = None,
        faiss_auto_save: bool = True,
        faiss_auto_load: bool = True,
        faiss_index_name: str = "dense_index"
    ):
        """
        初始化RAG检索器

        Args:
            embed_client: Embedding客户端
            rerank_client: Rerank客户端
            content_data: 内容数据（直接传入或从chunk_dir加载）
            chunk_dir: chunk文件目录，默认从DATA_PATHS读取
            faiss_auto_save: 是否自动保存FAISS索引到本地
            faiss_auto_load: 是否自动从本地加载FAISS索引
            faiss_index_name: FAISS索引文件名
        """
        self.embed_client = embed_client
        self.rerank_client = rerank_client
        self.chunk_dir = chunk_dir or DATA_PATHS.get('chunk_dir', 'data/chunk')

        # 加载内容数据
        if content_data is not None:
            self.content_data = content_data
        else:
            self.content_data = self._load_all_chunks()

        # 索引数据结构
        self.texts = []  # 每个文本块的内容
        self.chunk_indices = []  # 文本块在文档中的位置
        self.original_indices = []  # 所属文档索引
        self.metadata = []  # 文档元数据
        self.source_files = []  # 来源文件

        # 初始化FAISS索引管理器
        self.faiss_manager = FaissIndexManager(
            auto_save=faiss_auto_save,
            auto_load=faiss_auto_load,
            index_name=faiss_index_name
        )

        self._build_index()

    def _load_all_chunks(self) -> List[Dict[str, Any]]:
        """
        从chunk目录加载所有chunk文件

        Returns:
            合并后的所有文本块列表
        """
        if not os.path.exists(self.chunk_dir):
            print(f"警告: chunk目录不存在: {self.chunk_dir}")
            return []

        chunk_files = [
            os.path.join(self.chunk_dir, f)
            for f in os.listdir(self.chunk_dir)
            if f.endswith('.json')
        ]

        if not chunk_files:
            print(f"警告: 在 {self.chunk_dir} 中没有找到chunk文件")
            return []

        all_chunks = []
        for chunk_file in sorted(chunk_files):
            try:
                with open(chunk_file, 'r', encoding='utf-8') as f:
                    chunks = json.load(f)
                    # 添加来源文件信息
                    source_name = os.path.basename(chunk_file)
                    for chunk in chunks:
                        chunk['_source_file'] = source_name
                    all_chunks.extend(chunks)
                    print(f"加载: {source_name} ({len(chunks)} 个文档)")
            except Exception as e:
                print(f"加载文件失败: {chunk_file}, 错误: {e}")

        print(f"\n共加载 {len(chunk_files)} 个文件，{len(all_chunks)} 个文档")
        return all_chunks

    def _build_index(self):
        """构建索引"""
        if not self.content_data:
            print("警告: 没有内容数据，索引为空")
            return

        # 提取所有文本块
        for doc_idx, item in enumerate(self.content_data):
            source_file = item.get('_source_file', 'unknown')

            for block_idx, block in enumerate(item.get('正文', [])):
                if block.get('类型') == '文本':
                    self.texts.append(block['内容'])
                    self.chunk_indices.append(block_idx)
                    self.original_indices.append(doc_idx)
                    self.source_files.append(source_file)
                    self.metadata.append({
                        '一级标题': item.get('一级标题', ''),
                        '二级标题': item.get('二级标题', ''),
                        '三级标题': item.get('三级标题', ''),
                        '四级标题': item.get('四级标题', ''),
                        '正文': item.get('正文', []),
                        '来源文件': source_file
                    })

        if not self.texts:
            print("警告: 没有提取到文本块")
            return

        print(f"\n开始构建索引，共 {len(self.texts)} 条文本块...")

        # 尝试加载或创建FAISS索引
        if not self.faiss_manager.try_load_or_create():
            # 需要创建新索引
            print(f"生成稠密向量...")
            dense_vectors = self.embed_client.embed(self.texts, batch_size=32)
            self.faiss_manager.create_index(dense_vectors)

        # 构建BM25索引
        print("构建BM25稀疏索引...")
        self.tokenized_texts = [list(jieba.cut(text)) for text in self.texts]
        self.bm25 = BM25Okapi(self.tokenized_texts)
        print("索引构建完成")

    def add_documents(self, new_content: List[Dict[str, Any]]) -> int:
        """
        增量添加新文档到索引

        Args:
            new_content: 新文档列表

        Returns:
            添加的文本块数量
        """
        if not new_content:
            return 0

        start_idx = len(self.content_data)
        added_chunks = 0

        # 添加新文档到内容数据
        self.content_data.extend(new_content)

        # 提取新文本块
        new_texts = []
        new_chunk_indices = []
        new_original_indices = []
        new_source_files = []
        new_metadata = []

        for doc_idx, item in enumerate(new_content, start=start_idx):
            source_file = item.get('_source_file', 'unknown')

            for block_idx, block in enumerate(item.get('正文', [])):
                if block.get('类型') == '文本':
                    new_texts.append(block['内容'])
                    new_chunk_indices.append(block_idx)
                    new_original_indices.append(doc_idx)
                    new_source_files.append(source_file)
                    new_metadata.append({
                        '一级标题': item.get('一级标题', ''),
                        '二级标题': item.get('二级标题', ''),
                        '三级标题': item.get('三级标题', ''),
                        '四级标题': item.get('四级标题', ''),
                        '正文': item.get('正文', []),
                        '来源文件': source_file
                    })
                    added_chunks += 1

        if not new_texts:
            return 0

        # 更新索引结构
        self.texts.extend(new_texts)
        self.chunk_indices.extend(new_chunk_indices)
        self.original_indices.extend(new_original_indices)
        self.source_files.extend(new_source_files)
        self.metadata.extend(new_metadata)

        # 更新FAISS索引
        print(f"\n为新文档生成稠密向量，共 {len(new_texts)} 条...")
        new_dense_vectors = self.embed_client.embed(new_texts, batch_size=32)
        self.faiss_manager.add_vectors(new_dense_vectors)

        # 更新BM25索引（需要重建）
        print("更新BM25索引...")
        self.tokenized_texts = [list(jieba.cut(text)) for text in self.texts]
        self.bm25 = BM25Okapi(self.tokenized_texts)

        print(f"成功添加 {len(new_content)} 个文档，{added_chunks} 个文本块")
        return added_chunks

    def reload(self):
        """重新加载所有数据并重建索引"""
        print("\n重新加载数据...")
        self.content_data = self._load_all_chunks()

        # 清空现有索引
        self.texts = []
        self.chunk_indices = []
        self.original_indices = []
        self.metadata = []
        self.source_files = []

        # 重建索引
        self._build_index()

    def save_faiss_index(self) -> bool:
        """手动保存FAISS索引到本地"""
        return self.faiss_manager.save()

    def load_faiss_index(self) -> bool:
        """手动从本地加载FAISS索引"""
        return self.faiss_manager.load()

    def compute_rrf(self, dense_rank: List[tuple], sparse_rank: List[tuple], k: int = 60) -> List[tuple]:
        """计算RRF融合分数"""
        scores = defaultdict(float)
        for rank, (idx, _) in enumerate(dense_rank + sparse_rank):
            scores[idx] += 1.0 / (k + rank + 1)

        return sorted(scores.items(), key=lambda x: x[1], reverse=True)

    def rrf_bi_encoder_retrieve(self, query: str, top_k: int = None, rrf_k: int = None, embed_threshold: float = None) -> List[Dict[str, Any]]:
        """
        使用RRF融合稠密向量和BM25召回结果

        Args:
            query: 查询文本
            top_k: 返回前k个结果
            rrf_k: RRF融合参数
            embed_threshold: Embedding相似度阈值

        Returns:
            召回的文本块列表
        """
        # 使用config中的默认值
        top_k = top_k or RAG_CONFIG.get('top_k', 30)
        rrf_k = rrf_k or RAG_CONFIG.get('rrf_k', 60)
        embed_threshold = embed_threshold if embed_threshold is not None else RAG_CONFIG.get('embed_threshold', 0.5)

        if not self.texts:
            return []

        # 稠密向量召回
        query_dense = self.embed_client.embed([query], batch_size=1).astype('float32')
        dense_distances, dense_indices = self.faiss_manager.search(
            query_dense, min(top_k * 2, len(self.texts))
        )
        dense_rank = list(zip(dense_indices[0], dense_distances[0]))

        # 根据相似度阈值过滤 (FAISS返回的是距离，需要转换为相似度)
        # 假设使用余弦相似度，距离越小相似度越高
        # 这里简单处理：如果提供了阈值，过滤掉距离过大的结果
        if embed_threshold > 0:
            max_distance = 2.0 * (1 - embed_threshold)  # 简化的转换
            dense_rank = [(idx, dist) for idx, dist in dense_rank if dist <= max_distance]

        # BM25稀疏召回
        query_tokens = list(jieba.cut(query))
        bm25_scores = self.bm25.get_scores(query_tokens)
        bm25_top_indices = np.argsort(bm25_scores)[::-1][:top_k * 2]
        sparse_rank = [(idx, bm25_scores[idx]) for idx in bm25_top_indices]

        # RRF融合
        rrf_results = self.compute_rrf(dense_rank, sparse_rank, k=rrf_k)

        # 构建结果
        results = []
        for chunk_id, rrf_score in rrf_results[:top_k]:
            results.append({
                'chunk_id': chunk_id,
                'original_index': self.original_indices[chunk_id],
                'block_index': self.chunk_indices[chunk_id],
                'recalled_text': self.texts[chunk_id],
                'rrf_score': rrf_score,
                'metadata': self.metadata[chunk_id],
                'source_file': self.source_files[chunk_id]
            })

        return results

    def cross_encoder_retrieve(self, query: str, retrieved_docs: List[Dict], top_n: int = None, rerank_threshold: float = None) -> List[Dict]:
        """
        使用交叉编码器对召回结果进行重排序

        Args:
            query: 查询文本
            retrieved_docs: 召回的文档列表
            top_n: 返回前n个结果
            rerank_threshold: Reranker分数阈值

        Returns:
            重排序后的文档列表
        """
        # 使用config中的默认值
        top_n = top_n or RAG_CONFIG.get('rerank_top_n', 10)
        rerank_threshold = rerank_threshold if rerank_threshold is not None else RAG_CONFIG.get('rerank_threshold', 0.5)

        if not retrieved_docs:
            return []

        doc_texts = [doc['recalled_text'] for doc in retrieved_docs]
        rerank_scores = self.rerank_client.rerank(query, doc_texts, len(doc_texts), batch_size=8)

        for i, doc in enumerate(retrieved_docs):
            doc['rerank_score'] = rerank_scores[i]

        # 根据阈值过滤
        if rerank_threshold > 0:
            retrieved_docs = [doc for doc in retrieved_docs if doc['rerank_score'] >= rerank_threshold]

        retrieved_docs.sort(key=lambda x: x['rerank_score'], reverse=True)
        return retrieved_docs[:top_n]

    def get_stats(self) -> Dict[str, Any]:
        """获取索引统计信息"""
        return {
            'total_documents': len(self.content_data),
            'total_chunks': len(self.texts),
            'source_files': list(set(self.source_files)) if self.source_files else [],
            'unique_source_count': len(set(self.source_files)) if self.source_files else 0
        }
