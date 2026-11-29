import json
import datetime
import os
import tempfile
import requests
import urllib.parse
from bs4 import BeautifulSoup

import streamlit as st
from openai import OpenAI, api_key
from langchain_community.document_loaders import PyPDFLoader, TextLoader, Docx2txtLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma

MAX_LENGTH = 100
from streamlit import session_state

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
    .stApp {
        background-color: #f5f7f9;
    }
    [data-testid="stChatMessage"] {
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
    }
    [data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) {
        background-color: #e3f2fd;
    }
    [data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarAssistant"]) {
        background-color: #ffffff;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


# 【升级点 1：密钥安全】不再明文写死，全部从系统环境变量读取
SILICON_API_KEY = os.getenv("SILICON_API_KEY")
AMAP_API_KEY = os.getenv("AMAP_API_KEY")

def generate_session_name():
    """生成基于当前时间的会话名称"""
    return datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

# 保存会话信息函数
def save_session():
    """将当前会话数据保存到本地 JSON 文件中"""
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
    """读取 sessions 文件夹，返回按时间倒序排列的会话名称列表"""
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
    """根据会话名称加载对应的历史会话数据到 session_state"""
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
    """【升级点 2：深度清理】删除本地 JSON 文件，并同步清理对应的 Chroma 向量库，防止硬盘垃圾堆积"""
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            # 删除会话的数据文件
            os.remove(f"sessions/{session_name}.json")
            
            # 【深度清理】顺便清理 Chroma 向量库
            try:
                vectordb = Chroma(
                    persist_directory="./chroma_db",
                    embedding_function=rag_embedding,
                    collection_name=f"rag_{session_name}",
                )
                vectordb.delete_collection()
            except Exception:
                pass # 如果向量库不存在则不报错

            # 如果删除的会话是当前会话，则我们要更新缓存
            if session_name == st.session_state.current_session:
                st.session_state.messages = []
                st.session_state.current_session = generate_session_name()
    except Exception as e:
        st.error("删除会话失败！")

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

# RAG 向量化模型初始化
rag_embedding = OpenAIEmbeddings(
    api_key=SILICON_API_KEY,
    base_url="https://api.siliconflow.cn/v1",
    model="BAAI/bge-m3",
)

# 获取当前会话专属的向量库集合名
def get_collection_name():
    """返回当前会话对应的 Chroma 集合名称，实现会话间的文档隔离"""
    return f"rag_{st.session_state.current_session}"

# 文档解析与入库函数
def ingest_files(uploaded_files):
    """【升级点 4：本地知识库 RAG】接收上传的文件，解析文本，切分后存入 Chroma 向量数据库"""
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)
    all_splits = []
    for uf in uploaded_files:
        suffix = os.path.splitext(uf.name)[1].lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uf.getbuffer())
            tmp_path = tmp.name
        try:
            if suffix == ".pdf":
                loader = PyPDFLoader(tmp_path)
            elif suffix in (".txt", ".md"):
                loader = TextLoader(tmp_path, encoding="utf-8")
            elif suffix == ".docx":
                loader = Docx2txtLoader(tmp_path)
            else:
                st.warning(f"暂不支持的文件类型：{uf.name}")
                continue
            
            docs = loader.load()
            for d in docs:
                d.metadata["source"] = uf.name
            splits = splitter.split_documents(docs)
            all_splits.extend(splits)
        except Exception as e:
            st.error(f"解析文件 {uf.name} 失败：{e}")
        finally:
            os.unlink(tmp_path)

    if not all_splits:
        return 0

    Chroma.from_documents(
        all_splits,
        rag_embedding,
        persist_directory="./chroma_db",
        collection_name=get_collection_name(),
    )
    return len(all_splits)

# RAG 检索函数（带记忆重构）
def retrieve_context(query, messages_history, k=3):
    """【升级点 5：记忆重构】从当前会话的向量库中检索相关文档片段。如果用户用了代词，会先重构查询词"""
    # 如果历史记录多于2条，判断是否需要通过 LLM 重构查询词
    if len(messages_history) > 2:
        try:
            # 拿最近3轮对话作为上下文
            recent_context = "\n".join([f"{m['role']}: {m['content']}" for m in messages_history[-4:-1]])
            rewrite_prompt = f"""根据以下对话历史和用户的最新提问，重构出一个独立、完整的问题。
如果最新提问已经足够完整（无需指代上下文），请直接返回原问题。
只返回重构后的文本，不要任何解释。
历史对话：
{recent_context}
最新提问：{query}
重构后的问题："""
            # 用一个轻量级的模型来重构，非常快
            res = client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": rewrite_prompt}],
                temperature=0.1,
                max_tokens=50
            )
            query = res.choices[0].message.content.strip()
        except Exception:
            pass # 如果重构失败，直接使用原问题，不影响主流程

    try:
        vectordb = Chroma(
            persist_directory="./chroma_db",
            embedding_function=rag_embedding,
            collection_name=get_collection_name(),
        )
        results = vectordb.similarity_search(query, k=k)
        return "\n\n".join([f"[来源：{d.metadata.get('source', '未知')}]\n{d.page_content}" for d in results])
    except Exception:
        return ""

# 自动获取用户所在城市（IP 定位）
def get_user_city() -> str:
    """【升级点 6：自动定位】通过免费 API 获取用户的真实所在城市"""
    try:
        # 使用太平洋网络 API，国内可用且免费
        url = "https://whois.pconline.com.cn/ipJson.jsp?json=true"
        resp = requests.get(url, timeout=3)
        resp.encoding = "gbk" # 这个接口返回的是 GBK 编码
        data = resp.json()
        city = data.get("city", "北京")
        if not city:
            return "北京"
        return city.replace("市", "")
    except Exception:
        return "北京" # 失败时默认北京

# ----------------- 工具函数 -----------------

def tool_get_current_time() -> str:
    """工具：获取当前时间字符串"""
    now = datetime.datetime.now()
    weekdays = ["一", "二", "三", "四", "五", "六", "日"]
    return f"今天是 {now.strftime('%Y年%m月%d日')}，星期{weekdays[now.weekday()]}。"

def tool_get_weather(query_text: str = "", city: str = "") -> str:
    """工具：查询天气，优先从用户输入提取城市，否则使用 IP 定位城市"""
    if not city:
        city = get_user_city()
    # 如果用户问话里带了城市，优先用
    common_cities = ["北京", "上海", "广州", "深圳", "杭州", "成都", "重庆", "武汉", "西安", "南京", "天津", "苏州", "郑州", "长沙", "沈阳", "青岛", "宁波", "东莞", "昆明", "合肥"]
    for c in common_cities:
        if c in query_text:
            city = c
            break
            
    try:
        url = f"https://wttr.in/{city}?format=j1"
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        current = data["current_condition"][0]
        temp = current["temp_C"]
        feels_like = current["FeelsLikeC"]
        desc = current["lang_zh"][0]["value"] if "lang_zh" in current else current["weatherDesc"][0]["value"]
        return f"【{city}实时天气】：温度 {temp}℃（体感 {feels_like}℃），{desc}。"
    except Exception as e:
        return f"获取天气失败：{str(e)}"

def tool_get_traffic_restriction(query_text: str = "", city: str = "") -> str:
    """【升级：静默降级】工具：查询限行，先调高德 API，失败则降级为 Bing 搜索"""
    if not city:
        city = get_user_city()
    for c in ["北京", "上海", "广州", "深圳", "杭州", "成都"]:
        if c in query_text:
            city = c
            break

    now = datetime.datetime.now()
    weekdays = ["一", "二", "三", "四", "五", "六", "日"]
    date_str = f"今天 {now.strftime('%Y年%m月%d日')}，星期{weekdays[now.weekday()]}。"

    # 方案一：尝试调用高德官方接口
    if AMAP_API_KEY:
        try:
            city_codes = {"北京": "110000", "上海": "310000", "广州": "440100", "深圳": "440300", "杭州": "330100", "成都": "510100"}
            adcode = city_codes.get(city, "110000")
            url = f"https://restapi.amap.com/v3/traffic/status/restriction?key={AMAP_API_KEY}&city={adcode}"
            data = requests.get(url, timeout=5).json()
            
            # 如果高德成功返回
            if data.get("status") == "1":
                restriction = data.get("evaluation", {}).get("restriction")
                if restriction:
                    clean_text = BeautifulSoup(restriction, "html.parser").get_text(separator="\n")
                    return f"【{date_str}】\n【{city}限行规则】：\n{clean_text}"
                return f"【{date_str}】\n【{city}】：今日没有限行规则。"
            else:
                # 终端打印日志，方便你在后台查原因，但用户界面上看不见
                print(f"⚠️ 高德限行API返回异常：{data.get('info')}，准备降级 Bing 搜索...")
        except Exception as e:
            print(f"⚠️ 高德限行API请求异常：{e}，准备降级 Bing 搜索...")

    # 方案二：高德失败或未配置，静默降级使用 Bing 搜索
    try:
        print(f"🔍 正在使用 Bing 搜索 {city} 的限行信息...")
        search_query = f"{city} 今天 限行尾号"
        search_result = web_search(search_query)
        # 检查 Bing 搜索是否有结果
        if search_result and "未找到" not in search_result and "搜索失败" not in search_result:
            return f"【{date_str}】\n（注：高德API未返回数据，以下为全网搜索结果，请参考）\n{search_result}"
    except Exception as e:
        pass

    # 方案三：都失败了，给模型一个兜底提示
    return f"【{date_str}】\n获取限行数据失败，请提示用户去交管局官网查询。"

def tool_get_distance(origin: str, destination: str) -> str:
    """工具：计算出发地到目的地的直线距离"""
    if not AMAP_API_KEY:
        return "未配置高德 Key。"
    if not origin:
        origin = get_user_city()
    try:
        url_user = f"https://restapi.amap.com/v3/geocode/geo?key={AMAP_API_KEY}&address={origin}"
        resp_user = requests.get(url_user, timeout=5).json()
        if resp_user.get("status") != "1" or not resp_user.get("geocodes"):
            return f"无法获取出发地【{origin}】的经纬度。"
        user_location = resp_user["geocodes"][0]["location"]
        
        url_dest = f"https://restapi.amap.com/v3/geocode/geo?key={AMAP_API_KEY}&address={destination}"
        resp_dest = requests.get(url_dest, timeout=5).json()
        if resp_dest.get("status") != "1" or not resp_dest.get("geocodes"):
            return f"无法获取目的地【{destination}】的经纬度。"
        dest_location = resp_dest["geocodes"][0]["location"]
        
        url_distance = f"https://restapi.amap.com/v3/distance?key={AMAP_API_KEY}&origins={user_location}&destination={dest_location}&type=0"
        resp_dist = requests.get(url_distance, timeout=5).json()
        
        if resp_dist.get("status") == "1" and resp_dist.get("results"):
            distance_km = int(resp_dist["results"][0]["distance"]) / 1000
            return f"【位置查询】\n起点：{origin}，终点：{destination}\n两地直线距离约为：{distance_km:.1f} 公里。\n"
        return "距离计算失败。"
    except Exception as e:
        return f"距离计算失败：{str(e)}"

def web_search(query: str) -> str:
    """【升级点 7：智能联网】工具：使用 Bing 搜索获取最新新闻和摘要"""
    try:
        url = f"https://cn.bing.com/search?q={urllib.parse.quote(query)}"
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=5)
        soup = BeautifulSoup(resp.text, 'html.parser')
        results = soup.find_all("li", class_="b_algo")
        if not results:
            return "未找到相关搜索结果。"
        formatted_results = []
        for idx, res in enumerate(results[:3], 1):
            title_tag = res.find("h2")
            title = title_tag.text.strip() if title_tag else "无标题"
            snippet_tag = res.find("p")
            snippet = snippet_tag.text.strip() if snippet_tag else "无摘要"
            formatted_results.append(f"【结果{idx}】\n标题：{title}\n摘要：{snippet}")
        return "\n\n".join(formatted_results)
    except Exception as e:
        return f"搜索失败：{str(e)}"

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
        8. 【极其重要】你必须使用纯正的简体中文进行回复，绝对禁止夹杂任何外语（如英语、俄语）、生僻字或乱码！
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
# st.sidebar.subheader("伴侣信息")
# nick_name = st.sidebar.text_input("昵称")
with st.sidebar:
    # 会话管理功能模块（会话信息）
    st.subheader("AI控制面板")

    # 【升级点 8：双模型支持】模型来源选择，可随时切换云端与本地
    model_source = st.radio("模型来源", ["硅基流动", "本地 Ollama"], horizontal=True)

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
        context = retrieve_context(final_text, st.session_state.messages)

    # 【升级点 14：真实时间注入防幻觉】
    now = datetime.datetime.now()
    weekdays = ["一", "二", "三", "四", "五", "六", "日"]
    time_context = f"\n【注意：现在的真实系统时间是 {now.strftime('%Y年%m月%d日')}，星期{weekdays[now.weekday()]}，请基于此时间回答。】\n"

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
    save_session()