<!-- logo -->
<div align="center">

# Lingua Studio AI

**Belajar bahasa asing dari video apa pun, langsung di browser**

![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
![Node](https://img.shields.io/badge/Node.js-20%2B-green?logo=node.js&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![Status](https://img.shields.io/badge/Status-Local%20Web%20App-purple)

</div>

---

## 📖 Overview

Lingua Studio AI adalah aplikasi web lokal yang membantu Anda belajar bahasa asing menggunakan konten video asli (*native content*) — film, serial, podcast, atau video YouTube favorit Anda. Tidak seperti aplikasi belajar bahasa konvensional yang menggunakan kalimat buatan, Lingua Studio AI percaya bahwa cara terbaik untuk menguasai bahasa adalah dengan mendengar dan membaca konten yang memang dibuat oleh dan untuk penutur asli.

Alur belajar inti sangat sederhana: tonton video dengan subtitle, klik kata yang tidak Anda mengerti, dan dapatkan analisis lengkap seketika — arti, pelafalan (IPA), level CEFR, contoh kalimat, hingga penjelasan grammar dari AI. Kata yang dipelajari otomatis masuk ke dek flashcard pribadi Anda, dan sistem spaced repetition memastikan Anda mengulang kata pada waktu yang paling efektif untuk ingatan jangka panjang.

Aplikasi ini berjalan **sepenuhnya di komputer Anda sendiri**. Tidak ada akun yang perlu dibuat, tidak ada data yang dikirim ke server eksternal (kecuali ke AI provider pilihan Anda untuk analisis kata), dan semua video serta database kosakata Anda tersimpan secara lokal. AI bersifat opsional — fitur inti seperti pemutaran video, tampilan subtitle, dan flashcard bekerja tanpa koneksi internet sama sekali.

### Perbandingan dengan Aplikasi Lain

| Fitur | Lingua Studio AI | Duolingo | LingQ |
|-------|:----------------:|:--------:|:-----:|
| Belajar dari video bebas pilihan sendiri | ✅ | ❌ | ✅ |
| Data 100% tersimpan lokal | ✅ | ❌ | ❌ |
| AI provider bisa diganti-ganti | ✅ | ❌ | ❌ |
| Bisa pakai AI offline (Ollama) | ✅ | ❌ | ❌ |
| Transkrip otomatis via Whisper | ✅ | ❌ | Terbatas |
| Export ke Anki | ✅ | ❌ | ✅ |
| Tidak perlu langganan bulanan | ✅ | Freemium | Berbayar |
| Open source | ✅ | ❌ | ❌ |

---

## ✨ Fitur

🎬 **Video Library** — Import video lokal (MP4, MKV, AVI, MOV, WebM, dll.) atau download langsung dari YouTube dengan yt-dlp. Thumbnail otomatis di-generate, durasi terdeteksi, status download ditampilkan real-time.

📝 **Interactive Subtitle** — Tampilkan subtitle SRT/VTT bersamaan video. Klik satu kata untuk membuka panel kosakata. Subtitle bisa di-generate otomatis dari audio menggunakan Faster Whisper jika belum tersedia.

🤖 **AI Word Analysis** — Klik kata apa pun di subtitle dan dapatkan: arti dalam konteks, pelafalan IPA, level CEFR (A1–C2), kelas kata, contoh kalimat tambahan, dan padanan kata. Didukung OpenAI, Gemini, Claude, OpenRouter, dan Ollama.

🧠 **AI Sentence Analysis** — Pilih seluruh kalimat untuk mendapatkan analisis mendalam: struktur gramatikal, pola kalimat, penjelasan tiap bagian kalimat, terjemahan, dan catatan budaya jika relevan.

🃏 **Flashcard + SRS** — Setiap kata yang disimpan masuk ke dek flashcard dengan metadata lengkap. Algoritma spaced repetition mengatur jadwal ulangan otomatis sehingga Anda mengulang tepat saat kata hampir terlupakan.

🧪 **Quiz Generator** — Buat kuis otomatis dari dek flashcard Anda: pilihan ganda, isi kalimat rumpang, atau latihan mendengarkan. Kuis dapat difilter per bahasa, level CEFR, atau status kata.

📊 **Learning Progress** — Pantau streak harian, kalender aktivitas (heatmap), statistik kata baru vs. kata yang dikuasai, dan grafik perkembangan per bahasa. Target harian bisa diatur di Settings.

🔍 **Full-text Search** — Cari kata atau frasa di seluruh database subtitle yang pernah Anda tonton. Menggunakan FTS5 untuk pencarian cepat bahkan di database yang besar.

🔒 **Privacy First** — API key AI disimpan di memori saja, tidak pernah ditulis ke disk atau database. Video dan data kosakata tidak meninggalkan komputer Anda.

🔌 **AI Plugin System** — Arsitektur provider memungkinkan pergantian model AI tanpa mengubah kode aplikasi. Cukup pilih provider di Settings dan masukkan API key.

---

## 🛠️ Tech Stack

| Layer | Teknologi | Fungsi |
|-------|-----------|--------|
| **Frontend** | Next.js 15 + React 18 + TypeScript | UI utama aplikasi, App Router |
| **Styling** | Tailwind CSS + shadcn/ui | Komponen UI, tema dark mode |
| **State** | Zustand | Global state: player, dictionary, settings, vocabulary |
| **Backend** | FastAPI (Python 3.11+) + uvicorn | REST API, business logic |
| **Database** | SQLite + aiosqlite + SQLAlchemy 2.x async | Penyimpanan data lokal |
| **Search** | SQLite FTS5 virtual table | Full-text search subtitle & kosakata |
| **Media** | FFmpeg | Ekstraksi audio, thumbnail, konversi video |
| **Download** | yt-dlp | Download video dari YouTube dan 1000+ situs |
| **Transcription** | Faster Whisper (OpenAI Whisper) | Generate subtitle otomatis dari audio |
| **AI** | OpenAI / Gemini / Claude / OpenRouter / Ollama | Analisis kata & kalimat |
| **Export** | Python `sqlite3` + `zipfile` | Anki .apkg, CSV, JSON, ZIP backup |
| **Infra (opsional)** | Docker + Docker Compose + nginx | Deployment terkelola |

---

## 🏗️ Architecture

### Alur Data

```
  ┌─────────────────────────────────────────────────┐
  │         Browser (http://localhost:3000)          │
  │                                                   │
  │   Next.js 15 App Router                          │
  │   ┌──────────┬──────────┬──────────────────────┐ │
  │   │AppShell  │SearchBar │   Page Components    │ │
  │   │Sidebar   │AI Status │  library / player /  │ │
  │   │Shortcuts │          │  flashcards / quiz / │ │
  │   └──────────┴──────────┤  progress / settings │ │
  │                          └──────────────────────┘ │
  │   Zustand Stores:                                 │
  │   playerStore · dictionaryStore ·                 │
  │   settingsStore · vocabularyStore                 │
  └──────────────────┬──────────────────────────────┘
                     │ HTTP REST  /api/*
                     ▼ localhost:8000
  ┌─────────────────────────────────────────────────┐
  │         FastAPI Backend (uvicorn)                │
  │                                                   │
  │  Routers:                                        │
  │  videos · subtitles · ai · vocabulary ·          │
  │  flashcards · quiz · progress · settings ·       │
  │  search · export · dictionary                    │
  │                                                   │
  │  Services:                                       │
  │  ├── search_service   (FTS5 + LIKE queries)      │
  │  ├── export_service   (Anki .apkg, CSV, backup)  │
  │  └── settings_service (config + AI key in-mem)   │
  │                                                   │
  │  ┌──────────┐  ┌────────┐  ┌──────────────────┐ │
  │  │  SQLite  │  │ FFmpeg │  │  Faster Whisper  │ │
  │  │  FTS5    │  │ yt-dlp │  │  (local STT)     │ │
  │  └──────────┘  └────────┘  └──────────────────┘ │
  │                                                   │
  │  AI Provider (opsional):                         │
  │  OpenAI · Gemini · Claude · OpenRouter · Ollama  │
  └─────────────────────────────────────────────────┘
```

### Struktur Penyimpanan Lokal

Data aplikasi tersimpan di direktori yang dikontrol oleh variabel `APP_DATA_DIR`:

```
lingua-studio/           ← APP_DATA_DIR (default: ~/.local/share/lingua-studio)
├── database/
│   └── lingua.db        # SQLite — semua data pengguna
├── videos/              # Salinan video lokal
├── subtitles/           # File SRT / VTT
├── audio_cache/         # Cache audio TTS (bisa dibersihkan dari Settings)
├── thumbnails/          # Thumbnail video yang di-generate FFmpeg
├── exports/             # Anki .apkg, CSV, JSON, backup ZIP
└── logs/                # Log aplikasi (dirotasi otomatis)
```

> **Catatan:** Tidak ada data dari direktori ini yang pernah dikirim ke server eksternal secara otomatis.

---

## 📋 Prerequisites

| Software | Versi | Link Instalasi | Keterangan |
|----------|-------|---------------|------------|
| **Python** | 3.11+ | [python.org/downloads](https://python.org/downloads) | Wajib untuk backend |
| **Node.js** | 20+ | [nodejs.org](https://nodejs.org) | Wajib untuk frontend |
| **FFmpeg** | Terbaru | [ffmpeg.org/download](https://ffmpeg.org/download.html) | Wajib — pemrosesan video & audio |
| **yt-dlp** | Terbaru | [github.com/yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) | Wajib untuk download YouTube |
| **Git** | 2.x+ | [git-scm.com](https://git-scm.com) | Untuk clone repositori |
| **Docker + Compose** | v2+ | [docs.docker.com](https://docs.docker.com/get-docker/) | Opsional — untuk deployment Docker |
| **Ollama** | Terbaru | [ollama.com/download](https://ollama.com/download) | Opsional — AI offline & gratis |

### Instalasi FFmpeg

**Windows:**
```powershell
# Menggunakan winget
winget install ffmpeg

# Atau Chocolatey
choco install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu / Debian:**
```bash
sudo apt update && sudo apt install -y ffmpeg
```

### Instalasi yt-dlp

```bash
# Semua platform (via pip)
pip install yt-dlp

# Atau download binary langsung
# https://github.com/yt-dlp/yt-dlp/releases/latest
```

---

## 🚀 Installation

### Opsi A — Quick Start dengan Docker

Cara paling cepat tanpa perlu menyiapkan Python atau Node secara manual.

```bash
git clone https://github.com/username/lingua-studio-ai.git
cd lingua-studio-ai
cp .env.example .env
docker compose up --build -d
```

Buka browser dan akses **http://localhost**.

Untuk menentukan lokasi penyimpanan data:

```bash
# Buat file .env berisi:
APP_DATA_DIR=/home/user/lingua-data

# Lalu jalankan
docker compose up -d
```

Untuk melihat log:
```bash
docker compose logs -f
```

Untuk menghentikan:
```bash
docker compose down
```

---

### Opsi B — Setup Manual

#### Langkah 1: Clone Repositori

```bash
git clone https://github.com/username/lingua-studio-ai.git
cd lingua-studio-ai
```

#### Langkah 2: Setup Backend

```bash
cd backend

# Buat virtual environment
python -m venv .venv

# Aktifkan virtual environment
source .venv/bin/activate          # macOS / Linux
# atau
.venv\Scripts\Activate.ps1        # Windows PowerShell

# Install dependensi
pip install -r requirements.txt

# Jalankan backend
python run.py
```

Backend berjalan di **http://localhost:8000**. Dokumentasi API tersedia di http://localhost:8000/docs.

#### Langkah 3: Setup Frontend

Buka terminal baru (backend tetap berjalan di terminal pertama):

```bash
cd frontend

# Install dependensi
npm install

# Jalankan frontend development server
npm run dev
```

#### Langkah 4: Buka Aplikasi

Buka browser dan akses **http://localhost:3000**.

---

### Opsi C — Script Otomatis (macOS / Linux)

Jika ingin menyiapkan semua dependensi Python dan Node sekaligus:

```bash
# Setup awal (hanya perlu sekali)
bash scripts/setup.sh
```

Setelah setup selesai, gunakan perintah berikut untuk menjalankan keduanya sekaligus:

```bash
chmod +x start.sh
./start.sh
```

Script ini menjalankan backend dan frontend secara bersamaan, menampilkan URL, dan menghentikan keduanya ketika Anda menekan `Ctrl+C`.

### Opsi D — Script Setup Windows

```powershell
# Jalankan di PowerShell (sebagai user biasa, bukan Administrator)
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

Setelah setup, jalankan dua terminal secara manual (lihat Opsi B Langkah 2 & 3) atau gunakan:

```powershell
# Terminal 1 — Backend
cd backend; .venv\Scripts\Activate.ps1; python run.py

# Terminal 2 — Frontend
cd frontend; npm run dev
```

---

## ⚙️ Environment Variables

Salin `.env.example` ke `.env` dan sesuaikan nilainya:

```bash
cp .env.example .env
```

### Server Config

| Variabel | Default | Wajib | Keterangan |
|----------|---------|:-----:|------------|
| `BACKEND_HOST` | `0.0.0.0` | Tidak | Host binding uvicorn |
| `BACKEND_PORT` | `8000` | Tidak | Port backend FastAPI |
| `FRONTEND_PORT` | `3000` | Tidak | Port Next.js dev server |
| `APP_ENV` | `development` | Tidak | `development` atau `production` |
| `LOG_LEVEL` | `INFO` | Tidak | `DEBUG`, `INFO`, `WARNING`, `ERROR` |

### Storage Paths

| Variabel | Default | Wajib | Keterangan |
|----------|---------|:-----:|------------|
| `APP_DATA_DIR` | `~/.local/share/lingua-studio` | Tidak | Root direktori semua data pengguna |

> Semua subdirektori (videos, subtitles, dll.) dibuat otomatis di bawah `APP_DATA_DIR` saat pertama kali dijalankan.

### Whisper Config

| Variabel | Default | Wajib | Keterangan |
|----------|---------|:-----:|------------|
| `WHISPER_MODEL` | `base` | Tidak | `tiny`, `base`, `small`, `medium`, `large-v3` |
| `WHISPER_DEVICE` | `cpu` | Tidak | `cpu` atau `cuda` (GPU NVIDIA) |
| `WHISPER_COMPUTE_TYPE` | `int8` | Tidak | `int8`, `float16`, `float32` |
| `WHISPER_LANGUAGE` | *(auto-detect)* | Tidak | Kode bahasa ISO 639-1, misal `ja`, `en` |

> **Panduan memilih model Whisper:**
> - `tiny` / `base`: Cepat, akurasi cukup untuk bahasa dengan banyak data pelatihan (Inggris, Jepang)
> - `small` / `medium`: Seimbang antara kecepatan dan akurasi
> - `large-v3`: Akurasi tertinggi, butuh RAM lebih banyak (~3 GB)

### AI Provider (Semua Opsional)

> **Keamanan:** Variabel AI di bawah hanya digunakan sebagai nilai default awal. Setelah aplikasi berjalan, API key dikelola via Settings UI dan **hanya disimpan di memori** — tidak pernah ditulis ke file atau database.

| Variabel | Default | Keterangan |
|----------|---------|------------|
| `DEFAULT_AI_PROVIDER` | *(kosong)* | Provider default: `openai`, `gemini`, `claude`, `openrouter`, `ollama` |
| `OPENAI_DEFAULT_MODEL` | `gpt-4o-mini` | Model OpenAI default |
| `GEMINI_DEFAULT_MODEL` | `gemini-1.5-flash` | Model Gemini default |
| `CLAUDE_DEFAULT_MODEL` | `claude-haiku-4-5-20251001` | Model Claude default |
| `OPENROUTER_DEFAULT_MODEL` | `openai/gpt-4o-mini` | Model OpenRouter default |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | URL server Ollama lokal |
| `OLLAMA_DEFAULT_MODEL` | `llama3.1` | Model Ollama default |

### Feature Flags

| Variabel | Default | Keterangan |
|----------|---------|------------|
| `ENABLE_YOUTUBE_DOWNLOAD` | `true` | Aktifkan fitur download YouTube via yt-dlp |
| `ENABLE_WHISPER` | `true` | Aktifkan transcription otomatis |
| `MAX_UPLOAD_SIZE_MB` | `2048` | Batas ukuran upload video (dalam MB) |
| `DAILY_GOAL_MINUTES` | `20` | Target belajar harian default (menit) |

---

## 🤖 AI Provider Setup

AI bersifat **opsional**. Tanpa AI, fitur klik kata tetap menampilkan data dari cache lokal jika kata tersebut pernah dianalisis sebelumnya. Fitur inti seperti pemutaran video, subtitle, flashcard, dan SRS bekerja sepenuhnya tanpa AI dan tanpa koneksi internet.

Untuk mengaktifkan AI: buka **Settings → AI Provider**, pilih provider, masukkan API key, lalu klik **Test & Aktifkan**.

---

### OpenAI

Pilihan terbaik untuk kualitas analisis dan kecepatan respons.

1. Buat akun di [platform.openai.com](https://platform.openai.com)
2. Buka **API Keys** → **Create new secret key**
3. Di aplikasi: **Settings → AI Provider → OpenAI**
4. Tempel API key → klik **Test & Aktifkan**

| Model | Kecepatan | Kualitas | Estimasi Biaya per Analisis |
|-------|-----------|----------|----------------------------|
| `gpt-4o-mini` | ⚡⚡⚡ | ⭐⭐⭐⭐ | ~$0.001 |
| `gpt-4o` | ⚡⚡ | ⭐⭐⭐⭐⭐ | ~$0.01 |

**Rekomendasi:** `gpt-4o-mini` — murah dan cepat, kualitas lebih dari cukup untuk analisis kosakata.

---

### Google Gemini

1. Buka [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
2. Klik **Create API key**
3. Di aplikasi: **Settings → AI Provider → Google Gemini**
4. Tempel API key → klik **Test & Aktifkan**

| Model | Kecepatan | Kualitas | Estimasi Biaya per Analisis |
|-------|-----------|----------|----------------------------|
| `gemini-1.5-flash` | ⚡⚡⚡ | ⭐⭐⭐⭐ | ~$0.001 |
| `gemini-1.5-pro` | ⚡⚡ | ⭐⭐⭐⭐⭐ | ~$0.005 |

**Rekomendasi:** `gemini-1.5-flash` — tersedia tier gratis dengan batas penggunaan harian.

---

### Anthropic Claude

1. Buat akun di [console.anthropic.com](https://console.anthropic.com)
2. Buka **API Keys** → **Create Key**
3. Di aplikasi: **Settings → AI Provider → Anthropic (Claude)**
4. Tempel API key → klik **Test & Aktifkan**

| Model | Kecepatan | Kualitas | Estimasi Biaya per Analisis |
|-------|-----------|----------|----------------------------|
| `claude-haiku-4-5-20251001` | ⚡⚡⚡ | ⭐⭐⭐⭐ | ~$0.001 |
| `claude-sonnet-4-6` | ⚡⚡ | ⭐⭐⭐⭐⭐ | ~$0.008 |

**Rekomendasi:** `claude-haiku-4-5-20251001` untuk penggunaan sehari-hari, `claude-sonnet-4-6` untuk penjelasan grammar yang lebih mendalam.

---

### OpenRouter (Akses 100+ Model)

OpenRouter memungkinkan Anda menggunakan hampir semua model AI besar dari satu API key, termasuk model open-source.

1. Daftar di [openrouter.ai](https://openrouter.ai)
2. Buka **Keys** → **Create Key**
3. Di aplikasi: **Settings → AI Provider → OpenRouter**
4. Tempel API key
5. Masukkan nama model yang diinginkan (misal: `anthropic/claude-3-haiku`, `meta-llama/llama-3.1-8b-instruct:free`)
6. Klik **Test & Aktifkan**

> Beberapa model di OpenRouter tersedia secara gratis (ditandai `:free`). Cek daftar lengkap di [openrouter.ai/models](https://openrouter.ai/models).

---

### Ollama (100% Offline, Gratis)

Jalankan model AI besar secara lokal di komputer Anda — tidak perlu API key, tidak perlu internet.

1. Download dan install Ollama dari [ollama.com/download](https://ollama.com/download)
2. Pull model yang diinginkan:

```bash
# Model ringan (4 GB RAM)
ollama pull llama3.2

# Model lebih besar dengan kualitas lebih baik (8 GB RAM)
ollama pull llama3.1:8b

# Model khusus bahasa Jepang/Asia
ollama pull qwen2.5:7b
```

3. Di aplikasi: **Settings → AI Provider → Ollama (lokal)**
4. Masukkan nama model (misal: `llama3.2`) → klik **Test & Aktifkan**

> **Catatan kualitas:** Model Ollama yang berjalan lokal umumnya memberikan analisis yang kurang detail dibandingkan model cloud, terutama untuk bahasa dengan sumber daya terbatas seperti Bahasa Arab atau Jepang. Untuk bahasa Inggris, kualitasnya cukup baik.

---

## 🌍 Supported Languages

| Bahasa | Kode | Whisper STT | Romanisasi | Status |
|--------|------|:-----------:|:----------:|--------|
| English | `en` | ✅ | — | Tersedia |
| Japanese | `ja` | ✅ | Furigana (romaji) | Tersedia |
| Korean | `ko` | ✅ | Romanisasi (RR) | Tersedia |
| Mandarin Chinese | `zh` | ✅ | Pinyin | Tersedia |
| Arabic | `ar` | ✅ | Transliterasi | Tersedia |
| German | `de` | ✅ | — | Tersedia |
| French | `fr` | ✅ | — | Tersedia |
| Spanish | `es` | ✅ | — | Tersedia |
| Portuguese | `pt` | ✅ | — | Direncanakan |
| Russian | `ru` | ✅ | Transliterasi | Direncanakan |
| Italian | `it` | ✅ | — | Direncanakan |

> UI aplikasi menggunakan Bahasa Indonesia sebagai bahasa antarmuka. Bahasa target yang Anda pelajari diatur per dek flashcard dan bisa diubah di **Settings → Belajar**.

---

## ⌨️ Keyboard Shortcuts

| Shortcut | Aksi |
|----------|------|
| `Space` | Play / Pause video |
| `←` | Mundur 5 detik |
| `→` | Maju 5 detik |
| `S` | Simpan kata aktif ke flashcard |
| `T` | Toggle tampilan terjemahan subtitle |
| `F` | Toggle layar penuh |
| `Esc` | Tutup panel kamus / analisis kalimat |
| `Ctrl + F` | Buka search global |
| `Ctrl + ,` | Buka halaman Settings |

> Semua shortcut dinonaktifkan secara otomatis ketika fokus berada di dalam input field atau area yang bisa diedit.

---

## 📁 Project Structure

```
lingua-studio-ai/
│
├── backend/                        ← FastAPI backend
│   ├── app/
│   │   ├── ai/                     # Plugin AI provider
│   │   │   ├── base.py             # Abstract base class AIProvider
│   │   │   ├── openai_provider.py
│   │   │   ├── gemini_provider.py
│   │   │   ├── claude_provider.py
│   │   │   ├── openrouter_provider.py
│   │   │   └── ollama_provider.py
│   │   ├── database/
│   │   │   ├── connection.py       # Engine, session factory, migration runner
│   │   │   └── migrations/         # File SQL 001–008 (dijalankan berurutan)
│   │   ├── models/                 # ORM models SQLAlchemy
│   │   ├── routers/                # Route handler per domain
│   │   │   ├── ai.py
│   │   │   ├── dictionary.py
│   │   │   ├── export.py
│   │   │   ├── flashcards.py
│   │   │   ├── progress.py
│   │   │   ├── quiz.py
│   │   │   ├── search.py
│   │   │   ├── settings.py
│   │   │   ├── subtitles.py
│   │   │   ├── videos.py
│   │   │   └── vocabulary.py
│   │   ├── schemas/                # Pydantic request/response models
│   │   ├── services/               # Business logic
│   │   │   ├── export_service.py   # Anki .apkg, CSV, JSON, backup ZIP
│   │   │   ├── search_service.py   # FTS5 + LIKE multi-domain search
│   │   │   └── settings_service.py # Config + AI key in-memory
│   │   ├── config.py               # AppConfig (pydantic-settings + APP_DATA_DIR)
│   │   └── main.py                 # App factory: CORS, routers, upload endpoints
│   ├── Dockerfile
│   ├── requirements.txt
│   └── run.py                      # Entrypoint: uvicorn dengan hot-reload
│
├── frontend/                       ← Next.js 15 web app
│   ├── src/
│   │   ├── app/                    # Next.js App Router — satu folder per halaman
│   │   │   ├── library/            # Perpustakaan video (grid + import + download)
│   │   │   ├── player/             # Video player + subtitle + panel kamus
│   │   │   ├── flashcards/         # Manajemen dek + sesi review SRS
│   │   │   ├── quiz/               # Generator kuis + layar hasil
│   │   │   ├── progress/           # Dashboard + heatmap + statistik
│   │   │   ├── settings/           # 5-tab settings (AI, Subtitle, Whisper, Belajar, Storage)
│   │   │   ├── layout.tsx          # Root layout — AppShell wrapper
│   │   │   └── globals.css         # Tailwind base + CSS variables (light/dark)
│   │   ├── components/
│   │   │   ├── flashcard/          # DeckManager, FlashcardReview, VocabularyList
│   │   │   ├── layout/             # AppShell, Sidebar, SearchBar
│   │   │   └── player/             # VideoPlayer, SubtitleDisplay, DictionaryPanel, SentencePanel
│   │   ├── lib/
│   │   │   ├── api.ts              # Axios client + helper apiGet/apiPost/apiDelete
│   │   │   ├── fileInput.ts        # Browser file picker → upload ke backend
│   │   │   └── utils.ts            # cn(), formatDuration(), formatFileSize()
│   │   ├── store/                  # Zustand global state
│   │   │   ├── playerStore.ts      # currentVideo, activeSegment, showTranslation
│   │   │   ├── dictionaryStore.ts  # analyzeWord, analyzeSentence, checkAIStatus
│   │   │   ├── settingsStore.ts    # Settings tersinkron dengan backend (AI key in-mem)
│   │   │   └── vocabularyStore.ts  # CRUD vocabulary + optimistic updates
│   │   └── types/                  # TypeScript type definitions bersama
│   ├── Dockerfile
│   ├── next.config.js
│   ├── package.json
│   ├── tailwind.config.ts
│   └── tsconfig.json
│
├── scripts/
│   ├── setup.sh                    # Bootstrap macOS/Linux: venv + npm install
│   └── setup.ps1                   # Bootstrap Windows PowerShell (PS 5.1 compatible)
│
├── docker-compose.yml              # Services: backend + frontend + nginx
├── nginx.conf                      # Reverse proxy: /api → backend, / → frontend
├── start.sh                        # One-command dev start dengan PID tracking
├── .env.example                    # Template variabel lingkungan
└── README.md
```

---

## 🧑‍💻 Development Guide

### Menjalankan dalam Mode Development

```bash
# Backend dengan hot-reload
cd backend
source .venv/bin/activate
python run.py          # reload otomatis saat ada perubahan file .py

# Frontend dengan fast refresh
cd frontend
npm run dev            # HMR aktif, perubahan langsung terlihat di browser
```

### Menambah AI Provider Baru

Semua provider mengimplementasikan abstract class `AIProvider` di `backend/app/ai/base.py`:

```python
from abc import ABC, abstractmethod
from app.schemas.ai import WordAnalysis, SentenceAnalysis

class AIProvider(ABC):
    @abstractmethod
    async def analyze_word(
        self, word: str, context: str, target_language: str
    ) -> WordAnalysis: ...

    @abstractmethod
    async def analyze_sentence(
        self, sentence: str, target_language: str
    ) -> SentenceAnalysis: ...

    @abstractmethod
    async def check_connection(self) -> bool: ...
```

Langkah menambah provider baru:

1. Buat file `backend/app/ai/myprovider_provider.py` yang mengimplementasikan `AIProvider`
2. Daftarkan di `backend/app/services/settings_service.py` dalam fungsi `_build_provider()`
3. Tambahkan opsi provider di `frontend/src/app/settings/page.tsx` pada komponen `AiTab`

### Menambah Bahasa Baru

1. Tambahkan kode bahasa ISO 639-1 ke tabel `SUPPORTED_LANGUAGES` di `backend/app/config.py`
2. Perbarui prompt template di `backend/app/ai/base.py` jika bahasa membutuhkan instruksi khusus (misal: Jepang perlu output furigana)
3. Tambahkan entri bahasa di dropdown **Settings → Belajar** pada `frontend/src/app/settings/page.tsx`

### Type Checking & Linting

```bash
# Frontend — TypeScript type check
cd frontend
npm run type-check

# Frontend — ESLint
npm run lint

# Backend — linting (Ruff)
cd backend
ruff check app/

# Backend — type check (mypy)
mypy app/
```

### Aturan Kode

**Backend:**
- Semua parameter FastAPI menggunakan pola `Annotated`: `param: Annotated[str, Query(...)]`
- Setiap operasi database menggunakan `async with factory() as session:`
- I/O blocking (file, disk) dibungkus dengan `asyncio.to_thread()`
- Tidak ada ternary bersarang lebih dari satu level

**Frontend:**
- Semua props komponen menggunakan `Readonly<{...}>`
- Tidak ada nested ternary (aturan S3358) — ekstrak ke helper function atau komponen terpisah
- Semua `<label>` harus memiliki `htmlFor` yang cocok dengan `id` elemen target
- Tidak ada `role="button"` pada elemen `<div>` — gunakan `<button>` langsung

---

## ❓ FAQ

**Q: Apakah data saya dikirim ke server eksternal?**
Tidak. Semua video, subtitle, database kosakata, dan statistik belajar Anda tersimpan sepenuhnya di komputer sendiri. Satu-satunya koneksi keluar adalah ke AI provider yang Anda pilih secara eksplisit (untuk analisis kata/kalimat), dan ke YouTube melalui yt-dlp jika Anda mendownload video.

**Q: Apakah bisa dipakai tanpa internet?**
Ya, untuk fitur inti. Video lokal yang sudah diimpor, subtitle yang sudah ada, flashcard, SRS, dan quiz semua bekerja offline. Analisis kata via AI dan download YouTube membutuhkan koneksi internet. Jika Anda menggunakan Ollama, analisis AI pun bisa berjalan offline.

**Q: Berapa biaya penggunaan AI?**
API key milik Anda sendiri — Anda membayar langsung ke provider, bukan ke aplikasi ini. Estimasi biaya per analisis kata: $0.001–0.01 tergantung model. Sesi belajar intensif (50 kata baru) biasanya menghabiskan kurang dari $0.05. Ollama sepenuhnya gratis.

**Q: Format video apa yang didukung?**
Semua format yang didukung FFmpeg: MP4, MKV, AVI, MOV, WebM, FLV, dan ratusan format lainnya. Jika FFmpeg bisa memutarnya, aplikasi ini bisa memprosesnya.

**Q: Apakah bisa diakses dari perangkat lain di jaringan yang sama?**
Ya. Backend secara default sudah bind ke `0.0.0.0`. Untuk frontend, jalankan `npm run dev -- -H 0.0.0.0`, lalu akses `http://<IP-komputer-Anda>:3000` dari perangkat lain di jaringan yang sama. Pastikan firewall mengizinkan koneksi di port 3000 dan 8000.

**Q: Di mana flashcard tersimpan? Apakah bisa di-backup?**
Semua data tersimpan di `lingua.db` (SQLite). Untuk backup: gunakan `GET /api/export/backup` yang menghasilkan file ZIP berisi database dan semua export. Untuk restore: `POST /api/export/restore` dengan file ZIP tersebut. Anda juga bisa export ke format Anki `.apkg` untuk sinkronisasi dengan ekosistem Anki.

**Q: Bagaimana cara memperbarui model Whisper?**
Buka **Settings → Whisper**, pilih model yang diinginkan dari dropdown, dan simpan. Model akan didownload otomatis dari Hugging Face pada permintaan transcription berikutnya. Model disimpan di cache lokal setelah didownload.

**Q: Bisa belajar beberapa bahasa sekaligus?**
Ya. Setiap kata dalam kosakata memiliki tag bahasa. Gunakan filter bahasa di halaman Flashcard dan Quiz untuk beralih konteks. Set bahasa target default di **Settings → Belajar**.

**Q: Mengapa API key tidak tersimpan setelah restart?**
Ini adalah keputusan desain yang disengaja untuk keamanan. API key disimpan hanya di memori proses backend — tidak pernah ditulis ke database atau file config. Ini mencegah credential tersimpan dalam plaintext di disk. Anda perlu memasukkan kembali key setiap kali aplikasi di-restart. Sebagai alternatif, Anda bisa set variabel lingkungan `DEFAULT_AI_PROVIDER` di `.env` dan memasukkan key via environment (tidak direkomendasikan untuk komputer bersama).

---

## 🤝 Contributing

Kontribusi sangat diterima! Berikut alur kerja yang digunakan:

1. **Fork** repositori ini ke akun GitHub Anda
2. **Buat branch** dari `development`:
   ```bash
   git checkout -b feat/nama-fitur
   ```
3. **Buat perubahan** mengikuti aturan kode di Development Guide
4. **Jalankan type check** sebelum commit:
   ```bash
   cd frontend && npm run type-check && npm run lint
   cd backend && ruff check app/
   ```
5. **Commit** dengan pesan yang deskriptif
6. **Buat Pull Request** ke branch `development` dengan penjelasan:
   - Apa yang berubah dan mengapa
   - Screenshot jika ada perubahan UI
   - Cara menguji perubahan tersebut

Untuk panduan lengkap termasuk setup environment, konvensi penamaan, dan template PR, lihat [CONTRIBUTING.md](CONTRIBUTING.md).

Untuk melaporkan bug atau mengusulkan fitur, buka [GitHub Issue](https://github.com/username/lingua-studio-ai/issues) dengan template yang sesuai.

---

## 📄 License

MIT License — bebas digunakan, dimodifikasi, dan didistribusikan. Lihat file [LICENSE](LICENSE) untuk teks lengkap.

---

<div align="center">

Dibuat dengan ❤️ untuk para language learner yang percaya bahwa konten asli adalah guru terbaik.

</div>
