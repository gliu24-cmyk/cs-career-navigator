import requests
import json
from datetime import datetime, timedelta
import os
# 删掉原来的 "AQ.Ab8..."，改成下面这行：
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")


# ================= 1. 填入你的 Gemini Key =================
# ==========================================================

def fetch_all_sources():
    collected_data = []

    # 1. Hugging Face 每日热门论文
    try:
        hf_url = "https://huggingface.co/api/daily_papers?sort=trending&limit=3"
        papers = requests.get(hf_url, timeout=10).json()
        for item in papers:
            p = item["paper"]
            collected_data.append(
                f"【学术前沿】标题: {p['title']}\n"
                f"摘要: {p['summary'][:300]}...\n"
                f"链接: https://huggingface.co/papers/{p['id']}"
            )
    except Exception as e:
        print("HF 抓取跳过:", e)

    # 2. GitHub 近 7 天高星新项目
    try:
        last_week = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        gh_url = f"https://api.github.com/search/repositories?q=created:>{last_week}&sort=stars&order=desc&per_page=3"
        repos = requests.get(gh_url, timeout=10).json().get("items", [])
        for r in repos:
            collected_data.append(
                f"【开源工程】项目: {r['full_name']} (⭐{r['stargazers_count']} | 语言: {r['language']})\n"
                f"简介: {r['description']}\n"
                f"链接: {r['html_url']}"
            )
    except Exception as e:
        print("GitHub 抓取跳过:", e)

    # 3. Hacker News 硅谷技术头条
    try:
        top_ids = requests.get("https://hacker-news.firebaseio.com/v0/topstories.json", timeout=10).json()[:4]
        for tid in top_ids:
            story = requests.get(f"https://hacker-news.firebaseio.com/v0/item/{tid}.json", timeout=10).json()
            if story and "title" in story:
                link = story.get("url", f"https://news.ycombinator.com/item?id={tid}")
                collected_data.append(
                    f"【行业讨论】标题: {story['title']} (热度: {story.get('score', 0)})\n"
                    f"链接: {link}"
                )
    except Exception as e:
        print("HN 抓取跳过:", e)

    return "\n\n---\n\n".join(collected_data)


print("1. 正在抓取全网最新动态...")
raw_materials = fetch_all_sources()

prompt = f"""
你是一位拥有 10 年一线大厂研发与招聘经验的资深 CS 职业导师。
请从下面抓取的原始动态中，筛选出最值得 CS 在校生关注的 6 条，并严格按照指定的 JSON 格式输出。

JSON 结构要求如下（不要输出任何多余的解释文字）：
{{
  "daily_insight": "用1-2句话总结今天技术圈最值得关注的趋势，给迷茫的学生一点清醒的定心丸",
  "articles": [
    {{
      "title": "中文翻译标题",
      "source": "学术前沿 或 开源工程 或 行业讨论",
      "tag": "必须严格从这三个词选一个：简历硬技能 / 技术风向标 / 行业噪音",
      "summary": "一句话用大白话解释它是什么、解决了什么痛点",
      "mentor_comment": "直白分析：这对CS在校生意味着什么？如果要学，切入点是什么？语气真诚犀利。",
      "url": "原始链接"
    }}
  ]
}}

原始素材：
{raw_materials}
"""

print("2. 正在呼叫 AI 导师生成结构化数据...")
# 把原来的 gemini-2.5-flash 替换成下面这一行：
gemini_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent"
headers = {
    "Content-Type": "application/json",
    "x-goog-api-key": GEMINI_API_KEY
}
# 强制让 Gemini 返回标准 JSON 格式，方便前端网页直接读取
payload = {
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {
        "responseMimeType": "application/json"
    }
}

ai_res = requests.post(gemini_url, headers=headers, json=payload).json()
if "candidates" not in ai_res:
    print("❌ Gemini 调用失败，详细原因：", ai_res)
    exit()

# 解析并保存为 data.json
result_json = json.loads(ai_res["candidates"][0]["content"]["parts"][0]["text"])
result_json["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(result_json, f, ensure_ascii=False, indent=2)

print("✅ 成功生成 data.json！数据已就绪！")
