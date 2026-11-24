# Writing Feedback Assistant (PS155)

Everything is now in ONE folder — your original app + the local fine-tuning
pipeline, already wired together. No merging needed.

## Files
- `index.html`, `app.js`, `style.css` — your frontend (now with a Model
  toggle: Groq / Local)
- `server.py` — your backend, patched: env-based API key, local model
  support, engine routing
- `app.py` — old Streamlit prototype (not used by the main app, key fixed too)
- `.env.example` — copy to `.env` and add your Groq key
- `requirements.txt` — all Python deps in one place
- `1_generate_dataset.py` → `2_train.py` → `3_export_gguf.py` — the
  fine-tuning pipeline, run in order
- `Modelfile` — Ollama config for serving the fine-tuned model

## Setup (run once)

```powershell
cd writing-feedback-assistant
python -m venv venv
venv\Scripts\activate

pip install torch --index-url https://download.pytorch.org/whl/cu121
pip install -r requirements.txt
```

**Get a new Groq key** (the old one was exposed — revoke it at
console.groq.com first):
```powershell
copy .env.example .env
```
Open `.env` and paste your new key in.

## Run your app right now (Groq only, works immediately)
```powershell
python server.py
```
Open http://127.0.0.1:8000 — this works exactly as before, no fine-tuning
needed. The new "Model" dropdown will show "Local" but it'll error until
you complete the steps below — stick to "Groq (cloud)" until then.

## Add the local fine-tuned model (do this when ready)

**1. Generate training data:**
```powershell
python 1_generate_dataset.py
```
Start small (`examples_per_band=1` in the file, ~50 examples) to confirm
it works, then increase to 3-5 for a real run. **Review `dataset.jsonl`
by hand** — check scores aren't inflated and nothing rewrites the draft.

**2. Fine-tune:**
```powershell
python 2_train.py
```
This is the step most likely to hit VRAM limits on your 4GB 3050. If it
OOMs: close other apps, or move this step to Google Colab's free T4 GPU
(ask me for the notebook version) and download the resulting
`lora_adapter/` folder back to this project.

**3. Export for local serving:**
```powershell
python 3_export_gguf.py
```

**4. Install Ollama** (https://ollama.com, one-time), then:
```powershell
ollama create writing-feedback -f Modelfile
```

**5. Run your app** — same command as before:
```powershell
python server.py
```
Now the "Local (fine-tuned)" option in the dropdown actually works.

## How the toggle works
- **Groq**: full features — scoring, rubric mode, image analysis, everything.
- **Local**: text-only, standard sections + scoring. If you pick Local but
  submit an image or a custom rubric, `server.py` automatically falls back
  to Groq for that request — the demo never breaks, it just silently uses
  the right engine for the job. The response includes `"engine"` so you
  can show which one actually answered, if you want that visible in the UI.

## For your report
"Local fine-tuned Phi-4-mini-instruct handles standard text evaluation;
Groq's larger vision model remains available for image-based drafts and
custom rubrics" is a legitimate hybrid architecture — present it as a
design decision, not a limitation.
