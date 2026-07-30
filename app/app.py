import streamlit as st
import transcriber
import os
import time
import subprocess
import datetime
import zipfile
import shutil
import glob
import tempfile

def format_time(seconds):
    if seconds < 60:
        return f"{seconds:.2f} seconds"
    minutes = int(seconds // 60)
    secs = seconds % 60
    return f"{minutes} minute{'s' if minutes != 1 else ''} and {secs:.2f} seconds"

def get_ffmpeg_path():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"

st.set_page_config(page_title="Meeting Transcriber", page_icon="🎙️", layout="wide")

# Authentication Check
st.sidebar.header("🔒 Authentication")
expected_key = transcriber.get_secret("APP_ACCESS_KEY", "")
user_key = st.sidebar.text_input("Enter Access Key", type="password", help="Enter the secret key to unlock the application.")

if user_key != expected_key:
    st.title("🎙️ Automated Meeting Merging & Transcription")
    st.warning("🔒 This application is protected. Please enter the correct Access Key in the sidebar to unlock the transcriber.")
    st.stop()

# Sidebar Configuration
st.sidebar.header("⚙️ Configuration")
engine_choice = st.sidebar.selectbox(
    "Transcription Engine",
    [
        "Deepgram Nova-3 (Combined Audio & Diarization - Recommended)",
        "Groq Whisper (Individual Craig Tracks)"
    ],
    help="Deepgram Nova-3 transcribes the merged audio file with native AI diarization. Groq Whisper transcribes each individual .aac track from Craig Bot in parallel."
)

st.title("🎙️ Automated Meeting Merging & Transcription")
st.markdown("Upload your meeting ZIP (containing AAC files). The app will extract, merge the audio, transcribe using your selected engine, and present download buttons. **100% Stateless: no files are stored on the server.**")

uploaded_file = st.file_uploader("Upload meeting recording archive (.zip)", type=["zip"])

if uploaded_file is not None:
    if st.button("Process & Transcribe", type="primary"):
        
        today_str = datetime.datetime.now().strftime("%d_%m_%Y")
        merged_mp3_name = f"meeting_{today_str}.mp3"
        transcript_filename = f"meeting_{today_str}.txt"
        
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                zip_path = os.path.join(tmpdir, uploaded_file.name)
                extract_dir = os.path.join(tmpdir, "extracted")
                merged_mp3_path = os.path.join(tmpdir, merged_mp3_name)
                
                # 1. Unzipping
                with st.spinner("Unzipping..."):
                    t0 = time.time()
                    with open(zip_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    
                    os.makedirs(extract_dir, exist_ok=True)
                    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                        zip_ref.extractall(extract_dir)
                    t1 = time.time()
                    st.success(f"Unzipped in {format_time(t1 - t0)}")
                
                # 2. Merging audio with ffmpeg
                with st.spinner("Merging audio with ffmpeg..."):
                    t2 = time.time()
                    
                    aac_files = glob.glob(os.path.join(extract_dir, "*.aac"))
                    if not aac_files:
                        aac_files = glob.glob(os.path.join(extract_dir, "*", "*.aac"))
                    
                    if not aac_files:
                        st.error("No .aac files found in the extracted directory.")
                        st.stop()
                    
                    num_files = len(aac_files)
                    
                    # Build ffmpeg command (Voice Optimized: 16kHz, mono, 32k bitrate)
                    ffmpeg_args = [get_ffmpeg_path(), "-y"]
                    for file in aac_files:
                        ffmpeg_args.extend(["-i", file])
                    
                    ffmpeg_args.extend([
                        "-filter_complex", f"amix=inputs={num_files}:duration=longest,dynaudnorm",
                        "-ar", "16000",
                        "-ac", "1",
                        "-b:a", "32k",
                        merged_mp3_path
                    ])
                    
                    result = subprocess.run(ffmpeg_args, capture_output=True, text=True)
                    
                    if result.returncode != 0:
                        st.error(f"Error during audio merge:\n\n{result.stderr}")
                        st.stop()
                    
                    t3 = time.time()
                    st.success(f"Merged successful in {format_time(t3 - t2)}")
                
                # 3. Transcribing
                with st.spinner(f"Transcribing with {engine_choice.split(' ')[0]}..."):
                    t4 = time.time()
                    
                    if "Groq" in engine_choice:
                        formatted_text = transcriber.transcribe_groq_tracks(aac_files)
                    else:
                        with open(merged_mp3_path, "rb") as f:
                            audio_bytes = f.read()
                        formatted_text = transcriber.transcribe_deepgram(audio_bytes, "audio/mp3")
                    
                    t5 = time.time()
                    st.success(f"Transcription done in {format_time(t5 - t4)}")
                
                # Load audio bytes into memory before temporary directory is cleaned up
                with open(merged_mp3_path, "rb") as f:
                    mp3_bytes = f.read()

            # --- Presentation (Outside tempdir block, completely stateless in memory) ---
            st.success("🎉 Processing complete! Download your files below.")
            
            col1, col2 = st.columns(2)
            with col1:
                st.download_button(
                    label="📥 Download Transcript (.txt)",
                    data=formatted_text,
                    file_name=transcript_filename,
                    mime="text/plain",
                    use_container_width=True
                )
            with col2:
                st.download_button(
                    label="📥 Download Merged Audio (.mp3)",
                    data=mp3_bytes,
                    file_name=merged_mp3_name,
                    mime="audio/mp3",
                    use_container_width=True
                )
                
            st.subheader("🔊 Audio Preview")
            st.audio(mp3_bytes)
            
            st.subheader("📝 Transcript Preview")
            st.text_area("Results", value=formatted_text, height=400, label_visibility="collapsed")
            
        except Exception as e:
            st.error(f"An error occurred: {str(e)}")
