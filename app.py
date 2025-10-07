from flask import Flask, render_template, request, send_file
import os
import random
import pdfplumber
from docx import Document
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# -----------------------------
# Extract questions from files
# -----------------------------
def extract_questions(file_path, file_type):
    text = ""

    if file_type == "pdf":
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"

    elif file_type == "docx":
        doc = Document(file_path)
        for para in doc.paragraphs:
            text += para.text + "\n"

    elif file_type == "txt":
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()

    else:
        return None, "Unsupported file type."

    modules = {}
    current_module = None

    for line in text.splitlines():
        line = line.strip()
        if line.lower().startswith("module"):
            current_module = line
            modules[current_module] = []
        elif current_module and line:
            modules[current_module].append(line)

    return modules, None


# -----------------------------
# Generate formatted PDF
# -----------------------------
def generate_question_paper(selected_questions):
    output_pdf = "generated_question_paper.pdf"
    doc = SimpleDocTemplate(output_pdf, pagesize=A4,
                            rightMargin=40, leftMargin=40, topMargin=60, bottomMargin=40)
    styles = getSampleStyleSheet()
    story = []

    # SVCE Header
    logo_path = os.path.join("static", "svcelogo.jpg")
    if os.path.exists(logo_path):
        story.append(Image(logo_path, width=1.2 * inch, height=1.2 * inch))
    story.append(Paragraph(
        "<b>Sri Venkateshwara College of Engineering</b><br/>Vidyangar, Bengaluru - 562157", styles["Title"]))
    story.append(Paragraph("<b>INTERNAL ASSESSMENT TEST QUESTION PAPER</b>", styles["Heading2"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Programme: COMPUTER SCIENCE AND ENGINEERING", styles["Normal"]))
    story.append(Paragraph("Course Code and Title: BCS502 / COMPUTER NETWORKS", styles["Normal"]))
    story.append(Paragraph("Duration: 90 mins &nbsp;&nbsp;&nbsp;&nbsp; Max Marks: 50", styles["Normal"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph("<b>NOTE:</b> Answer any three full questions, choosing one full question from each part.", styles["Normal"]))
    story.append(Spacer(1, 12))

    # Add Questions
    q_no = 1
    for module, questions in selected_questions.items():
        story.append(Paragraph(f"<b>{module}</b>", styles["Heading3"]))
        for q in questions:
            story.append(Paragraph(f"{q_no}. {q}", styles["Normal"]))
            q_no += 1
        story.append(Spacer(1, 12))

    doc.build(story)
    return output_pdf


# -----------------------------
# Flask Routes
# -----------------------------
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        file = request.files["file"]
        if not file:
            return "No file uploaded."

        file_ext = file.filename.split(".")[-1].lower()
        file_path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(file_path)

        modules, error = extract_questions(file_path, file_ext)
        if error or not modules:
            return "This format is not yet supported or file is empty. Please upload a valid .pdf, .docx, or .txt file."

        # Store module data temporarily
        global uploaded_modules
        uploaded_modules = modules

        return render_template("index.html", modules=list(modules.keys()), step="select")

    return render_template("index.html", step="upload")


@app.route("/generate", methods=["POST"])
def generate():
    selected = request.form.getlist("modules")

    # Random selection pattern
    selected_questions = {}
    for module in selected:
        questions = uploaded_modules[module]
        if len(questions) >= 3:
            selected_questions[module] = random.sample(questions, 3)
        else:
            selected_questions[module] = questions

    pdf_path = generate_question_paper(selected_questions)
    return send_file(pdf_path, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True)
