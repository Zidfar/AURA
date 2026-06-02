FROM python:3.11.9-slim

# 1. Install dependencies sistem yang dibutuhkan oleh OpenCV dan PyTorch (Ditambahkan libgl1)
RUN apt-get update && apt-get install -y \
    build-essential \
    libglib2.0-0 \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

# 2. Buat user baru (Hugging Face mewajibkan user dengan UID 1000, bukan root)
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH

# 3. Tentukan working directory di dalam container
WORKDIR $HOME/app

# 4. Copy requirements dan install packages Python
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 5. Copy seluruh source code dan file bobot model ke dalam container
COPY --chown=user . .

# 6. Ekspos port 7860 (Port wajib untuk Hugging Face Spaces)
EXPOSE 7860

# 7. Jalankan Uvicorn dengan memaksa port ke 7860
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "7860"]