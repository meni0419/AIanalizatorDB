# python
from langchain_community.document_loaders import WebBaseLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import ChatOpenAI
from langchain.chains.summarize import load_summarize_chain
from langchain.prompts import PromptTemplate

def summarize_url(url: str, language: str = "ru") -> str:
    # 1) Загрузка страницы
    loader = WebBaseLoader(url)
    docs = loader.load()

    # 2) Разбиение на фрагменты (для устойчивости к большим страницам)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=2000,
        chunk_overlap=300,
        separators=["\n\n", "\n", ". ", "? ", "! ", " ", ""]
    )
    splits = splitter.split_documents(docs)

    # 3) Модель и промпт для суммаризации
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)

    map_prompt = PromptTemplate.from_template(
        "Суммаризируй следующий фрагмент веб-страницы на {language} кратко и по делу:\n\n{text}\n\nКраткое изложение:"
    )
    combine_prompt = PromptTemplate.from_template(
        "Объедини краткие пересказы фрагментов в сжатое, цельное резюме на {language}."
        " Сфокусируйся на ключевых фактах, определениях и выводах. Избегай воды."
    )

    chain = load_summarize_chain(
        llm,
        chain_type="map_reduce",
        map_prompt=map_prompt,
        combine_prompt=combine_prompt,
        return_intermediate_steps=False,
        verbose=False,
    )

    result = chain.invoke({
        "input_documents": splits,
        "language": language
    })
    return result["output_text"]

if __name__ == "__main__":
    test_url = "https://example.com/"
    print(summarize_url(test_url, language="ru"))