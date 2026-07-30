import requests
import json
import os
import streamlit as st

def get_secret(key, default=""):
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    return os.environ.get(key, default)

def transcribe_deepgram(audio_bytes, mimetype="audio/mp3"):
    api_key = get_secret("DEEPGRAM_API_KEY", "")
    if not api_key or api_key == "1bce09f1aec84385c2879c667e65b28a2a2bcb7f_placeholder":
        raise Exception("DEEPGRAM_API_KEY is not set in .streamlit/secrets.toml or environment.")
        
    url = "https://api.deepgram.com/v1/listen?diarize=true&punctuate=true&utterances=true&model=nova-3"
    headers = {
        "Authorization": f"Token {api_key}",
        "Content-Type": mimetype
    }
    
    response = requests.post(url, headers=headers, data=audio_bytes)
    
    if response.status_code != 200:
        raise Exception(f"Deepgram API Error: {response.status_code} - {response.text}")
        
    return format_deepgram_transcript(response.json())

def format_deepgram_transcript(deepgram_response):
    if "results" not in deepgram_response or "utterances" not in deepgram_response["results"]:
        results = deepgram_response.get("results", {})
        utterances = results.get("utterances", [])
        if not utterances:
            try:
                text = deepgram_response["results"]["channels"][0]["alternatives"][0]["transcript"]
                return f"[00:00:00][Speaker A] {text}"
            except KeyError:
                return "No speech detected or utterances not returned."
            
    utterances = deepgram_response["results"]["utterances"]
    formatted_lines = []
    
    for utt in utterances:
        speaker = utt.get("speaker", 0)
        speaker_label = f"Speaker {chr(65 + speaker)}"
        
        start_time = utt.get("start", 0.0)
        hours = int(start_time // 3600)
        minutes = int((start_time % 3600) // 60)
        seconds = int(start_time % 60)
        time_str = f"[{hours:02d}:{minutes:02d}:{seconds:02d}]"
        
        transcript = utt.get("transcript", "").strip()
        if transcript:
            line = f"{time_str}[{speaker_label}] {transcript}"
            formatted_lines.append(line)
        
    return "\n\n".join(formatted_lines)

def transcribe_groq_tracks(aac_files_list):
    api_key = get_secret("GROQ_API_KEY", "")
    if not api_key or api_key == "your_groq_api_key_here":
        raise Exception("GROQ_API_KEY is not set in .streamlit/secrets.toml. Please add your Groq API key to use Groq Whisper.")
        
    url = "https://api.groq.com/openai/v1/audio/transcriptions"
    headers = {
        "Authorization": f"Bearer {api_key}"
    }
    
    all_segments = []
    
    for filepath in aac_files_list:
        # Get speaker name from filename (e.g. "Craig#1234.aac" -> "Craig#1234")
        speaker_name = os.path.splitext(os.path.basename(filepath))[0]
        
        with open(filepath, "rb") as f:
            files = {
                "file": (os.path.basename(filepath), f, "audio/aac")
            }
            data = {
                "model": "whisper-large-v3",
                "response_format": "verbose_json",
                "timestamp_granularities[]": "segment"
            }
            
            response = requests.post(url, headers=headers, files=files, data=data)
            
            if response.status_code != 200:
                raise Exception(f"Groq API Error on {filepath}: {response.status_code} - {response.text}")
                
            res_json = response.json()
            segments = res_json.get("segments", [])
            
            # If segments not returned, fallback to full text at 00:00:00
            if not segments and res_json.get("text"):
                all_segments.append({
                    "start": 0.0,
                    "speaker": speaker_name,
                    "text": res_json["text"].strip()
                })
            else:
                for seg in segments:
                    all_segments.append({
                        "start": float(seg.get("start", 0.0)),
                        "speaker": speaker_name,
                        "text": seg.get("text", "").strip()
                    })
    
    # Sort all segments chronologically by start time
    all_segments.sort(key=lambda x: x["start"])
    
    formatted_lines = []
    for seg in all_segments:
        start_time = seg["start"]
        hours = int(start_time // 3600)
        minutes = int((start_time % 3600) // 60)
        seconds = int(start_time % 60)
        time_str = f"[{hours:02d}:{minutes:02d}:{seconds:02d}]"
        
        text = seg["text"]
        if text:
            line = f"{time_str}[{seg['speaker']}] {text}"
            formatted_lines.append(line)
            
    return "\n\n".join(formatted_lines)
