from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import os
import shutil
from datetime import datetime
from typing import List
import uvicorn

app = FastAPI(title="Audio Recorder API", version="1.0.0")

# Create uploads directory
UPLOAD_DIR = 'recordings'
os.makedirs(UPLOAD_DIR, exist_ok=True)

class WebAudioRecorder:
    def __init__(self):
        self.recordings = {}
        
    def save_audio_file(self, file: UploadFile, user_id: str = None):
        """Save uploaded audio file"""
        try:
            # Generate unique filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            user_prefix = f"{user_id}_" if user_id else ""
            
            # Get file extension from original filename or default to webm
            file_ext = file.filename.split('.')[-1] if '.' in file.filename else 'webm'
            filename = f"{user_prefix}recording_{timestamp}.{file_ext}"
            filepath = os.path.join(UPLOAD_DIR, filename)
            
            # Save the uploaded file
            with open(filepath, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            return filename, filepath
        except Exception as e:
            print(f"Error saving audio: {e}")
            return None, None
    
    def get_recordings(self):
        """Get list of all recordings"""
        try:
            recordings = []
            for filename in os.listdir(UPLOAD_DIR):
                if filename.lower().endswith(('.wav', '.webm', '.mp3', '.m4a')):
                    filepath = os.path.join(UPLOAD_DIR, filename)
                    size = os.path.getsize(filepath)
                    modified = datetime.fromtimestamp(os.path.getmtime(filepath))
                    recordings.append({
                        'filename': filename,
                        'size': size,
                        'size_kb': round(size / 1024, 1),
                        'modified': modified.strftime("%Y-%m-%d %H:%M:%S")
                    })
            
            # Sort by modification time (newest first)
            recordings.sort(key=lambda x: x['modified'], reverse=True)
            return recordings
        except Exception as e:
            print(f"Error getting recordings: {e}")
            return []

recorder = WebAudioRecorder()

# HTML template with JavaScript audio recorder
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>FastAPI Audio Recorder</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
            max-width: 900px; 
            margin: 0 auto; 
            padding: 20px; 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: #333;
        }
        
        .container {
            background: white;
            padding: 30px;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        
        h1 { 
            text-align: center; 
            color: #4a5568; 
            margin-bottom: 30px;
            font-size: 2.5em;
        }
        
        .controls {
            text-align: center;
            margin-bottom: 30px;
            padding: 20px;
            background: #f7fafc;
            border-radius: 10px;
        }
        
        .button { 
            padding: 12px 24px; 
            margin: 8px; 
            font-size: 16px; 
            cursor: pointer; 
            border: none;
            border-radius: 25px;
            transition: all 0.3s ease;
            font-weight: 600;
        }
        
        .button:hover { 
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        }
        
        .record { 
            background: linear-gradient(45deg, #ff6b6b, #ee5a24); 
            color: white; 
        }
        
        .stop { 
            background: linear-gradient(45deg, #4ecdc4, #44a08d); 
            color: white; 
        }
        
        .refresh { 
            background: linear-gradient(45deg, #3742fa, #2f3542); 
            color: white; 
        }
        
        .button:disabled {
            background: #cbd5e0;
            cursor: not-allowed;
            transform: none;
        }
        
        #status { 
            font-weight: bold; 
            margin: 20px 0; 
            padding: 15px;
            text-align: center;
            border-radius: 8px;
            background: #e2e8f0;
        }
        
        .status-recording { background: #fed7d7 !important; color: #c53030; }
        .status-success { background: #c6f6d5 !important; color: #2d7d32; }
        .status-error { background: #fed7d7 !important; color: #c53030; }
        
        .recordings-section {
            margin-top: 30px;
        }
        
        .recording-item { 
            padding: 20px; 
            border: 1px solid #e2e8f0; 
            margin: 10px 0; 
            border-radius: 10px;
            background: #f8fafc;
            transition: all 0.3s ease;
        }
        
        .recording-item:hover {
            border-color: #667eea;
            box-shadow: 0 2px 10px rgba(102, 126, 234, 0.1);
        }
        
        .recording-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }
        
        .recording-title {
            font-weight: 600;
            color: #2d3748;
            font-size: 1.1em;
        }
        
        .recording-meta {
            color: #718096;
            font-size: 0.9em;
        }
        
        .audio-player { 
            margin: 15px 0; 
            width: 100%;
            background: white;
            border-radius: 25px;
            padding: 5px;
        }
        
        .no-recordings {
            text-align: center;
            color: #718096;
            font-style: italic;
            padding: 40px;
        }
        
        @media (max-width: 600px) {
            body { padding: 10px; }
            .container { padding: 20px; }
            h1 { font-size: 2em; }
            .recording-header { flex-direction: column; align-items: flex-start; }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎙️ FastAPI Audio Recorder</h1>
        
        <div class="controls">
            <button id="recordBtn" class="button record">🔴 Start Recording</button>
            <button id="stopBtn" class="button stop" disabled>⏹️ Stop Recording</button>
            <button id="refreshBtn" class="button refresh">🔄 Refresh List</button>
        </div>
        
        <div id="status">Ready to record - Click "Start Recording" and allow microphone access</div>
        
        <div class="recordings-section">
            <h2>📝 Your Recordings</h2>
            <div id="recordings"></div>
        </div>
    </div>

    <script>
        let mediaRecorder;
        let audioChunks = [];
        let stream;
        let recordingStartTime;
        
        const recordBtn = document.getElementById('recordBtn');
        const stopBtn = document.getElementById('stopBtn');
        const refreshBtn = document.getElementById('refreshBtn');
        const status = document.getElementById('status');
        const recordings = document.getElementById('recordings');
        
        // Request microphone permission and setup
        async function setupAudio() {
            try {
                stream = await navigator.mediaDevices.getUserMedia({ 
                    audio: {
                        sampleRate: 44100,
                        channelCount: 1,
                        echoCancellation: true,
                        noiseSuppression: true,
                        autoGainControl: true
                    } 
                });
                updateStatus("🎤 Microphone ready - Click Start Recording!", "");
            } catch (err) {
                updateStatus(`❌ Microphone access denied: ${err.message}`, "status-error");
                recordBtn.disabled = true;
            }
        }
        
        function updateStatus(message, className = "") {
            status.textContent = message;
            status.className = className;
        }
        
        // Start recording
        recordBtn.addEventListener('click', async () => {
            if (!stream) {
                await setupAudio();
                if (!stream) return;
            }
            
            audioChunks = [];
            recordingStartTime = Date.now();
            
            // Use WebM with Opus codec for better compression
            const options = { mimeType: 'audio/webm;codecs=opus' };
            if (!MediaRecorder.isTypeSupported(options.mimeType)) {
                options.mimeType = 'audio/webm';
            }
            
            mediaRecorder = new MediaRecorder(stream, options);
            
            mediaRecorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    audioChunks.push(event.data);
                }
            };
            
            mediaRecorder.onstop = async () => {
                const audioBlob = new Blob(audioChunks, { type: mediaRecorder.mimeType });
                const duration = ((Date.now() - recordingStartTime) / 1000).toFixed(1);
                updateStatus(`Processing ${duration}s recording...`, "");
                await uploadAudio(audioBlob);
                loadRecordings();
            };
            
            mediaRecorder.start(1000); // Collect data every second
            recordBtn.disabled = true;
            stopBtn.disabled = false;
            updateStatus("🔴 Recording... Click Stop when finished", "status-recording");
        });
        
        // Stop recording
        stopBtn.addEventListener('click', () => {
            if (mediaRecorder && mediaRecorder.state === 'recording') {
                mediaRecorder.stop();
                recordBtn.disabled = false;
                stopBtn.disabled = true;
                updateStatus("⏳ Stopping recording...", "");
            }
        });
        
        // Upload audio to server
        async function uploadAudio(audioBlob) {
            const formData = new FormData();
            formData.append('file', audioBlob, 'recording.webm');
            
            try {
                const response = await fetch('/upload-audio/', {
                    method: 'POST',
                    body: formData
                });
                
                const result = await response.json();
                if (result.success) {
                    updateStatus(`✅ Recording saved: ${result.filename}`, "status-success");
                } else {
                    updateStatus(`❌ Error: ${result.message}`, "status-error");
                }
            } catch (err) {
                updateStatus(`❌ Upload failed: ${err.message}`, "status-error");
            }
        }
        
        // Load and display recordings
        async function loadRecordings() {
            try {
                const response = await fetch('/recordings/');
                const data = await response.json();
                
                recordings.innerHTML = '';
                
                if (data.recordings.length === 0) {
                    recordings.innerHTML = '<div class="no-recordings">No recordings yet. Start recording to see your audio files here!</div>';
                    return;
                }
                
                data.recordings.forEach(recording => {
                    const div = document.createElement('div');
                    div.className = 'recording-item';
                    div.innerHTML = `
                        <div class="recording-header">
                            <div class="recording-title">🎵 ${recording.filename}</div>
                            <div class="recording-meta">${recording.size_kb}KB</div>
                        </div>
                        <div class="recording-meta">📅 ${recording.modified}</div>
                        <audio controls class="audio-player" preload="metadata">
                            <source src="/play/${recording.filename}" type="audio/webm">
                            <source src="/play/${recording.filename}" type="audio/wav">
                            Your browser does not support audio playback.
                        </audio>
                    `;
                    recordings.appendChild(div);
                });
            } catch (err) {
                recordings.innerHTML = '<div class="no-recordings">❌ Error loading recordings</div>';
                console.error('Error loading recordings:', err);
            }
        }
        
        // Refresh recordings
        refreshBtn.addEventListener('click', () => {
            updateStatus("🔄 Refreshing recordings...", "");
            loadRecordings().then(() => {
                updateStatus("✅ Recordings refreshed!", "status-success");
                setTimeout(() => updateStatus("Ready to record", ""), 2000);
            });
        });
        
        // Initialize
        setupAudio();
        loadRecordings();
        
        // Handle page visibility changes
        document.addEventListener('visibilitychange', () => {
            if (document.hidden && mediaRecorder && mediaRecorder.state === 'recording') {
                // Optionally pause recording when page is hidden
                console.log('Page hidden while recording');
            }
        });
    </script>
</body>
</html>
'''

@app.get("/", response_class=HTMLResponse)
async def get_recorder():
    """Serve the audio recorder web interface"""
    return HTML_TEMPLATE

@app.post("/upload-audio/")
async def upload_audio(file: UploadFile = File(...)):
    """Upload and save audio recording"""
    try:
        # Validate file type
        if not file.content_type.startswith('audio/'):
            raise HTTPException(status_code=400, detail="File must be an audio file")
        
        # Save the audio file
        filename, filepath = recorder.save_audio_file(file)
        
        if filename:
            file_size = os.path.getsize(filepath)
            return {
                "success": True,
                "filename": filename,
                "size": file_size,
                "message": f"Audio saved successfully as {filename}"
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to save audio file")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading audio: {str(e)}")

@app.get("/recordings/")
async def get_recordings():
    """Get list of all recordings"""
    try:
        recordings = recorder.get_recordings()
        return {
            "success": True,
            "recordings": recordings,
            "count": len(recordings)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving recordings: {str(e)}")

@app.get("/play/{filename}")
async def play_recording(filename: str):
    """Stream audio file for playback"""
    try:
        filepath = os.path.join(UPLOAD_DIR, filename)
        
        if not os.path.exists(filepath):
            raise HTTPException(status_code=404, detail="Recording not found")
        
        # Determine media type based on file extension
        media_type = "audio/webm"
        if filename.lower().endswith('.wav'):
            media_type = "audio/wav"
        elif filename.lower().endswith('.mp3'):
            media_type = "audio/mpeg"
        elif filename.lower().endswith('.m4a'):
            media_type = "audio/mp4"
        
        return FileResponse(
            filepath, 
            media_type=media_type,
            filename=filename
        )
        
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Recording file not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error playing recording: {str(e)}")

@app.delete("/recordings/{filename}")
async def delete_recording(filename: str):
    """Delete a recording"""
    try:
        filepath = os.path.join(UPLOAD_DIR, filename)
        
        if not os.path.exists(filepath):
            raise HTTPException(status_code=404, detail="Recording not found")
        
        os.remove(filepath)
        return {
            "success": True,
            "message": f"Recording {filename} deleted successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting recording: {str(e)}")

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Audio Recorder API",
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    print("🎙️ Starting FastAPI Audio Recorder Server...")
    print("📱 Open your browser and go to: http://localhost:8000")
    print("🎤 Make sure to allow microphone access when prompted!")
    print("\n📋 API Endpoints:")
    print("  • GET  /          - Web interface")
    print("  • POST /upload-audio/ - Upload recording")
    print("  • GET  /recordings/   - List recordings")
    print("  • GET  /play/{filename} - Play recording")
    print("  • DELETE /recordings/{filename} - Delete recording")
    print("  • GET  /health    - Health check")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)