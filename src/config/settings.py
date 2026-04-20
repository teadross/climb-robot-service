"""
项目配置文件
"""
import os

# API配置
API_CONFIG = {
    'api_key': os.getenv('API_KEY', 'your_api_key_here'),
    'base_url': os.getenv('BASE_URL', 'https://wishub-x6.ctyun.cn/v1'),
    'embed_model_id': os.getenv('EMBED_MODEL_ID', 'your_embed_model_id_here'),
    'rerank_model_id': os.getenv('RERANK_MODEL_ID', 'your_rerank_model_id_here'),
    'llm_model_id': os.getenv('LLM_MODEL_ID', 'your_llm_model_id_here'),
}

# 爬虫配置 - 支持多个URL
# target_urls 格式: {标题: URL}
CRAWLER_CONFIG = {
    'target_urls': {
        "青少年攀岩运动教程编委会": "https://www.daowen.com/book/content/237892564/6169408.html",
        "前言": "https://www.daowen.com/book/content/237892564/6169409.html",
        "目录": "https://www.daowen.com/book/content/237892564/6169410.html",
        "第一章　攀岩运动概述": "https://www.daowen.com/book/content/237892564/6169411.html",
        "第一节　攀岩运动的起源与发展": "https://www.daowen.com/book/content/237892564/6169412.html",
        "一、攀岩运动的起源": "https://www.daowen.com/book/content/237892564/6169413.html",
        "二、攀岩运动的发展": "https://www.daowen.com/book/content/237892564/6169504.html",
        "第二节　攀岩运动的概念、特点与分类": "https://www.daowen.com/book/content/237892564/6169518.html",
        "一、攀岩运动的概念": "https://www.daowen.com/book/content/237892564/6169520.html",
        "二、攀岩运动的特点": "https://www.daowen.com/book/content/237892564/6169522.html",
        "三、攀岩运动的分类": "https://www.daowen.com/book/content/237892564/6169541.html",
        "第三节　攀岩运动的功能与价值": "https://www.daowen.com/book/content/237892564/6169542.html",
        "一、攀岩运动的功能": "https://www.daowen.com/book/content/237892564/6169543.html",
        "二、攀岩运动的价值": "https://www.daowen.com/book/content/237892564/6169544.html",
        "本章小结": "https://www.daowen.com/book/content/237892564/6172244.html",
        "第二章　攀岩运动装备、器材与场地": "https://www.daowen.com/book/content/237892564/6169546.html",
        "第一节　攀岩运动装备与器材": "https://www.daowen.com/book/content/237892564/6169547.html",
        "一、保护装备": "https://www.daowen.com/book/content/237892564/6170362.html",
        "二、辅助装备": "https://www.daowen.com/book/content/237892564/6170476.html",
        "三、攀岩器材": "https://www.daowen.com/book/content/237892564/6170602.html",
        "第二节　攀岩运动装备的连接使用": "https://www.daowen.com/book/content/237892564/6170605.html",
        "一、保护装备的连接使用": "https://www.daowen.com/book/content/237892564/6171269.html",
        "二、保护绳结的连接使用": "https://www.daowen.com/book/content/237892564/6171290.html",
        "第三节　攀岩运动场地": "https://www.daowen.com/book/content/237892564/6171293.html",
        "一、人工岩壁场地": "https://www.daowen.com/book/content/237892564/6171821.html",
        "二、自然岩壁场地": "https://www.daowen.com/book/content/237892564/6171823.html",
        "第三章　攀岩运动科学基础": "https://www.daowen.com/book/content/237892564/6171850.html",
        "第一节　攀岩运动的生理基础": "https://www.daowen.com/book/content/237892564/6171851.html",
        "一、能量代谢与血液循环": "https://www.daowen.com/book/content/237892564/6171888.html",
        "二、骨骼肌肉与神经控制": "https://www.daowen.com/book/content/237892564/6171889.html",
        "第二节　攀岩运动应激机制": "https://www.daowen.com/book/content/237892564/6171890.html",
        "一、运动适应的生理机制": "https://www.daowen.com/book/content/237892564/6171892.html",
        "二、运动适应的主要特性": "https://www.daowen.com/book/content/237892564/6171893.html",
        "三、运动应激的生理机制": "https://www.daowen.com/book/content/237892564/6171898.html",
        "第四章　攀岩训练原则": "https://www.daowen.com/book/content/237892564/6171904.html",
        "第一节　攀岩训练原则概述": "https://www.daowen.com/book/content/237892564/6171907.html",
        "一、攀岩训练原则的概念与种类": "https://www.daowen.com/book/content/237892564/6171909.html",
        "二、攀岩训练原则的指导意义": "https://www.daowen.com/book/content/237892564/6171913.html",
        "第二节　攀岩训练安全保障原则": "https://www.daowen.com/book/content/237892564/6171916.html",
        "一、攀岩训练安全保障原则的概念": "https://www.daowen.com/book/content/237892564/6171917.html",
        "二、贯彻攀岩训练安全保障原则的要点": "https://www.daowen.com/book/content/237892564/6171920.html",
        "第三节　攀岩训练动机激励原则": "https://www.daowen.com/book/content/237892564/6171921.html",
        "一、动机激励原则概念": "https://www.daowen.com/book/content/237892564/6171922.html",
        "二、动机激励原则的理论基础": "https://www.daowen.com/book/content/237892564/6171923.html",
        "三、贯彻攀岩训练动机激励原则的要点": "https://www.daowen.com/book/content/237892564/6171924.html",
        "第四节　攀岩训练循序渐进原则": "https://www.daowen.com/book/content/237892564/6171925.html",
        "一、攀岩训练循序渐进原则的概念": "https://www.daowen.com/book/content/237892564/6171926.html",
        "二、攀岩训练循序渐进原则的理论基础": "https://www.daowen.com/book/content/237892564/6171930.html",
        "三、贯彻攀岩训练循序渐进原则要点": "https://www.daowen.com/book/content/237892564/6171931.html",
        "第五节　攀岩训练区别对待原则": "https://www.daowen.com/book/content/237892564/6171933.html",
        "一、攀岩训练区别对待原则的概念": "https://www.daowen.com/book/content/237892564/6171935.html",
        "二、攀岩训练区别对待原则的现实基础和理论基础": "https://www.daowen.com/book/content/237892564/6171936.html",
        "三、贯彻攀岩训练区别对待原则的要点": "https://www.daowen.com/book/content/237892564/6171940.html",
        "第五章　攀岩素质及其训练": "https://www.daowen.com/book/content/237892564/6171943.html",
        "第一节　攀岩身体素质训练": "https://www.daowen.com/book/content/237892564/6171945.html",
        "一、攀岩身体素质": "https://www.daowen.com/book/content/237892564/6171948.html",
        "二、攀岩身体素质训练的概念和分类": "https://www.daowen.com/book/content/237892564/6171950.html",
        "三、攀岩身体素质训练的作用": "https://www.daowen.com/book/content/237892564/6171951.html",
        "第二节　攀岩协调性素质": "https://www.daowen.com/book/content/237892564/6171952.html",
        "一、协调性的概念和影响因素": "https://www.daowen.com/book/content/237892564/6171953.html",
        "二、攀岩协调性素质训练的概念、特点与影响因素": "https://www.daowen.com/book/content/237892564/6171954.html",
        "三、协调性素质训练的原则与基本要求": "https://www.daowen.com/book/content/237892564/6171957.html",
        "四、攀岩协调性素质的训练方法": "https://www.daowen.com/book/content/237892564/6171960.html",
        "第三节　攀岩速度素质": "https://www.daowen.com/book/content/237892564/6171962.html",
        "一、速度素质的概念、分类和影响因素": "https://www.daowen.com/book/content/237892564/6172035.html",
        "二、发展速度素质的原则": "https://www.daowen.com/book/content/237892564/6172036.html",
        "三、速度素质训练的基本要求": "https://www.daowen.com/book/content/237892564/6172037.html",
        "四、攀岩速度素质的训练方法": "https://www.daowen.com/book/content/237892564/6172038.html",
        "第四节　攀岩力量素质": "https://www.daowen.com/book/content/237892564/6172039.html",
        "一、攀岩力量素质的概念": "https://www.daowen.com/book/content/237892564/6172043.html",
        "二、力量素质的种类和影响因素": "https://www.daowen.com/book/content/237892564/6172044.html",
        "三、发展力量素质的原则": "https://www.daowen.com/book/content/237892564/6172045.html",
        "四、力量训练的基本要求": "https://www.daowen.com/book/content/237892564/6172046.html",
        "五、攀岩力量素质的训练方法": "https://www.daowen.com/book/content/237892564/6172047.html",
        "第五节　攀岩柔韧素质": "https://www.daowen.com/book/content/237892564/6172048.html",
        "一、攀岩柔韧素质训练的概念": "https://www.daowen.com/book/content/237892564/6172052.html",
        "二、柔韧素质的分类": "https://www.daowen.com/book/content/237892564/6172053.html",
        "三、柔韧素质的影响因素": "https://www.daowen.com/book/content/237892564/6172055.html",
        "四、发展柔韧素质的原则": "https://www.daowen.com/book/content/237892564/6172056.html",
        "五、柔韧素质训练基本要求": "https://www.daowen.com/book/content/237892564/6172057.html",
        "六、攀岩柔韧素质的训练方法": "https://www.daowen.com/book/content/237892564/6172058.html",
        "第六章　攀岩技术及其训练": "https://www.daowen.com/book/content/237892564/6172060.html",
        "第一节　攀岩技术概述": "https://www.daowen.com/book/content/237892564/6172061.html",
        "一、攀岩技术相关概念": "https://www.daowen.com/book/content/237892564/6172062.html",
        "二、攀岩技术要素": "https://www.daowen.com/book/content/237892564/6172063.html",
        "三、攀岩技术分类": "https://www.daowen.com/book/content/237892564/6172064.html",
        "四、攀岩技术组合": "https://www.daowen.com/book/content/237892564/6172065.html",
        "五、攀岩技术的影响因素": "https://www.daowen.com/book/content/237892564/6172066.html",
        "六、攀岩技术运用技巧": "https://www.daowen.com/book/content/237892564/6172067.html",
        "第二节　攀岩技术形成与迁移理论": "https://www.daowen.com/book/content/237892564/6172068.html",
        "一、攀岩技术形成理论": "https://www.daowen.com/book/content/237892564/6172069.html",
        "二、攀岩技术迁移理论": "https://www.daowen.com/book/content/237892564/6172070.html",
        "第三节　攀岩基本技术": "https://www.daowen.com/book/content/237892564/6172071.html",
        "一、攀岩基本技术分析": "https://www.daowen.com/book/content/237892564/6172133.html",
        "二、攀岩技术分析方法": "https://www.daowen.com/book/content/237892564/6172136.html",
        "第四节　攀岩基本技术、技能和技巧训练": "https://www.daowen.com/book/content/237892564/6172137.html",
        "一、攀岩技术训练": "https://www.daowen.com/book/content/237892564/6172138.html",
        "二、攀岩技能训练": "https://www.daowen.com/book/content/237892564/6172140.html",
        "三、攀岩技巧训练": "https://www.daowen.com/book/content/237892564/6172142.html",
        "第七章　攀岩训练方法与手段": "https://www.daowen.com/book/content/237892564/6172144.html",
        "第一节　攀岩训练概述": "https://www.daowen.com/book/content/237892564/6172145.html",
        "一、攀岩训练概念、特征与要求": "https://www.daowen.com/book/content/237892564/6172146.html",
        "二、攀岩训练方法与手段内涵": "https://www.daowen.com/book/content/237892564/6172147.html",
        "第二节　攀岩训练方法与手段": "https://www.daowen.com/book/content/237892564/6172148.html",
        "一、攀岩分解训练法": "https://www.daowen.com/book/content/237892564/6172154.html",
        "二、攀岩完整训练法": "https://www.daowen.com/book/content/237892564/6172174.html",
        "三、攀岩重复训练法": "https://www.daowen.com/book/content/237892564/6172181.html",
        "四、攀岩循环训练法": "https://www.daowen.com/book/content/237892564/6172184.html",
        "第八章　攀岩教练素养和执教团队": "https://www.daowen.com/book/content/237892564/6172187.html",
        "第一节　攀岩教练素养概述": "https://www.daowen.com/book/content/237892564/6172188.html",
        "一、教练的概念": "https://www.daowen.com/book/content/237892564/6172189.html",
        "二、教练的职业任务、角色和作用": "https://www.daowen.com/book/content/237892564/6172193.html",
        "三、攀岩教练的职业要求、任务和作用": "https://www.daowen.com/book/content/237892564/6172194.html",
        "四、攀岩教练职业素养的概念与构成要素": "https://www.daowen.com/book/content/237892564/6172196.html",
        "第二节　攀岩教练执教团队": "https://www.daowen.com/book/content/237892564/6172202.html",
        "一、执教团队的构成要素和职责分工": "https://www.daowen.com/book/content/237892564/6172219.html",
        "二、教练执教团队的改进与优化": "https://www.daowen.com/book/content/237892564/6172221.html",
        "三、我国攀岩教练执教团队的构建": "https://www.daowen.com/book/content/237892564/6172222.html",
        "第三节　攀岩教练的执教能力": "https://www.daowen.com/book/content/237892564/6172224.html",
        "一、执教能力的概念": "https://www.daowen.com/book/content/237892564/6172225.html",
        "二、攀岩执教能力的权重分布情况": "https://www.daowen.com/book/content/237892564/6172242.html",
        "三、攀岩教练执教能力的影响因素": "https://www.daowen.com/book/content/237892564/6172243.html",
        "阅读": "https://www.daowen.com/book/content/237892564/6171888.html",
    },
    'encoding': 'utf-8',
    'timeout': 30,
}

# 文本处理配置
PROCESSOR_CONFIG = {
    'max_text_length': 512,
    'garbage_texts': {
        "(https://www.daowen.com)",
        "注：图片来源于《山野杂志》",
        "注：图片来源于地大宣传部"
    },
    'title_patterns': {
        'level1': r'^[一二三四五六七八九十]+、',
        'level2': r'^\（[一二三四五六七八九十]+\）',
        'level3': r'^[1-9]\.',
        'level4': r'^\（[1-9]\）',
        'figure': r'^图[0-9-]+.*',
        'table': r'^表[0-9-]+.*',
    },
    # 文本切分器配置
    'splitter': {
        'type': 'overlap',  # 可选: 'basic', 'overlap', 'summary'
        'max_length': 512,
        # overlap切分器配置
        'overlap_size': 100,
        # summary切分器配置
        'summary_max_length': 200,
    }
}

# RAG配置
RAG_CONFIG = {
    'top_k': 10,
    'rerank_top_n': 5,
    'rrf_k': 60,
    'rerank_threshold': 0.5,   # Reranker分数阈值
    'embed_threshold': 0.5,    # Embedding相似度阈值
    'max_iteration': 5,        # 多跳模式最大迭代次数
}

# 数据路径
DATA_PATHS = {
    'output_json': 'data/output.json',  # 兼容旧版本
    'index_dir': 'data/index',
    'crawler_dir': 'data/crawler',
    'chunk_dir': 'data/chunk',  # 切分后的文本块保存目录
}
