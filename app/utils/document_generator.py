from docx import Document
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet


def generate_docx(content: str, file_path: str):
    document = Document()
    for line in content.split("\n"):
        document.add_paragraph(line)
    document.save(file_path)


def generate_pdf(content: str, file_path: str):
    doc = SimpleDocTemplate(file_path)
    styles = getSampleStyleSheet()
    elements = []

    for line in content.split("\n"):
        elements.append(Paragraph(line, styles["Normal"]))

    doc.build(elements)
