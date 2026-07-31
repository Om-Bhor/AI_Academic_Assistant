from processing import create_embedding
from config import (
    SIMILARITY_THRESHOLD,
    collection
    )

def retrieve_chunks(query):
    if not query.strip():
        return None
    query_embedding = create_embedding(query)
    results = collection.query(
        query_embeddings =[query_embedding],
        n_results = 3
    )
    return results

def build_context(results):
    context = ""
    for doc in results["documents"][0]:
        context += doc
        context += "\n\n"
    return context

def validate_retrieval(results):

    if not results:
        return False

    documents = results.get("documents", [])
    distances = results.get("distances", [])

    if not documents or not documents[0]:
        return False

    if not distances or not distances[0]:
        return False

    best_distance = distances[0][0]

    return best_distance <= SIMILARITY_THRESHOLD