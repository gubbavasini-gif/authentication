from docx import Document
from datetime import datetime


def generate_agreement_doc(data: dict, file_path: str, state: str):

    if state.lower() == "telangana":
        template_path = "app/templates/telangana_template.txt"
    elif state.lower() == "andhra_pradesh":
        template_path = "app/templates/andhra_pradesh_template.txt"
    else:
        raise ValueError("Invalid state")

    with open(template_path, "r", encoding="utf-8") as file:
        content = file.read()

    # Replace placeholders
    content = content.format(
        date=datetime.now().strftime("%d-%m-%Y"),
        seller_name=data["seller_name"],
        buyer_name=data["buyer_name"],
        property_address=data["property_address"],
        total_price=data["total_price"],
        token_amount=data["token_amount"]
    )

    document = Document()
    document.add_paragraph(content)
    document.save(file_path)
