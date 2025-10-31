#!/usr/bin/env python3
# Fast exact-lookup restore across ONLY columns that contain tokens in each chunk.
# Input:  /data/processed/*.csv
# Output: /data/restored/*.csv
# Env:
#   ENCRYPT_MAPPING=1  # mapping.json is Fernet-encrypted (needs mapping.key)
#   CHUNK_SIZE=150000  # tune for RAM/throughput
#   ENGINE=pyarrow|c|python
#   DEBUG=1            # extra counters

import os, json, glob, sys
import pandas as pd
from typing import Dict

try:
    from cryptography.fernet import Fernet
except Exception:
    Fernet = None

DATA_DIR = "/data"
IN_DIR   = os.path.join(DATA_DIR, "processed")
OUT_DIR  = os.path.join(DATA_DIR, "restored")
MAP_PATH = os.path.join(DATA_DIR, "mapping.json")
KEY_PATH = os.path.join(DATA_DIR, "mapping.key")

ENCRYPT_MAPPING = os.environ.get("ENCRYPT_MAPPING","0").lower() in {"1","true","yes"}
DEBUG          = os.environ.get("DEBUG","0").lower() in {"1","true","yes"}
CHUNK_SIZE     = int(os.environ.get("CHUNK_SIZE","150000"))
ENGINE_PREF    = os.environ.get("ENGINE","").strip().lower()

TOKEN_RE = r"TKN-\d{6}"  # detection only; exact replacements use dict lookup

def choose_engine() -> str:
    if ENGINE_PREF in {"pyarrow","c","python"}:
        return ENGINE_PREF
    try:
        import pyarrow  # noqa
        return "pyarrow"
    except Exception:
        return "c"

def read_csv_iter(path: str):
    engine = choose_engine()
    opts = dict(dtype=str, engine=None if engine=="pyarrow" else engine, chunksize=CHUNK_SIZE)
    for enc in ("utf-8","utf-8-sig","cp1252","latin1"):
        try:
            return pd.read_csv(path, encoding=enc, **opts)
        except UnicodeDecodeError:
            continue
        except ValueError as e:
            if "chunksize" in str(e).lower():
                return pd.read_csv(path, encoding=enc, dtype=str, engine=None if engine=="pyarrow" else engine)
            raise
    return pd.read_csv(path, encoding="latin1", dtype=str, engine="python",
                       on_bad_lines="skip", chunksize=CHUNK_SIZE)

def load_mapping() -> Dict[str,str]:
    if not os.path.exists(MAP_PATH):
        sys.exit("mapping.json not found in /data")
    if ENCRYPT_MAPPING:
        if Fernet is None:
            sys.exit("cryptography required for ENCRYPT_MAPPING=1")
        if not os.path.exists(KEY_PATH):
            sys.exit("ENCRYPT_MAPPING=1 but mapping.key not found")
        key = open(KEY_PATH,"rb").read()
        f = Fernet(key)
        return json.loads(f.decrypt(open(MAP_PATH,"rb").read()).decode())
    return json.load(open(MAP_PATH,"r",encoding="utf-8"))

def restore_file(in_path: str, rev: Dict[str,str]):
    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, os.path.basename(in_path))

    reader = read_csv_iter(in_path)
    it = reader if isinstance(reader, pd.io.parsers.TextFileReader) else [reader]

    total = 0
    first = True
    engine = choose_engine()

    for chunk in it:
        if chunk is None or len(chunk) == 0:
            continue
        total += len(chunk)

        # ensure strings
        for c in chunk.columns:
            chunk[c] = chunk[c].astype("string")

        # detect which columns actually contain tokens in THIS chunk
        mask_cols = []
        for c in chunk.columns:
            # vectorized contains on a single regex; cheap
            if chunk[c].str.contains(TOKEN_RE, na=False, regex=True).any():
                mask_cols.append(c)

        if mask_cols:
            before = None
            if DEBUG:
                before = sum(chunk[c].str.contains(TOKEN_RE, na=False, regex=True).sum() for c in mask_cols)

            # exact match replacement using dict lookup on only those columns
            for c in mask_cols:
                s = chunk[c]
                chunk[c] = s.map(rev).fillna(s)

            if DEBUG:
                after = sum(chunk[c].str.contains(TOKEN_RE, na=False, regex=True).sum() for c in mask_cols)
                print(f"{os.path.basename(in_path)} [{engine}] rows {total} | cols {len(mask_cols)} | tokens {before}→{after}", flush=True)
        else:
            if DEBUG:
                print(f"{os.path.basename(in_path)} [{engine}] rows {total} | no tokens in chunk", flush=True)

        # append output
        chunk.to_csv(out_path, mode="w" if first else "a",
                     header=first, index=False, encoding="utf-8", lineterminator="\n")
        first = False

    print(f"{os.path.basename(in_path)}: done → {out_path}")

def main():
    files = sorted(glob.glob(os.path.join(IN_DIR, "*.csv")))
    if not files:
        print("Place processed CSVs in /data/processed/*.csv")
        return

    mapping = load_mapping()
    rev = {v: k for k, v in mapping.items()}  # token -> original

    print(f"Engine: {choose_engine()} | Chunk size: {CHUNK_SIZE} | Files: {len(files)}")
    for path in files:
        restore_file(path, rev)

    print("Done. Restored CSVs → /data/restored")

if __name__ == "__main__":
    main()
