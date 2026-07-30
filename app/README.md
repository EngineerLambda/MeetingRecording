# 🎙️ Automated Meeting Merging & Transcription App

A Streamlit web application that takes multitrack Discord meeting archives (like `.zip` files from Craig Bot containing `.aac` tracks), merges them into voice-optimized `.mp3` files using `ffmpeg`, and generates accurate, speaker-labeled transcripts.

## ✨ Features

- **Dual Transcription Engines**:
  - **Groq Whisper (Recommended for Craig Archives)**: Transcribes each individual `.aac` user track in parallel using `whisper-large-v3`, completely eliminating API timeouts and using the `.aac` filenames (Discord usernames) as 100% accurate speaker labels.
  - **Deepgram Nova-3**: Transcribes the merged `.mp3` file with native AI diarization.
- **100% Stateless Architecture**: No audio or transcript files are ever saved to the server's disk! All processing happens in ephemeral memory/temporary directories that vanish immediately after processing.
- **Automated Audio Merging**: Under the hood, the app uses `ffmpeg` (`amix` filter) to merge multi-track audio into a clean, voice-optimized (16kHz, mono, 32kbps) `.mp3` file.
- **Instant Browser Downloads**: Provides direct UI download buttons for both the transcript (`.txt`) and the merged audio (`.mp3`).
- **Granular Timing & Status**: Real-time progress spinners and elapsed time reporting for Unzipping, Merging, and Transcribing.

---

## 🚀 How to Deploy on Streamlit Community Cloud (Free)

### Step 1: Push to GitHub
1. Initialize a Git repository inside this directory (make sure `.gitignore` is present so you don't commit audio files or secrets!):
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   ```
2. Create a new repository on GitHub and push this code:
   ```bash
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
   git push -u origin main
   ```

### Step 2: Deploy on Streamlit Cloud
1. Go to [share.streamlit.io](https://share.streamlit.io/) and log in with your GitHub account.
2. Click **New app**.
3. Select your GitHub repository, branch (`main`), and main file path (`app.py`).
4. **Before clicking Deploy**, click on **Advanced settings...** -> **Secrets**, and paste your API keys in TOML format:
   ```toml
   APP_ACCESS_KEY = "L4M3D4"
   DEEPGRAM_API_KEY = "1bce09f1aec84385c2879c667e65b28a2a2bcb7f"
   GROQ_API_KEY = "your_groq_api_key_here"
   ```
5. Click **Deploy!**

> **Note on dependencies**: Streamlit Cloud will automatically detect `requirements.txt` (for Python packages) and `packages.txt` (to install Linux system `ffmpeg`).

---

## 💻 Running Locally

To run this application on your local machine:
```bash
# Install Python dependencies
pip install -r requirements.txt

# Start the Streamlit app
streamlit run app.py
```
*Locally, your API keys can be stored inside `.streamlit/secrets.toml`.*
