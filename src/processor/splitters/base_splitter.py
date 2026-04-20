"""
文本切分器基类
"""
from abc import ABC, abstractmethod
from typing import List


class BaseTextSplitter(ABC):
    """文本切分器基类"""
    
    def __init__(self, max_length: int = 512):
        """
        初始化切分器
        
        Args:
            max_length: 每个文本块的最大长度
        """
        self.max_length = max_length
    
    @abstractmethod
    def split(self, text: str) -> List[str]:
        """
        将文本切分成多个块
        
        Args:
            text: 输入文本
            
        Returns:
            切分后的文本块列表
        """
        pass
    
    def _split_sentences(self, text: str) -> List[str]:
        """
        按句号切分句子
        
        Args:
            text: 输入文本
            
        Returns:
            句子列表
        """
        import re
        sentences = re.split('。', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        sentences = [s + '。' for s in sentences]
        return sentences
