from fastapi import FastAPI, Request, UploadFile, File
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from groq import Groq
import os
import io
import re
import base64
import requests
from dotenv import load_dotenv

load_dotenv()  # reads .env in this folder, if present

app = FastAPI()

# API key now loaded from environment (.env file or system env var) — set it with:
#   1. copy .env.example to .env and fill in your key, OR
#   2. PowerShell: $env:GROQ_API_KEY="your_key"
# The original hardcoded key in this file was exposed and should be
# revoked at console.groq.com if you haven't already.
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "writing-feedback"

class DraftRequest(BaseModel):
    draft: str
    images: list[str] = []
    citation_style: str = "auto"
    strict_mode: bool = False
    rubric: str = ""
    engine: str = "groq"  # "groq" or "local" — lets the UI toggle between them

@app.get("/")
async def read_root():
    return FileResponse("index.html")

@app.get("/style.css")
async def read_css():
    return FileResponse("style.css")

@app.get("/app.js")
async def read_js():
    return FileResponse("app.js")

def extract_text_and_images(content: bytes, filename: str) -> dict:
    """Extracts text and up to 3 inline images from supported file extensions."""
    ext = os.path.splitext(filename)[1].lower()
    text = ""
    images = []
    
    if ext in [".txt", ".md"]:
        text = content.decode("utf-8")
    elif ext == ".pdf":
        import fitz  # PyMuPDF
        pdf_file = io.BytesIO(content)
        doc = fitz.open(stream=pdf_file, filetype="pdf")
        text_parts = []
        for page in doc:
            text_parts.append(page.get_text())
            image_list = page.get_images(full=True)
            for img in image_list:
                xref = img[0]
                base_image = doc.extract_image(xref)
                width = base_image.get("width", 0)
                height = base_image.get("height", 0)
                
                # Filter out tiny images/icons and check aspect ratio
                if width < 50 or height < 50:
                    continue
                aspect_ratio = width / height
                if aspect_ratio > 95.0 or aspect_ratio < (1.0 / 95.0):
                    continue
                    
                if len(images) >= 3:
                    break
                    
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]
                base64_img = base64.b64encode(image_bytes).decode("utf-8")
                images.append(f"data:image/{image_ext};base64,{base64_img}")
        text = "\n".join(text_parts)
    elif ext == ".docx":
        import docx
        docx_file = io.BytesIO(content)
        doc = docx.Document(docx_file)
        text_parts = []
        for para in doc.paragraphs:
            text_parts.append(para.text)
        for rel in doc.part.relations.values():
            if "image" in rel.target_ref:
                image_bytes = rel.target_part.blob
                
                # Filter by size and aspect ratio
                try:
                    from PIL import Image
                    img = Image.open(io.BytesIO(image_bytes))
                    width, height = img.size
                    if width < 50 or height < 50:
                        continue
                    aspect_ratio = width / height
                    if aspect_ratio > 95.0 or aspect_ratio < (1.0 / 95.0):
                        continue
                except Exception:
                    pass
                    
                if len(images) >= 3:
                    break
                    
                image_ext = os.path.splitext(rel.target_ref)[1].replace(".", "")
                if not image_ext:
                    image_ext = "png"
                base64_img = base64.b64encode(image_bytes).decode("utf-8")
                images.append(f"data:image/{image_ext};base64,{base64_img}")
        text = "\n".join(text_parts)
    else:
        raise ValueError("Unsupported file format. Please upload .txt, .md, .pdf, or .docx.")
        
    if not text.strip():
        raise ValueError("The file seems to be empty or contains no readable text.")
        
    return {"filename": filename, "text": text, "images": images}

def get_feedback_and_score(user_input: str, images_payload: list[str], citation_style: str = "auto", strict_mode: bool = False, rubric: str = "") -> tuple[str, int]:
    """Sends draft and images to Groq, retrieves academic feedback, and extracts the score."""
    
    strict_instructions = ""
    if strict_mode:
        strict_instructions = """
    - STRICT EVALUATION MODE: Act as an extremely rigorous, critical, and demanding academic reviewer.
      Provide highly detailed criticism of structural weaknesses, gaps in argumentation, logical flaws, style issues, and citation errors.
      Do not give soft or generic praise; focus on raising the draft to top-tier academic standards.
        """
    else:
        strict_instructions = """
    - CONSTRUCTIVE MODE: Act as a helpful and encouraging writing mentor.
      Highlight strengths as well as areas of improvement, and provide constructive guidance on how to fix issues.
        """

    rubric_instructions = ""
    if rubric.strip():
        rubric_instructions = f"""
    - CUSTOM EVALUATION RUBRIC: You MUST evaluate the draft specifically against these custom rubric criteria, and prioritize feedback based on:
      {rubric}
        """

    citation_instructions = "- CITATION STYLE REQUIREMENT: "
    if citation_style == "auto":
        citation_instructions += "Auto-detect the citation style used in the draft, evaluate its consistency, and note if multiple styles are mixed."
    else:
        citation_instructions += f"Evaluate all citations strictly according to the {citation_style.upper()} style guide. Identify any formatting errors or deviations from this style."

    if rubric.strip():
        # === RUBRIC MODE: evaluate ONLY against the custom rubric criteria ===
        prompt = f"""
    You are an academic writing evaluator.

    A CUSTOM RUBRIC has been provided. You MUST evaluate the student's draft EXCLUSIVELY against the rubric criteria listed below.
    DO NOT output the standard sections (Structure, Citations, Originality, Suggestions).
    Instead, use each rubric criterion as a ### section heading and evaluate the draft against it.

    STRICT RULES:
    - DO NOT rewrite the text
    - DO NOT paraphrase the text
    - DO NOT generate improved versions
    - ONLY give feedback based on the rubric criteria provided
    - If the draft doesn't address a criterion at all, say so explicitly
    - DO NOT include a "thinking process", chain of thought, or introductory filler. Start your response IMMEDIATELY with the requested ### headings.

    EVALUATION SETTINGS:
    {strict_instructions}
    {citation_instructions}

    CUSTOM RUBRIC TO EVALUATE AGAINST:
    {rubric}

    FORMATTING REQUIREMENTS:
    - Create a ### heading for each rubric criterion (use the criterion name as the heading)
    - Under each heading, provide bullet points starting with `- ` evaluating the draft against that criterion
    - Be specific and reference the actual draft content
    - Do NOT output plain paragraphs; use bullet lists only

    FORMAT EXAMPLE (adapt headings to match the actual rubric criteria):

    ### [Criterion 1 Name]
    - [Provide specific feedback regarding Criterion 1]
    - [Another specific point...]

    ### [Criterion 2 Name]
    - [Provide specific feedback regarding Criterion 2]
    - [Another specific point...]

    ### Score
    Score: [Overall Number between 0 and 100]/100

    Student Draft:
    {user_input}
    """
    else:
        # === STANDARD MODE: evaluate across all 4 standard academic dimensions ===
        prompt = f"""
You are a strict academic writing evaluator.

Your primary goal is ACCURATE scoring.
Avoid score inflation and avoid clustering scores around the middle.
If there are any images provided (from diagrams, charts, figures, or screenshots in the draft), analyze them in relation to the text as well.

========================
CORE PRINCIPLE (ANTI-GRAVITY SCORING)
========================
DO NOT start from a base score.

Instead:
1. FIRST classify the essay quality
2. THEN assign a score strictly within that band

If unsure → choose the LOWER band

========================
QUALITY CLASSIFICATION (MANDATORY)
========================

EXCELLENT (85–95):
- Clear structure (intro, body, conclusion)
- Strong, well-developed arguments
- Specific, detailed reasoning
- Logical flow throughout

GOOD (70–84):
- Clear structure
- Some development of ideas
- Reasonable clarity
- Missing depth or strong support

AVERAGE (50–69):
- Basic or inconsistent structure
- Limited depth
- Generic or repetitive ideas
- Weak argument development

POOR (25–49):
- Weak or unclear structure
- Vague, shallow, or confusing content
- Minimal explanation

VERY SHORT (10–30):
- Too little content to evaluate properly
- Lacks development entirely

NONSENSICAL (0–15):
- Incoherent, random, or meaningless text
- Cannot be logically evaluated

========================
STRICT SCORING RULES
========================
- You MUST assign a score within the chosen band
- NEVER give 70 unless it is clearly GOOD
- NEVER give 75+ to average essays
- NEVER give 50+ to weak essays
- NEVER give 30+ to very short responses
- NEVER give 20+ to nonsense

- If the essay lacks depth → cap at 75
- If generic → cap at 65
- If unclear → cap at 50

========================
EDGE CASE DETECTION
========================
- If < 40 words → VERY SHORT
- If text is incoherent or random → NONSENSICAL
- If no citations → say: "No citations provided"

========================
FEEDBACK RULES
========================
- DO NOT rewrite the essay
- DO NOT paraphrase
- ONLY provide feedback
- DO NOT include a "thinking process", chain of thought, or introductory filler. Start your response IMMEDIATELY with the requested ### headings.

- Each bullet must be specific and unique
- Avoid generic phrases like:
  "improve clarity", "improve structure"

- Suggestions must be actionable

========================
EVALUATION SETTINGS
========================
{strict_instructions}
{citation_instructions}

========================
OUTPUT FORMAT (STRICT)
========================
You MUST follow this exact format, but replace the placeholders with your actual detailed evaluation and real scores:

### Structure
- [Provide a specific, actionable point regarding the draft's structure]
- [Provide another specific point...]

### Citations
- [Provide specific feedback on citations]
- [Another point...]

### Originality
- [Provide specific feedback on originality]
- [Another point...]

### Suggestions
- [Provide an actionable suggestion]
- [Another suggestion...]

### Score
Structure: [Number between 0 and 100]/100
Citations: [Number between 0 and 100]/100
Originality: [Number between 0 and 100]/100
Score: [Overall Number between 0 and 100]/100

========================
FINAL CHECK (MANDATORY)
========================
Before giving the score, verify:

- Does the score match the quality category?
- Is the score too close to 70 without justification?
- Is the score inflated?

If yes → LOWER the score.

========================
STYLE
========================
- Use clear academic tone
- Be concise but informative

========================
Student Draft:
{user_input}
"""

    content_list = [{"type": "text", "text": prompt}]
    for base64_image_url in images_payload[:3]:
        content_list.append({
            "type": "image_url",
            "image_url": {
                "url": base64_image_url
            }
        })

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{
            "role": "user",
            "content": content_list
        }],
        temperature=0.0
    )

    feedback = response.choices[0].message.content

    # Force strip any introductory chain-of-thought by finding the first heading
    if "### " in feedback:
        feedback = "### " + feedback.split("### ", 1)[1]

    # Remove rewritten draft if present
    if "updated draft" in feedback.lower():
        feedback = feedback.split("updated draft")[0]

    # Extract sub-scores (structure, citations, originality) before stripping score block
    structure_match = re.search(r"Structure:\s*[\*\_]*(\d+)", feedback)
    citations_match = re.search(r"Citations:\s*[\*\_]*(\d+)", feedback)
    originality_match = re.search(r"Originality:\s*[\*\_]*(\d+)", feedback)
    sub_scores = {
        "structure":   int(structure_match.group(1))   if structure_match   else None,
        "citations":   int(citations_match.group(1))   if citations_match   else None,
        "originality": int(originality_match.group(1)) if originality_match else None,
    }

    # Extract overall score
    score_match = re.search(r"Score:\s*[\*\_]*(\d+)", feedback)
    if score_match:
        score = int(score_match.group(1))
        # Strip the entire ### Score block (including sub-score lines) from displayed feedback
        if "### Score" in feedback:
            feedback = feedback.split("### Score")[0].strip()
        else:
            feedback = re.sub(r"\n*Score:\s*[\*\_]*\d+.*", "", feedback).strip()
    else:
        words = user_input.split()
        if len(words) > 0:
            unique_ratio = len(set(words)) / len(words)
            score = int(60 + (unique_ratio * 30) + min(10, len(words) / 100))
            score = max(50, min(100, score))
        else:
            score = 70

    return feedback, score, sub_scores

def get_local_feedback_and_score(user_input: str, citation_style: str = "auto", strict_mode: bool = False) -> tuple[str, int, dict]:
    """
    Local, text-only equivalent of get_feedback_and_score(), served via
    Ollama using the fine-tuned model. No rubric mode and no image support
    here — those stay on the Groq path. Uses the same regex parsing as
    the Groq version so the response shape is identical either way.
    """
    mode_str = "strict" if strict_mode else "constructive"
    instruction = (
        f"Evaluate this academic draft in {mode_str} mode. Citation style: "
        f"{citation_style}. Provide Structure, Citations, Originality, and "
        f"Suggestions sections with specific bullet points, followed by a "
        f"Score section with sub-scores and an overall score out of 100. "
        f"Do not rewrite or paraphrase the draft — only give feedback."
    )
    prompt = f"{instruction}\n\nStudent Draft:\n{user_input}"

    response = requests.post(
        OLLAMA_URL,
        json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
        timeout=90,
    )
    response.raise_for_status()
    feedback = response.json()["response"].strip()

    if "updated draft" in feedback.lower():
        feedback = feedback.split("updated draft")[0].strip()

    structure_match = re.search(r"Structure:\s*[\*\_]*(\d+)", feedback)
    citations_match = re.search(r"Citations:\s*[\*\_]*(\d+)", feedback)
    originality_match = re.search(r"Originality:\s*[\*\_]*(\d+)", feedback)
    sub_scores = {
        "structure":   int(structure_match.group(1))   if structure_match   else None,
        "citations":   int(citations_match.group(1))   if citations_match   else None,
        "originality": int(originality_match.group(1)) if originality_match else None,
    }

    score_match = re.search(r"Score:\s*[\*\_]*(\d+)", feedback)
    if score_match:
        score = int(score_match.group(1))
        if "### Score" in feedback:
            feedback = feedback.split("### Score")[0].strip()
        else:
            feedback = re.sub(r"\n*Score:\s*[\*\_]*\d+.*", "", feedback).strip()
    else:
        score = 60  # fallback if the local model didn't produce a parseable score block

    return feedback, score, sub_scores

@app.post("/api/parse-file")
async def parse_file(file: UploadFile = File(...)):
    try:
        content = await file.read()
        result = extract_text_and_images(content, file.filename)
        return result
    except ValueError as ve:
        return {"error": str(ve)}
    except Exception as e:
        return {"error": f"Failed to parse file: {str(e)}"}

@app.post("/api/feedback")
async def generate_feedback(request: DraftRequest):
    user_input = request.draft
    images_payload = request.images
    
    if not user_input.strip():
        return {"error": "Please enter some text."}

    # Local model is text-only: force Groq if there are images or a rubric,
    # regardless of what the UI toggle requested.
    use_local = (request.engine == "local") and not images_payload and not request.rubric.strip()

    try:
        if use_local:
            feedback, score, sub_scores = get_local_feedback_and_score(
                user_input,
                citation_style=request.citation_style,
                strict_mode=request.strict_mode,
            )
            return {"feedback": feedback, "score": score, "sub_scores": sub_scores, "engine": "local"}
        else:
            feedback, score, sub_scores = get_feedback_and_score(
                user_input,
                images_payload,
                citation_style=request.citation_style,
                strict_mode=request.strict_mode,
                rubric=request.rubric
            )
            return {"feedback": feedback, "score": score, "sub_scores": sub_scores, "engine": "groq"}
    except Exception as e:
        return {"error": f"API Error: {str(e)}"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)

