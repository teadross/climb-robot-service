"""
FAISS索引管理模块
"""
import os
import faiss
import numpy as np
from typing import Optional
from src.config import DATA_PATHS


class FaissIndexManager:
    """FAISS索引管理器：支持索引的保存、加载和自动管理"""
    
    def __init__(
        self,
        index_dir: str = None,
        auto_save: bool = True,
        auto_load: bool = True,
        index_name: str = "dense_index"
    ):
        """
        初始化FAISS索引管理器
        
        Args:
            index_dir: 索引文件保存目录，默认为DATA_PATHS中的index_dir
            auto_save: 是否自动保存索引到本地
            auto_load: 初始化时是否自动从本地加载索引
            index_name: 索引文件名
        """
        self.index_dir = index_dir or DATA_PATHS['index_dir']
        self.auto_save = auto_save
        self.auto_load = auto_load
        self.index_name = index_name
        self.index_path = os.path.join(self.index_dir, f"{index_name}.faiss")
        self.vectors_path = os.path.join(self.index_dir, f"{index_name}_vectors.npy")
        
        self.index: Optional[faiss.Index] = None
        self.vectors: Optional[np.ndarray] = None
        self.dim: Optional[int] = None
        
        # 确保目录存在
        os.makedirs(self.index_dir, exist_ok=True)
    
    def create_index(self, vectors: np.ndarray) -> faiss.Index:
        """
        从向量创建FAISS索引
        
        Args:
            vectors: 向量数组，形状为 (n, dim)
            
        Returns:
            FAISS索引对象
        """
        self.vectors = vectors.astype('float32')
        self.dim = vectors.shape[1]
        
        # 创建内积索引
        self.index = faiss.IndexFlatIP(self.dim)
        self.index.add(self.vectors)
        
        print(f"FAISS索引创建完成，共 {self.index.ntotal} 条向量，维度 {self.dim}")
        
        # 自动保存
        if self.auto_save:
            self.save()
        
        return self.index
    
    def save(self) -> bool:
        """
        保存索引到本地文件
        
        Returns:
            是否保存成功
        """
        if self.index is None:
            print("警告：没有可保存的索引")
            return False
        
        try:
            # 保存FAISS索引
            faiss.write_index(self.index, self.index_path)
            
            # 保存原始向量（用于后续重建或验证）
            if self.vectors is not None:
                np.save(self.vectors_path, self.vectors)
            
            print(f"FAISS索引已保存到: {self.index_path}")
            return True
        except Exception as e:
            print(f"保存索引失败: {e}")
            return False
    
    def load(self) -> bool:
        """
        从本地文件加载索引
        
        Returns:
            是否加载成功
        """
        if not os.path.exists(self.index_path):
            print(f"索引文件不存在: {self.index_path}")
            return False
        
        try:
            # 加载FAISS索引
            self.index = faiss.read_index(self.index_path)
            self.dim = self.index.d
            
            # 尝试加载原始向量
            if os.path.exists(self.vectors_path):
                self.vectors = np.load(self.vectors_path)
            
            print(f"FAISS索引已加载，共 {self.index.ntotal} 条向量，维度 {self.dim}")
            return True
        except Exception as e:
            print(f"加载索引失败: {e}")
            return False
    
    def try_load_or_create(self, vectors: np.ndarray = None) -> bool:
        """
        尝试加载现有索引，如果不存在则创建新索引
        
        Args:
            vectors: 用于创建新索引的向量，仅在加载失败时使用
            
        Returns:
            是否成功获取索引（加载或创建）
        """
        # 先尝试加载
        if self.auto_load and self.load():
            return True
        
        # 如果加载失败且有提供向量，则创建新索引
        if vectors is not None:
            self.create_index(vectors)
            return True
        
        return False
    
    def search(self, query_vector: np.ndarray, top_k: int) -> tuple:
        """
        搜索最相似的向量
        
        Args:
            query_vector: 查询向量
            top_k: 返回前k个结果
            
        Returns:
            (distances, indices) 元组
        """
        if self.index is None:
            raise ValueError("索引未初始化，请先创建或加载索引")
        
        query_vector = query_vector.astype('float32')
        if len(query_vector.shape) == 1:
            query_vector = query_vector.reshape(1, -1)
        
        return self.index.search(query_vector, top_k)
    
    def get_ntotal(self) -> int:
        """获取索引中的向量总数"""
        if self.index is None:
            return 0
        return self.index.ntotal
    
    def is_loaded(self) -> bool:
        """检查索引是否已加载"""
        return self.index is not None
    
    def delete_index_files(self) -> bool:
        """
        删除本地索引文件

        Returns:
            是否删除成功
        """
        try:
            if os.path.exists(self.index_path):
                os.remove(self.index_path)
            if os.path.exists(self.vectors_path):
                os.remove(self.vectors_path)
            print(f"索引文件已删除")
            return True
        except Exception as e:
            print(f"删除索引文件失败: {e}")
            return False

    def add_vectors(self, new_vectors: np.ndarray) -> int:
        """
        向现有索引中添加新向量

        Args:
            new_vectors: 新向量数组，形状为 (n, dim)

        Returns:
            添加的向量数量
        """
        if self.index is None:
            raise ValueError("索引未初始化，请先创建或加载索引")

        new_vectors = new_vectors.astype('float32')

        # 检查维度是否匹配
        if new_vectors.shape[1] != self.dim:
            raise ValueError(f"向量维度不匹配: 期望 {self.dim}, 实际 {new_vectors.shape[1]}")

        # 添加向量到索引
        self.index.add(new_vectors)

        # 更新原始向量数组
        if self.vectors is not None:
            self.vectors = np.vstack([self.vectors, new_vectors])
        else:
            self.vectors = new_vectors

        print(f"成功添加 {new_vectors.shape[0]} 条向量，当前共 {self.index.ntotal} 条")

        # 自动保存
        if self.auto_save:
            self.save()

        return new_vectors.shape[0]
