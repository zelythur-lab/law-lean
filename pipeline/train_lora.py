#!/usr/bin/env python3
"""LoRA 微調自己的抽取模型（Colab T4）。

基底 Qwen2.5-3B-Instruct（開源權重），4bit 量化 + LoRA，
訓練完合併權重就是自己的模型 law-lean-extract-3b：
格式內建、推論快、不用每次塞長 prompt 和範例。

Colab 先裝：
  !pip install -q peft trl accelerate bitsandbytes datasets
用法：
  !python3 make_dataset.py --drafts drafts.jsonl --out train.jsonl
  !python3 train_lora.py --data train.jsonl --out law-lean-extract-3b
"""
import argparse
import json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train.jsonl")
    ap.add_argument("--base", default="Qwen/Qwen2.5-3B-Instruct")
    ap.add_argument("--out", default="law-lean-extract-3b")
    ap.add_argument("--epochs", type=float, default=3.0)
    ap.add_argument("--lr", type=float, default=2e-4)
    args = ap.parse_args()

    import torch
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)
    from trl import SFTConfig, SFTTrainer

    rows = [json.loads(l) for l in open(args.data, encoding="utf-8")]
    print(f"訓練資料 {len(rows)} 筆，基底 {args.base}")
    if len(rows) < 200:
        print("警告：資料太少，這次只是驗證訓練管線跑得通，"
              "模型品質不會有意義。")

    tok = AutoTokenizer.from_pretrained(args.base)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    def to_text(r):
        return {"text": tok.apply_chat_template(
            r["messages"], tokenize=False)}

    ds = Dataset.from_list([to_text(r) for r in rows])

    model = AutoModelForCausalLM.from_pretrained(
        args.base, dtype=torch.float16, device_map="auto",
        quantization_config=BitsAndBytesConfig(load_in_4bit=True))
    model.config.use_cache = False

    trainer = SFTTrainer(
        model=model,
        train_dataset=ds,
        peft_config=LoraConfig(
            r=16, lora_alpha=32, lora_dropout=0.05,
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                            "gate_proj", "up_proj", "down_proj"],
            task_type="CAUSAL_LM"),
        args=SFTConfig(
            output_dir=args.out + "-ckpt",
            num_train_epochs=args.epochs,
            per_device_train_batch_size=4,
            gradient_accumulation_steps=4,
            learning_rate=args.lr,
            logging_steps=10,
            save_strategy="no",
            fp16=True,
            report_to=[],
            dataset_text_field="text",
            max_length=1024,
        ),
    )
    trainer.train()

    # 合併 LoRA 進基底，存成完整模型（自己的權重檔）
    merged = trainer.model.merge_and_unload()
    merged.save_pretrained(args.out)
    tok.save_pretrained(args.out)
    print(f"完成：{args.out}（合併後完整模型）")
    print("推論：extract.py --backend hf --model " + args.out)


if __name__ == "__main__":
    main()
