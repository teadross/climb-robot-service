"""
爬取和处理数据的Pipeline模块

支持批量爬取多个URL并处理成文本块
"""
import json
import os
from typing import List, Dict, Any, Optional
from src.config import CRAWLER_CONFIG, DATA_PATHS, PROCESSOR_CONFIG
from src.crawler import WebCrawler
from src.processor import TextProcessor


class CrawlProcessor:
    """爬取和处理数据的协调器"""

    def __init__(self):
        self.crawler_dir = DATA_PATHS['crawler_dir']
        self.chunk_dir = DATA_PATHS['chunk_dir']
        self.encoding = CRAWLER_CONFIG['encoding']
        self.timeout = CRAWLER_CONFIG['timeout']

        # 确保目录存在
        os.makedirs(self.crawler_dir, exist_ok=True)
        os.makedirs(self.chunk_dir, exist_ok=True)

    def _sanitize_filename(self, filename: str) -> str:
        """清理文件名中的非法字符"""
        illegal_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
        for char in illegal_chars:
            filename = filename.replace(char, '_')
        if len(filename) > 200:
            filename = filename[:200]
        return filename.strip()

    def _get_filename_from_title(self, title: str) -> str:
        """从标题生成文件名"""
        filename = self._sanitize_filename(title)
        if not filename.endswith('.json'):
            filename += '.json'
        return filename

    def crawl_single(self, url: str, title: str = None, force: bool = False) -> str:
        """
        爬取单个URL

        Args:
            url: 目标URL
            title: 页面标题，用于命名文件
            force: 是否强制重新爬取

        Returns:
            保存的文件路径
        """
        # 优先使用标题生成文件名
        if title:
            filename = self._get_filename_from_title(title)
        else:
            # 从URL生成文件名（兼容旧逻辑）
            url_parts = url.rstrip('/').split('/')
            filename = url_parts[-1] if url_parts[-1] else 'index'
            if not filename.endswith('.json'):
                filename += '.json'

        save_path = os.path.join(self.crawler_dir, filename)

        # 如果文件已存在且不强制重新爬取，直接返回
        if os.path.exists(save_path) and not force:
            print(f"文件已存在，跳过爬取: {filename}")
            return save_path

        print(f"\n开始爬取: {title or url}")
        crawler = WebCrawler(
            url=url,
            title=title,
            encoding=self.encoding,
            save_path=save_path
        )
        crawler.crawl(save=True)

        return save_path

    def crawl_all(self, urls: dict = None, force: bool = False) -> List[str]:
        """
        爬取所有URL

        Args:
            urls: URL字典 {标题: URL}，默认使用CRAWLER_CONFIG中的target_urls
            force: 是否强制重新爬取

        Returns:
            保存的文件路径列表
        """
        urls = urls or CRAWLER_CONFIG.get('target_urls', {})

        if not urls:
            raise ValueError("没有配置目标URL")

        # 支持字典格式 {标题: URL} 或列表格式 [URL]
        if isinstance(urls, dict):
            url_items = list(urls.items())  # [(标题, URL), ...]
        else:
            # 兼容旧格式：列表
            url_items = [(None, url) for url in urls]

        print(f"开始批量爬取，共 {len(url_items)} 个URL")
        print("=" * 60)

        saved_files = []
        for i, (title, url) in enumerate(url_items, 1):
            display_name = title or url
            print(f"\n[{i}/{len(url_items)}] 处理: {display_name}")
            try:
                save_path = self.crawl_single(url, title=title, force=force)
                saved_files.append(save_path)
            except Exception as e:
                print(f"爬取失败: {display_name}, 错误: {e}")

        print(f"\n{'=' * 60}")
        print(f"爬取完成，成功 {len(saved_files)}/{len(url_items)} 个")

        return saved_files

    def process_single(self, crawler_file: str, title: str = None, force: bool = False) -> str:
        """
        处理单个爬取文件

        Args:
            crawler_file: 爬取结果文件路径
            title: 页面标题，用于设置一级标题
            force: 是否强制重新处理

        Returns:
            保存的chunk文件路径
        """
        # 生成对应的chunk文件名
        base_name = os.path.basename(crawler_file)
        chunk_file = os.path.join(self.chunk_dir, base_name)

        # 如果文件已存在且不强制重新处理，直接返回
        if os.path.exists(chunk_file) and not force:
            print(f"Chunk文件已存在，跳过处理: {base_name}")
            return chunk_file

        print(f"\n处理文件: {base_name}")

        # 加载爬取结果
        with open(crawler_file, 'r', encoding='utf-8') as f:
            elements = json.load(f)

        # 如果没有传入标题，尝试从文件名提取（去掉.json后缀）
        if title is None:
            title = base_name[:-5] if base_name.endswith('.json') else base_name

        # 处理文本，传入页面标题
        processor = TextProcessor()
        chunks = processor.process(elements, save=False, page_title=title)

        # 保存到chunk目录
        with open(chunk_file, 'w', encoding='utf-8') as f:
            json.dump(chunks, f, ensure_ascii=False, indent=2)

        print(f"处理完成，生成 {len(chunks)} 个文本块 -> {chunk_file}")

        return chunk_file

    def process_all(self, force: bool = False) -> List[str]:
        """
        处理所有爬取文件

        Args:
            force: 是否强制重新处理

        Returns:
            保存的chunk文件路径列表
        """
        # 获取所有crawler文件
        crawler_files = [
            os.path.join(self.crawler_dir, f)
            for f in os.listdir(self.crawler_dir)
            if f.endswith('.json')
        ]

        if not crawler_files:
            print("没有找到爬取文件")
            return []

        # 构建文件名到标题的映射（从配置中）
        target_urls = CRAWLER_CONFIG.get('target_urls', {})
        filename_to_title = {}
        if isinstance(target_urls, dict):
            for title, url in target_urls.items():
                # 生成对应的文件名
                filename = self._get_filename_from_title(title)
                filename_to_title[filename] = title

        print(f"\n开始批量处理，共 {len(crawler_files)} 个文件")
        print("=" * 60)

        chunk_files = []
        for i, crawler_file in enumerate(crawler_files, 1):
            print(f"\n[{i}/{len(crawler_files)}] 处理文件...")
            try:
                # 从文件名获取标题
                base_name = os.path.basename(crawler_file)
                title = filename_to_title.get(base_name)
                chunk_file = self.process_single(crawler_file, title=title, force=force)
                chunk_files.append(chunk_file)
            except Exception as e:
                print(f"处理失败: {crawler_file}, 错误: {e}")

        print(f"\n{'=' * 60}")
        print(f"处理完成，成功 {len(chunk_files)}/{len(crawler_files)} 个")

        return chunk_files

    def run(self, urls: dict = None, force_crawl: bool = False, force_process: bool = False):
        """
        执行完整的爬取和处理流程

        Args:
            urls: URL字典 {标题: URL}，默认使用配置中的target_urls
            force_crawl: 是否强制重新爬取
            force_process: 是否强制重新处理
        """
        # 爬取
        self.crawl_all(urls=urls, force=force_crawl)

        # 处理
        self.process_all(force=force_process)

    def add_url(self, url: str, title: str = None, process: bool = True) -> Dict[str, str]:
        """
        新增单个URL（增量更新）

        Args:
            url: 新增URL
            title: 页面标题
            process: 是否立即处理

        Returns:
            包含crawler_file和chunk_file路径的字典
        """
        result = {}

        # 爬取
        crawler_file = self.crawl_single(url, title=title, force=True)
        result['crawler_file'] = crawler_file

        # 处理
        if process:
            chunk_file = self.process_single(crawler_file, title=title, force=True)
            result['chunk_file'] = chunk_file

        return result

    def add_urls(self, urls: dict, process: bool = True) -> List[Dict[str, str]]:
        """
        批量新增URL（增量更新）

        Args:
            urls: URL字典 {标题: URL}
            process: 是否立即处理

        Returns:
            结果列表
        """
        results = []
        # 支持字典格式 {标题: URL}
        if isinstance(urls, dict):
            url_items = list(urls.items())
        else:
            # 兼容旧格式：列表
            url_items = [(None, url) for url in urls]

        for title, url in url_items:
            try:
                result = self.add_url(url, title=title, process=process)
                results.append(result)
            except Exception as e:
                display_name = title or url
                print(f"添加URL失败: {display_name}, 错误: {e}")

        return results

    def list_crawler_files(self) -> List[str]:
        """列出所有爬取文件"""
        return [
            os.path.join(self.crawler_dir, f)
            for f in os.listdir(self.crawler_dir)
            if f.endswith('.json')
        ]

    def list_chunk_files(self) -> List[str]:
        """列出所有chunk文件"""
        return [
            os.path.join(self.chunk_dir, f)
            for f in os.listdir(self.chunk_dir)
            if f.endswith('.json')
        ]

    def load_all_chunks(self) -> List[Dict[str, Any]]:
        """
        加载所有chunk文件的内容

        Returns:
            合并后的所有文本块列表
        """
        chunk_files = self.list_chunk_files()

        if not chunk_files:
            return []

        all_chunks = []
        for chunk_file in chunk_files:
            with open(chunk_file, 'r', encoding='utf-8') as f:
                chunks = json.load(f)
                # 添加来源文件信息
                for chunk in chunks:
                    chunk['_source_file'] = os.path.basename(chunk_file)
                all_chunks.extend(chunks)

        print(f"加载了 {len(chunk_files)} 个chunk文件，共 {len(all_chunks)} 个文本块")

        return all_chunks
