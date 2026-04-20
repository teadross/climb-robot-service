"""
LLM聊天客户端模块
"""
from openai import OpenAI
from typing import List, Dict, Optional
from src.config import API_CONFIG


class ChatClient:
    """LLM聊天客户端"""
    
    def __init__(self, api_key: str = None, base_url: str = None, model_id: str = None):
        self.api_key = api_key or API_CONFIG['api_key']
        self.base_url = base_url or API_CONFIG['base_url']
        self.model_id = model_id or API_CONFIG.get('llm_model_id', 'your-llm-model-id')
        
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
    
    def chat(self, query: str, context: str = None, history: List[Dict] = None, temperature: float = 0.7) -> str:
        """
        与LLM进行对话
        
        Args:
            query: 用户查询
            context: 检索到的上下文（可选）
            history: 对话历史（可选）
            temperature: 温度参数
            
        Returns:
            LLM的回复
        """
        messages = []
        
        # 添加系统提示
        if context:
            system_prompt = f"""你是一个专业的问答助手。请根据以下提供的参考资料回答用户的问题。
如果参考资料中没有相关信息，请明确告知用户。

参考资料：
{context}
"""
        else:
            system_prompt = "你是一个专业的问答助手。"
        
        messages.append({"role": "system", "content": system_prompt})
        
        # 添加历史对话
        if history:
            messages.extend(history)
        
        # 添加用户查询
        messages.append({"role": "user", "content": query})
        
        # 调用API
        response = self.client.chat.completions.create(
            model=self.model_id,
            messages=messages,
            temperature=temperature
        )
        
        return response.choices[0].message.content
    
    def chat_with_rag(self, query: str, retrieved_results: List[Dict], history: List[Dict] = None) -> str:
        """
        使用RAG结果进行对话
        
        Args:
            query: 用户查询
            retrieved_results: RAG检索结果
            history: 对话历史
            
        Returns:
            LLM的回复
        """
        from src.rag.formatter import ResultFormatter
        
        # 格式化上下文
        context = ResultFormatter.format_context_for_llm(retrieved_results)
        
        return self.chat(query, context=context, history=history)
    
    def chat_stream(self, query: str, context: str = None, history: List[Dict] = None, temperature: float = 0.7):
        """
        与LLM进行流式对话
        
        Args:
            query: 用户查询
            context: 检索到的上下文（可选）
            history: 对话历史（可选）
            temperature: 温度参数
            
        Yields:
            流式输出的文本片段
        """
        messages = []
        
        # 添加系统提示
        if context:
            system_prompt = f"""你是一个专业的问答助手。请根据以下提供的参考资料回答用户的问题。
如果参考资料中没有相关信息，请明确告知用户。

参考资料：
{context}
"""
        else:
            system_prompt = "你是一个专业的问答助手。"
        
        messages.append({"role": "system", "content": system_prompt})
        
        # 添加历史对话
        if history:
            messages.extend(history)
        
        # 添加用户查询
        messages.append({"role": "user", "content": query})
        
        # 调用API（流式）
        response = self.client.chat.completions.create(
            model=self.model_id,
            messages=messages,
            temperature=temperature,
            stream=True
        )
        
        for chunk in response:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    
    def chat_with_rag_stream(self, query: str, retrieved_results: List[Dict], history: List[Dict] = None):
        """
        使用RAG结果进行流式对话
        
        Args:
            query: 用户查询
            retrieved_results: RAG检索结果
            history: 对话历史
            
        Yields:
            流式输出的文本片段
        """
        from src.rag.formatter import ResultFormatter
        
        # 格式化上下文
        context = ResultFormatter.format_context_for_llm(retrieved_results)
        
        yield from self.chat_stream(query, context=context, history=history)

    def summarize(self, text: str, max_length: int = 200, temperature: float = 0.3) -> str:
        """
        对文本进行摘要
        
        Args:
            text: 待摘要的文本
            max_length: 摘要的最大长度（字符数）
            temperature: 温度参数，摘要任务使用较低温度
            
        Returns:
            摘要文本
        """
        prompt = f"""请对以下文本进行简洁的摘要，保留关键信息，摘要长度控制在{max_length}字以内：

文本：{text}

摘要："""

        messages = [
            {"role": "system", "content": "你是一个专业的文本摘要助手，擅长提取文本的核心要点。"},
            {"role": "user", "content": prompt}
        ]

        try:
            response = self.client.chat.completions.create(
                model=self.model_id,
                messages=messages,
                temperature=temperature,
                max_tokens=max_length
            )
            
            summary = response.choices[0].message.content.strip()
            return summary

        except Exception as e:
            print(f"生成摘要失败: {e}，返回原文前{max_length}字")
            return text[:max_length]
