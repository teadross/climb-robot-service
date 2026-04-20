# 攀岩服务系统

一个包含三个核心功能的攀岩辅助系统：视频动作分析、教材数据爬取、RAG智能问答。

## 项目结构

```
climb-robot-service/
├── src/
│   ├── analyzer/           # 攀岩视频分析模块
│   │   ├── camera_capture.py    # 摄像头捕获
│   │   ├── frame_sampler.py     # 帧采样器
│   │   └── climbing_analyzer.py # 动作分析器
│   ├── pipeline/          # Pipeline模块
│   │   ├── climbing_analyzer_pipeline.py  # 攀岩视频分析Pipeline
│   │   ├── crawl_processor.py             # 数据爬取Pipeline
│   │   ├── single_hop.py                  # 单跳问答Pipeline
│   │   ├── multi_hop.py                   # 多跳问答Pipeline
│   │   └── query_rewriter.py              # 查询改写器
│   ├── rag/               # RAG检索模块
│   │   ├── retriever.py          # 检索器
│   │   ├── formatter.py          # 结果格式化
│   │   └── faiss_index_manager.py # FAISS索引管理
│   ├── crawler/           # 网页爬虫
│   │   └── web_crawler.py        # 网页爬取器
│   ├── processor/         # 文本处理
│   │   ├── text_processor.py     # 文本处理器
│   │   └── splitters/            # 文本切分器
│   ├── clients/           # API客户端
│   │   ├── embed_client.py      # Embedding客户端
│   │   └── rerank_client.py     # Rerank客户端
│   ├── llm/               # 大语言模型
│   │   └── chat_client.py       # 聊天客户端
│   └── config/            # 配置
│       └── settings.py          # 配置文件
├── data/                  # 数据目录
│   ├── crawler/           # 爬取的原始数据
│   └── chunk/             # 处理后的文本块
├── tests/                 # 测试脚本
├── analysis_output/       # 视频分析输出
├── ana_app.py             # 攀岩分析 - Streamlit界面
├── ana_pipe.py            # 攀岩分析 - CLI工具
├── rag_app.py             # RAG问答 - Streamlit界面
├── rag_pipe.py            # RAG问答 - CLI工具
└── requirements.txt      # 依赖列表
```

## 功能模块

### 1. 攀岩视频分析模块

**功能**：通过摄像头实时捕获攀岩动作，结合AI大模型分析技术动作并提供教练建议。

**核心流程**：
```
摄像头捕获 → 帧采样 → 图像分析 → 大模型判断 → 结果输出
```

**文件**：
- `climbing_analyzer_pipeline.py` - Pipeline核心实现
- `ana_app.py` - Streamlit可视化界面
- `ana_pipe.py` - 命令行CLI工具

**使用方式**：

界面模式：
```bash
streamlit run ana_app.py
```

命令行模式：
```bash
# 摄像头实时分析
python ana_pipe.py camera -r 2 -s

# 分析图像文件
python ana_pipe.py image path/to/image.jpg
```

### 2. 数据爬取模块

**功能**：从指定网站爬取攀岩教材内容，支持增量添加URL。

**核心流程**：
```
网页爬取 → HTML解析 → 文本结构化 → 文本切分 → 保存Chunk
```

**文件**：
- `crawl_processor.py` - 爬取处理Pipeline
- `web_crawler.py` - 网页爬取器
- `text_processor.py` - 文本处理器

**使用方式**：

```bash
# 爬取并处理所有配置中的URL
python tests/main_crawl.py --crawl --process

# 强制重新爬取
python tests/main_crawl.py --crawl --force-crawl --process

# 增量添加单个URL
python tests/main_crawl.py --add-url "https://example.com/page"
```

### 3. RAG问答模块

**功能**：基于爬取的教材内容，实现智能问答。支持单跳（快速直接回答）和多跳（深度推理）两种模式。

**核心流程**：

单跳模式：
```
用户问题 → 查询改写 → RRF检索 → Rerank重排 → LLM回答
```

多跳模式：
```
用户问题 → 查询改写 → 搜索 → 思考 → 规划 → (循环迭代) → 回答
```

**文件**：
- `single_hop.py` - 单跳问答Pipeline
- `multi_hop.py` - 多跳问答Pipeline
- `rag_app.py` - Streamlit可视化界面
- `rag_pipe.py` - 命令行CLI工具

**使用方式**：

界面模式：
```bash
streamlit run rag_app.py
```

命令行模式：
```bash
python rag_pipe.py
```

命令行交互命令：
- `/mode single` - 切换到快速模式
- `/mode multi` - 切换到深度模式
- `/add url` - 添加新URL
- `/reload` - 重新加载数据

## 设计思路

### 模块化架构

系统采用模块化设计，各功能模块独立封装：

- **Pipeline模式**：每个功能都有独立的Pipeline类，统一入口便于调用
- **配置分离**：配置集中管理，支持环境变量覆盖
- **数据解耦**：通过固定文件实现实时显示解耦

### RAG系统设计

采用混合检索策略，结合稠密向量和稀疏向量：

1. **Embedding召回**：使用Embedding模型将文本转为向量
2. **BM25召回**：传统关键词匹配作为补充
3. **RRF融合**：结合多种召回结果
4. **Rerank重排**：使用交叉编码器进一步排序
5. **阈值过滤**：确保返回结果的相关性

### 多跳推理机制

多跳模式通过迭代方式解决复杂问题：

1. 查询改写：处理多轮对话中的指代消解
2. 搜索：在知识库中检索相关信息
3. 思考：判断当前信息是否足以回答
4. 规划：如需更多信息，规划下一步搜索
5. 循环迭代：直到获得满意答案或达到最大迭代次数

## 环境配置

### 配置文件

复制 `.env.example` 为 `.env` 并配置：

```bash
cp .env.example .env
```

主要配置项：
- `API_KEY` - API密钥
- `BASE_URL` - API地址
- `EMBED_MODEL_ID` - Embedding模型ID
- `RERANK_MODEL_ID` - Rerank模型ID
- `LLM_MODEL_ID` - LLM模型ID

### 安装依赖

```bash
pip install -r requirements.txt
```

## 改进方案

### 功能增强

1. **视频分析模块**
   - 支持多摄像头同时分析
   - 增加动作序列分析，评估连贯性
   - 实现动作评分和历史对比

2. **RAG问答模块**
   - 增加流式输出，改善用户体验
   - 支持自定义Prompt模板
   - 增加文档上传功能

3. **数据爬取模块**
   - 支持更多网站格式
   - 实现增量更新机制
   - 增加数据清洗和去重

### 技术优化

1. **性能优化**
   - 集成本地Embedding模型，减少API调用
   - 实现批量处理和缓存机制
   - 优化多跳推理效率

2. **数据管理**
   - 支持数据库存储，便于大规模数据管理
   - 实现数据版本控制
   - 增加数据导出/导入功能

3. **可靠性**
   - 增加错误重试机制
   - 实现请求限流
   - 增加日志和监控

### 用户体验

1. **界面优化**
   - 响应式设计，支持移动端
   - 增加深色模式
   - 提供更丰富的数据可视化

2. **交互增强**
   - 支持语音输入/输出
   - 增加快捷键支持
   - 实现历史记录和收藏

3. **扩展性**
   - 插件机制，支持扩展功能
   - 多语言支持
   - API开放，便于集成

## 技术栈

| 类别 | 技术 |
|------|------|
| Web框架 | Streamlit |
| 图像处理 | OpenCV, Pillow |
| 文本处理 | jieba, BeautifulSoup |
| 向量检索 | FAISS |
| 稀疏检索 | BM25 (rank-bm25) |
| API调用 | requests, openai |
| 机器学习 | scikit-learn, numpy |
