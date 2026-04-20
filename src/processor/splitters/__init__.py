"""
文本切分器模块
"""
from .base_splitter import BaseTextSplitter
from .basic_splitter import BasicSplitter
from .overlap_splitter import OverlapSplitter
from .summary_splitter import SummarySplitter

__all__ = [
    'BaseTextSplitter',
    'BasicSplitter',
    'OverlapSplitter',
    'SummarySplitter',
    'get_splitter'
]


def get_splitter(splitter_type: str = 'basic', **kwargs):
    """
    根据类型获取切分器实例
    
    Args:
        splitter_type: 切分器类型，可选 'basic', 'overlap', 'summary'
        **kwargs: 切分器参数
        
    Returns:
        切分器实例
    """
    splitters = {
        'basic': BasicSplitter,
        'overlap': OverlapSplitter,
        'summary': SummarySplitter,
    }
    
    if splitter_type not in splitters:
        raise ValueError(f"未知的切分器类型: {splitter_type}，可选: {list(splitters.keys())}")
    
    return splitters[splitter_type](**kwargs)
