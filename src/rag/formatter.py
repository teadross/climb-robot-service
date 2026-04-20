"""
RAG结果格式化模块
"""
from typing import List, Dict, Any


class ResultFormatter:
    """结果格式化器"""
    
    @staticmethod
    def format_results(retrieved_docs: List[Dict], content_data: List[Dict]) -> List[Dict[str, Any]]:
        """
        格式化检索结果为统一格式
        
        Args:
            retrieved_docs: 检索到的文档列表
            content_data: 原始内容数据
            
        Returns:
            格式化后的结果列表
        """
        results = []
        for doc in retrieved_docs:
            original_idx = doc['original_index']
            original_item = content_data[original_idx]
            
            # 获取完整正文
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
    
    @staticmethod
    def format_context_for_llm(results: List[Dict]) -> str:
        """
        将检索结果格式化为LLM可用的上下文
        
        Args:
            results: 检索结果列表
            
        Returns:
            格式化后的上下文字符串
        """
        contexts = []
        for i, result in enumerate(results, 1):
            context = f"""
[文档 {i}]
标题层级: {result['一级标题']} > {result['二级标题']} > {result['三级标题']} > {result['四级标题']}
相关内容: {result['召回文段']}
"""
            contexts.append(context)
        
        return '\n---\n'.join(contexts)
