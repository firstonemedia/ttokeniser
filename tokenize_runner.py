#!/usr/bin/env python3
import os, json, glob
import pandas as pd
from cryptography.fernet import Fernet

DATA_DIR = "/data"
IN_DIR  = os.path.join(DATA_DIR, "in")
OUT_DIR = os.path.join(DATA_DIR, "out")
MAPPING_FILE = os.path.join(DATA_DIR, "mapping.json")
KEY_FILE = os.path.join(DATA_DIR, "mapping.key")

# columns to obfuscate (case-insensitive)
TARGETS = {"name","email","id","id / passport number","cellphone","cell phone","mobile"}

# set ENCRYPT_MAPPING=1 to encrypt mapping.json on disk
ENCRYPT_MAPPING = os.environ.get("ENCRYPT_MAPPING","0").lower() in {"1","true","yes"}

def canon(s: str) -> str:
    # normalize for stable tokens across files and minor variants
    return " ".join(str(s).strip().split()).lower()

def make_token(i: int) -> str:
    return f"TKN-{i:06d}"

def read_csv_any(path: str) -> pd.DataFrame:
    # tolerant CSV reader for mixed encodings
    for enc in ("utf-8", "utf-8-sig", "cp1252", "latin1"):
        try:
            return pd.read_csv(path, dtype=str, encoding=enc).fillna("")
        except UnicodeDecodeError:
            continue
    # last resort
    return pd.read_csv(path, dtype=str, encoding="latin1", engine="python", on_bad_lines="skip").fillna("")

def load_mapping() -> dict:
    if not os.path.exists(MAPPING_FILE):
        return {}
    if ENCRYPT_MAPPING:
        if not os.path.exists(KEY_FILE):
            raise SystemExit("ENCRYPT_MAPPING=1 but mapping.key not found")
        key = open(KEY_FILE,"rb").read()
        f = Fernet(key)
        return json.loads(f.decrypt(open(MAPPING_FILE,"rb").read()).decode())
    return json.load(open(MAPPING_FILE,"r",encoding="utf-8"))

def save_mapping(mapping: dict) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    if ENCRYPT_MAPPING:
        if not os.path.exists(KEY_FILE):
            open(KEY_FILE,"wb").write(Fernet.generate_key())
        key = open(KEY_FILE,"rb").read()
        f = Fernet(key)
        enc = f.encrypt(json.dumps(mapping, ensure_ascii=False).encode())
        open(MAPPING_FILE,"wb").write(enc)
        print(f"Mapping encrypted → {MAPPING_FILE}  Key → {KEY_FILE}")
    else:
        json.dump(mapping, open(MAPPING_FILE,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"Mapping written → {MAPPING_FILE}")

def next_counter(tokens) -> int:
    nums = []
    for v in tokens:
        if isinstance(v,str) and v.startswith("TKN-"):
            try:
                nums.append(int(v.split("-")[1]))
            except Exception:
                pass
    return (max(nums)+1) if nums else 1

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    files = sorted(glob.glob(os.path.join(IN_DIR, "*.csv")))
    if not files:
        print("Place CSVs in /data/in/*.csv")
        return

    mapping = load_mapping()                # exact original string -> token
    index = next_counter(set(mapping.values()))
    canon_to_token = {canon(k): v for k,v in mapping.items()}

    for path in files:
        df = read_csv_any(path)
        # find target columns
        cols = [c for c in df.columns if canon(c) in TARGETS]
        if cols:
            print(f"Tokenizing: {os.path.basename(path)} cols: {cols}")
        else:
            print(f"No target columns in: {os.path.basename(path)}")
        for col in cols:
            for i, val in df[col].items():
                if not val: 
                    continue
                ckey = canon(val)
                if ckey in canon_to_token:
                    df.at[i, col] = canon_to_token[ckey]
                else:
                    tok = make_token(index); index += 1
                    canon_to_token[ckey] = tok
                    # store reversibility against the exact original string
                    mapping[val] = tok
                    df.at[i, col] = tok
        out = os.path.join(OUT_DIR, os.path.basename(path))
        df.to_csv(out, index=False, encoding="utf-8")

    save_mapping(mapping)
    print("Done. Tokenized CSVs → /data/out")

if __name__ == "__main__":
    main()
