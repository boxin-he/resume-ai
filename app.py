import streamlit as st
import fitz
from supabase import create_client, Client
from openai import OpenAI

# ====================== 你的配置（已填好） ======================
SUPABASE_URL = "https://soiysdfdrdrntljhxgof.supabase.co"
SUPABASE_KEY = "sb_publishable_J-PG9ee7XGALLpWcUhs8GQ_qCvDLXpC"
DOUBAO_API_KEY = "9d033e4a-8085-4448-98db-cfc0beddf1ad"

# ====================== 初始化 ======================
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
st.set_page_config(page_title="AI简历助手", layout="wide")

# ====================== 登录 + 注册 功能 ======================
if "user" not in st.session_state:
    st.session_state.user = None

# ———— 登录界面 ————
if not st.session_state.user:
    st.title("💼 AI简历面试助手")

    # 选项卡：登录 / 注册
    tab1, tab2 = st.tabs(["🔐 登录", "📝 注册"])

    # 登录
    with tab1:
        username = st.text_input("用户名", key="login_user")
        password = st.text_input("密码", type="password", key="login_pwd")
        if st.button("登录"):
            res = supabase.table("users").select("*").eq("username", username).eq("password", password).execute()
            if res.data:
                st.session_state.user = res.data[0]
                st.success("登录成功！")
                st.rerun()
            else:
                st.error("用户名或密码错误")

    # 注册（直接写入数据库，秒用！）
    with tab2:
        new_user = st.text_input("设置用户名", key="reg_user")
        new_pwd = st.text_input("设置密码", type="password", key="reg_pwd")
        if st.button("注册"):
            if not new_user or not new_pwd:
                st.warning("用户名和密码不能为空")
            else:
                try:
                    res = supabase.table("users").insert({
                        "username": new_user,
                        "password": new_pwd
                    }).execute()
                    st.success("注册成功！请去登录")
                except:
                    st.error("用户名已存在")

    st.stop()

# ====================== 已登录：显示主功能 ======================
user = st.session_state.user
st.success(f"欢迎回来，{user['username']}")

# 读取已保存简历
resume_data = supabase.table("resumes").select("*").eq("user_id", user["id"]).execute()
saved_resume = resume_data.data[0] if resume_data.data else None

# 上传 / 显示简历
st.subheader("📄 我的简历")
resume_text = None

if saved_resume:
    st.success("✅ 已保存简历，无需再次上传")
    resume_text = saved_resume["content"]
    if st.button("删除当前简历"):
        supabase.table("resumes").delete().eq("id", saved_resume["id"]).execute()
        st.rerun()
else:
    uploaded = st.file_uploader("上传 PDF 简历", type="pdf")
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

# ====================== JD 分析 ======================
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
