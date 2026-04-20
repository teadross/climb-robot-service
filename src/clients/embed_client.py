"""
Embedding客户端模块
"""
import numpy as np
from typing import List, Optional
from openai import OpenAI
from src.config import API_CONFIG


class EmbedClient:
    """Embedding客户端：用于生成文本的稠密向量"""
    
    def __init__(self, api_key: str = None, base_url: str = None, model_id: str = None):
        self.api_key = api_key or API_CONFIG['api_key']
        self.base_url = base_url or API_CONFIG['base_url']
        self.model_id = model_id or API_CONFIG['embed_model_id']
        
        self.openai_client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
    
    def embed(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        """
        生成文本的稠密向量（支持分批处理）
        
        Args:
            texts: 文本列表
            batch_size: 每批处理的文本数量，默认为32
            
        Returns:
            numpy数组，形状为 (len(texts), embedding_dim)
        """
        if not texts:
            return np.array([])
        
        all_vectors = []
        total = len(texts)
        
        for i in range(0, total, batch_size):
            batch = texts[i:i + batch_size]
            
            response = self.openai_client.embeddings.create(
                input=batch,
                model=self.model_id
            )
            
            batch_vectors = [embedding.embedding for embedding in response.data]
            all_vectors.extend(batch_vectors)
            
            # 打印进度
            processed = min(i + batch_size, total)
            if total > batch_size:
                print(f"Embedding进度: {processed}/{total} ({processed/total*100:.1f}%)")
        
        return np.array(all_vectors)
    
    def embed_single(self, text: str) -> np.ndarray:
        """
        生成单个文本的稠密向量
        
        Args:
            text: 单个文本
            
        Returns:
            numpy数组，形状为 (embedding_dim,)
        """
        result = self.embed([text], batch_size=1)
        return result[0] if len(result) > 0 else None
