import streamlit as st
import fitz
from supabase import create_client, Client
from openai import OpenAI

# ====================== 你的配置 ======================
SUPABASE_URL = "https://soiysdfdrdrntljhxgof.supabase.co"
SUPABASE_KEY = "sb_publishable_J-PG9ee7XGALLpWcUhs8GQ_qCvDLXpC"
DOUBAO_API_KEY = "9d033e4a-8085-4448-98db-cfc0beddf1ad"

# ====================== 初始化 ======================
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
st.set_page_config(page_title="AI简历助手", layout="wide")

# ====================== 登录 ======================
st.title("💼 AI简历面试助手（可云端保存）")

if "user" not in st.session_state:
    username = st.text_input("用户名")
    password = st.text_input("密码", type="password")

    if st.button("登录"):
        res = supabase.table("users").select("*").eq("username", username).eq("password", password).execute()
        if res.data:
            st.session_state.user = res.data[0]
            st.success("登录成功！")
            st.rerun()
        else:
            st.error("账号或密码错误")
    st.stop()

user = st.session_state.user

# ====================== 读取已保存简历 ======================
resume_data = supabase.table("resumes").select("*").eq("user_id", user["id"]).execute()
saved_resume = resume_data.data[0] if resume_data.data else None

# ====================== 上传/保存简历 ======================
st.subheader("📄 我的简历")
resume_text = None

if saved_resume:
    st.success("✅ 已保存简历，无需再次上传")
    resume_text = saved_resume["content"]
    if st.button("删除当前简历"):
        supabase.table("resumes").delete().eq("id", saved_resume["id"]).execute()
        st.rerun()
else:
    uploaded = st.file_uploader("上传简历 PDF", type="pdf")
    if uploaded:
        text = ""
        doc = fitz.open(stream=uploaded.read(), filetype="pdf")
        for page in doc:
            text += page.get_text()

        if st.button("保存简历到云端"):
            supabase.table("resumes").insert({
                "user_id": user["id"],
                "content": text
            }).execute()
            st.success("保存成功！")
            st.rerun()
    st.stop()

# ====================== JD 分析（已修复！） ======================
st.subheader("🔍 岗位匹配分析")
jd = st.text_area("粘贴 JD 即可，不用再传简历")

if jd and st.button("开始分析"):
    with st.spinner("AI 分析中..."):
        client = OpenAI(
            api_key=DOUBAO_API_KEY,
            base_url="https://ark.cn-beijing.volces.com/api/v3"
        )

        prompt = f"""
        简历内容：{resume_text}
        岗位JD：{jd}

        请输出：
        1. 匹配度 0-100
        2. 优势
        3. 不足
        4. 10道高频面试题
        """

        res = client.chat.completions.create(
            model="doubao-seed-2-0-lite-260215",
            messages=[{"role": "user", "content": prompt}]
        )

        st.markdown("### 分析结果")
        st.write(res.choices[0].message.content)