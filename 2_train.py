"""
Step 2: Fine-tune Phi-4-mini-instruct with QLoRA on the real feedback format
(Structure/Citations/Originality/Suggestions + banded scoring).
Tuned for 4GB VRAM (laptop RTX 3050).

Run: python 2_train.py
Input:  dataset.jsonl  (from step 1, hand-reviewed)
Output: lora_adapter/
"""

from unsloth import FastLanguageModel
from datasets import load_dataset
from trl import SFTTrainer
from transformers import TrainingArguments

# Outputs now include 4 sections + scoring -> longer than before, needs more room
MAX_SEQ_LENGTH = 1536
DATASET_PATH = "dataset.jsonl"
OUTPUT_DIR = "outputs"
ADAPTER_DIR = "lora_adapter"

model, tokenizer = FastLanguageModel.from_pretrained(
    model_name="unsloth/Phi-4-mini-instruct",
    max_seq_length=MAX_SEQ_LENGTH,
    load_in_4bit=True,
    dtype=None,
)

model = FastLanguageModel.get_peft_model(
    model,
    r=8,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
    lora_alpha=8,
    lora_dropout=0,
    bias="none",
    use_gradient_checkpointing="unsloth",  # critical on 4GB
    random_state=42,
)

# Instruction now carries mode settings (strict/constructive, citation style)
# — matches how your real app varies its prompt per-request.
PROMPT_TEMPLATE = """<|system|>
You are an academic writing evaluator. Follow the instruction exactly, including
the output format. Never rewrite or paraphrase the student's draft — only
evaluate it.
<|end|>
<|user|>
{instruction}

Student Draft:
{input}
<|end|>
<|assistant|>
{output}
<|end|>"""


def format_example(example):
    text = PROMPT_TEMPLATE.format(
        instruction=example["instruction"],
        input=example["input"],
        output=example["output"],
    )
    return {"text": text}


dataset = load_dataset("json", data_files=DATASET_PATH, split="train")
dataset = dataset.map(format_example)

print(f"Loaded {len(dataset)} training examples.")
if len(dataset) < 50:
    print("WARNING: small dataset for this task's complexity (4 sections + "
          "scoring). Consider generating more examples in step 1.")

trainer = SFTTrainer(
    model=model,
    train_dataset=dataset,
    tokenizer=tokenizer,
    dataset_text_field="text",
    max_seq_length=MAX_SEQ_LENGTH,
    args=TrainingArguments(
        per_device_train_batch_size=1,   # must be 1 on 4GB VRAM
        gradient_accumulation_steps=8,
        num_train_epochs=3,
        learning_rate=2e-4,
        fp16=True,
        logging_steps=5,
        optim="adamw_8bit",
        output_dir=OUTPUT_DIR,
        save_strategy="epoch",
    ),
)

trainer.train()

model.save_pretrained(ADAPTER_DIR)
tokenizer.save_pretrained(ADAPTER_DIR)
print(f"\nDone. LoRA adapter saved to {ADAPTER_DIR}/")
print("Next: run 3_export_gguf.py")
