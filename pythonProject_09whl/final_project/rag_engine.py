import os
import tempfile
import streamlit as st
from langchain_community.document_loaders import PyPDFLoader, TextLoader, Docx2txtLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from final_project.config import rag_embedding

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
def retrieve_context(query, messages_history, client, model_name, k=3):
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