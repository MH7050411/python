import streamlit as st
from openai import OpenAI


print("-------->重新加载文件")
st.set_page_config(
    page_title="AI application",
    page_icon="🧊",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
    }
)

# 大标题
st.title("AI application")
# logo
# st.logo("")

# 系统提示词
SYSTEM_PROMPT = "你是一个可爱的AI助理，你的名字叫小可爱,请用温柔可爱的语气回答用户问题"

# 初始化聊天信息
if "messages" not in st.session_state:
    st.session_state.messages = []

# 展示所有聊天记录
# st.session_state.messages ---->
# {"role":"user", "content": 用户问题1}，
# {"role": "assistant", "content": 大模型返回结果1}，
# {"role": "user", "content": 用户问题2}，
# {"role": "assistant", "content": 大模型返回结果2}，
for message in st.session_state.messages:
    st.chat_message(message["role"]).write(message["content"])



# 创建HTTP client
client = OpenAI(
    api_key="sk-ctkjylwungtmvnohekuterenoodklqtjanrugpobpzxlebbz",
    base_url="https://api.siliconflow.cn/v1"
)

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
            {"role": "system", "content": SYSTEM_PROMPT},
            # {"role": "user", "content": prompt}
            # 实现聊天记忆功能（通过列表解包来把一条条聊天记录传进来）
            *st.session_state.messages

        ],
        stream=True
    )


    # 以流式输出的方式来显示大模型的结果
    # 使用全局唯一的空组件来固定位置流式显示大模型恢复
    response_message = st.empty()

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





