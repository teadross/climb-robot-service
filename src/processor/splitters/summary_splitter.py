"""
逐句摘要文本切分器

使用大模型对前文进行摘要，然后将摘要与当前句子组合
"""
from typing import List
from .base_splitter import BaseTextSplitter
from src.llm.chat_client import ChatClient


class SummarySplitter(BaseTextSplitter):
    """
    逐句摘要切分器

    第1句话的切分内容：第1句话本身
    第2句话的切分内容：大模型对第1句话的摘要 + 第2句话本身
    第3句话的切分内容：大模型对第2句话切分内容的摘要 + 第3句话本身
    ...
    第n句话的切分内容：大模型对第n-1句话切分内容的摘要 + 第n句话本身
    """

    def __init__(
        self,
        max_length: int = 512,
        summary_max_length: int = 200,
        chat_client: 'ChatClient' = None,
        api_key: str = None,
        base_url: str = None,
        model_id: str = None
    ):
        """
        初始化逐句摘要切分器

        Args:
            max_length: 每个文本块的最大长度
            summary_max_length: 摘要的最大长度
            chat_client: ChatClient实例（推荐直接传入）
            api_key: API密钥（当chat_client为None时使用）
            base_url: API基础URL（当chat_client为None时使用）
            model_id: 模型ID（当chat_client为None时使用）
        """
        super().__init__(max_length)
        self.summary_max_length = summary_max_length
        self.chat_client = ChatClient(
            api_key=api_key,
            base_url=base_url,
            model_id=model_id
        )

    def _generate_summary(self, text: str) -> str:
        """
        使用ChatClient生成文本摘要

        Args:
            text: 待摘要的文本

        Returns:
            摘要文本
        """
        return self.chat_client.summarize(
            text=text,
            max_length=self.summary_max_length,
            temperature=0.3
        )

    def split(self, text: str) -> List[str]:
        """
        将文本按逐句摘要方式切分

        Args:
            text: 输入文本

        Returns:
            切分后的文本块列表
        """
        sentences = self._split_sentences(text)

        if not sentences:
            return []

        if len(sentences) == 1:
            return [sentences[0]]

        chunks = []
        previous_chunk = None  # 存储上一句的切分内容（用于生成摘要）

        for i, sentence in enumerate(sentences):
            if i == 0:
                # 第1句话：切分内容就是句子本身
                chunk_content = sentence
                previous_chunk = chunk_content
                chunks.append(chunk_content)
            else:
                # 第n句话：大模型对第n-1句话切分内容的摘要 + 第n句话本身
                print(f"正在为第{i+1}/{len(sentences)}句话生成摘要...")
                summary = self._generate_summary(previous_chunk)

                # 组合摘要和当前句子
                chunk_content = f"【前文摘要】{summary}\n【当前内容】{sentence}"

                # 检查是否超过max_length
                if len(chunk_content) > self.max_length:
                    # 如果超过，截断摘要部分
                    available_length = self.max_length - len(sentence) - len("【前文摘要】\n【当前内容】")
                    if available_length > 0:
                        summary = summary[:available_length]
                        chunk_content = f"【前文摘要】{summary}\n【当前内容】{sentence}"
                    else:
                        # 如果摘要空间不够，只保留当前句子
                        chunk_content = sentence

                previous_chunk = chunk_content
                chunks.append(chunk_content)

        return chunks
