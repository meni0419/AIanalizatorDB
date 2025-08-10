# python
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
import json
from pathlib import Path
import argparse

def softmax(x):
    e_x = torch.exp(x - torch.max(x))
    return e_x / torch.sum(e_x, dim=-1, keepdim=True)

def main(model_dir: str, text: str):
    model = AutoModelForSequenceClassification.from_pretrained(model_dir)
    tokenizer = AutoTokenizer.from_pretrained(model_dir)

    inputs = tokenizer(text, return_tensors="pt", truncation=True)
    with torch.no_grad():
        logits = model(**inputs).logits
        probs = softmax(logits).squeeze(0).tolist()

    id2label = model.config.id2label
    pred_id = int(torch.argmax(logits, dim=-1).item())
    pred_label = id2label[pred_id]
    print(f"Text: {text}\nPred: {pred_label}\nProbs: {dict((id2label[i], round(p,3)) for i,p in enumerate(probs))}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model_dir", type=str, default="models/run-001/best")
    parser.add_argument("--text", type=str, default="Your sample text here")
    args = parser.parse_args()
    main(**vars(args))