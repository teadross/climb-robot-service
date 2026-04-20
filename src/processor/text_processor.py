"""
文本处理模块
"""
import re
import json
from typing import List, Dict, Any
from src.config import PROCESSOR_CONFIG, DATA_PATHS
from src.processor.splitters import get_splitter


class TextProcessor:
    """文本处理器：负责文本切分和结构化"""

    def __init__(self, splitter_type: str = None):
        """
        初始化文本处理器

        Args:
            splitter_type: 切分器类型，可选 'basic', 'overlap', 'summary'，默认从配置读取
        """
        self.max_length = PROCESSOR_CONFIG['max_text_length']
        self.garbage_texts = PROCESSOR_CONFIG['garbage_texts']
        self.patterns = PROCESSOR_CONFIG['title_patterns']

        # 初始化切分器
        splitter_config = PROCESSOR_CONFIG.get('splitter', {})
        self.splitter_type = splitter_type or splitter_config.get('type', 'basic')
        self._init_splitter(splitter_config)

    def _init_splitter(self, splitter_config: Dict):
        """初始化文本切分器"""
        splitter_kwargs = {
            'max_length': splitter_config.get('max_length', self.max_length)
        }

        if self.splitter_type == 'overlap':
            splitter_kwargs['overlap_size'] = splitter_config.get('overlap_size', 100)
        elif self.splitter_type == 'summary':
            splitter_kwargs['summary_max_length'] = splitter_config.get('summary_max_length', 200)

        self.splitter = get_splitter(self.splitter_type, **splitter_kwargs)
        print(f"使用切分器: {self.splitter_type}")

    def split_text(self, text: str) -> List[str]:
        """
        将长文本切分成多个块

        Args:
            text: 输入文本

        Returns:
            切分后的文本块列表
        """
        if len(text) <= self.max_length:
            return [text]

        return self.splitter.split(text)

    def associate_captions(self, elements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """关联图片和表格标题"""
        # 第一次遍历：处理图片标题关联
        for i, element in enumerate(elements):
            if element['type'] == 'text':
                text = element['content']
                if re.match(self.patterns['figure'], text):
                    # 向前查找最近的图片
                    for j in range(i - 1, -1, -1):
                        if elements[j]['type'] == 'img':
                            elements[j]['caption'] = text
                            break
                elif re.match(self.patterns['table'], text):
                    # 向后查找最近的表格
                    for j in range(i + 1, len(elements)):
                        if elements[j]['type'] == 'img':
                            elements[j]['caption'] = text
                            elements[j]['type'] = 'table'
                            break
        return elements

    def structure_content(self, elements: List[Dict[str, Any]], page_title: str = None) -> List[Dict[str, Any]]:
        """将元素列表结构化为JSON格式

        Args:
            elements: 爬取的元素列表
            page_title: 页面标题，将作为默认的一级标题
        """
        elements = self.associate_captions(elements)

        content = []
        current_level1 = page_title if page_title else ""  # 使用页面标题作为默认一级标题
        current_level2 = ""
        current_level3 = ""
        current_level4 = ""
        current_content = []

        def save_current_content():
            """保存当前内容块"""
            if current_content:
                content.append({
                    '一级标题': current_level1,
                    '二级标题': current_level2,
                    '三级标题': current_level3,
                    '四级标题': current_level4,
                    '正文': current_content.copy()
                })
                current_content.clear()

        for element in elements:
            if element['type'] == 'text' and element['content'] not in self.garbage_texts:
                text = element['content']

                # 检查各级标题
                if re.match(self.patterns['level1'], text):
                    save_current_content()
                    current_level1 = text
                    current_level2 = current_level3 = current_level4 = ""
                elif re.match(self.patterns['level2'], text):
                    save_current_content()
                    current_level2 = text
                    current_level3 = current_level4 = ""
                elif re.match(self.patterns['level3'], text):
                    save_current_content()
                    current_level3 = text
                    current_level4 = ""
                elif re.match(self.patterns['level4'], text):
                    save_current_content()
                    current_level4 = text
                elif re.match(self.patterns['figure'], text) or re.match(self.patterns['table'], text):
                    # 标题已与图片关联，跳过
                    pass
                else:
                    # 处理正文文本
                    paragraphs = self.split_text(text)
                    for para in paragraphs:
                        current_content.append({'类型': '文本', '内容': para})

            elif element['type'] == 'img':
                current_content.append({
                    '类型': '图片',
                    '标题': element.get('caption', ''),
                    '链接': element.get('url', '')
                })
            elif element['type'] == 'table':
                current_content.append({
                    '类型': '表格',
                    '标题': element.get('caption', ''),
                    '链接': element.get('url', '')
                })

        # 保存最后一部分
        save_current_content()

        # 过滤空内容
        return [item for item in content if item['正文']]

    def save_to_json(self, content: List[Dict[str, Any]], filepath: str = None):
        """保存内容到JSON文件"""
        filepath = filepath or DATA_PATHS['output_json']
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(content, f, ensure_ascii=False, indent=2)
        print(f"内容已保存到 {filepath}")

    def process(self, elements: List[Dict[str, Any]], save: bool = True, page_title: str = None) -> List[Dict[str, Any]]:
        """处理爬取的元素并返回结构化内容

        Args:
            elements: 爬取的元素列表
            save: 是否保存到文件
            page_title: 页面标题，将作为默认的一级标题
        """
        content = self.structure_content(elements, page_title=page_title)
        if save:
            self.save_to_json(content)
        return content
