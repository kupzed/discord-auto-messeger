#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
Discord Auto Message Bot (Production-Ready & Robust Version)
==============================================================================
Deskripsi : Bot otomatis posting ke channel Discord berkala dengan 0 eksternal dependency.
Fitur     :
  - Native Environment Variable Loader (.env support tanpa library tambahan)
  - Rate Limit Handling (HTTP 429) dengan automatic retry & backoff
  - Graceful Shutdown (Interruptible sleep untuk respon Ctrl+C seketika)
  - Templating Dinamis ({now} untuk waktu, {counter} untuk jumlah pesan terkirim)
  - Clean & Modular Architecture
==============================================================================
"""

import http.client
import json
import logging
import os
import random
import sys
import time
from datetime import datetime
from logging.handlers import RotatingFileHandler

# Path Direktori Utama
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")
CFG_PATH = os.path.join(BASE_DIR, "config.json")
LOG_PATH = os.path.join(BASE_DIR, "bot.log")


# ==============================================================================
# 1. SETUP LOGGING
# ==============================================================================
def setup_logger() -> logging.Logger:
    """
    Mengkonfigurasi sistem logging dengan 2 handler:
    1. RotatingFileHandler: Menyimpan log ke bot.log (max 1MB, rotasi 3 file).
    2. StreamHandler: Menampilkan log ke konsol/stdout.
    """
    logger = logging.getLogger("discordbot")
    logger.setLevel(logging.INFO)

    # Prevent duplicate handlers if re-initialized
    if logger.hasHandlers():
        logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(message)s", "%Y-%m-%d %H:%M:%S"
    )

    # File handler with rotation
    fh = RotatingFileHandler(
        LOG_PATH, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    # Console handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    return logger


log = setup_logger()


# ==============================================================================
# 2. ENVIRONMENT VARIABLE & CONFIG LOADER
# ==============================================================================
def load_env_file(filepath: str = ENV_PATH) -> None:
    """
    Membaca file .env secara native tanpa library eksternal (python-dotenv)
    dan menginjeksikannya ke os.environ jika belum terdefinisi.
    """
    if not os.path.exists(filepath):
        log.warning(f"File {filepath} tidak ditemukan. Menggunakan environment variable sistem.")
        return

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                # Abaikan baris kosong dan komentar
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, value = line.split("=", 1)
                    key = key.strip()
                    # Bersihkan tanda petik jika ada
                    value = value.strip().strip('"').strip("'")
                    if key and key not in os.environ:
                        os.environ[key] = value
    except Exception as e:
        log.error(f"Gagal membaca file .env: {e}")


def load_config():
    """
    Membaca kredensial dari Environment Variables dan konfigurasi bot
    dari file config.json (struktur flat).
    """
    # Load environment variables terlebih dahulu
    load_env_file()

    token = (os.getenv("DISCORD_TOKEN") or "").strip()
    channel_id = (os.getenv("DISCORD_CHANNEL_ID") or "").strip()

    # Validasi Kredensial Sensitif
    if not token or not channel_id:
        raise ValueError(
            "Kredensial tidak lengkap! Pastikan 'DISCORD_TOKEN' dan 'DISCORD_CHANNEL_ID' "
            "telah diset di file .env atau Environment Variable."
        )

    # Otomatis tambahkan prefix "Bot " jika belum ada (sesuai spesifikasi Bot API)
    if not token.lower().startswith("bot "):
        log.info('Menambahkan prefix "Bot " ke token secara otomatis.')
        token = "Bot " + token

    # Membaca config.json untuk data non-sensitif
    if not os.path.exists(CFG_PATH):
        raise FileNotFoundError(f"File konfigurasi {CFG_PATH} tidak ditemukan.")

    with open(CFG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    interval = int(cfg.get("interval_seconds", 300))
    messages = cfg.get("messages", [])

    if not isinstance(messages, list) or len(messages) == 0:
        messages = ["Hello from Discord Auto Message Bot! [{now}]"]

    return channel_id, token, messages, interval


# ==============================================================================
# 3. HTTP NETWORK HELPERS & MESSAGE SENDER (WITH RATE LIMIT RETRY)
# ==============================================================================
def get_headers(token: str) -> dict:
    """Mengembalikan HTTP Header standar untuk Discord API v10."""
    return {
        "Content-Type": "application/json",
        "User-Agent": "DiscordBot (https://github.com, v1.0.0)",
        "Authorization": token,
    }


def render_message(template: str, counter: int) -> str:
    """
    Mengganti placeholder dinamis pada template pesan:
      - {now}     : Waktu saat ini (YYYY-MM-DD HH:MM:SS)
      - {counter} : Urutan jumlah pesan yang berhasil terkirim
    """
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return template.replace("{now}", now_str).replace("{counter}", str(counter))


def send_message(channel_id: str, token: str, content: str, retry_count: int = 0) -> bool:
    """
    Mengirim pesan HTTP POST ke Discord API v10.
    Menangani HTTP 429 (Rate Limit) dengan membaca header/body retry_after
    dan melakukan penundaan serta percobaan ulang otomatis (retry).
    """
    max_retries = 5
    if retry_count > max_retries:
        log.error("Batas maksimum retry tercapai. Gagal mengirim pesan.")
        return False

    body = json.dumps({"content": content, "tts": False})
    headers = get_headers(token)
    conn = http.client.HTTPSConnection("discord.com", 443, timeout=30)

    try:
        conn.request(
            "POST",
            f"/api/v10/channels/{channel_id}/messages",
            body=body,
            headers=headers,
        )
        resp = conn.getresponse()
        resp_body = resp.read()

        # HTTP Status 2xx: Sukses
        if 200 <= resp.status < 300:
            log.info("Pesan berhasil terkirim ke channel %s.", channel_id)
            return True

        # HTTP Status 429: Rate Limited
        elif resp.status == 429:
            retry_after = 5.0  # Default fallback jika gagal parsing
            try:
                data = json.loads(resp_body.decode("utf-8"))
                retry_after = float(data.get("retry_after", 5.0))
            except Exception:
                retry_header = resp.getheader("Retry-After")
                if retry_header:
                    retry_after = float(retry_header)

            log.warning(
                "Terkena Rate Limit (HTTP 429)! Tidur selama %.2f detik sebelum coba lagi (Retry #%d)...",
                retry_after,
                retry_count + 1,
            )
            time.sleep(retry_after)
            # Percobaan ulang (Recursive Retry)
            return send_message(channel_id, token, content, retry_count + 1)

        # HTTP Status Lainnya (Error Client/Server)
        else:
            snippet = (resp_body[:300] if resp_body else b"").decode(errors="ignore")
            log.error(
                "Gagal mengirim pesan! HTTP %s %s | Response: %s",
                resp.status,
                resp.reason,
                snippet,
            )
            return False

    except Exception as e:
        log.exception("Terjadi kesalahan koneksi/network saat mengirim pesan: %s", e)
        return False
    finally:
        try:
            conn.close()
        except Exception:
            pass


# ==============================================================================
# 4. RESPONSIVE / INTERRUPTIBLE SLEEP & MAIN LOOP
# ==============================================================================
def interruptible_sleep(seconds: float) -> None:
    """
    Tidur selama 'seconds' detik secara bertahap dalam interval kecil (0.5 detik).
    Memungkinkan bot merespons sinyal interupsi (Ctrl+C) secara instan tanpa tertahan.
    """
    step = 0.5
    elapsed = 0.0
    while elapsed < seconds:
        time.sleep(min(step, seconds - elapsed))
        elapsed += step


def main():
    log.info("=== Memulai Discord Auto Message Bot ===")
    
    try:
        channel_id, token, messages, interval = load_config()
    except Exception as e:
        log.critical("Gagal memuat konfigurasi awal: %s", e)
        sys.exit(1)

    log.info(
        "Konfigurasi dimuat | Channel ID: %s | Interval: %ds | Total Template Pesan: %d",
        channel_id,
        interval,
        len(messages),
    )

    message_counter = 1  # Counter pesan terkirim

    while True:
        try:
            # Pilih template pesan secara acak
            template = random.choice(messages)
            content = render_message(template, message_counter)
            
            # Kirim pesan
            success = send_message(channel_id, token, content)
            if success:
                message_counter += 1

        except Exception as e:
            log.exception("Kesalahan tak terduga dalam main loop: %s", e)

        # Tidur responsif sebelum iterasi berikutnya
        interruptible_sleep(interval)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log.info("Bot dihentikan oleh pengguna (KeyboardInterrupt / Ctrl+C). Sampai jumpa!")
        sys.exit(0)
