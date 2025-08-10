# python
from pathlib import Path
from langchain_community.document_loaders import TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import FAISS
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate

def build_qa_chain(file_path: str):
    # 1) Загрузка и сплит
    docs = TextLoader(file_path, encoding="utf-8").load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    chunks = splitter.split_documents(docs)

    # 2) Векторный индекс
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    vs = FAISS.from_documents(chunks, embeddings)

    # 3) LLM + Retriever
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1)
    retriever = vs.as_retriever(search_kwargs={"k": 4})

    system_prompt = """Ты отвечаешь на вопросы строго по предоставленным фрагментам.
Если информации нет — скажи, что ответ не найден в документе. Отвечай кратко на русском."""
    qa_prompt = PromptTemplate.from_template(
        "Контекст:\n{context}\n\nВопрос: {question}\n\nОтвет (кратко и по делу):"
    )

    chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=retriever,
        chain_type_kwargs={"prompt": qa_prompt},
        return_source_documents=True
    )
    # Обертка для добавления системного тона
    def ask(q: str):
        result = chain.invoke({"query": q})
        return {
            "answer": result["result"],
            "sources": [str(s.metadata.get("source")) for s in result["source_documents"]]
        }

    return ask

if __name__ == "__main__":
    # Подготовьте небольшой файл, например data/notes.txt
    path = Path("data/notes.txt")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text("Это пример текстового файла.\nЗдесь можно хранить конспекты.", encoding="utf-8")

    qa = build_qa_chain(str(path))
    print(qa("О чем этот документ?"))