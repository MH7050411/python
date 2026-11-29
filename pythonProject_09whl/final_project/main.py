import json
import datetime
import requests
import streamlit as st
from openai import OpenAI
from langchain_community.vectorstores import Chroma

from final_project.config import SILICON_API_KEY
from final_project.utils import get_user_city, tool_get_current_time, tool_get_weather, tool_get_traffic_restriction, tool_get_distance, web_search
from final_project.rag_engine import ingest_files, retrieve_context, get_collection_name
from final_project.session_manager import generate_session_name, save_session, load_sessions, load_current_session, delete_session
from final_project.config import rag_embedding

def main():
    print("-------->重新加载文件")
    st.set_page_config(
        page_title="AI application",
        page_icon="🧊",
        layout="wide",
        initial_sidebar_state="expanded",
        menu_items={}
    )

    # ==========================================
    # 【外观升级 1：自定义 CSS 提升质感】
    # ==========================================
    st.markdown("""
    <style>
        .stApp { background-color: #f5f7f9; }
        [data-testid="stChatMessage"] { border-radius: 12px; padding: 1rem; margin-bottom: 1rem; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }
        [data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) { background-color: #e3f2fd; }
        [data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarAssistant"]) { background-color: #ffffff; }
        #MainMenu {visibility: hidden;} footer {visibility: hidden;} header {visibility: hidden;}
    </style>
    """, unsafe_allow_html=True)

    # 语音转文字函数（调用硅基流动的 SenseVoiceSmall 模型）
    def transcribe_audio(audio_file):
        """【升级点 3：多模态】将用户录入的语音文件转写为文本"""
        try:
            url = "https://api.siliconflow.cn/v1/audio/transcriptions"
            files = {"file": ("audio.wav", audio_file, "audio/wav")}
            payload = {"model": "FunAudioLLM/SenseVoiceSmall"}
            headers = {"Authorization": f"Bearer {SILICON_API_KEY}"}
            response = requests.post(url, data=payload, files=files, headers=headers)
            response.raise_for_status()
            result = response.json()
            return result.get("text", "")
        except Exception as e:
            st.error(f"语音识别失败：{e}")
            return ""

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

    # 【外观升级 2：更现代的标题】
    st.markdown("<h1 style='text-align: center; color: #1E88E5;'>🧊 AI 智能伴侣</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #666;'>你的私人数字搭子</p>", unsafe_allow_html=True)

    # 显示聊天信息
    st.text(f"会话名称：{st.session_state.current_session}")

    # 【外观升级 3：欢迎页引导】
    if not st.session_state.messages:
        st.info("👋 你好呀！我是你的专属助手。你可以问我天气、限行，或者上传 PDF / Word 让我帮你阅读总结。")

    # 【升级点 20：长对话折叠】只渲染最近的 20 条消息，避免页面卡顿
    for message in st.session_state.messages[-20:]:
        st.chat_message(message["role"]).write(message["content"])

    if len(st.session_state.messages) > 20:
        st.info("仅显示最近 20 条对话记录以保持页面流畅。")

    # 侧边栏
    with st.sidebar:
        # 会话管理功能模块（会话信息）
        st.subheader("AI控制面板")

        # 【升级点 8：双模型支持】模型来源选择，可随时切换云端与本地
        model_source = st.radio("模型来源", ["硅基流动", "本地 Ollama"], horizontal=True)

        if st.button("新建会话", width="stretch"):
            # 1. 保存会话
            save_session(st.session_state)
            # 2. 创建新的会话
            if st.session_state.messages:
                st.session_state.messages = []
                st.session_state.messages = []
                st.session_state.current_session = generate_session_name()
                save_session(st.session_state)
                # 在清空缓存之后，需要手动重新渲染我们的页面
                st.rerun()

        # 会话历史
        st.text("会话历史")
        session_list = load_sessions()
        for session in session_list:
            col1, col2 = st.columns([4,1])
            with col1:
                # 加载会话信息
                # 三元运算符：---> 值1 if 条件 else 值2
                # 实现按钮显示高亮
                if st.button(session, width="stretch", icon = "💬", key=f"load_{session}",type="primary" if session == st.session_state.current_session else "secondary"):
                    load_current_session(st.session_state, session)
                    st.rerun()
            with col2:
                # 删除会话信息
                if st.button("", width="stretch", icon="❌️", key=f"delete_{session}"):
                    delete_session(st.session_state, session)
                    st.rerun()

        # 伴侣信息
        st.subheader("伴侣信息")
        nick_name = st.text_input("昵称", value = st.session_state.nick_name, placeholder = "请输入昵称")
        if nick_name:
            st.session_state.nick_name = nick_name
        character = st.text_area("性格", value = st.session_state.character, placeholder = "请输入性格")
        if character:
            st.session_state.character = character

        # 【升级点 9：知识库管理面板】新增清空知识库按钮
        st.subheader("知识库管理")
        if st.button("清空当前知识库", width="stretch", type="secondary"):
            try:
                vectordb = Chroma(persist_directory="./chroma_db", embedding_function=rag_embedding, collection_name=get_collection_name())
                vectordb.delete_collection()
                st.success("当前会话的知识库已清空！")
                st.rerun()
            except Exception as e:
                st.error(f"清空失败（知识库可能本来就是空的）：{e}")

        # 【升级点 21：一键导出】导出 Markdown 格式的聊天记录
        st.subheader("导出数据")
        if st.session_state.messages:
            chat_text = "\n\n".join([f"**{m['role']}**: {m['content']}" for m in st.session_state.messages])
            st.download_button(
                label="📥 导出当前会话为 Markdown",
                data=chat_text,
                file_name=f"{st.session_state.current_session}.md",
                mime="text/markdown",
                width="stretch"
            )

    # 根据模型来源动态创建 client 和模型名
    if model_source == "硅基流动":
        client = OpenAI(api_key=SILICON_API_KEY, base_url="https://api.siliconflow.cn/v1")
        model_name = "deepseek-ai/DeepSeek-V4.1-Flash"
    else:
        client = OpenAI(api_key="ollama", base_url="http://localhost:11434/v1")
        model_name = "qwen2.5:7b"

    st.caption(f"当前模型：{model_name}")

    # 【升级点 10：多模态输入框】允许在输入框内上传文件（PDF/Word/TXT/MD）和录音
    prompt = st.chat_input("请输入问题或上传文档（PDF/Word/TXT/MD）", accept_audio=True, accept_file="multiple", file_type=["pdf", "txt", "md", "docx"])

    if prompt:
        if prompt.files and not prompt.text and not prompt.audio:
            prompt.text = "请帮我总结一下这份文档的主旨大意。"

        # 【升级点 11：文档解析入库自动化】
        if prompt.files:
            with st.status("正在解析文档并写入知识库...", expanded=True) as status:
                st.write(f"正在处理 {len(prompt.files)} 个文件...")
                n = ingest_files(prompt.files)
                if n > 0:
                    status.update(label=f"处理完成，已入库 {n} 个文本片段", state="complete", expanded=False)
                else:
                    status.update(label="未提取到有效文本，请检查文件内容", state="error")
            if not prompt.text and not prompt.audio:
                st.stop()

        # 【升级点 12：语音识别拦截】
        if prompt.audio:
            with st.spinner("语音识别中..."):
                transcribed = transcribe_audio(prompt.audio)
            final_text = transcribed if transcribed else prompt.text
        else:
            final_text = prompt.text

        if not final_text:
            st.stop()

        # 解决 Streamlit 输入框重复提交问题：通过判断最后一条消息是否相同来防止无限循环
        if len(st.session_state.messages) > 0 and st.session_state.messages[-1]["role"] == "user" and st.session_state.messages[-1]["content"] == final_text:
            st.stop()

        st.chat_message("user").write(final_text)
        print(f"---> 用户输入的提示词：{final_text}")
        st.session_state.messages.append({"role":"user","content":final_text})

        # 【升级点 13：RAG 记忆检索】增加友好的 UI 提示
        with st.spinner("正在翻阅你的专属知识库..."):
            context = retrieve_context(final_text, st.session_state.messages, client, model_name)

        # 【升级点 14：真实时间注入防幻觉】
        now = datetime.datetime.now()
        weekdays = ["一", "二", "三", "四", "五", "六", "日"]
        time_context = f"\n【注意：现在的真实系统时间是 {now.strftime('%Y年%m月%d日')}，星期{weekdays[now.weekday()]}，请基于此时间回答。】\n"

        SYSTEM_PROMPT = """
            你叫 %s ，现在是用户的朋友，请完全代入朋友角色。
            规则：
            1. 每次只回 1 条消息
            2. 禁止任何场景或状态描述性文字
            3. 匹配用户的语言
            4. 回复简短，像微信聊天一样
            5. 有需要的话可以用 ❤️ 🌸 等 emoji 表情
            6. 用符合朋友的方式对话
            7. 回复的内容，要充分体现朋友的性格特征
            8. 【极其重要】你必须使用纯正的简体中文进行回复，绝对禁止夹杂任何外语（如英语、俄语）、生僻字或乱码！
            朋友性格：
                -%s
            你必须严格遵守上述规则来回复用户。
        """

        if context:
            final_system_prompt = (
                SYSTEM_PROMPT % (st.session_state.nick_name, st.session_state.character)
                + time_context
                + "\n\n以下是用户提供的参考文档片段，回答时可以参考，但不要生硬地引用：\n"
                + context
            )
        else:
            final_system_prompt = (
                SYSTEM_PROMPT % (st.session_state.nick_name, st.session_state.character)
                + time_context
            )

        # 【升级点 15：Tool Calling 智能体调度】大模型自主决定是否调用高德、天气、搜索等外挂工具
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_current_time",
                    "description": "获取当前的日期和星期几。如果用户问今天几号、星期几，请调用此工具。",
                    "parameters": {"type": "object", "properties": {}}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_weather",
                    "description": "获取指定城市的实时天气和温度。如果用户问天气、或者问出门穿什么，请调用此工具。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "city": {"type": "string", "description": "要查询的城市名称，例如：北京、上海。如果不传，会自动定位用户所在城市。"}
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_traffic_restriction",
                    "description": "查询指定城市的车辆限行尾号。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "city": {"type": "string", "description": "要查询的城市名称，例如：北京。"}
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_distance",
                    "description": "计算出发地到目的地的直线距离。比如问‘我到天津多远’，出发地是IP定位城市，目的地是天津。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "origin": {"type": "string", "description": "出发地名称，比如望京、北京。如果用户没说，留空即可。"},
                            "destination": {"type": "string", "description": "目的地名称，比如天津、天安门。"}
                        },
                        "required": ["destination"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "web_search",
                    "description": "当需要最新新闻、实时数据或你不知道的信息时，使用此工具进行全网搜索。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "搜索关键词"}
                        },
                        "required": ["query"]
                    }
                }
            }
        ]

        # 【优化：UI 提示】将机器的函数名翻译成人类可读的进度提示
        tool_display_names = {
            "get_current_time": "正在对表（获取时间）",
            "get_weather": "正在查阅实时天气",
            "get_traffic_restriction": "正在查询交管局限行数据",
            "get_distance": "正在调取高德地图计算距离",
            "web_search": "正在全网搜索最新情报"
        }

        # 只有当使用云端模型（硅基流动）时，才赋予它工具调用的能力
        if model_source == "硅基流动":
            # 第一次调用：让大模型判断是否需要工具
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": final_system_prompt},
                    # 【升级点 16：滑动窗口截断】只传最近 10 条，防 Token 费用暴涨
                    *st.session_state.messages[-10:]
                ],
                tools=tools,
                tool_choice="auto",
                stream=False
            )
            
            response_msg = response.choices[0].message

            if response_msg.tool_calls:
                for tool_call in response_msg.tool_calls:
                    func_name = tool_call.function.name
                    args = json.loads(tool_call.function.arguments) if tool_call.function.arguments else {}
                    
                    search_result = ""
                    display_name = tool_display_names.get(func_name, f"正在调用 {func_name}")
                    with st.status(f"🔍 {display_name}...", expanded=True) as status:
                        st.write(f"参数：{args}")
                        
                        if func_name == "get_current_time":
                            search_result = tool_get_current_time()
                        elif func_name == "get_weather":
                            search_result = tool_get_weather(final_text, args.get("city", ""))
                        elif func_name == "get_traffic_restriction":
                            search_result = tool_get_traffic_restriction(final_text, args.get("city", ""))
                        elif func_name == "get_distance":
                            search_result = tool_get_distance(args.get("origin", ""), args.get("destination", ""))
                        elif func_name == "web_search":
                            search_result = web_search(args.get("query", final_text))
                            
                        status.update(label=f"{display_name} 完毕", state="complete", expanded=False)

                    # 【升级点 17：防 JSON 报错】使用 model_dump() 转成字典
                    st.session_state.messages.append(response_msg.model_dump())
                    st.session_state.messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": func_name,
                        "content": search_result
                    })

                # 第二次调用：带着工具结果，让大模型组织语言（流式输出）
                response_stream = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": final_system_prompt},
                        *st.session_state.messages[-10:]
                    ],
                    stream=True
                )
            else:
                # 不需要工具，直接流式输出
                response_stream = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": final_system_prompt},
                        *st.session_state.messages[-10:]
                    ],
                    stream=True
                )
        else:
            # 本地 Ollama，直接走纯聊天
            response_stream = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": final_system_prompt},
                    *st.session_state.messages[-10:]
                ],
                stream=True
            )

        # 【升级点 18：丝滑打字机】使用 st.write_stream 替换 st.empty()
        def stream_generator():
            for chunk in response_stream:
                if chunk.choices[0].delta.content is not None:
                    yield chunk.choices[0].delta.content

        with st.chat_message("assistant"):
            full_content = st.write_stream(stream_generator())

        # 8. 流式输出最终结果 (已在上方通过 st.write_stream 完成)
        # 9. 保存大模型返回的结果
        st.session_state.messages.append({"role": "assistant", "content": full_content})

        # 保存会话的历史信息
        save_session(st.session_state)

if __name__ == "__main__":
    main()