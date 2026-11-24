"""
Step 1: Generate training dataset that matches YOUR actual app's output format
(Structure/Citations/Originality/Suggestions + banded scoring).

Strategy: use Groq (llama-3.3-70b) as a "teacher" — same idea as your existing
server.py, just repurposed to generate training examples instead of live
feedback. We deliberately generate paragraphs across ALL quality bands so the
small model learns to actually discriminate quality, not just say nice things.

Run this locally where GROQ_API_KEY is set (do NOT hardcode it — see note below).
Output: dataset.jsonl
"""

import json
import os
import time
from groq import Groq
from dotenv import load_dotenv
load_dotenv()

# SECURITY: never hardcode the key. Set it via:
#   PowerShell: $env:GROQ_API_KEY="your_key"
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

TOPICS = [
    "climate change and renewable energy",
    "the impact of social media on mental health",
    "artificial intelligence in education",
    "the French Revolution",
    "photosynthesis and plant biology",
    "globalization and local economies",
    "the causes of World War I",
    "cybersecurity and data privacy",
    "urbanization and city planning",
    "the ethics of genetic engineering",
]

# Deliberately span the SAME quality bands your scoring rubric uses,
# so the fine-tuned model learns real discrimination, not just "be nice."
QUALITY_BANDS = [
    ("EXCELLENT", "a well-structured, well-argued paragraph with strong evidence "
                   "and proper citations (85-95 quality)"),
    ("GOOD", "a reasonably clear paragraph with some development but missing "
             "depth or strong support (70-84 quality)"),
    ("AVERAGE", "a paragraph with basic/inconsistent structure, generic or "
                "repetitive ideas, weak argument development (50-69 quality)"),
    ("POOR", "a paragraph with weak/unclear structure, vague or confusing "
             "content, minimal explanation (25-49 quality)"),
    ("VERY_SHORT", "an underdeveloped paragraph under 40 words that lacks "
                    "real content (10-30 quality)"),
]

CITATION_ISSUES = [
    "no citations at all",
    "citations present but inconsistent style (mixing APA and MLA)",
    "a direct quote with no citation",
    "proper, consistent citations throughout",
]

GEN_SYSTEM_PROMPT = """You are generating training data for a writing feedback tool.
Given a topic, a target quality band, and a citation condition, write a realistic
student-written academic paragraph (100-200 words) that matches those exact
characteristics. Sound like a real undergraduate, not a professional writer.
Return ONLY the paragraph text, no preamble, no labels."""


# ---- This mirrors the STANDARD MODE prompt from your server.py ----
def build_teacher_prompt(user_input: str, strict_mode: bool, citation_style: str) -> str:
    strict_instructions = (
        """- STRICT EVALUATION MODE: Act as an extremely rigorous, critical, and
demanding academic reviewer. Provide highly detailed criticism of structural
weaknesses, gaps in argumentation, logical flaws, style issues, and citation
errors. Do not give soft or generic praise."""
        if strict_mode else
        """- CONSTRUCTIVE MODE: Act as a helpful and encouraging writing mentor.
Highlight strengths as well as areas of improvement, and provide constructive
guidance on how to fix issues."""
    )

    if citation_style == "auto":
        citation_instructions = ("- CITATION STYLE REQUIREMENT: Auto-detect the "
            "citation style used in the draft, evaluate its consistency, and "
            "note if multiple styles are mixed.")
    else:
        citation_instructions = (f"- CITATION STYLE REQUIREMENT: Evaluate all "
            f"citations strictly according to the {citation_style.upper()} "
            f"style guide. Identify any formatting errors or deviations.")

    return f"""
You are a strict academic writing evaluator.

Your primary goal is ACCURATE scoring. Avoid score inflation and avoid
clustering scores around the middle.

========================
CORE PRINCIPLE (ANTI-GRAVITY SCORING)
========================
DO NOT start from a base score.
1. FIRST classify the essay quality
2. THEN assign a score strictly within that band
If unsure -> choose the LOWER band

========================
QUALITY CLASSIFICATION (MANDATORY)
========================
EXCELLENT (85-95): Clear structure, strong arguments, specific reasoning, logical flow.
GOOD (70-84): Clear structure, some development, reasonable clarity, missing depth.
AVERAGE (50-69): Basic/inconsistent structure, limited depth, generic ideas.
POOR (25-49): Weak/unclear structure, vague/confusing content, minimal explanation.
VERY SHORT (10-30): Too little content to evaluate properly.
NONSENSICAL (0-15): Incoherent, random, or meaningless text.

========================
STRICT SCORING RULES
========================
- Assign a score within the chosen band
- NEVER give 70 unless clearly GOOD
- NEVER give 75+ to average essays
- NEVER give 50+ to weak essays
- NEVER give 30+ to very short responses
- If lacking depth -> cap at 75; if generic -> cap at 65; if unclear -> cap at 50

========================
FEEDBACK RULES
========================
- DO NOT rewrite the essay
- DO NOT paraphrase
- ONLY provide feedback
- Each bullet must be specific and unique — avoid "improve clarity" style filler
- Suggestions must be actionable

========================
EVALUATION SETTINGS
========================
{strict_instructions}
{citation_instructions}

========================
OUTPUT FORMAT (STRICT)
========================
### Structure
- point
- point

### Citations
- point
- point

### Originality
- point
- point

### Suggestions
- point
- point

### Score
Structure: <number>/100
Citations: <number>/100
Originality: <number>/100
Score: <number>/100

Student Draft:
{user_input}
"""


def generate_paragraph(topic: str, band_label: str, band_desc: str, citation_issue: str) -> str:
    user_msg = (f"Topic: {topic}\nTarget quality: {band_desc}\n"
                f"Citation condition: {citation_issue}")
    resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": GEN_SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        temperature=0.9,
    )
    return resp.choices[0].message.content.strip()


def generate_teacher_feedback(paragraph: str, strict_mode: bool, citation_style: str) -> str:
    prompt = build_teacher_prompt(paragraph, strict_mode, citation_style)
    resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
    )
    feedback = resp.choices[0].message.content.strip()
    if "updated draft" in feedback.lower():
        feedback = feedback.split("updated draft")[0].strip()
    return feedback


def build_instruction(strict_mode: bool, citation_style: str) -> str:
    """This becomes the instruction the small model conditions on."""
    mode_str = "strict" if strict_mode else "constructive"
    return (f"Evaluate this academic draft in {mode_str} mode. Citation style: "
            f"{citation_style}. Provide Structure, Citations, Originality, and "
            f"Suggestions sections with specific bullet points, followed by a "
            f"Score section with sub-scores and an overall score out of 100. "
            f"Do not rewrite or paraphrase the draft — only give feedback.")


def main(examples_per_band: int = 3, out_path: str = "dataset.jsonl"):
    examples = []
    citation_styles = ["auto", "apa", "mla"]
    total = len(TOPICS) * len(QUALITY_BANDS) * examples_per_band
    count = 0

    for topic in TOPICS:
        for band_label, band_desc in QUALITY_BANDS:
            for i in range(examples_per_band):
                count += 1
                citation_issue = CITATION_ISSUES[i % len(CITATION_ISSUES)]
                strict_mode = (i % 2 == 0)
                citation_style = citation_styles[i % len(citation_styles)]

                print(f"[{count}/{total}] {topic[:25]:25s} | {band_label:12s} | strict={strict_mode}")
                try:
                    paragraph = generate_paragraph(topic, band_label, band_desc, citation_issue)
                    time.sleep(0.4)
                    feedback = generate_teacher_feedback(paragraph, strict_mode, citation_style)
                    time.sleep(0.4)

                    examples.append({
                        "instruction": build_instruction(strict_mode, citation_style),
                        "input": paragraph,
                        "output": feedback,
                    })
                except Exception as e:
                    print(f"  !! skipped: {e}")
                    continue

    with open(out_path, "w", encoding="utf-8") as f:
        for ex in examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    print(f"\nDone. Wrote {len(examples)} examples to {out_path}")
    print("Review a sample before training — check that scores actually match")
    print("quality bands (no score inflation) and that no output rewrites the draft.")


if __name__ == "__main__":
    # ~150 examples to start. Bump examples_per_band to 5-6 for ~250-300.
    main(examples_per_band=1)
