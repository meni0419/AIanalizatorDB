# python
from datasets import load_dataset, ClassLabel, DatasetDict
from transformers import AutoTokenizer, AutoModelForSequenceClassification, DataCollatorWithPadding, TrainingArguments, Trainer
import evaluate
import numpy as np
import pandas as pd
from pathlib import Path
import argparse

def load_local_csv(train_path: str, test_path: str):
    ds = DatasetDict({
        "train": load_dataset("csv", data_files=train_path)["train"],
        "test": load_dataset("csv", data_files=test_path)["train"]
    })
    # создаем метки как ClassLabel
    labels = sorted(list(set(ds["train"]["label"])))
    label2id = {l: i for i, l in enumerate(labels)}
    id2label = {i: l for l, i in label2id.items()}

    def map_labels(example):
        example["label"] = label2id[example["label"]]
        return example

    ds = ds.map(map_labels)
    ds = ds.cast_column("label", ClassLabel(num_classes=len(labels), names=labels))
    return ds, label2id, id2label

def main(model_name: str, train_csv: str, test_csv: str, out_dir: str, epochs: int = 3, lr: float = 2e-5, batch_size: int = 16, seed: int = 42):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    ds, label2id, id2label = load_local_csv(train_csv, test_csv)
    tokenizer = AutoTokenizer.from_pretrained(model_name, use_fast=True)

    def tokenize_fn(batch):
        return tokenizer(batch["text"], truncation=True)

    tokenized = ds.map(tokenize_fn, batched=True, remove_columns=["text"])
    collator = DataCollatorWithPadding(tokenizer=tokenizer)

    num_labels = len(label2id)
    model = AutoModelForSequenceClassification.from_pretrained(
        model_name, num_labels=num_labels, id2label=id2label, label2id=label2id
    )

    metric_acc = evaluate.load("accuracy")
    metric_f1 = evaluate.load("f1")

    def compute_metrics(eval_pred):
        logits, labels = eval_pred
        preds = np.argmax(logits, axis=-1)
        acc = metric_acc.compute(predictions=preds, references=labels)["accuracy"]
        f1 = metric_f1.compute(predictions=preds, references=labels, average="weighted")["f1"]
        return {"accuracy": acc, "f1_weighted": f1}

    args = TrainingArguments(
        output_dir=str(out),
        learning_rate=lr,
        per_device_train_batch_size=batch_size,
        per_device_eval_batch_size=batch_size,
        num_train_epochs=epochs,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1_weighted",
        seed=seed,
        report_to=[],
        logging_steps=20
    )

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=tokenized["train"],
        eval_dataset=tokenized["test"],
        tokenizer=tokenizer,
        data_collator=collator,
        compute_metrics=compute_metrics
    )

    trainer.train()
    eval_res = trainer.evaluate()
    print("Eval:", eval_res)

    trainer.save_model(str(out / "best"))
    (out / "label2id.json").write_text(pd.Series(label2id).to_json(), encoding="utf-8")
    print(f"Saved model to {out/'best'}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model_name", type=str, default="distilbert-base-uncased")
    parser.add_argument("--train_csv", type=str, default="data/processed/train.csv")
    parser.add_argument("--test_csv", type=str, default="data/processed/test.csv")
    parser.add_argument("--out_dir", type=str, default="models/run-001")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    main(**vars(args))