import os
import json
import chromadb
from dotenv import load_dotenv
from google import genai
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI



load_dotenv()
client = genai.Client(
    api_key=os.getenv("GOOGLE_API_KEY")
)
groq_api_key = os.getenv("GROQ_API_KEY")

os.makedirs("./Chroma_db", exist_ok=True)
db_client = chromadb.PersistentClient(
    path= "Chroma_db"
)

try:
    collection = db_client.get_collection(
        name = "multimodal_rag"
    )
except:
    collection = db_client.create_collection(
        name="multimodal_rag"
    )

SCOPES = [
    "https://www.googleapis.com/auth/drive"
    ]
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CREDENTIAL_DIR = os.path.join(BASE_DIR, ".credential")
CREDENTIALS_FILES = os.path.join(
    CREDENTIAL_DIR,
    "credentials.json"
)

TOKEN_FILE = os.path.join(
    CREDENTIAL_DIR,
    "token.pickle"
)


METADATA_FOLDER = ".metadata"

os.makedirs(METADATA_FOLDER, exist_ok=True)

REGISTRY_FILES = os.path.join(
    METADATA_FOLDER,
    "file_registry.json"
)

 
CACHE_FOLDER = "temp_downloads"
os.makedirs(
    CACHE_FOLDER,
    exist_ok=True
)
os.makedirs(os.path.join(CACHE_FOLDER, "Notes"), exist_ok=True)

os.makedirs(os.path.join(CACHE_FOLDER, "PYQs"), exist_ok=True)

os.makedirs(os.path.join(CACHE_FOLDER, "Images"), exist_ok=True)

 

SIMILARITY_THRESHOLD = 1.2

# YoutubePart
embeddings =  HuggingFaceEmbeddings(model_name = "BAAI/bge-small-en-v1.5")
model = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0
)
