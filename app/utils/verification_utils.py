import os
import uuid
import pytesseract
from PIL import Image
from pdf2image import convert_from_path


UPLOAD_DIR = "uploaded_docs"

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
POPPLER_PATH = r"C:\poppler\poppler-25.12.0\Library\bin"


async def save_file(file):
    if not os.path.exists(UPLOAD_DIR):
        os.makedirs(UPLOAD_DIR)

    file_extension = file.filename.split(".")[-1]
    unique_name = f"{uuid.uuid4()}.{file_extension}"
    file_path = os.path.join(UPLOAD_DIR, unique_name)

    content = await file.read()

    with open(file_path, "wb") as f:
        f.write(content)

    return file_path


async def extract_text_from_image(image_path):
    try:
        image = Image.open(image_path)
        text = pytesseract.image_to_string(image)
        return text
    except Exception as e:
        return f"Image OCR Failed: {str(e)}"


async def extract_text_from_pdf(pdf_path):
    try:
        pages = convert_from_path(pdf_path, poppler_path=POPPLER_PATH)

        full_text = ""

        for page in pages:
            text = pytesseract.image_to_string(page)
            full_text += text + "\n"

        return full_text

    except Exception as e:
        return f"PDF OCR Failed: {str(e)}"


async def extract_data_from_document(file_path, doc_type):

    extension = file_path.split(".")[-1].lower()

    print("Processing file:", file_path)
    print("Detected extension:", extension)

    if extension in ["jpg", "jpeg", "png"]:
        extracted_text = await extract_text_from_image(file_path)

    elif extension == "pdf":
        extracted_text = await extract_text_from_pdf(file_path)

    else:
        extracted_text = "Unsupported file format for OCR"

    result = {
        "raw_text": extracted_text,
        "document_type": doc_type
    }

    return result
