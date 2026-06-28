# 🤖 Discord Auto Message Bot

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Dependencies](https://img.shields.io/badge/dependencies-zero-success.svg)](#features)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Bot otomatisasi pesan Discord yang dirancang untuk berjalan 24/7 dengan keandalan tinggi, konsumsi memori ringan, dan **tanpa ketergantungan library eksternal** (_Zero Dependencies_). Dibuat menggunakan modul bawaan Python (`http.client`), skrip ini sangat ideal untuk penyiapan server VPS, pengujian API, maupun portofolio pengembangan backend/bot resmi.

---

## ✨ Fitur Utama

- 🔒 **Zero External Dependencies**: Murni menggunakan Python Standard Library (`http.client`, `json`, `logging`, dll). Tidak perlu menjalankan `pip install`.
- 🛡️ **Keamanan Kredensial & Env Loader Native**: Membaca kredensial sensitif dari berkas `.env` secara otomatis tanpa memerlukan library `python-dotenv`.
- ⚡ **Penanganan Rate Limit (HTTP 429)**: Secara cerdas membaca header/body `retry_after` dari Discord API jika terkena rate limit, lalu melakukan _automatic retry & backoff_.
- 🛑 **Graceful Shutdown (Interruptible Sleep)**: Siklus penundaan (_sleep_) dipecah secara mikro (`0.5s`) sehingga bot merespons sinyal hentikan (`Ctrl+C` / `SIGINT`) secara instan tanpa membeku.
- 📝 **Templating Pesan Dinamis**: Mendukung placeholder otomatis:
  - `{now}` : Menampilkan stempel waktu saat ini (`YYYY-MM-DD HH:MM:SS`).
  - `{counter}` : Menampilkan urutan/jumlah total pesan yang sukses terkirim sejak bot aktif.
- 🪵 **Sistem Logging Ganda & Rotasi**: Menampilkan log rapi di konsol (_stdout_) sekaligus menyimpan berkas `bot.log` dengan fitur rotasi berkas otomatis (maksimal 1MB, rotasi 3 arsip).

---

## 📁 Struktur Proyek

```text
discord-auto-messeger/
├── main.py            # Script utama logika bot & jaringan HTTP
├── config.json        # Konfigurasi pesan & interval waktu (Flat Structure)
├── .env.example       # Template environment variable (Aman untuk GitHub)
├── .env               # File kredensial lokal (Diabaikan oleh Git)
├── .gitignore         # Daftar berkas/direktori yang diabaikan Git
└── bot.log            # Berkas log runtime (Otomatis dibuat saat bot berjalan)
```

---

## 🛠️ Persyaratan Sistem

- **Python 3.8** atau versi yang lebih baru.
- Token Bot Discord & Channel ID target.

---

## 🚀 Panduan Instalasi & Konfigurasi

### 1. Kloning Repositori

```bash
git clone https://github.com/kupzed/discord-auto-messeger.git
cd discord-auto-messeger
```

### 2. Penyiapan Environment Variable (`.env`)

Salin berkas `.env.example` menjadi `.env`:

```bash
cp .env.example .env
```

Buka berkas `.env` lalu isi kredensial Bot Discord Anda:

```env
DISCORD_TOKEN=Bot YOUR_DISCORD_BOT_TOKEN_HERE
DISCORD_CHANNEL_ID=YOUR_DISCORD_CHANNEL_ID_HERE
```

> ⚠️ **Penting:** Jangan pernah mengunggah (_push_) berkas `.env` ke repositori publik. Berkas ini sudah dimasukkan ke dalam `.gitignore`.

### 3. Penyiapan Berkas Konfigurasi (`config.json`)

Sesuaikan durasi interval dan daftar template pesan pada berkas [config.json](config.json):

```json
{
  "interval_seconds": 300,
  "messages": [
    "Halo dari Bot! [Pesan #{counter}] - Waktu: {now}",
    "Bot ini berjalan 24/7 secara otomatis. [Pesan #{counter}]",
    "Update status terkini pada {now} (Total terkirim: {counter})"
  ]
}
```

---

## 💻 Cara Menjalankan Bot

### Jalankan Langsung di Terminal

```bash
python3 main.py
```

**Contoh Output Konsol:**

```text
2026-06-28 22:28:53 | INFO    | === Memulai Discord Auto Message Bot ===
2026-06-28 22:28:53 | INFO    | Konfigurasi dimuat | Channel ID: 1520800003491102720 | Interval: 300s | Total Template Pesan: 3
2026-06-28 22:28:53 | INFO    | Pesan berhasil terkirim ke channel 1520800003491102720.
```

---

## 🔄 Menjalankan 24/7 di Background (VPS / Server)

Agar bot tetap berjalan meskipun sesi terminal atau koneksi SSH ditutup, Anda dapat menggunakan salah satu metode berikut:

### Metode A: Menggunakan `nohup` (Sederhana)

```bash
nohup python3 main.py > /dev/null 2>&1 &
```

### Metode B: Menggunakan `systemd` (Direkomendasikan untuk Production)

Buat berkas layanan di `/etc/systemd/system/discordbot.service`:

```ini
[Unit]
Description=Discord Auto Message Bot Service
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/path/to/discord-auto-messeger
ExecStart=/usr/bin/python3 /path/to/discord-auto-messeger/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Aktifkan dan jalankan service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable discordbot
sudo systemctl start discordbot
```

---

## 📋 Referensi Konfigurasi

| Parameter            | Tipe    | Deskripsi                                                                     |
| :------------------- | :------ | :---------------------------------------------------------------------------- |
| `DISCORD_TOKEN`      | String  | Token resmi Bot Discord. Otomatis menambahkan prefix `Bot ` jika belum ada.   |
| `DISCORD_CHANNEL_ID` | String  | ID unik dari Channel Discord tempat pesan akan diposting.                     |
| `interval_seconds`   | Integer | Waktu penundaan (dalam detik) antar pengiriman pesan (misal `300` = 5 menit). |
| `messages`           | Array   | Daftar template string pesan yang akan dipilih secara acak (_random choice_). |

---

## 📄 Lisensi

Proyek ini didistribusikan di bawah lisensi **MIT License**. Lihat berkas `LICENSE` untuk informasi lebih lanjut.
