"""
Step 3: Export fine-tuned model to GGUF for local serving via Ollama.

Run: python 3_export_gguf.py
Input:  lora_adapter/  (from step 2)
Output: gguf_model/  (contains the .gguf file + a Modelfile for Ollama)
"""

from unsloth import FastLanguageModel

ADAPTER_DIR = "lora_adapter"
GGUF_DIR = "gguf_model"

# ---- 1. Load the fine-tuned model (base + LoRA merged) ----
model, tokenizer = FastLanguageModel.from_pretrained(
    model_name=ADAPTER_DIR,
    max_seq_length=1024,
    load_in_4bit=True,
)

# ---- 2. Export to GGUF, quantized for fast local inference ----
model.save_pretrained_gguf(
    GGUF_DIR,
    tokenizer,
    quantization_method="q4_k_m",  # good balance of size/quality for 4GB systems
)

print(f"\nDone. GGUF model saved in {GGUF_DIR}/")
print("Next: create the Ollama Modelfile and run:")
print(f"  ollama create writing-feedback -f Modelfile")
