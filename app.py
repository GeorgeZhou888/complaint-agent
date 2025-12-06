import json
from docx import Document
import os
import streamlit as st
from openai import OpenAI

# ==================== 1. 加载系统提示 ====================
with open('system_prompt.json', 'r', encoding='utf-8') as f:
    system_prompt_data = json.load(f)
system_prompt = system_prompt_data.get('prompt', '')

# ==================== 2. 加载知识库（带异常保护） ====================
knowledge_base_dir = 'knowledge_base'
knowledge_base = {}

for filename in os.listdir(knowledge_base_dir):
    if filename.lower().endswith('.docx'):
        doc_path = os.path.join(knowledge_base_dir, filename)
        try:
            doc = Document(doc_path)
            text = '\n'.join([p.text for p in doc.paragraphs if p.text.strip()])
            knowledge_base[filename] = text
        except Exception as e:
            print(f"【警告】跳过无法读取的文件 {filename}: {e}")

# ==================== 3. 简单检索函数 ====================
def retrieve_knowledge(query: str) -> str:
    relevant = []
    for content in knowledge_base.values():
        if query.lower() in content.lower():
            relevant.append(content[:500])
    return "\n\n".join(relevant) if relevant else "无相关知识库内容"

# ==================== 4. DeepSeek 调用（支持云端 secrets） ====================
client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY", "sk-0b4869cb750446d5b268ad33f95e3701"),
    base_url="https://api.deepseek.com/v1"
)

def generate_complaint_letter(event_description: str) -> str:
    relevant = retrieve_knowledge(event_description)
    full_prompt = f"{system_prompt}\n\n知识库参考：{relevant}\n\n用户事件：{event_description}\n请生成完整的行政投诉信。"

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": full_prompt}],
        max_tokens=2500,
        temperature=0.7
    )
    return response.choices[0].message.content

# ==================== 5. Streamlit 界面 ====================
st.title("行政投诉信生成器")
st.caption("输入事件描述 → 一键生成专业行政投诉信")

event = st.text_area("请详细描述事件（越详细越好）", height=200)

if st.button("一键生成投诉信", type="primary"):
    if not event.strip():
        st.error("请先输入事件描述！")
    else:
        with st.spinner("DeepSeek 正在生成，请稍等 5-15 秒..."):
            try:
                result = generate_complaint_letter(event)
                st.markdown("### 生成结果")
                st.text_area("完整投诉信（可直接复制使用）", result, height=600)
                st.success("生成成功！")
            except Exception as e:
                st.error(f"生成失败：{e}")

st.markdown("---")
st.info("本地运行：http://localhost:8501\n云部署后将获得永久固定链接，关电脑也一直可用！")