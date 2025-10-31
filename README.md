# 🧩 Tokenizer

> **Privacy-safe CSV Obfuscation & Restoration Toolkit**

[![Docker](https://img.shields.io/badge/Docker-ready-blue?logo=docker)](https://www.docker.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-green?logo=python)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-stable-success)]()

---

### 🧠 What is this?

**Tokenizer** is a lightweight, Docker-based utility for anonymizing and restoring sensitive data in CSV files.

It replaces personal identifiers (like `Name`, `Email`, `ID`, and `Cellphone`) with deterministic tokens (`TKN-000001`, etc.), safely uploads the obfuscated data for AI processing, and later restores the original values using a local mapping file.

✅ 100% offline
✅ Reversible
✅ Handles millions of rows
✅ Works across multiple CSVs

---

## 📦 Features

* 🔐 **Reversible tokenization** — deterministic tokens, locally stored mapping
* ⚡ **Fast & memory-efficient** — chunked I/O, optimized for large datasets
* 📁 **Multi-file aware** — same token for same person across multiple CSVs
* 🔒 **Optional encryption** — secure your mapping with Fernet (AES-128)
* 🧾 **Clear progress logs** — see exactly what’s being processed
* 🐳 **Runs entirely in Docker** — no Python setup needed

---

## 📁 Folder Structure

```
Tokeniser/
├─ docker-compose.yml
├─ Dockerfile
├─ requirements.txt
├─ tokenize_runner.py     ← obfuscates all CSVs in data/in/
├─ restore_runner.py      ← restores CSVs in data/processed/
└─ data/
   ├─ in/                 ← original CSV files
   ├─ out/                ← tokenized copies
   ├─ processed/          ← AI-processed tokenized CSVs
   ├─ restored/           ← final restored files
   ├─ mapping.json        ← token→original map (keep secret!)
   └─ mapping.key         ← encryption key (if enabled)
```

---

## 🚀 Quick Start

### 1️⃣ Clone or download

```bash
git clone https://github.com/firstonemedia/ttokeniser/ttokenizer.git
cd tokenizer
```

### 2️⃣ Build the Docker image

```bash
docker compose build --no-cache
```

### 3️⃣ Prepare folders

```bash
mkdir -p data/in data/out data/processed data/restored
```

### 4️⃣ Add your CSVs

Export your Excel sheets as `.csv` and drop them into:

```
data/in/
```

### 5️⃣ Tokenize (obfuscate)

```bash
docker compose run --rm tokenizer python3 /app/tokenize_runner.py
```

✅ Output:

```
data/out/           ← tokenized files ready for upload
data/mapping.json   ← your local reversible mapping
```

> ⚠️ **Never upload `mapping.json` or `mapping.key`** — keep them offline and secure.

### 6️⃣ Upload to your AI or cloud system

Use the tokenized files (`data/out/`).
When the AI finishes, download results into:

```
data/processed/
```

### 7️⃣ Restore (de-tokenize)

```bash
docker compose run --rm tokenizer python3 /app/restore_runner.py
```

✅ Output:

```
data/restored/      ← fully restored, human-readable data
```

---

## ⚙️ Configuration Options

| Environment Variable | Default  | Description                                             |
| -------------------- | -------- | ------------------------------------------------------- |
| `ENCRYPT_MAPPING`    | `0`      | Encrypt mapping.json with Fernet (creates mapping.key). |
| `CHUNK_SIZE`         | `150000` | Number of rows processed per chunk.                     |
| `ENGINE`             | auto     | CSV parser: `pyarrow`, `c`, or `python`.                |
| `DEBUG`              | `0`      | Print token counts per chunk.                           |
| `EMBEDDED`           | `0`      | Replace tokens inside larger text (slower).             |

Example:

```bash
docker compose run --rm -e ENCRYPT_MAPPING=1 -e CHUNK_SIZE=200000 tokenizer python3 /app/restore_runner.py
```

---

## 🔄 Typical Workflow

```text
Excel/CSV
   │
   ▼
data/in/
   │
   ├─► tokenize_runner.py  →  data/out/
   │
   ├─► (Upload to AI / external processing)
   │
   └─► AI output → data/processed/
         │
         ▼
     restore_runner.py  →  data/restored/
```

---

## 🧰 Technical Details

* Tokens follow the format `TKN-000001`, incrementing deterministically.
* Mapping file: JSON object `{original_value: token}`.
* Reversible restoration: mapping inverted automatically.
* Compatible encodings: UTF-8, CP1252, Latin-1.
* Safe for 2 M+ rows per file (chunked read/write).
* Multi-file consistency: same mapping across all CSVs.

---

## 🛡️ Security Notes

* 🔒 All operations run **locally in Docker** — no external data transfer.
* ⚠️ Keep `mapping.json` and `mapping.key` private. They are the only link between tokenized and original data.
* 💾 You can safely share or upload tokenized CSVs (`data/out/`) anywhere.

---

## 🧑‍💻 Example Log Output

```
Engine: pyarrow | Chunk size: 150000 | Files: 10
2012.csv [pyarrow] rows 150000 | cols 3 | tokens 145000→0
2012.csv: done → /data/restored/2012.csv
Done. Restored CSVs → /data/restored
```

---

## 🪪 License

**MIT License** — free for personal or commercial use.
Attribution appreciated:
👉 [github.com/firstonemedia/ttokeniser/](https://github.com/firstonemedia/ttokeniser/)

---

### 💡 Contributing

Pull requests are welcome!
If you’ve improved speed, added UI wrappers, or built integrations (Vault, n8n, or Make), feel free to submit a PR.

---

### ❤️ Credits

Built by humans who want to use AI responsibly —
protecting privacy *without blocking innovation*.
