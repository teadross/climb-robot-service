import json
import numpy as np
import faiss
import jieba
from rank_bm25 import BM25Okapi
from openai import OpenAI
import requests
from collections import defaultdict

# 读取output.json文件
with open('output.json', 'r', encoding='utf-8') as f:
    content = json.load(f)

class EmbedClient:
    def __init__(self, api_key, base_url, embed_model_id, rerank_model_id=None):
        self.openai_client = OpenAI(
            api_key=api_key,
            base_url=base_url
        )
        self.embed_model_id = embed_model_id
        self.rerank_model_id = rerank_model_id
    
    def embed(self, texts):
        # 使用OpenAI API调用bge-m3模型获取稠密向量
        response = self.openai_client.embeddings.create(
            input=texts,
            model=self.embed_model_id
        )
        dense_vectors = np.array([embedding.embedding for embedding in response.data])
        
        return dense_vectors

class RerankClient:
    def __init__(self, api_key, base_url, model_id):
        self.api_key = api_key
        self.base_url = base_url
        self.model_id = model_id
        
    def rerank(self, query: str, documents: list[str], top_n:int) -> list[float]:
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


class RAGRetriever:
    def __init__(self, embed_client: EmbedClient, rerank_client: RerankClient, content_data):
        self.embed_client = embed_client
        self.rerank_client = rerank_client
        self.content_data = content_data
        
        self.texts = []  # 每个文本块的内容
        self.chunk_indices = []  # 每个文本块在文档中的位置索引
        self.original_indices = []  # 对应的原始文档索引
        self.metadata = []  # 原始文档的元数据
        
        for doc_idx, item in enumerate(content_data):
            for block_idx, block in enumerate(item['正文']):
                if block['类型'] == '文本':
                    self.texts.append(block['内容'])
                    self.chunk_indices.append(block_idx)
                    self.original_indices.append(doc_idx)
                    self.metadata.append({
                        '一级标题': item['一级标题'],
                        '二级标题': item['二级标题'],
                        '三级标题': item['三级标题'],
                        '四级标题': item['四级标题'],
                        '正文': item['正文']
                    })
        
        print(f"开始生成稠密向量，共 {len(self.texts)} 条文本块...")
        print(f"内容为： {self.texts}")
        self.dense_vectors = embed_client.embed(self.texts)
        self.dense_index = faiss.IndexFlatIP(self.dense_vectors.shape[1])
        self.dense_index.add(self.dense_vectors.astype('float32'))        
        print(f"稠密索引构建完成，共 {self.dense_index.ntotal} 条向量")
        
        # 使用jieba分词和BM25构建稀疏索引
        self.tokenized_texts = [list(jieba.cut(text)) for text in self.texts]
        print(f"开始构建BM25稀疏索引，共 {len(self.tokenized_texts)} 条文本块...")
        print(f"内容为： {self.tokenized_texts}")
        self.bm25 = BM25Okapi(self.tokenized_texts)
        print("BM25稀疏索引构建完成")
    
    def compute_rrf(self, dense_rank, sparse_rank, k=60):
        scores = defaultdict(float)
        for rank, (idx, _) in enumerate(dense_rank + sparse_rank):
            scores[idx] += 1.0 / (k + rank + 1)
        
        sorted_docs = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_docs
    
    def rrf_bi_encoder_retrieve(self, query, top_k=30, rrf_k=60):
        query_dense = self.embed_client.embed([query])        
        # 稠密向量召回
        query_dense = query_dense.astype('float32')
        dense_distances, dense_indices = self.dense_index.search(query_dense, min(top_k * 2, len(self.texts)))
        dence_rank = list(zip(dense_indices[0], dense_distances[0]))
        print(f"稠密搜索结果：{dence_rank}")
        
        # BM25稀疏召回
        query_tokens = list(jieba.cut(query))
        print(f"查询分词：{query_tokens}")
        bm25_scores = self.bm25.get_scores(query_tokens)
        # 获取top_k*2个最相关的文档索引
        bm25_top_indices = np.argsort(bm25_scores)[:top_k * 2]
        sparse_rank = [(idx, bm25_scores[idx]) for idx in bm25_top_indices]
        print(f"稀疏搜索结果：{sparse_rank}")
        
        rrf_results = self.compute_rrf(dence_rank, sparse_rank, k=rrf_k)
        
        results = []
        for chunk_id, rrf_score in rrf_results[:top_k]:
            original_idx = self.original_indices[chunk_id]
            block_idx = self.chunk_indices[chunk_id]
            results.append({
                'chunk_id': chunk_id,
                'original_index': original_idx,
                'block_index': block_idx,
                'recalled_text': self.texts[chunk_id],
                'rrf_score': rrf_score,
                'metadata': self.metadata[chunk_id]
            })
        
        return results

    def cross_encoder_retrieve(self, query, retrieved_docs, top_n=15):
        # 提取被召回的具体文本块内容
        doc_texts = [doc['recalled_text'] for doc in retrieved_docs]
        
        # 调用rerank API获取重排序分数
        rerank_scores = self.rerank_client.rerank(query, doc_texts, len(doc_texts))
        print(rerank_scores)
        
        # 将分数添加到对应的文档中
        for i, doc in enumerate(retrieved_docs):
            doc['rerank_score'] = rerank_scores[i]
        
        # 按照重排序分数排序
        retrieved_docs.sort(key=lambda x: x['rerank_score'], reverse=True)
        
        return retrieved_docs[:top_n]

def format_results(retrieved_docs, content_data):
    results = []
    for doc in retrieved_docs:
        original_idx = doc['original_index']
        original_item = content_data[original_idx]
        
        # 获取完整的正文内容（所有文本块）
        full_text = '\n'.join([
            block['内容'] for block in original_item['正文'] 
            if block['类型'] == '文本'
        ])
        
        results.append({
            '一级标题': doc['metadata']['一级标题'],
            '二级标题': doc['metadata']['二级标题'],
            '三级标题': doc['metadata']['三级标题'],
            '四级标题': doc['metadata']['四级标题'],
            '正文': full_text,
            '召回文段': doc['recalled_text'],
            'rrf_score': doc.get('rrf_score', 0),
            'rerank_score': doc.get('rerank_score', 0)
        })
    
    return results

def search(query, retriever: RAGRetriever, top_k=30, rerank_top_n=15):
    retrieved_docs = retriever.rrf_bi_encoder_retrieve(query, top_k=top_k, rrf_k=60)
    print(f"RRF召回 {len(retrieved_docs)} 条文本块")
    retrieved_docs = retriever.cross_encoder_retrieve(query, retrieved_docs, top_n=rerank_top_n)
    print(f"重排序后返回 {len(retrieved_docs)} 条文本块")
    
    results = format_results(retrieved_docs, content)
    
    return results

if __name__ == "__main__":
    # 请输入您的OpenAI API密钥
    api_key = "4e17443439884a3a89d88b7ce51a49ab"
    base_url = "https://wishub-x6.ctyun.cn/v1"
    embed_model_id = "46c1326f63044fbe80443af579466fe3"
    rerank_model_id = "fdfd185a79494673b65451956cf5b4ba"
    
    print("正在初始化模型...")
    embedder = EmbedClient(api_key, base_url, embed_model_id)
    reranekr = RerankClient(api_key, base_url, rerank_model_id)
    
    print("\n构建RAG索引...")
    retriever = RAGRetriever(embedder, reranekr, content)
    
    query = "攀岩运动在中国的发展历程"
    print(f"\n执行搜索: {query}")
    
    results = search(query, retriever, top_k=30, rerank_top_n=15)
    
    print(f"\n返回 {len(results)} 条结果")
    for i, result in enumerate(results, 1):
        print(f"\n结果 {i}:")
        print(f"  一级标题: {result['一级标题']}")
        print(f"  二级标题: {result['二级标题']}")
        print(f"  三级标题: {result['三级标题']}")
        print(f"  四级标题: {result['四级标题']}")
        print(f"  RRF分数: {result['rrf_score']:.4f}")
        print(f"  重排序分数: {result['rerank_score']:.4f}")
        print(f"  召回文段: {result['召回文段'][:100]}...")
