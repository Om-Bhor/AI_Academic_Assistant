import chromadb
import os
import requests
from dotenv import load_dotenv
from google import genai
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from IPython.display import display,Markdown

from google_drive import (
    authenticate_drive,
    load_registry,
    get_folder_id,
    sync_drive,
    initialize_drive
    )
from pyq import process_pyq
from processing import initialize_registry
from notes import sync_embeddings 
from youtube import ask_question_youtube
from rag_components import (
    retrieve_chunks,
    validate_retrieval,
    build_context
    )
from prompts import (
    classify_query,
    detect_intent,
    create_prompt
)
from config import (
    client,
    collection
)

drive_service = authenticate_drive()
initialize_drive(drive_service)

registry = load_registry()
initialize_registry(registry)
academic_folder_id = get_folder_id("Academic Data")
notes_folder_id = get_folder_id("Notes",academic_folder_id)
pyq_folder_id = get_folder_id("PYQs",academic_folder_id)

def load_notes():
    new_data = sync_drive(
        notes_folder_id,
        "Notes",
        registry
        )
    if new_data:
        new_chunks = sync_embeddings(
            new_data,
            collection
            )

def load_pyq():
    new_pyq = sync_drive(
        pyq_folder_id,
        "PYQ",
        registry
        )
    if new_pyq:
        all_chunks = process_pyq(
            new_pyq,
            collection
            )
# load_notes()
# load_pyq()
def ask_question_notes(query,intent):
    query_type = classify_query(query)
    if query_type =="non-academic":
        return {
        "answer":
        """
        This assistant is designed only for
        academic learning, placement preparation,
        interview preparation and career guidance.

        Please ask an academic-related question.
        """,
        "sources":[]
        }
    results = retrieve_chunks(query)
    # print(results)
    retrieval_found = validate_retrieval(results)
    if retrieval_found:
        context = build_context(results)
        metadata = results["metadatas"][0]
    else:
        context = ""
        metadata = []
    # Step 5: Create prompt
    prompt = create_prompt(
        intent,context,query,retrieval_found
    ) 
     

    # Step 6: Generate answer
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    sources = []
    for item in metadata:
        sources.append(
            f"{item['source']} (Chunk {item['chunk_id']})"
        )
    return {
        "answer":response.text,
        "sources": sources
        }

def answer(query):
    intent = detect_intent(query)
    if (intent == "youtube"):
        answer = ask_question_youtube(query)
        return answer
    else:
        answer = ask_question_notes(query,intent)
        return answer
     
# def :
#     question = input("Ask Question : ")
#     if question.lower == "exit":
#         break
#     answer(question)
