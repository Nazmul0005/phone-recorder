import pyaudio
import wave
import threading
import time
from datetime import datetime

class AudioRecorder:
    def __init__(self):
        # Audio configuration
        self.chunk = 1024  # Record in chunks of 1024 samples
        self.sample_format = pyaudio.paInt16  # 16 bits per sample
        self.channels = 2  # Stereo recording
        self.fs = 44100  # Sample rate (44.1kHz - CD quality)
        
        self.p = pyaudio.PyAudio()
        self.recording = False
        self.frames = []
        
    def start_recording(self):
        """Start recording audio"""
        if self.recording:
            print("Already recording!")
            return
            
        print("Recording started... Press Enter to stop.")
        self.recording = True
        self.frames = []
        
        # Open stream for recording
        self.stream = self.p.open(format=self.sample_format,
                                channels=self.channels,
                                rate=self.fs,
                                frames_per_buffer=self.chunk,
                                input=True)
        
        # Start recording in a separate thread
        self.record_thread = threading.Thread(target=self._record)
        self.record_thread.start()
    
    def _record(self):
        """Internal method to handle recording"""
        while self.recording:
            data = self.stream.read(self.chunk)
            self.frames.append(data)
    
    def stop_recording(self):
        """Stop recording and save to file"""
        if not self.recording:
            print("Not currently recording!")
            return
            
        self.recording = False
        self.record_thread.join()
        
        # Stop and close the stream
        self.stream.stop_stream()
        self.stream.close()
        
        print("Recording stopped.")
        return self._save_recording()
    
    def _save_recording(self):
        """Save recorded audio to WAV file"""
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"recording_{timestamp}.wav"
        
        # Save the recorded data as a WAV file
        wf = wave.open(filename, 'wb')
        wf.setnchannels(self.channels)
        wf.setsampwidth(self.p.get_sample_size(self.sample_format))
        wf.setframerate(self.fs)
        wf.writeframes(b''.join(self.frames))
        wf.close()
        
        print(f"Recording saved as: {filename}")
        return filename
    
    def play_recording(self, filename):
        """Play back a recorded audio file"""
        try:
            # Open the audio file
            wf = wave.open(filename, 'rb')
            
            # Create output stream
            stream = self.p.open(format=self.p.get_format_from_width(wf.getsampwidth()),
                               channels=wf.getnchannels(),
                               rate=wf.getframerate(),
                               output=True)
            
            print(f"Playing: {filename}")
            
            # Play the audio
            data = wf.readframes(self.chunk)
            while data:
                stream.write(data)
                data = wf.readframes(self.chunk)
            
            # Clean up
            stream.stop_stream()
            stream.close()
            wf.close()
            
            print("Playback finished.")
            
        except FileNotFoundError:
            print(f"File {filename} not found!")
        except Exception as e:
            print(f"Error playing file: {e}")
    
    def list_recordings(self):
        """List all recording files in current directory"""
        import os
        recordings = [f for f in os.listdir('.') if f.startswith('recording_') and f.endswith('.wav')]
        if recordings:
            print("Available recordings:")
            for i, recording in enumerate(recordings, 1):
                print(f"{i}. {recording}")
            return recordings
        else:
            print("No recordings found.")
            return []
    
    def cleanup(self):
        """Clean up PyAudio"""
        self.p.terminate()


def main():
    recorder = AudioRecorder()
    
    print("=== Python Audio Recorder ===")
    print("Commands:")
    print("1. 'record' - Start recording")
    print("2. 'stop' - Stop recording") 
    print("3. 'play <filename>' - Play a recording")
    print("4. 'list' - List all recordings")
    print("5. 'quit' - Exit program")
    print()
    
    try:
        while True:
            command = input("Enter command: ").strip().lower()
            
            if command == 'record':
                recorder.start_recording()
                
            elif command == 'stop':
                filename = recorder.stop_recording()
                
            elif command.startswith('play'):
                parts = command.split(' ', 1)
                if len(parts) > 1:
                    recorder.play_recording(parts[1])
                else:
                    recordings = recorder.list_recordings()
                    if recordings:
                        try:
                            choice = int(input("Enter recording number to play: ")) - 1
                            if 0 <= choice < len(recordings):
                                recorder.play_recording(recordings[choice])
                            else:
                                print("Invalid choice!")
                        except ValueError:
                            print("Please enter a valid number!")
                            
            elif command == 'list':
                recorder.list_recordings()
                
            elif command == 'quit':
                break
                
            else:
                print("Unknown command! Use: record, stop, play, list, or quit")
    
    except KeyboardInterrupt:
        print("\nExiting...")
    
    finally:
        recorder.cleanup()


if __name__ == "__main__":
    main()