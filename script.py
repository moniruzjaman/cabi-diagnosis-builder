import fitz  # PyMuPDF
import json
import os
import re

# --- CONFIGURATION ---
INPUT_PDF = "input/Diagnostic-Field-Guide.pdf"
OUTPUT_DIR = "output"
IMAGE_DIR = os.path.join(OUTPUT_DIR, "images")
OUTPUT_JSON = os.path.join(OUTPUT_DIR, "database.json")

# The main symptoms we are looking for (Based on PDF Table of Contents)
TARGET_SYMPTOMS = [
    "Wilt", "Leaf spot", "Witches’ broom", "Canker", "Mosaic",
    "Yellowing of leaves", "Distortion of leaves", "Little leaf",
    "Galls", "Drying/necrosis/blight"
]

def setup_environment():
    """Creates necessary folders."""
    if not os.path.exists(IMAGE_DIR):
        os.makedirs(IMAGE_DIR)
    print(f"[Setup] Folders ready at: {OUTPUT_DIR}")

def extract_images(page, page_num):
    """Extracts images from a page and saves them."""
    image_list = page.get_images(full=True)
    saved_files = []
    
    for img_index, img in enumerate(image_list):
        xref = img[0]
        try:
            base_image = page.parent.extract_image(xref)
            image_bytes = base_image["image"]
            image_ext = base_image["ext"]
            
            # Create a smart filename: img_page05_01.jpg
            filename = f"img_page{page_num:02d}_{img_index}.{image_ext}"
            filepath = os.path.join(IMAGE_DIR, filename)
            
            with open(filepath, "wb") as f:
                f.write(image_bytes)
            
            saved_files.append(filename)
        except Exception as e:
            print(f"Error extracting image on page {page_num}: {e}")
            
    return saved_files

def process_pdf():
    doc = fitz.open(INPUT_PDF)
    database = {
        "metadata": {
            "source": "CABI Plantwise Diagnostic Field Guide",
            "total_pages": len(doc)
        },
        "diagnostic_keys": []
    }

    print(f"[Processing] Starting extraction of {len(doc)} pages...")

    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text()
        
        # 1. Extract Images
        images = extract_images(page, page_num + 1)
        
        # 2. Parse Text for Symptoms
        # We look for the headers defined in TARGET_SYMPTOMS
        # We use a simple check to see if the symptom title is in the text
        # (In a production app, you would use font size detection here)
        
        found_symptom = None
        for symptom in TARGET_SYMPTOMS:
            # Check if the symptom name appears as a header (heuristic: standalone or early in text)
            # The PDF has headers like "WILT" or "LEAF SPOT"
            if symptom.upper() in text.upper() and len(text) < 2000: 
                found_symptom = symptom
        
        # Only add to DB if we found relevant info or images
        if found_symptom or images:
            entry = {
                "page": page_num + 1,
                "symptom_category": found_symptom, # Will be None if just general info
                "text_preview": text[:250].replace('\n', ' ').strip(),
                "images": images
            }
            database["diagnostic_keys"].append(entry)

    doc.close()
    return database

def save_database(data):
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    print(f"[Success] Database saved to: {OUTPUT_JSON}")

# --- MAIN EXECUTION ---
if __name__ == "__main__":
    setup_environment()
    if os.path.exists(INPUT_PDF):
        db_data = process_pdf()
        save_database(db_data)
        print("[Done] Your database is ready in the 'output' folder.")
    else:
        print(f"[Error] PDF not found at: {INPUT_PDF}. Please check the path.")
        