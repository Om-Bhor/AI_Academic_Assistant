import os
import io
import pickle
import json
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

from config import (
    SCOPES,
    CREDENTIALS_FILES,
    TOKEN_FILE,
    METADATA_FOLDER,
    REGISTRY_FILES,
    CACHE_FOLDER,
)

def authenticate_drive():
    creds =None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE,"rb") as token:
            creds =pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILES,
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

drive_service = None
def initialize_drive(service):
    global drive_service
    drive_service = service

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

def load_registry():
    if not os.path.exists(REGISTRY_FILES):
        return {}
    with open(REGISTRY_FILES,"r") as file:
        return json.load(file)

def save_registry(registry):

    with open(REGISTRY_FILES, "w") as file:
        json.dump(
            registry,
            file,
            indent=4
        )
    
def file_needs_processing(file, registry):
    file_id = file["id"]
    modified_time = file["modifiedTime"]
    if file_id not in registry:
        return True
        
    if registry[file_id]["modifiedTime"] != modified_time:
        return True
    return False

def get_collection_name(folder):

    collections = {

        "Notes": "academic_notes",

        "PYQs": "previous_year_questions",

        "Assignments": "assignments"

    }

    return collections.get(folder)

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

def delete_cache(file_path):

    if os.path.exists(file_path):

        os.remove(file_path)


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

def ingest_file(file):
    local_path = download_drive_file(file)
    return local_path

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
        local_path = ingest_file(file)
        downloaded_files.append(
            {
                "drive_file": file,
                "local_path": local_path
            }
        )

    return downloaded_files

