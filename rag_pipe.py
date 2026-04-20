"""
RAG问答系统主入口

支持单跳和多跳两种问答模式，支持多数据源
"""
import json
import sys
import os

# 添加src到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.config import DATA_PATHS
from src.pipeline.crawl_processor import CrawlProcessor
from src.clients import EmbedClient, RerankClient
from src.rag import RAGRetriever
from src.llm import ChatClient
from src.pipeline import SingleHopPipeline, MultiHopPipeline


class RAGPipeline:
    """RAG流程管道类 - 支持单跳和多跳模式，支持多数据源"""

    def __init__(self):
        self.content = None
        self.embedder = None
        self.reranker = None
        self.retriever = None
        self.chat_client = None
        self.single_hop = None
        self.multi_hop = None
        self.crawl_processor = None

    def load_content(self):
        """从chunk目录加载所有内容"""
        self.crawl_processor = CrawlProcessor()
        self.content = self.crawl_processor.load_all_chunks()

        if not self.content:
            raise FileNotFoundError(f"在 {DATA_PATHS['chunk_dir']} 中没有找到数据文件，请先运行 main_crawl.py 爬取数据")

        print(f"加载完成，共 {len(self.content)} 个文档段落")
        return self.content

    def add_urls(self, urls: list):
        """
        增量添加新URL

        Args:
            urls: 新增URL列表
        """
        if not urls:
            return

        print("\n" + "=" * 60)
        print("增量添加新URL")
        print("=" * 60)

        if self.crawl_processor is None:
            self.crawl_processor = CrawlProcessor()

        # 爬取和处理新URL
        results = self.crawl_processor.add_urls(urls, process=True)

        # 加载新文档
        new_docs = []
        for result in results:
            if 'chunk_file' in result:
                with open(result['chunk_file'], 'r', encoding='utf-8') as f:
                    chunks = json.load(f)
                    source_name = os.path.basename(result['chunk_file'])
                    for chunk in chunks:
                        chunk['_source_file'] = source_name
                    new_docs.extend(chunks)

        # 如果有retriever，增量添加到索引
        if self.retriever and new_docs:
            print(f"\n增量添加 {len(new_docs)} 个新文档到索引...")
            self.retriever.add_documents(new_docs)
        else:
            # 否则重新加载所有内容
            self.reload_content()

        return results

    def reload_content(self):
        """重新加载所有内容并重建索引"""
        if self.retriever:
            self.retriever.reload()
            self.content = self.retriever.content_data
        else:
            self.load_content()

    def build_rag_system(self, max_iteration=5):
        """
        构建RAG系统

        Args:
            max_iteration: 多跳问答最大迭代次数
        """
        print("\n" + "=" * 60)
        print("初始化RAG系统")
        print("=" * 60)

        self.embedder = EmbedClient()
        self.reranker = RerankClient()

        # RAGRetriever会自动从chunk_dir加载所有数据
        self.retriever = RAGRetriever(
            self.embedder,
            self.reranker,
            content_data=self.content,
            faiss_auto_save=True,
            faiss_auto_load=True
        )

        self.chat_client = ChatClient()

        # 创建单跳和多跳pipeline
        self.single_hop = SingleHopPipeline(self.retriever, self.chat_client)
        self.multi_hop = MultiHopPipeline(self.retriever, self.chat_client, max_iteration=max_iteration)

        # 显示统计信息
        stats = self.retriever.get_stats()
        print("\nRAG系统初始化完成")
        print(f"- 文档总数: {stats['total_documents']}")
        print(f"- 文本块总数: {stats['total_chunks']}")
        print(f"- 数据源: {stats['unique_source_count']} 个文件")
        print(f"- 单跳问答（快速/直接回答）")
        print(f"- 多跳问答（深度/仔细思考），最大迭代: {max_iteration}")

    def query(self, question, mode='single', history=None):
        """
        执行问答

        Args:
            question: 用户问题
            mode: 问答模式，'single'（单跳/快速）或 'multi'（多跳/深度）
            history: 对话历史

        Returns:
            问答结果字典
        """
        if mode == 'single':
            return self.single_hop.query(question, history=history)
        elif mode == 'multi':
            return self.multi_hop.query(question, history=history)
        else:
            raise ValueError(f"未知的问答模式: {mode}，可选: 'single', 'multi'")

    def initialize(self, max_iteration=5):
        """
        初始化整个流程

        Args:
            max_iteration: 多跳问答最大迭代次数
        """
        print("RAG问答系统")
        print("=" * 60)

        print("加载数据...")
        self.load_content()

        # 构建RAG系统
        self.build_rag_system(max_iteration=max_iteration)

    def run_interactive(self, default_mode='single'):
        """
        运行交互式查询

        Args:
            default_mode: 默认问答模式，'single' 或 'multi'
        """
        print("\n" + "=" * 60)
        print("开始交互式查询 (输入 'quit' 退出)")
        print("命令: /mode single - 切换到快速模式")
        print("      /mode multi  - 切换到深度模式")
        print("      /add url     - 添加新URL")
        print("      /reload      - 重新加载数据")
        print("=" * 60)

        history = []
        current_mode = default_mode
        mode_names = {'single': '快速（直接回答）', 'multi': '深度（仔细思考）'}

        while True:
            query = input(f"\n[{mode_names[current_mode]}] 请输入您的问题: ").strip()

            if query.lower() in ['quit', 'exit', 'q']:
                print("再见!")
                break

            if not query:
                continue

            # 处理命令
            if query.startswith('/mode '):
                new_mode = query.split()[-1].lower()
                if new_mode in ['single', 'multi']:
                    current_mode = new_mode
                    print(f"已切换到: {mode_names[current_mode]}")
                else:
                    print("无效的模式，可选: single, multi")
                continue

            if query.startswith('/add '):
                url = query.split()[-1]
                print(f"添加新URL: {url}")
                self.add_urls([url])
                continue

            if query == '/reload':
                print("重新加载数据...")
                self.reload_content()
                continue

            # 执行问答
            print(f"\n使用 {mode_names[current_mode]} 模式...")
            result = self.query(query, mode=current_mode, history=history)

            # 显示答案
            print("\n" + "=" * 60)
            print("答案")
            print("=" * 60)
            print(result['answer'])

            # 如果是多跳模式，显示思维链
            if current_mode == 'multi' and 'chain_of_thought' in result:
                print("\n" + "=" * 60)
                print("思维链")
                print("=" * 60)
                for i, thought in enumerate(result['chain_of_thought'], 1):
                    print(f"{i}. {thought}")

            # 添加到历史
            history.append({"role": "user", "content": query})
            history.append({"role": "assistant", "content": result['answer']})

            # 限制历史长度
            if len(history) > 10:
                history = history[-10:]


def cli_test():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='RAG问答系统')
    parser.add_argument('--mode', choices=['single', 'multi'], default='single',
                        help='默认问答模式: single(快速/直接回答) 或 multi(深度/仔细思考)')
    parser.add_argument('--max-iter', type=int, default=5, help='多跳模式最大迭代次数 (默认: 5)')
    parser.add_argument('--add-url', type=str, help='添加新URL并增量更新')

    args = parser.parse_args()

    # 创建pipeline
    pipeline = RAGPipeline()

    # 初始化
    pipeline.initialize(max_iteration=args.max_iter)

    # 如果指定了添加URL
    if args.add_url:
        pipeline.add_urls([args.add_url])

    # 运行交互式查询
    pipeline.run_interactive(default_mode=args.mode)


if __name__ == "__main__":
    cli_test()
