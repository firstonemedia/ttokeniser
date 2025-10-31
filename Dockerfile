FROM python:3.11-bookworm

WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY tokenize_runner.py /app/tokenize_runner.py
COPY restore_runner.py  /app/restore_runner.py

WORKDIR /data
