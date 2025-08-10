# python
import pandas as pd
import re
from sklearn.model_selection import train_test_split
from pathlib import Path
import argparse

def basic_clean(text: str) -> str:
    if not isinstance(text, str):
        return ""
    t = text.strip()
    t = re.sub(r"\s+", " ", t)           # нормализуем пробелы
    t = re.sub(r"[^\S\r\n]+", " ", t)
    return t

def main(input_csv: str, out_dir: str, test_size: float = 0.2, seed: int = 42):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(input_csv)  # ожидается колонки: text,label
    assert {"text", "label"}.issubset(df.columns), "Нужны колонки text,label"

    # очистка
    df["text"] = df["text"].apply(basic_clean)

    # удаляем пустые и дубликаты
    df = df[df["text"].str.len() > 0]
    df = df.drop_duplicates(subset=["text"])

    # сплит (страт. по метке)
    train_df, test_df = train_test_split(
        df, test_size=test_size, random_state=seed, stratify=df["label"]
    )

    train_df.to_csv(out / "train.csv", index=False)
    test_df.to_csv(out / "test.csv", index=False)
    print(f"Saved: {out/'train.csv'} ({len(train_df)}), {out/'test.csv'} ({len(test_df)})")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input_csv", type=str, default="data/raw/dataset.csv")
    parser.add_argument("--out_dir", type=str, default="data/processed")
    parser.add_argument("--test_size", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    main(**vars(args))