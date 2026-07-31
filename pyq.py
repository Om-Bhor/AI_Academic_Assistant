import os
import time
import shutil
import pypdfium2 as pyfium
from PIL import Image
from config import (
    CACHE_FOLDER,
    client
)
from processing import store_embeddings

def pdf_to_images(pdf_path):
    pdf =pyfium.PdfDocument(pdf_path)
    pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
    image_folder = os.path.join(
        CACHE_FOLDER,
        "Images",
        pdf_name
    )
    os.makedirs(image_folder, exist_ok=True)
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

def analyze_image(image_path):
    image = Image.open(image_path)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            image,
            """
            You are reading an engineering university question paper.

            Extract each question separately.

            For every question return:

            Question Number:
            Marks:
            Question Text:

            Ignore:
            - Headers
            - Footers
            - Page numbers
            - Instructions

            Return one question after another.
            """
        ]
    )

    return response.text

def analyze_image_safe(image_path):
    while True:
        try:
            return analyze_image(image_path)
        except Exception as e:
            print(f"Waiting Because{e}")
        time.sleep(25)
    
def delete_image_folder():
    image_folder = os.path.join(CACHE_FOLDER,"Images")
    if os.path.exists(image_folder):
        shutil.rmtree(image_folder)
    os.makedirs(image_folder,exist_ok=True)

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
    # delete_image_folder()        
    return visual_docs

def process_pyq(new_pyq,collection):
     
    for item in new_pyq:
        drive_file = item["drive_file"]
        pdf_path= item["local_path"]
        print(f"\nProcessing PYQ: {drive_file['name']}")
        visual_docs = extract_visual_content(pdf_path)
        chunks = []
        for chunk in visual_docs:
            chunks.append(
                {
                    "drive_file": drive_file,
                    "source":drive_file['name'],
                    "chunk_id":chunk['page'],                            
                    "content": chunk['content'],
                    "type": chunk["type"],
                    "page": chunk.get("page")
                }
            )
        store_embeddings(chunks,collection,drive_file)
    delete_image_folder()


    



