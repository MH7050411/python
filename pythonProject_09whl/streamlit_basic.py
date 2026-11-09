# 1.命令提示符界面：pip install streamlit
# 2.使用
import streamlit as st
# 使用st封装的API来使用

st.set_page_config(
    page_title="AI App",
    page_icon="🧊",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://www.extremelycoolapp.com/help',
        'Report a bug': "https://www.extremelycoolapp.com/bug",
        'About': "# This is a header. This is an *extremely* cool app!"
    }
)

st.title("Streamlit 入门演示")
# 运行你的streamlit应用: streamlit run 文件名.py

st.header("一级标题")
st.subheader("二级标题")

# 如何写文字
st.write("欢迎使用streamlit")

# # 如何写图片
# st.image(".../...") #"内容路径"
#
# # 写音频
# st.audio(".../...")
#
# # 写logo
# st.logo(".../...", link="......")

# 表格
st.table({
    "姓名":["张三","李四"],
    "年龄":[18,19]
})

# 输入框
name = st.text_input("请输入姓名")
st.write(name)

# 密码输入
password = st.text_input("请输入姓名",type="password")
st.write(password)

# 单选按钮
gender = st.radio("请输入您的性别", ["male","female","other"])
st.write(f"您的性别为：{gender}")
