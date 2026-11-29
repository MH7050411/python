import json
import os
import datetime
import streamlit as st
from langchain_community.vectorstores import Chroma
from final_project.config import rag_embedding

def generate_session_name():
    """生成基于当前时间的会话名称"""
    return datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

# 保存会话信息函数
def save_session(st_session):
    """将当前会话数据保存到本地 JSON 文件中"""
    # 1. 保存会话
    if st_session.current_session:
        # 创建新的会话字典
        session_data = {
            "nick_name": st_session.nick_name,
            "character": st_session.character,
            "current_session": st_session.current_session,
            "messages": st_session.messages
        }
        # 判断当前目录下是否存在sessions目录，如果不存在就使用mkdir来创建
        if not os.path.exists("sessions"):
            os.mkdir("sessions")
        # 保存会话信息JSON格式
        with open(f"sessions/{st_session.current_session}.json", "w", encoding="utf-8") as f:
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

def load_current_session(st_session, session_name):
    """根据会话名称加载对应的历史会话数据到 session_state"""
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            # 读取会话数据
            with open(f"sessions/{session_name}.json", "r", encoding="utf-8") as f:
                session_data = json.load(f)
                st_session.nick_name = session_data["nick_name"]
                st_session.character = session_data["character"]
                st_session.messages = session_data["messages"]
                st_session.current_session = session_data["current_session"]
    except Exception as e:
        st.error("加载会话失败！")

# 删除会话
def delete_session(st_session, session_name):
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
            if session_name == st_session.current_session:
                st_session.messages = []
                st_session.current_session = generate_session_name()
    except Exception as e:
        st.error("删除会话失败！")