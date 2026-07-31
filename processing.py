import pdfplumber
import os
import chromadb
import time
from docx import Document
from pptx import Presentation
from config import (
    CACHE_FOLDER,
    client,
    collection
    )
from google_drive import (
    update_registry,
    delete_cache
    )

registry= None
def initialize_registry(Registry):
    global registry
    registry = Registry

def extract_docx(file_path):
    doc = Document(file_path)
    text =""
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            text += paragraph.text + "\n"
    return text

def load_document(file_path):
    extension = os.path.splitext(file_path)[1].lower()
    documents = []
    if extension ==".txt":
        with open(file_path,"r",encoding="utf-8") as file:
            text =file.read()
        if text.strip():
            documents.append(
                {
                    "content":text,
                    "type":"text"
                }
            )
    
    elif extension ==".pdf":
        text =""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
            
                if page_text:
                    text += page_text+ "\n"
        text = text.replace("\u2028", "\n")
        text = text.replace("\u2029", "\n")
        if text.strip():
            documents.append(
                {
                    "content":text,
                    "type":"text"
                }
            )
    # elif extension == ".pptx":
    #     ppt_documents = extract_pptx(file_path)
    #     documents.extend(ppt_documents)
    elif extension == ".docx":
        text = extract_docx(file_path)
        documents.append(
            {
                "content":text,
                "type": "text"
            }
        )
    else:
        print(f"Skipping Unsupported file: {file_path} {extension}")
    return documents

def chunk_text(text,chunk_size=1000,overlap=200):
    chunks = []
    start =0
    while start<len(text):
        end = start+chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks    

def create_embedding(text):
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents = text
    )
    return response.embeddings[0].values

def store_embeddings(chunks,collection,drive_file):
    for chunk in chunks:
        embedding = create_embedding(chunk["content"])
        collection.add(
            ids = [f"{chunk['source']}_{chunk['chunk_id']}"],
            documents = [chunk["content"]],
            embeddings = [embedding],
            metadatas=[
                {
                    "source": chunk["source"],
                    "chunk_id": chunk["chunk_id"],
                    "type": chunk["type"],
                    # "page": chunk.get("page")
                }
            ]
        )
        update_registry(
            chunk["drive_file"],
            registry,
            status="embedded"
        )

        delete_cache(
            os.path.join(
                CACHE_FOLDER,
                chunk["drive_file"]["folder"],
                chunk["source"]
            )
        )
    print("stored successfully")
    return None


