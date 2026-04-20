"""
Pipeline模块

包含单跳和多跳问答的pipeline实现，以及数据爬取处理
"""
from .single_hop import SingleHopPipeline
from .multi_hop import MultiHopPipeline
from .crawl_processor import CrawlProcessor

__all__ = ['SingleHopPipeline', 'MultiHopPipeline', 'CrawlProcessor']
