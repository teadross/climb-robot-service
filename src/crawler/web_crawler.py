"""
网页爬取模块
"""
import json
import os
import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Any
from src.config import CRAWLER_CONFIG, DATA_PATHS


class WebCrawler:
    """网页内容爬取器"""

    def __init__(self, url: str = None, title: str = None, encoding: str = None, save_path: str = None):
        self.url = url
        self.title = title  # 页面标题，用于命名文件
        self.encoding = encoding or CRAWLER_CONFIG['encoding']
        self.timeout = CRAWLER_CONFIG['timeout']
        # 根据标题或URL生成文件名
        self.save_path = save_path or self._get_default_save_path()

    def _get_default_save_path(self) -> str:
        """根据标题或URL生成默认保存路径"""
        # 优先使用标题命名文件，如果标题存在
        if self.title:
            # 清理标题中的特殊字符，确保文件名合法
            filename = self._sanitize_filename(self.title)
        else:
            # 移除URL末尾的斜杠，然后获取最后一部分
            url_parts = self.url.rstrip('/').split('/')
            filename = url_parts[-1] if url_parts[-1] else 'index'

        # 确保文件名以.json结尾
        if not filename.endswith('.json'):
            filename += '.json'
        return os.path.join(DATA_PATHS.get('crawler_dir', 'data/crawler'), filename)

    def _sanitize_filename(self, filename: str) -> str:
        """清理文件名中的非法字符"""
        # 替换Windows和Unix系统中的非法字符
        illegal_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
        for char in illegal_chars:
            filename = filename.replace(char, '_')
        # 限制文件名长度
        if len(filename) > 200:
            filename = filename[:200]
        return filename.strip()

    def fetch(self) -> str:
        """获取网页HTML内容"""
        response = requests.get(self.url, timeout=self.timeout)
        response.encoding = self.encoding
        return response.text

    def parse(self, html: str) -> List[Dict[str, Any]]:
        """解析HTML，提取文本和图片元素"""
        soup = BeautifulSoup(html, 'html.parser')
        elements = soup.find_all(['p', 'img'])

        all_elements = []
        for element in elements:
            if element.name == 'p':
                text = element.get_text(strip=True)
                if text:
                    all_elements.append({'type': 'text', 'content': text})
            elif element.name == 'img':
                img_url = element.get('src')
                # 处理SVG占位图
                if img_url and 'data:image/svg+xml' in img_url:
                    img_url = element.get('data-original') or element.get('data-src') or img_url
                all_elements.append({'type': 'img', 'url': img_url, 'caption': ''})

        return all_elements

    def save(self, elements: List[Dict[str, Any]]) -> str:
        """
        保存爬取结果到JSON文件

        Args:
            elements: 爬取的元素列表

        Returns:
            保存的文件路径
        """
        # 确保目录存在
        os.makedirs(os.path.dirname(self.save_path), exist_ok=True)

        # 保存到JSON文件
        with open(self.save_path, 'w', encoding='utf-8') as f:
            json.dump(elements, f, ensure_ascii=False, indent=2)

        print(f"爬取结果已保存到: {self.save_path}")
        return self.save_path

    def load(self) -> List[Dict[str, Any]]:
        """
        从JSON文件加载爬取结果

        Returns:
            元素列表
        """
        if not os.path.exists(self.save_path):
            raise FileNotFoundError(f"爬取结果文件不存在: {self.save_path}")

        with open(self.save_path, 'r', encoding='utf-8') as f:
            elements = json.load(f)

        print(f"从文件加载爬取结果: {self.save_path}，共 {len(elements)} 个元素")
        return elements

    def crawl(self, save: bool = True) -> List[Dict[str, Any]]:
        """
        爬取并解析网页内容

        Args:
            save: 是否保存到文件，默认为True

        Returns:
            解析后的元素列表
        """
        print(f"开始爬取网页: {self.url}")
        html = self.fetch()
        elements = self.parse(html)
        print(f"爬取完成，共 {len(elements)} 个元素")

        if save:
            self.save(elements)

        return elements
