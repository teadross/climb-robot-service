import requests
from bs4 import BeautifulSoup
import json
import re

# 目标URL
url = "https://www.daowen.com/book/content/237892564/6169504.html"

# 发送请求获取网页内容
response = requests.get(url)
response.encoding = 'utf-8'  # 设置编码为utf-8

# 解析网页
soup = BeautifulSoup(response.text, 'html.parser')

# 文本处理函数：如果文本长度超过512字，按照句号切分并重新组合

def process_text(text):
    max_length = 512
    if len(text) <= max_length:
        return [text]
    
    # 按照句号切分句子
    sentences = re.split('。', text)
    # 移除空句子
    sentences = [s.strip() for s in sentences if s.strip()]
    # 为每个句子添加句号
    sentences = [s + '。' for s in sentences]
    
    if not sentences:
        return []
    
    # 计算每个段落的目标长度
    total_length = sum(len(s) for s in sentences)
    num_paragraphs = (total_length + max_length - 1) // max_length  # 向上取整
    target_length = total_length // num_paragraphs
    
    paragraphs = []
    current_paragraph = ""
    current_length = 0
    
    for sentence in sentences:
        sentence_length = len(sentence)
        
        # 如果当前段落加上这个句子超过目标长度，且当前段落不为空，则结束当前段落
        if current_length + sentence_length > target_length and current_paragraph:
            paragraphs.append(current_paragraph)
            current_paragraph = sentence
            current_length = sentence_length
        else:
            current_paragraph += sentence
            current_length += sentence_length
    
    # 添加最后一个段落
    if current_paragraph:
        paragraphs.append(current_paragraph)
    
    return paragraphs

# 提取内容
content = []

# 标题正则表达式
level1_pattern = r'^[一二三四五六七八九十]+、'
level2_pattern = r'^\（[一二三四五六七八九十]+\）'
level3_pattern = r'^[1-9]\.'
level4_pattern = r'^\（[1-9]\）'

# 垃圾文本集合
garbage_texts = {
    "(https://www.daowen.com)",
    "注：图片来源于《山野杂志》",
    "注：图片来源于地大宣传部"
}

# 图片和表格标题正则表达式
figure_pattern = r'^图[0-9-]+.*'
table_pattern = r'^表[0-9-]+.*'

# 查找所有的段落和标题
elements = soup.find_all(['p', 'img'])

# 初始化标题层级
current_level1 = ""
current_level2 = ""
current_level3 = ""
current_level4 = ""
current_content = []

# 存储所有元素，用于后续处理
all_elements = []

# 第一次遍历，收集所有元素
for element in elements:
    if element.name == 'p':
        text = element.get_text(strip=True)
        if text:
            all_elements.append({'type': 'text', 'content': text})
    elif element.name == 'img':
        img_url = element.get('src')
        # 检查是否是SVG占位图
        if 'data:image/svg+xml' in img_url:
            # 尝试从元素的其他属性获取真实图片链接
            if element.get('data-original'):
                img_url = element.get('data-original')
            elif element.get('data-src'):
                img_url = element.get('data-src')
        all_elements.append({'type': 'img', 'url': img_url, 'caption': ''})

# 第二次遍历，处理标题与图片的关联
for i, element in enumerate(all_elements):
    if element['type'] == 'text':
        text = element['content']
        
        # 检查是否是图片标题
        if re.match(figure_pattern, text):
            # 查找后面的图片
            for j in range(i + 1, 0, -1):
                if all_elements[j]['type'] == 'img':
                    all_elements[j]['caption'] = text
                    break
        # 检查是否是表格标题
        elif re.match(table_pattern, text):
            # 查找后面的图片
            for j in range(i + 1, len(all_elements)):
                if all_elements[j]['type'] == 'img':
                    all_elements[j]['caption'] = text
                    all_elements[j]['type'] = 'table'
                    break

# 第三次遍历，构建最终的JSON结构
for element in all_elements:
    if element['type'] == 'text' and element['content'] not in garbage_texts:
        text = element['content']
        
        # 检查是否是各级标题
        if re.match(level1_pattern, text):
            # 一级标题
            if current_content:
                # 保存当前内容
                content.append({
                    '一级标题': current_level1,
                    '二级标题': current_level2,
                    '三级标题': current_level3,
                    '四级标题': current_level4,
                    '正文': current_content
                })
                # 重置内容
                current_content = []
            current_level1 = text
            current_level2 = ""
            current_level3 = ""
            current_level4 = ""
        elif re.match(level2_pattern, text):
            # 二级标题
            if current_content:
                # 保存当前内容
                content.append({
                    '一级标题': current_level1,
                    '二级标题': current_level2,
                    '三级标题': current_level3,
                    '四级标题': current_level4,
                    '正文': current_content
                })
                # 重置内容
                current_content = []
            current_level2 = text
            current_level3 = ""
            current_level4 = ""
        elif re.match(level3_pattern, text):
            # 三级标题
            if current_content:
                # 保存当前内容
                content.append({
                    '一级标题': current_level1,
                    '二级标题': current_level2,
                    '三级标题': current_level3,
                    '四级标题': current_level4,
                    '正文': current_content
                })
                # 重置内容
                current_content = []
            current_level3 = text
            current_level4 = ""
        elif re.match(level4_pattern, text):
            # 四级标题
            if current_content:
                # 保存当前内容
                content.append({
                    '一级标题': current_level1,
                    '二级标题': current_level2,
                    '三级标题': current_level3,
                    '四级标题': current_level4,
                    '正文': current_content
                })
                # 重置内容
                current_content = []
            current_level4 = text
        # 检查是否是图片或表格标题
        elif re.match(figure_pattern, text) or re.match(table_pattern, text):
            # 标题已经与图片关联，跳过
            pass
        else:
            # 处理文本长度
            paragraphs = process_text(text)
            for para in paragraphs:
                current_content.append({'类型': '文本', '内容': para})
    elif element['type'] == 'img' or element['type'] == 'table':
        # 添加图片或表格
        if element['type'] == 'table':
            current_content.append({'类型': '表格', '标题': element['caption'], '链接': element['url']})
        else:
            current_content.append({'类型': '图片', '标题': element['caption'], '链接': element['url']})

# 保存最后一部分内容
if current_content:
    content.append({
        '一级标题': current_level1,
        '二级标题': current_level2,
        '三级标题': current_level3,
        '四级标题': current_level4,
        '正文': current_content
    })

# 过滤掉空内容
content = [item for item in content if item['正文']]

# 转换为JSON格式
json_content = json.dumps(content, ensure_ascii=False, indent=2)

# 打印结果
print(json_content)

# 保存到文件
with open('output.json', 'w', encoding='utf-8') as f:
    f.write(json_content)

print("\n内容已保存到output.json文件")