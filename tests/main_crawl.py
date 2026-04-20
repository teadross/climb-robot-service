"""
数据爬取和处理脚本

用于爬取网页内容并处理成文本块，供RAG系统使用
"""
import sys
import os

# 添加src到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.pipeline.crawl_processor import CrawlProcessor


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='数据爬取和处理')
    parser.add_argument('--crawl', action='store_true', help='执行爬取')
    parser.add_argument('--process', action='store_true', help='执行处理')
    parser.add_argument('--force-crawl', action='store_true', help='强制重新爬取')
    parser.add_argument('--force-process', action='store_true', help='强制重新处理')
    parser.add_argument('--add-url', type=str, help='新增单个URL')
    parser.add_argument('--url-file', type=str, help='从文件读取URL列表（每行一个URL）')

    args = parser.parse_args()

    processor = CrawlProcessor()

    # 新增单个URL
    if args.add_url:
        print(f"新增URL: {args.add_url}")
        result = processor.add_url(args.add_url)
        print(f"完成:")
        print(f"  - 原始数据: {result.get('crawler_file')}")
        if 'chunk_file' in result:
            print(f"  - 处理后数据: {result['chunk_file']}")
        return

    # 从文件读取URL列表
    if args.url_file:
        with open(args.url_file, 'r', encoding='utf-8') as f:
            urls = [line.strip() for line in f if line.strip()]
        print(f"从文件读取 {len(urls)} 个URL")
        processor.crawl_all(urls=urls, force=args.force_crawl)
        if args.process or args.force_process:
            processor.process_all(force=args.force_process)
        return

    # 默认执行完整流程
    if not args.crawl and not args.process:
        args.crawl = True
        args.process = True

    if args.crawl:
        processor.crawl_all(force=args.force_crawl)

    if args.process:
        processor.process_all(force=args.force_process)


if __name__ == "__main__":
    main()
