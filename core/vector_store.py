import numpy as np
from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def build_vector_store(transcript: str) -> dict:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
    )
    chunks = splitter.split_text(transcript) or [transcript]
    docs = [
        Document(page_content=chunk, metadata={"chunk_index": i})
        for i, chunk in enumerate(chunks)
    ]

    vectorizer = TfidfVectorizer()
    matrix = vectorizer.fit_transform([d.page_content for d in docs])
    return {"docs": docs, "vectorizer": vectorizer, "matrix": matrix}


def load_vector_store():
    raise NotImplementedError("In-memory TF-IDF store is built fresh per session.")


def get_retriever(vector_store: dict, k: int = 4):
    def retrieve(query: str) -> list[Document]:
        q_vec = vector_store["vectorizer"].transform([query])
        scores = cosine_similarity(q_vec, vector_store["matrix"]).flatten()
        top_indices = np.argsort(scores)[::-1][:k]
        return [vector_store["docs"][i] for i in top_indices]

    return RunnableLambda(retrieve)