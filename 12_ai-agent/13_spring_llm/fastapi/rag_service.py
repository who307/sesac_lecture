"""D_05의 문서 준비와 D_07의 Chroma 저장·재사용을 HTTP 서비스에 연결합니다."""
from functools import lru_cache
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

LESSON_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = LESSON_DIR / "data"
DATABASE_DIR = LESSON_DIR / ".chroma-lab" / "center-rag-v1"
FILENAMES = ("center_policy.txt", "course_guide.txt")


def build_model():
    return ChatOpenAI(
        model="gpt-4o-mini", temperature=0, max_tokens=400,
        timeout=15, max_retries=0, use_responses_api=False,
    )


@lru_cache(maxsize=1)
def get_retriever():
    """첫 실제 요청에 준비하고, 같은 서버 실행에서는 재사용합니다."""
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small", request_timeout=20, max_retries=0,
    )
    store = Chroma(
        collection_name="center_rag_v1",
        embedding_function=embeddings,
        persist_directory=str(DATABASE_DIR),
    )
    if not store.get(limit=1)["ids"]:
        documents = []
        for filename in FILENAMES:
            path = DATA_DIR / filename
            documents.append(Document(
                page_content=path.read_text(encoding="utf-8"),
                metadata={"source": path.name},
            ))
        splitter = RecursiveCharacterTextSplitter(chunk_size=220, chunk_overlap=40)
        chunks = splitter.split_documents(documents)
        store.add_documents(chunks, ids=[f"chunk-{number}" for number in range(len(chunks))])
    return store.as_retriever(search_kwargs={"k": 2})




