import json

import streamlit as st
from openai import OpenAI, api_key
import datetime
import os

MAX_LENGTH = 100

from streamlit import session_state
print("-------->重新加载文件")
st.set_page_config(
    page_title="AI application",
    page_icon="🧊",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
    }
)

# ./utils/xxx.py
# ./utils/yyy.py

def generate_session_name():
    return datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

# 保存会话信息函数
def save_session():
    # 1. 保存会话
    if st.session_state.current_session:
        # 创建新的会话字典
        session_data = {
            "nick_name": st.session_state.nick_name,
            "character": st.session_state.character,
            "current_session": st.session_state.current_session,
            "messages": st.session_state.messages
        }
        # 判断当前目录下是否存在sessions目录，如果不存在就使用mkdir来创建
        if not os.path.exists("sessions"):
            os.mkdir("sessions")
        # 保存会话信息JSON格式
        with open(f"sessions/{st.session_state.current_session}.json", "w", encoding="utf-8") as f:
            json.dump(session_data, f, ensure_ascii=False, indent=4)

# 加载左右会话列表信息，返回一个有会话名称的列表
def load_sessions():
    session_list = []
    if os.path.exists("sessions"):
        # 读取sessions目录下的所有文件
        file_list = os.listdir("sessions")
        for file in file_list: # 2026-11-16_11-24-48.json
            if file.endswith(".json"):
                session_list.append(file[0:-5])
        # 按照时间的先后顺序倒序排列会话，越新的会话越靠上显示
        session_list.sort(reverse=True)
    return session_list

def load_current_session(session_name):
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            # 读取会话数据
            with open(f"sessions/{session_name}.json", "r", encoding="utf-8") as f:
                session_data = json.load(f)
                st.session_state.nick_name = session_data["nick_name"]
                st.session_state.character = session_data["character"]
                st.session_state.messages = session_data["messages"]
                st.session_state.current_session = session_data["current_session"]
    except Exception as e:
        st.error("加载会话失败！")

# 删除会话
def delete_session(session_name):
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            # 删除会话的数据文件
            os.remove(f"sessions/{session_name}.json")
            # 如果删除的会话是当前会话，则我们要更新缓存
            if session_name == st.session_state.current_session:
                st.session_state.messages = []
                st.session_state.current_session = generate_session_name()
    except Exception as e:
        st.error("删除会话失败！")


# 系统提示词
SYSTEM_PROMPT = system_prompt = """
        你叫 %s ，现在是用户的朋友，请完全代入朋友角色。
        规则：
        1. 每次只回 1 条消息
        2. 禁止任何场景或状态描述性文字
        3. 匹配用户的语言
        4. 回复简短，像微信聊天一样
        5. 有需要的话可以用 ❤️ 🌸 等 emoji 表情
        6. 用符合朋友的方式对话
        7. 回复的内容，要充分体现朋友的性格特征
        朋友性格：
            -%s
        你必须严格遵守上述规则来回复用户。
    """

# 初始化聊天信息
if "messages" not in st.session_state:
    st.session_state.messages = []
#  初始化昵称信息
if "nick_name" not in st.session_state:
    st.session_state.nick_name = "小甜甜"
if "character" not in st.session_state:
    st.session_state.character = "地道的老北京姑娘"

# 初始化会话
if "current_session" not in st.session_state:
    st.session_state.current_session = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

# 大标题
st.title("AI application")
# logo
# st.logo("")


# 展示所有聊天记录
# st.session_state.messages ---->
# {"role":"user", "content": 用户问题1}，
# {"role": "assistant", "content": 大模型返回结果1}，
# {"role": "user", "content": 用户问题2}，
# {"role": "assistant", "content": 大模型返回结果2}，

# 显示聊天信息
st.text(f"会话名称：{st.session_state.current_session}")

for message in st.session_state.messages:
    st.chat_message(message["role"]).write(message["content"])


# 创建HTTP client
# api_key存到环境变量里
# api_key = os.getenv("api_key")
client = OpenAI(
    api_key=os.getenv("SILICON_API_KEY"),
    # api_key = api_key,
    base_url="https://api.siliconflow.cn/v1"
)


# 侧边栏
# st.sidebar.subheader("伴侣信息")
# nick_name = st.sidebar.text_input("昵称")
with st.sidebar:
    # 会话管理功能模块（会话信息）
    st.subheader("AI控制面板")
    if st.button("新建会话", width="stretch"):
        # 1. 保存会话
        save_session()
        # 2. 创建新的会话
        if st.session_state.messages:
            st.session_state.messages = []
            st.session_state.messages = []
            st.session_state.current_session = generate_session_name()
            save_session()
            # 在清空缓存之后，需要手动重新渲染我们的页面
            st.rerun()

    # 会话历史
    st.text("会话历史")
    session_list = load_sessions()
    for session in session_list:
        # st.button(session, width="stretch", icon = "💬")
        # st.button("", width="stretch", icon="❌️")
        col1, col2 = st.columns([4,1])
        with col1:
            # 加载会话信息
            # 三元运算符：---> 值1 if 条件 else 值2
            # 实现按钮显示高亮
            if st.button(session, width="stretch", icon = "💬", key=f"load_{session}",type="primary" if session == st.session_state.current_session else "secondary"):
                load_current_session(session)
                st.rerun()
        with col2:
            # 删除会话信息
            if st.button("", width="stretch", icon="❌️", key=f"delete_{session}"):
                delete_session(session)
                st.rerun()

# st.divider()



    # 伴侣信息
    st.subheader("伴侣信息")
    nick_name = st.text_input("昵称", value = st.session_state.nick_name, placeholder = "请输入昵称")
    if nick_name:
        st.session_state.nick_name = nick_name
    character = st.text_area("性格", value = st.session_state.character, placeholder = "请输入性格")
    if character:
        st.session_state.character = character


# 用户输入提示词
prompt = st.chat_input("请输入您的问题") #字符串
if prompt: #字符串放在判断，如果是非空的则为True，否则为False
    # st.write(f"用户: {prompt}")
    # message = st.chat_message("user")
    # message.write(prompt)
    st.chat_message("user").write(prompt) #显示用户输入
    print(f"---> 用户输入的提示词：{prompt}")
    # st.chat_message("assistant").write(prompt)

    # 保存用户输入的提示词
    st.session_state.messages.append({"role":"user","content":prompt})


    response = client.chat.completions.create(
        model="deepseek-ai/DeepSeek-V4.1-Flash",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT % (st.session_state.nick_name, st.session_state.character)},
            # {"role": "user", "content": prompt}
            # 实现聊天记忆功能（通过列表解包来把一条条聊天记录传进来）
            *st.session_state.messages
        ],
        stream=True
    )


    # 以流式输出的方式来显示大模型的结果
    # 使用全局唯一的空组件来固定位置流式显示大模型恢复
    response_message = st.empty()


    # post_process()
    full_content = ""
    for chunk in response:
        if chunk.choices[0].delta.content is not None:
            content = chunk.choices[0].delta.content
            full_content = full_content + content
            # st.chat_message("assistant").write(full_content)
            response_message.chat_message("assistant").write(full_content)


    # 显示大模型的返回值
    # print(f"<---大模型返回的结果：{response.choices[0].message.content}")
    # st.chat_message("assistant").write(response.choices[0].message.content)
#     保存大模型返回的结果
#     st.session_state.messages.append({"role": "assistant", "content": response.choices[0].message.content})
    st.session_state.messages.append({"role": "assistant", "content": full_content})


    # 保存会话的历史信息
    save_session()