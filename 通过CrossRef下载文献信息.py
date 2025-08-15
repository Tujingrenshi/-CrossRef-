# 导入必要的库
import requests  # 用于发送HTTP请求
import time      # 用于添加延迟
import csv       # 用于CSV文件操作
from datetime import datetime  # 用于获取当前时间

# 搜索参数设置
query_word = "high entropy alloy"  # 搜索关键词
max_results = 1000  # 最大获取结果数量（设为None则不限制）
save_paper_with_abstract = False  # 是否只保存有摘要的论文（True/False）
your_Email_Address = "0123456789@qq.com"  # 这里需要填入你的邮箱地址，随便填写也行

def create_user_agent(topic, email="0123456789@qq.com"):
    """
    创建符合Crossref要求的用户代理字符串
    参数:
        topic: 研究主题
        email: 联系邮箱
    返回:
        格式化的用户代理字符串
    """
    # 移除主题中的非字母数字字符
    safe_topic = "".join([c for c in topic.title() if c.isalnum()])
    return f"{safe_topic}ResearchBot (mailto:{email})"

def search_literature(query="high entropy alloy", max_results=None, save_paper_with_abstract=False, your_Email_Address=your_Email_Address):
    """
    从Crossref API搜索学术文献
    参数:
        query: 搜索关键词
        max_results: 最大返回结果数（None表示尽可能多）
        save_paper_with_abstract: 是否只保存有摘要的文献
    返回:
        包含文献信息的列表
    """
    # Crossref API端点
    url = "https://api.crossref.org/works"
    
    # 如果未指定最大结果数，默认设为500
    if max_results is None:
        max_results = 500
    
    # 分页参数设置
    rows_per_page = 100  # 每页最多获取100条结果
    total_fetched = 0    # 已获取结果计数器
    results = []         # 存储结果的列表
    offset = 0           # 分页偏移量

    # 设置请求头
    headers = {
        "User-Agent": create_user_agent(query, your_Email_Address)
    }

    print(f"🔍 开始搜索 '{query}'，目标下载最多 {max_results} 篇文献...")
    if save_paper_with_abstract:
        print("📄 筛选条件：仅包含有效摘要的文献")

    # 开始分页获取数据
    while total_fetched < max_results:
        # 计算当前页需要获取的数量
        current_rows = min(rows_per_page, max_results - total_fetched)
        
        # 设置请求参数
        params = {
            "query": query,  # 搜索词
            "rows": current_rows,  # 每页数量
            "offset": offset,  # 偏移量
            "sort": "relevance",  # 按相关性排序
            "select": "title,author,DOI,container-title,published-print,abstract",  # 选择返回字段
            "filter": "type:journal-article"  # 只获取期刊文章
        }

        try:
            # 发送GET请求
            response = requests.get(url, params=params, headers=headers)
            response.raise_for_status()  # 检查请求是否成功
            data = response.json()  # 解析JSON响应
            
            # 提取文献条目
            items = data.get('message', {}).get('items', [])
            # 获取总结果数
            total_found = data.get('message', {}).get('total-results', 0)

            # 如果是第一次请求，打印总结果数
            if offset == 0:
                print(f"📊 Crossref 估算共找到约 {total_found:,} 篇相关文献。")

            # 如果没有结果，终止循环
            if len(items) == 0:
                print("📭 没有更多结果，停止获取。")
                break

            # 处理每条文献记录
            for item in items:
                # 提取标题（默认为空字符串列表中的第一个元素）
                title = item.get("title", [""])[0] or "无标题"
                # 提取作者信息
                authors = [
                    f"{a.get('given', '')} {a.get('family', '')}".strip()
                    for a in item.get("author", []) if a.get("family")
                ]
                # 提取DOI
                doi = item.get("DOI", "")
                # 提取期刊名称
                journal = item.get("container-title", [""])[0] or "未知期刊"
                # 提取出版年份
                year = (
                    item.get("published-print", {})
                    .get("date-parts", [[None]])[0][0]
                    if item.get("published-print")
                    else "N/A"
                )
                # 提取摘要
                abstract = item.get("abstract", "")

                # 清洗摘要
                if abstract:
                    import re
                    # 去除HTML标签
                    clean_abstract = re.sub(r'<[^>]+>', '', abstract).strip()
                    # 合并多余空白
                    clean_abstract = re.sub(r'\s+', ' ', clean_abstract)
                else:
                    clean_abstract = ""

                # 如果设置了只保存有摘要的文献，且当前摘要无效则跳过
                if save_paper_with_abstract and (not clean_abstract or len(clean_abstract) < 10):
                    continue  # 跳过无摘要或摘要太短的条目

                # 确定最终保存的摘要内容
                final_abstract = clean_abstract if clean_abstract else "Crossref中无摘要"

                # 将文献信息添加到结果列表
                results.append({
                    "标题": title,
                    "作者": ", ".join(authors) if authors else "无作者信息",
                    "DOI": doi,
                    "期刊": journal,
                    "年份": year,
                    "摘要": final_abstract
                })

                total_fetched += 1
                # 如果已达到最大数量，终止循环
                if total_fetched >= max_results:
                    break

            # 更新偏移量
            offset += current_rows
            time.sleep(0.2)  # 遵守API速率限制

        except requests.exceptions.RequestException as e:
            print(f"❌ 请求失败: {e}")
            break
        except Exception as e:
            print(f"❌ 处理数据时发生错误: {e}")
            continue

    print(f"✅ 成功获取 {len(results)} 篇文献。")
    return results

# 执行搜索
papers = search_literature(
    query=query_word,
    max_results=max_results,
    save_paper_with_abstract=save_paper_with_abstract,
    your_Email_Address=your_Email_Address
)

# 生成CSV文件名（包含当前时间戳）
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
csv_filename = f"{query_word.replace(' ', '_')}_文献_{timestamp}.csv"

# 将结果保存为CSV文件
with open(csv_filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
    # 定义CSV字段名
    fieldnames = ['标题', '作者', 'DOI', '期刊', '年份', '摘要']
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    
    # 写入表头
    writer.writeheader()
    # 写入所有文献数据
    writer.writerows(papers)

print(f"💾 所有 {len(papers)} 篇文献已保存至 '{csv_filename}'")