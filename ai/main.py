# =====================================================================
# HOTFIX: ENVIRONMENT CONFIGURATION FOR STABILITY (FIX EXIT CODE 139)
# =====================================================================
import os
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"       # Matikan optimasi satuDNN TensorFlow yang memicu segfault
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"     # Izinkan duplikasi library OpenMP antara Torch & TF
os.environ["OMP_NUM_THREADS"] = "1"             # Batasi thread OpenMP agar tidak tabrakan di CPU gratisan
os.environ["MKL_NUM_THREADS"] = "1"             # Batasi thread MKL demi stabilitas container
# =====================================================================
import tensorflow as tf
import torch
import random # Ditambahkan untuk mengacak waktu penanganan

# =====================================================================
# ADVANCED MONKEY PATCH: PYTORCH 2.6+ WEIGHTS_ONLY COMPATIBILITY HOTFIX
# =====================================================================
_original_torch_load = torch.load
def _patched_torch_load(*args, **kwargs):
    if 'weights_only' not in kwargs:
        kwargs['weights_only'] = False
    return _original_torch_load(*args, **kwargs)
torch.load = _patched_torch_load
# =====================================================================

import os
import cv2
import numpy as np

import platform
import json
import urllib.request
import urllib.parse
from datetime import datetime
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from ultralytics import YOLO
from tensorflow.keras.models import load_model
from tensorflow.keras.applications.resnet_v2 import preprocess_input
from contextlib import asynccontextmanager

# --- DEKLARASI CUSTOM LAYER (FINAL & KERAS 3 COMPATIBLE) ---
@tf.keras.utils.register_keras_serializable()
class AuraAttentionLayer(tf.keras.layers.Layer):
    def __init__(self, channels=2048, reduction_factor=16, **kwargs):
        super(AuraAttentionLayer, self).__init__(**kwargs)
        self.channels = channels
        self.reduction_factor = reduction_factor
        self.global_pool = tf.keras.layers.GlobalAveragePooling2D()
        
        self.dense_squeeze = None
        self.dense_excitation = None
        self.reshape = tf.keras.layers.Reshape((1, 1, self.channels))

    def build(self, input_shape):
        if isinstance(input_shape, (list, tuple)):
            if len(input_shape) == 4:
                actual_channels = input_shape[-1]
            else:
                actual_channels = self.channels
        else:
            actual_channels = self.channels
            
        if actual_channels is None:
             actual_channels = self.channels
             
        reduced_channels = actual_channels // self.reduction_factor
        
        self.dense_squeeze = tf.keras.layers.Dense(reduced_channels, activation='relu', use_bias=False, name='dense')
        self.dense_excitation = tf.keras.layers.Dense(actual_channels, activation='sigmoid', use_bias=False, name='dense_1')
        
        self.dense_squeeze.build((None, actual_channels))
        self.dense_excitation.build((None, reduced_channels))
        
        super(AuraAttentionLayer, self).build(input_shape)

    def call(self, inputs):
        squeeze = self.global_pool(inputs)
        excitation = self.dense_squeeze(squeeze)
        excitation = self.dense_excitation(excitation)
        excitation = self.reshape(excitation)
        
        excitation_casted = tf.cast(excitation, dtype=inputs.dtype)
        
        return inputs * excitation_casted

    def compute_output_shape(self, input_shape):
        return input_shape

    def get_config(self):
        config = super(AuraAttentionLayer, self).get_config()
        config.update({"channels": self.channels, "reduction_factor": self.reduction_factor})
        return config


# Global Variables
LENS_MODEL_PATH = "the_lens_aura_v26.pt"
BRAIN_MODEL_PATH = "the_brain_aura_best.keras"
ALI_DATABASE_PATH = "ali_database.json" # File untuk menyimpan skor total komunitas

lens_model = None
brain_model = None
CLASS_NAMES = ['Berat', 'Kecil', 'Menengah']


# --- LIFESPAN MANAGER ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    global lens_model, brain_model
    
    if not os.path.exists(LENS_MODEL_PATH) or not os.path.exists(BRAIN_MODEL_PATH):
        print("⚠️ Peringatan: Pastikan file bobot model '.pt' dan '.keras' berada di direktori yang sama dengan main.py")
    else:
        print("🔄 Memuat Model The Lens (YOLO)...")
        lens_model = YOLO(LENS_MODEL_PATH)
        
        print("🔄 Memuat Model The Brain (CNN + Custom Layer)...")
        brain_model = load_model(
            BRAIN_MODEL_PATH, 
            custom_objects={'AuraAttentionLayer': AuraAttentionLayer}
        )
        print("✅ Semua model sukses dimuat ke memori!")
    
    yield  
    print("🛑 Mematikan server API AURA...")


app = FastAPI(
    title="AURA (Automated Road Assessment) API",
    description="REST API Produksi untuk Deteksi Lubang, Analisis Tingkat Bahaya, dan Severity Scoring",
    version="3.4",
    lifespan=lifespan  
)

# =====================================================================
# ENDPOINT 1 (GET): HEALTH & DEVICE CHECK
# =====================================================================
@app.get("/api/v1/health")
async def health_check():
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cpu_name = platform.processor() or "Unknown CPU Architecture"
    cpu_cores = os.cpu_count()
    
    gpu_active = torch.cuda.is_available()
    gpu_name = torch.cuda.get_device_name(0) if gpu_active else "Tidak Terdeteksi / CPU Mode"
    is_ready = lens_model is not None and brain_model is not None
    
    return {
        "status_server": "Aktif dan Siap Menerima Request" if is_ready else "Menunggu Inisialisasi Model",
        "tanggal_waktu": current_time,
        "device_info": {
            "sistem_operasi": platform.system(),
            "cpu_model": f"{cpu_name} ({cpu_cores} Cores)",
            "gpu_model": gpu_name,
            "akselerasi_gpu_aktif": gpu_active
        }
    }


# =====================================================================
# SISTEM KECERDASAN SPASIAL & SCORING (OSM, ALI INDEX)
# =====================================================================
def estimate_relative_depth(crop_img):
    gray = cv2.cvtColor(crop_img, cv2.COLOR_BGR2GRAY)
    std_dev = np.std(gray)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    depth_score = (std_dev * 0.4) + (laplacian_var * 0.01)
    return round(min(max(depth_score, 0), 100), 2)

def tentukan_kategori_pelaporan(cnn_severity, kategori_osm):
    kategori = kategori_osm
    if cnn_severity == 'Berat' and kategori == 'Ringan':
        kategori = 'Sedang'
    return kategori

def hitung_severity_score(area_pct, depth_pct, kategori):
    """Menghitung nilai Severity Scoring (0-100) dan menentukan kategorinya."""
    # Bobot dasar dari lokasi OSM
    bobot_kategori = {'Kritis': 40, 'Sedang': 20, 'Ringan': 5}
    nilai_dasar = bobot_kategori.get(kategori, 5)
    
    # Perhitungan: Nilai dasar + (Area x 0.3) + (Kedalaman x 0.3)
    score = nilai_dasar + (area_pct * 0.3) + (depth_pct * 0.3)
    score = int(round(min(score, 100))) # Memastikan maksimal 100
    
    # Penentuan Label Berdasarkan Range yang diminta
    if score <= 25:
        label = "Buruk"
    elif score <= 50:
        label = "Cukup"
    elif score <= 80:
        label = "Baik"
    else:
        label = "Sangat Baik"
        
    return score, label

def update_ali_database(skor_tambahan):
    """Sistem Mock Database untuk menyimpan total Index ALI (AURA Location Index)."""
    total_ali = 0
    # Membaca data lama jika file database sudah ada
    if os.path.exists(ALI_DATABASE_PATH):
        with open(ALI_DATABASE_PATH, "r") as f:
            data = json.load(f)
            total_ali = data.get("total_index_ali", 0)
            
    # Menambahkan skor laporan terbaru ke total keseluruhan
    total_ali += skor_tambahan
    
    # Menyimpan kembali ke file database JSON
    with open(ALI_DATABASE_PATH, "w") as f:
        json.dump({"total_index_ali": total_ali, "terakhir_diperbarui": str(datetime.now())}, f, indent=4)
        
    return total_ali

def cek_fasilitas_osm(lat: float, lon: float, radius: int = 300):
    overpass_url = "https://overpass-api.de/api/interpreter"
    query = f"""
    [out:json][timeout:10];
    (
      node(around:{radius},{lat},{lon})["amenity"];
      way(around:{radius},{lat},{lon})["amenity"];
      node(around:{radius},{lat},{lon})["shop"];
    );
    out center;
    """
    try:
        data = urllib.parse.urlencode({'data': query}).encode('utf-8')
        headers = {
            'User-Agent': 'AURA_Capstone_Project/3.4 (Research API; Cirebon)',
            'Accept': 'application/json'
        }
        req = urllib.request.Request(overpass_url, data=data, headers=headers)
        
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
            
        elements = result.get("elements", [])
        if not elements:
            return "Jalanan Sepi (Tidak ada fasilitas umum terdeteksi)", "Ringan", []
            
        kritis_found = []
        sedang_found = []
        
        for el in elements:
            tags = el.get("tags", {})
            name = tags.get("name", "Fasilitas Tanpa Nama")
            amenity = tags.get("amenity", "")
            shop = tags.get("shop", "")
            
            if amenity in ['hospital', 'clinic', 'doctors', 'school', 'kindergarten', 'college', 'university', 'bus_station']:
                kritis_found.append(f"{name} ({amenity})")
            elif amenity in ['marketplace', 'place_of_worship', 'police', 'community_centre'] or shop:
                sedang_found.append(f"{name} ({amenity or 'shop'})")
                
        if kritis_found:
            return "Area Kritis (Dekat Fasilitas Medis/Pendidikan/Transportasi)", "Kritis", kritis_found[:5]
        elif sedang_found:
            return "Area Pemukiman/Komersial (Kawasan Ramai)", "Sedang", sedang_found[:5]
        else:
            return "Fasilitas Umum Terbatas", "Ringan", []
            
    except Exception as e:
        return f"Sistem pemetaan OSM gagal: {str(e)}", "Tidak Terpetakan", []


# =====================================================================
# ENDPOINT 3 (POST): INFERENCE UNIFIED (OSM + YOLOV10 + RESNET CNN + SCORING)
# =====================================================================
@app.post("/api/v1/analyze")
async def analyze_road(
    file: UploadFile = File(..., description="Foto lubang jalan (.jpg / .jpeg)"),
    lat: float = Form(..., description="Latitude lokasi laporan (Garis Lintang)"),
    lon: float = Form(..., description="Longitude lokasi laporan (Garis Bujur)")
):
    if lens_model is None or brain_model is None:
        raise HTTPException(status_code=503, detail="Model belum siap atau file bobot tidak ditemukan.")

    if not file.filename.lower().endswith(('.jpg', '.jpeg', '.png')):
        raise HTTPException(status_code=400, detail="Format file tidak didukung. Unggah file JPG atau PNG.")

    # 1. Analisis OpenStreetMap
    konteks_lokasi, kategori_dasar_osm, fasilitas_terdeteksi = cek_fasilitas_osm(lat, lon)

    # 2. Proses Gambar
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if img is None:
        raise HTTPException(status_code=400, detail="Gagal membaca file gambar. File rusak.")

    h, w, _ = img.shape
    analisis_kerusakan_list = []
    total_skor_severity_laporan = 0

    # 3. Inferensi YOLO
    results = lens_model.predict(img, conf=0.25, verbose=False)
    
    for box in results[0].boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        box_w = x2 - x1
        box_h = y2 - y1
        
        area_pct = round(((box_w * box_h) / (w * h)) * 100, 2)

        crop_img = img[y1:y2, x1:x2]
        if crop_img.shape[0] < 10 or crop_img.shape[1] < 10:
            continue
            
        depth_pct = estimate_relative_depth(crop_img)

        # 4. Inferensi CNN
        crop_resized = cv2.resize(crop_img, (224, 224))
        crop_rgb = cv2.cvtColor(crop_resized, cv2.COLOR_BGR2RGB)
        crop_array = np.expand_dims(crop_rgb, axis=0)
        crop_preprocessed = preprocess_input(crop_array)

        pred_probs = brain_model.predict(crop_preprocessed, verbose=0)
        predicted_class_idx = np.argmax(pred_probs[0])
        severity_cnn = CLASS_NAMES[predicted_class_idx]

        # 5. Penentuan Kategori & Penghitungan Severity Scoring
        kategori_pelaporan = tentukan_kategori_pelaporan(severity_cnn, kategori_dasar_osm)
        skor_angka, skor_kategori = hitung_severity_score(area_pct, depth_pct, kategori_pelaporan)
        
        # Tambahkan ke variabel total skor untuk disimpan ke database ALI
        total_skor_severity_laporan += skor_angka

        analisis_kerusakan_list.append({
            "Severity_Visual": severity_cnn,
            "Persentase_Kerusakan": f"{area_pct}%",
            "Persentase_Kedalaman": f"{depth_pct}%",
            "Kategori_Pelaporan_OSM": kategori_pelaporan,
            "Severity_Scoring": {
                "Nilai_Score": skor_angka,
                "Status_Score": skor_kategori,
                "Petugas_Penanganan": "Dinas PUPR Kota Cirebon",
                "Estimasi_Waktu_Penanganan": random.choice(["24 Jam", "48 Jam", "72 Jam"])
            }
        })

    # 6. Akumulasi Total Index ALI Komunitas ke Database Lokal
    index_ali_terbaru = update_ali_database(total_skor_severity_laporan)

    # 7. Response JSON Keseluruhan
    output_payload = {
        "Image_File": file.filename,
        "Total_Lubang_Terdeteksi": len(analisis_kerusakan_list),
        "AURA_Location_Index_Kumulatif": index_ali_terbaru,
        "Konteks_Geospasial": {
            "Latitude": lat,
            "Longitude": lon,
            "Detail_Lokasi": konteks_lokasi,
            "Fasilitas_Radius_300m": fasilitas_terdeteksi
        },
        "Analisis_Kerusakan": analisis_kerusakan_list
    }

    return output_payload


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)