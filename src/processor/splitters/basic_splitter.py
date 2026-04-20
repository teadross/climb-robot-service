"""
基础文本切分器
"""
from typing import List
from .base_splitter import BaseTextSplitter


class BasicSplitter(BaseTextSplitter):
    """
    基础文本切分器
    
    按句号切分句子，然后将句子组合成段落，确保每段不超过max_length
    """
    
    def split(self, text: str) -> List[str]:
        """
        将文本切分成多个块
        
        Args:
            text: 输入文本
            
        Returns:
            切分后的文本块列表
        """
        if len(text) <= self.max_length:
            return [text]
        
        sentences = self._split_sentences(text)
        
        if not sentences:
            return []
        
        # 计算目标段落数
        total_length = sum(len(s) for s in sentences)
        num_paragraphs = (total_length + self.max_length - 1) // self.max_length
        target_length = total_length // num_paragraphs
        
        paragraphs = []
        current_paragraph = ""
        current_length = 0
        
        for sentence in sentences:
            sentence_length = len(sentence)
            
            # 如果当前段落加上这个句子超过目标长度，且当前段落不为空，则结束当前段落
            if current_length + sentence_length > target_length and current_paragraph:
                paragraphs.append(current_paragraph)
                current_paragraph = sentence
                current_length = sentence_length
            else:
                current_paragraph += sentence
                current_length += sentence_length
        
        # 添加最后一个段落
        if current_paragraph:
            paragraphs.append(current_paragraph)
        
        return paragraphs
