# %%
import sys

print(sys.executable)

# %%
import os
import io
import pickle

from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

# %%
import pdfplumber
import pypdfium2 as pyfium
import chromadb
import time
from docx import Document
from pptx import Presentation
from IPython.display import display,Markdown
from PIL import Image
from dotenv import load_dotenv
from google import genai


# %%
SCOPES = [
    "https://www.googleapis.com/auth/drive"
    ]

# %%
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath("AI_Academic_Assistant")))

CREDENTIAL_DIR = os.path.join(BASE_DIR, ".credential")
CREDENTIALS_FILE = os.path.join(
    CREDENTIAL_DIR,
    "credentials.json"
)

TOKEN_FILE = os.path.join(
    CREDENTIAL_DIR,
    "token.pickle"
)

# %%
def authenticate_drive():
    global CREDENTIALS_FILE
    global TOKEN_FILE
    creds =None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE,"rb") as token:
            creds =pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE,
                SCOPES
            )
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "wb") as token:
            pickle.dump(creds, token)
    service = build(
        "drive",
        "v3",
        credentials=creds
    )
    return service

# %%
drive_service = authenticate_drive()

# %%
def get_folder_id(folder_name, parent_id=None):

    query = (
        f"name='{folder_name}' "
        "and mimeType='application/vnd.google-apps.folder' "
        "and trashed=false"
    )

    if parent_id:
        query += f" and '{parent_id}' in parents"

    response = drive_service.files().list(
        q=query,
        fields="files(id,name)"
    ).execute()

    folders = response.get("files", [])

    if not folders:
        return None

    return folders[0]["id"]

# %%
academic_folder_id = get_folder_id("Academic Data")
notes_folder_id = get_folder_id("Notes",academic_folder_id)

# %%
pyq_folder_id = get_folder_id("PYQs",academic_folder_id)
print(pyq_folder_id)

# %%
def list_drive_files(folder_id, folder_name):

    query = (
        f"'{folder_id}' in parents "
        "and trashed = false"
    )

    response = drive_service.files().list(
        q=query,
        fields="files(id,name,mimeType,modifiedTime)"
    ).execute()

    files = response.get("files", [])

    for file in files:
        file["folder"] = folder_name

    return files

# %%
from googleapiclient.errors import HttpError

try:
    notes_files = list_drive_files(notes_folder_id,"Notes")
    pyq_files = list_drive_files(pyq_folder_id,"PYQs")
except HttpError as error:
    print(error)

# %%
print(pyq_files[0])

# %%
import os
import json

METADATA_FOLDER = ".metadata"

os.makedirs(METADATA_FOLDER, exist_ok=True)

REGISTRY_FILES = os.path.join(
    METADATA_FOLDER,
    "file_registry.json"
)

# %%
def load_registry():
    if not os.path.exists(REGISTRY_FILES):
        return {}
    with open(REGISTRY_FILES,"r") as file:
        return json.load(file)

# %%
registry = load_registry()

# %%
def save_registry(registry):

    with open(REGISTRY_FILES, "w") as file:
        json.dump(
            registry,
            file,
            indent=4
        )

# %%
def file_needs_processing(file, registry):
    file_id = file["id"]
    modified_time = file["modifiedTime"]
    if file_id not in registry:
        return True
        
    if registry[file_id]["modifiedTime"] != modified_time:
        return True
    return False

# %%
def get_collection_name(folder):

    collections = {

        "Notes": "academic_notes",

        "PYQs": "previous_year_questions",

        "Assignments": "assignments"

    }

    return collections.get(folder)

# %%
def update_registry(file, registry, status="embedded"):

    registry[file["id"]] = {

        "name": file["name"],

        "folder": file["folder"],

        "collection": get_collection_name(file["folder"]),

        "type": file["mimeType"],

        "modifiedTime": file["modifiedTime"],

        "status": status,

        "imagesExtracted": False,

        "visionProcessed": False

    }

    save_registry(registry)

# %%
CACHE_FOLDER = "temp_downloads"
if os.path.exists(CACHE_FOLDER):
    print("It There Already")
else:
    os.makedirs(
        CACHE_FOLDER,
        exist_ok=True
    )
    os.makedirs(os.path.join(CACHE_FOLDER, "Notes"), exist_ok=True)

    os.makedirs(os.path.join(CACHE_FOLDER, "PYQs"), exist_ok=True)

    os.makedirs(os.path.join(CACHE_FOLDER, "Images"), exist_ok=True)

# %%
import os

def delete_cache(file_path):

    if os.path.exists(file_path):

        os.remove(file_path)

# %%
import os
import io
from googleapiclient.http import MediaIoBaseDownload

def download_drive_file(file):

    folder_path = os.path.join(
        CACHE_FOLDER,
        file["folder"]
    )

    os.makedirs(folder_path, exist_ok=True)

    file_path = os.path.join(
        folder_path,
        file["name"]
    )

    try:

        request = drive_service.files().get_media(
            fileId=file["id"]
        )

        with io.FileIO(file_path, "wb") as fh:

            downloader = MediaIoBaseDownload(fh, request)

            done = False

            while not done:

                status, done = downloader.next_chunk()

                if status:
                    print(
                        f"Downloading {file['name']} : "
                        f"{int(status.progress() * 100)}%"
                    )

        return file_path

    except Exception as e:

        print(f"Failed to download {file['name']}")

        print(e)

        return None

# %%
def ingest_file(file, registry):
    local_path = download_drive_file(file)
    return local_path

# %%
def sync_drive(folder_id, folder_name,registry):
    files = list_drive_files(
        folder_id,
        folder_name
    )

    downloaded_files = []

    for file in files:
        if not file_needs_processing(file, registry):
            print(f"Skipping {file}")
            continue
        print("Downloading", file)
        local_path = ingest_file(
            file,
            registry
        )
        downloaded_files.append(
            {
                "drive_file": file,
                "local_path": local_path
            }
        )

    return downloaded_files

# %%
load_dotenv()
client = genai.Client(
    api_key=os.getenv("GOOGLE_API_KEY")
)

# %%
os.makedirs("./Chroma_db", exist_ok=True)
db_client = chromadb.PersistentClient(
    path= "Chroma_db"
)

# %%
try:
    collection = db_client.get_collection(
        name = "multimodal_rag"
    )
    print("collection loaded")
except:
    collection = db_client.create_collection(
        name="multimodal_rag"
    )
    print("collection created")

# %%
def pdf_to_images(pdf_path):
    pdf =pyfium.PdfDocument(pdf_path)
    image_folder = "AI_Academic_Assistant/notebook/temp_downloads/Images"
    image_paths= []
    for i in range(len(pdf)):
        page=pdf[i]
        bitmap = page.render(scale=2)
        image = bitmap.to_pil()
        image_path = os.path.join(
            image_folder,
            f"page_{i+1}.png"
        )
        image.save(image_path)
        image_paths.append(image_path)
    return image_paths

# %%
def analyze_image(image_path):
    image = Image.open(image_path)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            image,
            """
            You are reading an engineering university question paper.

            Extract every question exactly as written.

            Rules:
            - Ignore college name.
            - Ignore page numbers.
            - Ignore instructions.
            - Ignore headers and footers.
            - Preserve question numbering.
            - Preserve marks if present.
            - Return clean text only.
            """
        ]
    )

    return response.text

# %%
import time
def analyze_image_safe(image_path):
    while True:
        try:
            return analyze_image(image_path)
        except Exception as e:
            print(f"Waiting Because{e}")
        time.sleep(25)

# %%
import time
def extract_visual_content(pdf_path):
    image_paths = pdf_to_images(pdf_path)
    visual_docs =[]
    for page_no, image_path in enumerate(image_paths):
        print(f"Processing Image{page_no+1}")
        description = analyze_image_safe(image_path)
        visual_docs.append(
            {
                "content": description,
                "type":"image",
                "page":page_no+1
            }
        )
        print(f"Processed Page {page_no+1}")
        time.sleep(15)
        
    return visual_docs

# %%
# visual_docs = extract_visual_content(
#     "../Data/M5.pdf"
# )

# %%
def extract_docx(file_path):
    doc = Document(file_path)
    text =""
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            text += paragraph.text + "\n"
    return text

# %%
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


# %%
def chunk_text(text,chunk_size=1000,overlap=200):
    chunks = []
    start =0
    while start<len(text):
        end = start+chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks    

# %%
def create_embedding(text):
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents = text
    )
    return response.embeddings[0].values

# %%
def store_embeddings(new_chunks):
    global registry
    for chunk in new_chunks:
        embedding = create_embedding(chunk["content"])
        collection.add(
            ids = [f"{chunk['source']}_{chunk['chunk_id']}"],
            documents = [chunk["content"]],
            embeddings = [embedding],
            metadatas=[
                {
                    "source" : chunk["source"],
                    "chunk_id" :chunk["chunk_id"],
                    "type": chunk["type"]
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

# %%
def process_pyq(new_pyq):
    global registry
    all_visual_doc = []
    for item in new_pyq:
        drive_file = item["drive_file"]
        pdf_path= item["local_path"]
        print(f"\nProcessing PYQ: {drive_file['name']}")
        try:
            visual_docs = extract_visual_content(pdf_path)
            all_visual_doc.append(
                "file_name": drive_file["name"],
                "file_id": drive_file["id"],
                "pages": visual_docs
            )
            update_registry(
                drive_file,
                registry,
                status:"processed"
            )
            delete_cache(pdf_path)
        except Exception as e:
            print(f"Failed: {drive_file['name']}")
            print(e)
    return all_visual_doc

    


# %%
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
    store_embeddings(all_chunks)
    return None

# %%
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

new_pyq = sync_drive(pyq_folder_id,"PYQ",registry)
if new_pyq:
    process_pyq(new_pyq) 

# %%
def create_embedding(text):
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents = text
    )
    return response.embeddings[0].values

# %%
def retrieve_chunks(query):
    if not query.strip():
        return None
    query_embedding = create_embedding(query)
    results = collection.query(
        query_embeddings =[query_embedding],
        n_results = 3
    )
    return results

# %%
results = retrieve_chunks(
    "What is supervised machine learning ?"
)

print(results)

# %%
def build_context(results):
    context = ""
    for doc in results["documents"][0]:
        context += doc
        context += "\n\n"
    return context

# %%
def classify_query(query):

   query = query.lower()

   academic_keywords = [

      "assignment",
      "mcq",
      "summary",
      "notes",
      "exam",
      "question",
      "important question",
      "interview",
      "placement",
      "career",
      "roadmap",
      "project",
      "python",
      "java",
      "sql",
      "javascript",
      "machine learning",
      "deep learning",
      "ai",
      "artificial intelligence",
      "rag",
      "llm",
      "agent",
      "dsa",
      "data structure",
      "algorithm",
      "resume",
      "operating system",
      "dbms",
      "computer network",
      "aptitude",
      "coding"
   ]

   blocked_keywords = [
      "who is",
      "stock",
      "share market",
      "crypto",
      "bitcoin",
      "politics",
      "election",
      "prime minister",
      "president",
      "movie",
      "actor",
      "actress",
      "celebrity",
      "ipl",
      "football",
      "cricket",
      "weather",
      "news"
   ]

   for keyword in blocked_keywords:

      if keyword in query:
         return "non-academic"

   # for keyword in academic_keywords:

   #    if keyword in query:
   #       return "academic"

   return "academic"

# %%
print(classify_query("who is virat kohli"))

# %%
def detect_intent(question):
    question = question.lower()
    if "mcq" in question or "multiple choice questions" in question:
        return "mcq"
    elif "summary" in question or "summarize" in question:
        return "summary"
    elif "imp question" in question or "important question" in question:
        return "important_question"
    elif "solve" in question or "assignment" in question:
        return "assignment"
    elif "interview" in question or "viva" in question:
        return "interview_prep"
    elif "placement" in question or "off-campus" in question:
        return "placement_prep"
    elif "roadmap" in question or "career" in question :
        return "career_guidance"
    elif "project idea" in question or "project ideas" in question or "project" in question :
        return "project_idea"
    else:
        return "explanation"

# %%
print(detect_intent("give a 10 MCQ's on supervised"))

# %%
def create_prompt(intent, context, question,retrieval_found):
    if retrieval_found:

        source_instruction = f"""
        Use the provided study material as the PRIMARY source.

        If the answer exists in the study material,
        answer using the study material.

        Do not ignore the provided context.

        Study Material:
        {context}
        """

    else:

        source_instruction = """
        No relevant study material was found.

        Answer using your academic knowledge.

        You may answer ONLY questions related to:

        - Academic subjects
        - Assignments
        - Exams
        - Interview preparation
        - Placement preparation
        - Career guidance
        - Programming
        - Artificial Intelligence
        - Machine Learning
        - Data Structures & Algorithms
        - Project ideas

        Do NOT answer:

        - Politics
        - News
        - Stock market
        - Cryptocurrency
        - Sports
        - Entertainment
        - Celebrity topics
        """
    if intent == "mcq":

        return f"""
            You are an AI Academic Assistant.

            Using ONLY the provided context,
            generate 10 MCQs.

            For each MCQ provide:

            1. Question
            2. Four Options
            3. Correct Answer
            4. Explanation

            Context:
            {source_instruction}

            Student Request:
            {question}
            """

    elif intent == "summary":

        return f"""
            You are an AI Academic Assistant.

            Create concise exam notes.

            Include:

            - Key Concepts
            - Important Definitions
            - Important Points

            Context:
            {source_instruction}

            Student Request:
            {question}
            """

    elif intent == "important_questions":

        return f"""
            You are an AI Academic Assistant.

            Generate likely university exam questions.

            Provide:

            - 2 Marks Questions
            - 5 Marks Questions
            - 10 Marks Questions

            Context:
            {source_instruction}

            Student Request:
            {question}
            """

    elif intent == "assignment":

        return f"""
            You are an AI Academic Assistant.

            Solve the assignment question step by step.

            Use only the provided context.

            Context:
            {source_instruction}

            Student Request:
            {question}
            """
    elif intent == "interview_prep":

        return f"""
        You are an AI Academic Assistant.

        Help the student prepare for interviews.

        Include:

        - Important concepts to study
        - Common interview questions
        - Preparation strategy
        - Mistakes to avoid

        Student Question:
        {question}
        """
    elif intent == "placement_prep":

        return f"""
        You are an AI Academic Assistant.

        Help the student prepare for placements.

        Include:

        - Preparation roadmap
        - Important skills
        - Aptitude preparation
        - Technical preparation
        - Interview preparation tips

        Student Question:
        {question}
        """
    elif intent == "career_guidance":

        return f"""
        You are an AI Academic Assistant.

        Provide a structured career roadmap.

        Include:

        - Skills to learn
        - Technologies to focus on
        - Projects to build
        - Resources
        - Career opportunities

        Student Question:
        {question}
        """
    elif intent == "project_idea":

        return f"""
        You are an AI Academic Assistant.

        Suggest practical project ideas.

        For each project provide:

        - Project Title
        - Difficulty Level
        - Tech Stack
        - Features
        - Learning Outcomes

        Student Question:
        {question}
        """
    else:

        return f"""
            You are an AI Academic Assistant.

            Explain clearly in simple student-friendly language.

            Context:
            {source_instruction}

            Student Question:
            {question}
            """

# %%
SIMILARITY_THRESHOLD = 1.2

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

# %%
def ask_question(query):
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
    intent = detect_intent(query)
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
    

# %%
while True:
    query = input("\nEnter a Question:")
    if query.lower()== "exit":
        break
    Answer = ask_question(query)
    display(Markdown(Answer["answer"]))
    print("\nSources:")

    for source in Answer["sources"]:
        print("-", source)


