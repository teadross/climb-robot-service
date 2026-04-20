"""
查询改写模块

实现功能：
1. 多轮对话：指代消解，提取完整问题
2. 单轮对话：语气词过滤、错别字改写
3. 返回改写后的问题，用于搜索
"""
import re
from typing import List, Dict, Any, Optional
from src.llm.chat_client import ChatClient


class QueryRewriter:
    """查询改写器"""

    # 常见无意义语气词
    FILLER_WORDS = [
        '啊', '呢', '吧', '吗', '嘛', '哦', '噢', '嗯', '哎', '唉',
        '哈', '呀', '哇', '啦', '咯', '呗', '嘿', '嗨', '哼', '呵',
        '那个', '这个', '就是', '话说', '怎么说呢', '可以说',
        '请问一下', '我想问一下', '我想问问', '能不能告诉我',
        '能不能帮我', '能不能给我', '能不能介绍一下',
        '能不能解释一下', '能不能说明一下',
        '能不能', '能不能给我', '能不能帮我', '能不能介绍一下',
    ]

    def __init__(self, chat_client: ChatClient):
        """
        初始化查询改写器

        Args:
            chat_client: 聊天客户端，用于调用大模型
        """
        self.chat_client = chat_client

    def rewrite(
        self,
        query: str,
        history: List[Dict[str, str]] = None,
        max_history_turns: int = 2
    ) -> Dict[str, Any]:
        """
        改写查询

        Args:
            query: 当前用户问题
            history: 对话历史
            max_history_turns: 最大历史轮数

        Returns:
            包含改写后查询和相关信息的字典
        """
        history = history or []

        # 截取最近两轮对话
        recent_history = history[-max_history_turns * 2:] if len(history) > max_history_turns * 2 else history

        # 判断是否为多轮对话
        if recent_history:
            # 多轮对话：进行指代消解
            rewritten_query = self._rewrite_multi_turn(query, recent_history)
            rewrite_type = "multi_turn"
        else:
            # 单轮对话：进行基础改写
            rewritten_query = self._rewrite_single_turn(query)
            rewrite_type = "single_turn"

        return {
            'original_query': query,
            'rewritten_query': rewritten_query,
            'rewrite_type': rewrite_type,
            'history_used': len(recent_history)
        }

    def _rewrite_single_turn(self, query: str) -> str:
        """
        单轮对话改写
        - 过滤无意义语气词
        - 错别字改写
        """
        # 先进行基础清洗
        cleaned = self._basic_clean(query)

        # 使用大模型进行改写
        prompt = f"""你是一个查询改写助手。请对用户的输入进行改写，要求：
1. 去除无意义的语气词（如"啊"、"呢"、"吧"、"请问一下"等）
2. 修正明显的错别字
3. 保持原意不变
4. 如果输入已经规范，直接返回原句

用户输入：{cleaned}

请只返回改写后的查询，不要添加任何解释："""

        try:
            rewritten = self.chat_client.chat(prompt, temperature=0.3).strip()
            # 如果改写结果为空或太长，返回清洗后的原文
            if not rewritten or len(rewritten) > len(query) * 2:
                return cleaned
            return rewritten
        except Exception as e:
            print(f"[查询改写] 单轮改写失败: {e}")
            return cleaned

    def _rewrite_multi_turn(self, query: str, history: List[Dict[str, str]]) -> str:
        """
        多轮对话改写
        - 指代消解
        - 提取完整问题
        """
        # 格式化历史对话
        history_str = self._format_history(history)

        prompt = f"""你是一个对话理解助手。请根据对话历史，将用户的当前问题改写成一个完整、独立的查询。

要求：
1. 将指代词（如"它"、"这个"、"那个"、"他"、"她"等）替换为具体实体
2. 结合上下文补充缺失的信息
3. 去除无意义的语气词
4. 保持问题的核心意图
5. 改写后的查询应该可以直接用于搜索，不需要依赖对话历史

对话历史：
{history_str}

当前问题：{query}

请只返回改写后的完整查询，不要添加任何解释："""

        try:
            rewritten = self.chat_client.chat(prompt, temperature=0.3).strip()
            # 如果改写结果为空，返回原文
            if not rewritten:
                return query
            return rewritten
        except Exception as e:
            print(f"[查询改写] 多轮改写失败: {e}")
            return query

    def _basic_clean(self, query: str) -> str:
        """基础清洗：去除常见语气词"""
        cleaned = query.strip()

        # 去除开头的语气词
        for filler in sorted(self.FILLER_WORDS, key=len, reverse=True):
            if cleaned.startswith(filler):
                cleaned = cleaned[len(filler):].strip()
                break

        # 去除结尾的语气词
        for filler in sorted(self.FILLER_WORDS, key=len, reverse=True):
            if cleaned.endswith(filler):
                cleaned = cleaned[:-len(filler)].strip()
                break

        # 去除重复的标点
        cleaned = re.sub(r'([。！？，])\1+', r'\1', cleaned)

        # 去除多余空格
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()

        return cleaned

    def _format_history(self, history: List[Dict[str, str]]) -> str:
        """格式化历史对话"""
        lines = []
        for msg in history:
            role = "用户" if msg.get("role") == "user" else "助手"
            content = msg.get("content", "")
            lines.append(f"{role}: {content}")
        return "\n".join(lines)

    def quick_rewrite(self, query: str) -> str:
        """
        快速改写（不使用大模型，仅做基础清洗）
        用于需要快速响应的场景
        """
        return self._basic_clean(query)
