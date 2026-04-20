import requests
from bs4 import BeautifulSoup
import json

# 目标URL
url = "https://www.daowen.com/book/content/237892564/index.html"

# 发送请求
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

response = requests.get(url, headers=headers)
response.encoding = 'utf-8'

# 解析HTML
soup = BeautifulSoup(response.text, 'html.parser')

# 查找目录栏 - 根据常见的HTML结构，目录通常在aside、nav或特定的div中
# 先尝试找到目录相关的容器
catalog = {}

# 尝试多种可能的目录结构
# 1. 查找包含目录链接的ul/li结构
# 2. 查找带有特定class的目录容器

# 方法1: 查找所有链接，筛选出章节链接
all_links = soup.find_all('a', href=True)

for link in all_links:
    href = link.get('href', '')
    text = link.get_text(strip=True)
    # 筛选出内容页面的链接（通常包含 /book/content/ 或类似模式）
    if '/book/content/' in href and text:
        # 确保链接是完整的URL
        if href.startswith('http'):
            full_url = href
        else:
            full_url = 'https://www.daowen.com' + href
        catalog[text] = full_url

# 如果上面的方法没有找到，尝试其他选择器
if not catalog:
    # 尝试查找目录相关的div或aside
    catalog_container = soup.find(['aside', 'nav', 'div'], class_=lambda x: x and ('catalog' in x.lower() or 'menu' in x.lower() or '目录' in x.lower() if x else False))
    if catalog_container:
        links = catalog_container.find_all('a', href=True)
        for link in links:
            href = link.get('href', '')
            text = link.get_text(strip=True)
            if text:
                if href.startswith('http'):
                    full_url = href
                else:
                    full_url = 'https://www.daowen.com' + href
                catalog[text] = full_url

# 输出结果
print(f"找到 {len(catalog)} 个目录项\n")
print(json.dumps(catalog, ensure_ascii=False, indent=2))

# 保存到文件
with open('catalog.json', 'w', encoding='utf-8') as f:
    json.dump(catalog, f, ensure_ascii=False, indent=2)

print("\n结果已保存到 catalog.json")
