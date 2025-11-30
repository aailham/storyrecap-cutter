# StoryRecap Cutter 🎬✂️

Aplikasi desktop berbasis Python untuk memotong video secara otomatis berdasarkan naskah alur cerita yang digenerate oleh AI (Gemini).

## Fitur Utama ✨

*   **AI Script Generation**: Membuat naskah alur cerita film (Recap) dengan berbagai tone (Jenaka, Misterius, Action, dll) menggunakan Google Gemini AI.
*   **Smart Video Cutter**: Memotong video secara otomatis berdasarkan timestamp yang direkomendasikan AI.
*   **Progress Bar**: Indikator proses yang detail dengan persentase.
*   **Manual Prompt Editing**: Edit prompt AI sebelum generate naskah.
*   **Auto-Resume**: Bisa generate ulang naskah tanpa perlu upload ulang video.
*   **Text Overlay**: Menambahkan judul clickbait pada thumbnail (Opsional).

## Cara Install & Menjalankan (Development) 🛠️

Jika Anda ingin menjalankan source code Python-nya langsung:

1.  **Clone Repository**
    ```bash
    git clone https://github.com/aailham/storyrecap-cutter.git
    cd storyrecap-cutter
    ```

2.  **Buat Virtual Environment**
    ```bash
    python3 -m venv venv
    source venv/bin/activate  # Mac/Linux
    # venv\Scripts\activate   # Windows
    ```

3.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Jalankan Aplikasi**
    ```bash
    python main.py
    ```

## Cara Build Aplikasi (.app / .exe) 📦

Untuk membuat aplikasi standalone:

**macOS:**
```bash
./build_app.sh
```
Aplikasi akan muncul di folder `dist/StoryRecap Cutter.app`.

**Windows:**
Gunakan PyInstaller di Windows:
```cmd
pyinstaller --onefile --windowed --icon=app_icon.ico --add-data "gemini_client.py;." main.py
```

## Konfigurasi ⚙️

*   **Gemini API Key**: Diperlukan untuk fitur AI. Dapatkan di [Google AI Studio](https://aistudio.google.com/). Masukkan key di menu Settings aplikasi.

## Lisensi 📄

Private / Proprietary.
