"""
Overlap文本切分器
"""
from typing import List
from .base_splitter import BaseTextSplitter


class OverlapSplitter(BaseTextSplitter):
    """
    Overlap文本切分器
    
    切分文本块时，相邻块之间会有重叠内容，保证上下文连贯性
    """
    
    def __init__(self, max_length: int = 512, overlap_size: int = 100):
        """
        初始化Overlap切分器
        
        Args:
            max_length: 每个文本块的最大长度
            overlap_size: 相邻块之间的重叠字符数
        """
        super().__init__(max_length)
        self.overlap_size = overlap_size
    
    def split(self, text: str) -> List[str]:
        """
        将文本切分成多个带重叠的块
        
        Args:
            text: 输入文本
            
        Returns:
            切分后的文本块列表（相邻块之间有重叠）
        """
        if len(text) <= self.max_length:
            return [text]
        
        sentences = self._split_sentences(text)
        
        if not sentences:
            return []
        
        chunks = []
        current_chunk = ""
        current_length = 0
        
        for i, sentence in enumerate(sentences):
            sentence_length = len(sentence)
            
            # 如果当前句子单独就超过max_length，需要截断
            if sentence_length > self.max_length:
                # 先保存当前块
                if current_chunk:
                    chunks.append(current_chunk)
                    current_chunk = ""
                    current_length = 0
                
                # 将长句子分段
                for j in range(0, sentence_length, self.max_length - self.overlap_size):
                    chunk = sentence[j:j + self.max_length]
                    if chunk:
                        chunks.append(chunk)
                continue
            
            # 检查加入当前句子是否会超过max_length
            if current_length + sentence_length > self.max_length and current_chunk:
                # 保存当前块
                chunks.append(current_chunk)
                
                # 计算overlap：取当前块末尾的overlap_size个字符
                if len(current_chunk) > self.overlap_size:
                    overlap_text = current_chunk[-self.overlap_size:]
                else:
                    overlap_text = current_chunk
                
                # 新块以overlap文本开头
                current_chunk = overlap_text + sentence
                current_length = len(current_chunk)
            else:
                current_chunk += sentence
                current_length += sentence_length
        
        # 添加最后一个块
        if current_chunk:
            chunks.append(current_chunk)
        
        return chunks
