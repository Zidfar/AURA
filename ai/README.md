# AURA (Automated Road Assessment)
## REST API Documentation v3.4

AURA (Automated Road Assessment) merupakan sistem analisis kondisi jalan berbasis Artificial Intelligence yang mengintegrasikan:

- YOLO Object Detection
- Computer Vision Depth Estimation
- ResNet CNN Classification
- OpenStreetMap Overpass API

Sistem digunakan untuk mendeteksi dan mengklasifikasikan kerusakan jalan serta memberikan rekomendasi penanganan berdasarkan kondisi visual dan konteks geografis.

---

# 1. Deployment Lokal

## Persiapan Environment

Masuk ke direktori utama aplikasi:

```bash
cd App
```

Buat Virtual Environment:

```bash
python -m venv venv
```

Aktifkan Virtual Environment:

### Windows PowerShell

```powershell
.\venv\Scripts\activate
```

### Windows CMD

```cmd
.\venv\Scripts\activate.bat
```

Install seluruh dependency:

```bash
pip install -r requirements.txt --upgrade --force-reinstall
```

---

# 2. Menjalankan Server

Pastikan Virtual Environment sudah aktif, kemudian jalankan:

```bash
python .\main.py
```

Server akan:

- Memuat model AI ke memori
- Melakukan patching PyTorch otomatis
- Mengaktifkan akselerasi CUDA apabila GPU tersedia
- Menjalankan layanan REST API

Default URL:

```text
http://127.0.0.1:8000
```
Atau bisa akses di : 
```text
https://dennis1645-aura-ai.hf.space
```

---

# 3. REST API Endpoint

## A. Health Check

Digunakan untuk memastikan server aktif dan perangkat keras siap digunakan.

### Endpoint

```http
GET /api/v1/health
```

### URL

```text
http://127.0.0.1:8000/api/v1/health
```

Atau bisa akses di : 
```text
https://dennis1645-aura-ai.hf.space/api/v1/health
```

### Response

```json
{
  "status_server": "Aktif dan Siap Menerima Request",
  "tanggal_waktu": "2026-05-28 12:21:00",
  "device_info": {
    "sistem_operasi": "Windows",
    "cpu_model": "AMD Ryzen 5 5600H (12 Cores)",
    "gpu_model": "NVIDIA GeForce RTX 3050 6GB Laptop GPU",
    "akselerasi_gpu_aktif": true
  }
}
```

---

## B. Location Check

Melakukan analisis lingkungan sekitar berdasarkan koordinat GPS.

Radius pencarian:

```text
300 Meter
```

### Endpoint

```http
GET /api/v1/check-location
```

### URL

```text
http://127.0.0.1:8000/api/v1/check-location?lat=-6.7321&lon=108.5524
```
Atau bisa akses di : 
```text
https://dennis1645-aura-ai.hf.space/api/v1/check-location?lat=-6.7321&lon=108.5524
```

### Parameter

| Parameter | Tipe | Keterangan |
|------------|------|------------|
| lat | Float | Latitude |
| lon | Float | Longitude |

### Response

```json
{
  "status": "success",
  "koordinat_target": {
    "latitude": -6.7321,
    "longitude": 108.5524
  },
  "radius_pencarian": "300 meter",
  "analisis_konteks_osm": "Area Kritis (Dekat Fasilitas Medis/Pendidikan/Transportasi)",
  "kategori_lokasi": "Kritis",
  "fasilitas_terdeteksi": [
    "Klinik Farmatama (clinic)",
    "RSUD Gunung Jati Cirebon (hospital)",
    "SD Islam Al Azhar 3 Cirebon (school)"
  ]
}
```

---

## C. Unified Inference Assessment

Endpoint utama untuk melakukan:

- Deteksi lubang jalan
- Analisis tingkat kerusakan
- Estimasi kedalaman
- Penentuan prioritas penanganan
- Analisis lokasi berbasis OpenStreetMap

### Endpoint

```http
POST /api/v1/analyze
```

### Content Type

```http
multipart/form-data
```

### Parameter Request

| Parameter | Tipe | Keterangan |
|------------|------|------------|
| file | Binary File | Gambar jalan (.jpg/.png) |
| lat | Float | Latitude lokasi |
| lon | Float | Longitude lokasi |

### Contoh Request cURL

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/analyze" \
-F "file=@Percobaan3.jpeg" \
-F "lat=-6.7321" \
-F "lon=108.5524"
```

Atau bisa akses di : 
```bash
curl -X POST "https://dennis1645-aura-ai.hf.space/api/v1/analyze" \
-F "file=@Percobaan3.jpeg" \
-F "lat=-6.7321" \
-F "lon=108.5524"
```

### Response

```json
{
  "Image_File": "Percobaan3.jpeg",
  "Total_Lubang_Terdeteksi": 1,
  "AURA_Location_Index_Kumulatif": 119,
  "Konteks_Geospasial": {
    "Latitude": -6.7321,
    "Longitude": 108.5524,
    "Detail_Lokasi": "Area Kritis (Dekat Fasilitas Medis/Pendidikan/Transportasi)",
    "Fasilitas_Radius_300m": [
      "RSUD Gunung Jati Cirebon (hospital)",
      "SD Islam Al Azhar 3 Cirebon (school)"
    ]
  },
  "Analisis_Kerusakan": [
    {
      "Severity_Visual": "Kecil",
      "Persentase_Kerusakan": "38.41%",
      "Persentase_Kedalaman": "57.25%",
      "Kategori_Pelaporan_OSM": "Kritis",
      "Severity_Scoring": {
        "Nilai_Score": 69,
        "Status_Score": "Baik",
        "Petugas_Penanganan": "Dinas PUPR Kota Cirebon",
        "Estimasi_Waktu_Penanganan": "24 Jam"
      }
    }
  ]
}
```

---

# 4. Arsitektur Sistem

```text
Input Gambar Jalan
        │
        ▼
YOLO Object Detection
        │
        ▼
Depth Estimation
        │
        ▼
ResNet CNN Classification
        │
        ▼
OpenStreetMap Analysis
        │
        ▼
Severity Scoring Engine
        │
        ▼
JSON Response
```

---

# 5. Teknologi yang Digunakan

- Python
- FastAPI
- Uvicorn
- PyTorch
- YOLO
- ResNet CNN
- OpenCV
- OpenStreetMap Overpass API
- CUDA GPU Acceleration

---

# 6. Catatan

- Format gambar yang didukung:
  - JPG
  - JPEG
  - PNG

- GPU CUDA akan digunakan secara otomatis apabila tersedia.

- Endpoint Health Check direkomendasikan dipanggil terlebih dahulu sebelum mengirim gambar berukuran besar.

---

## Versi

**AURA REST API**
Version: **3.4 Production**
