import streamlit as st
from groq import Groq
import re
import os

# Initialize Groq client
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

st.set_page_config(page_title="Writing Feedback Assistant")

st.title("📄 Academic Writing Feedback Assistant")

st.write("Paste your draft below and get feedback.")

# Input box
user_input = st.text_area("Enter your draft here:", height=300)

# Character + word counter
words = len(user_input.split())
chars = len(user_input)
st.caption(f"📝 {words} words · {chars} characters")

# Evaluation Settings Expander
with st.expander("⚙️ Evaluation Settings"):
    col1, col2 = st.columns(2)
    with col1:
        citation_style = st.selectbox(
            "Citation Style",
            ["Auto-Detect", "APA 7th", "MLA 9th", "Chicago", "IEEE", "Harvard"],
            index=0
        )
    with col2:
        strict_mode = st.toggle("Strict Mode", value=False)
    rubric = st.text_area(
        "Custom Rubric (optional)",
        placeholder="Paste your grading rubric here, e.g. 'Thesis clarity: 20%, Evidence quality: 30%...'",
        height=100
    )

if st.button("Generate Feedback"):
    if user_input.strip() == "":
        st.warning("Please enter some text.")
    else:
        st.subheader("Feedback:")

        # Construct specific settings prompts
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
        if citation_style == "Auto-Detect":
            citation_instructions += "Auto-detect the citation style used in the draft, evaluate its consistency, and note if multiple styles are mixed."
        else:
            citation_instructions += f"Evaluate all citations strictly according to the {citation_style.upper()} style guide. Identify any formatting errors or deviations from this style."

        prompt = f"""
        You are an academic writing evaluator.

        Analyze the student's draft and provide feedback ONLY.

        STRICT RULES:
        - DO NOT rewrite the text
        - DO NOT paraphrase the text
        - DO NOT generate improved versions
        - ONLY give feedback
        

        EDGE CASE RULES:
        - If the text is very short, state that it lacks depth and cannot be fully evaluated
        - If no citations are present, explicitly say: “No citations provided”
        - If the text is nonsensical or incoherent, explain that it cannot be meaningfully evaluated
        - If arguments are weak or vague, clearly explain why

        EVALUATION SETTINGS:
        {strict_instructions}
        {citation_instructions}
        {rubric_instructions}

        FORMATTING REQUIREMENTS:
        - You MUST format the feedback for each section strictly as a bulleted list starting with `- `.
        - Do not output plain text paragraphs for the section content. Use list items only.

        FORMAT:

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
        Score: <number>/100

        STYLE:
        - Be specific and avoid vague statements
        - Keep feedback clear and constructive

        Student Draft:
        {user_input}
        """

        with st.spinner("Analyzing draft and generating feedback..."):
            response = client.chat.completions.create(
                model="meta-llama/llama-4-scout-17b-16e-instruct",
                messages=[{"role": "user", "content": prompt}],
            )

        feedback = response.choices[0].message.content

        # Remove rewritten draft if present
        if "updated draft" in feedback.lower():
            feedback = feedback.split("updated draft")[0]
            
        # Parse the dynamic AI score
        score_match = re.search(r"Score:\s*(\d+)", feedback)
        if score_match:
            score = int(score_match.group(1))
            # Clean the score formatting out of the markdown feedback so it doesn't print twice
            feedback = re.sub(r"### Score\s*\n*Score:\s*\d+(/100)?", "", feedback).strip()
            feedback = re.sub(r"\n*Score:\s*\d+(/100)?", "", feedback).strip()
        else:
            score = 70  # Fallback score

        st.subheader("📊 Overall Score")

        if score >= 80:
            st.success(f"{score}/100 — Excellent")
        elif score >= 60:
            st.warning(f"{score}/100 — Good")
        else:
            st.error(f"{score}/100 — Needs Improvement")

        st.progress(score / 100)
        
        st.markdown(feedback)