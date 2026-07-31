from processing import (
    load_document,
    chunk_text,
    store_embeddings
    )
from config import collection

def sync_embeddings(downloaded_files,collection):
     
    all_chunks = []
    for item in downloaded_files:
        drive_file = item["drive_file"]
        file_path = item["local_path"]
        print(f"Reading file {drive_file['name']}")
        
        documents = load_document(file_path)
        for doc in documents:
            chunks = chunk_text(doc["content"])
            for i,chunk in enumerate(chunks):
                all_chunks.append(
                    {
                        "drive_file": drive_file,
                        "source":drive_file['name'],
                        "chunk_id": i,
                        "content": chunk,
                        "type":doc["type"]
                    }
                )
        print(f"Loaded{drive_file['name']}")
        store_embeddings(all_chunks,collection,drive_file)
    return None