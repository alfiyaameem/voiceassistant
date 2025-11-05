import os
import tkinter as tk
from tkinter import ttk, scrolledtext
from dotenv import load_dotenv
import sounddevice as sd
import soundfile as sf
import numpy as np
from openai import OpenAI
import pygame.mixer
import tempfile
import threading
import queue

# Load environment variables
load_dotenv()

class VoiceAssistant:
    def __init__(self, root):
        self.root = root
        root.title("AI Voice Assistant")
        root.geometry("800x600")
        
        # Initialize OpenAI
        self.openai = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # Initialize audio
        pygame.mixer.init()
        
        # Setup GUI
        self.setup_gui()
        
        # Chat history for context
        self.chat_history = []
        
        # Audio settings
        self.sample_rate = 44100
        self.recording_time = 5  # seconds
        
        # Processing queue
        self.audio_queue = queue.Queue()
        
    def setup_gui(self):
        # Create main container
        main_container = ttk.Frame(self.root, padding="10")
        main_container.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # Chat display
        self.chat_display = scrolledtext.ScrolledText(
            main_container,
            wrap=tk.WORD,
            width=70,
            height=20,
            font=("Segoe UI", 10)
        )
        self.chat_display.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # Control frame
        control_frame = ttk.Frame(main_container)
        control_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E))
        
        # Record button
        self.record_button = ttk.Button(
            control_frame,
            text="🎤 Hold to Speak",
            command=None
        )
        self.record_button.grid(row=0, column=0, padx=5)
        self.record_button.bind('<ButtonPress-1>', self.start_recording)
        self.record_button.bind('<ButtonRelease-1>', self.stop_recording)
        
        # Status label
        self.status_var = tk.StringVar(value="Ready")
        self.status_label = ttk.Label(
            control_frame,
            textvariable=self.status_var,
            font=("Segoe UI", 9)
        )
        self.status_label.grid(row=0, column=1, padx=5)
        
        # Configure grid weights
        main_container.columnconfigure(0, weight=1)
        main_container.rowconfigure(0, weight=1)
        
    def update_chat(self, role, message):
        self.chat_display.insert(tk.END, f"{role}: {message}\n\n")
        self.chat_display.see(tk.END)
        self.chat_history.append({"role": "user" if role == "You" else "assistant", "content": message})
        
    def start_recording(self, event):
        self.status_var.set("Recording...")
        self.record_button.state(['pressed'])
        
        # Start recording in a separate thread
        self.recording = True
        threading.Thread(target=self.record_audio).start()
        
    def stop_recording(self, event):
        self.recording = False
        self.record_button.state(['!pressed'])
        self.status_var.set("Processing...")
        
    def record_audio(self):
        try:
            # Record audio
            audio_data = sd.rec(
                int(self.recording_time * self.sample_rate),
                samplerate=self.sample_rate,
                channels=1,
                dtype=np.float32
            )
            sd.wait()
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_audio:
                sf.write(temp_audio.name, audio_data, self.sample_rate)
                self.process_audio(temp_audio.name)
                
        except Exception as e:
            self.status_var.set("Error recording audio")
            self.update_chat("System", f"Error: {str(e)}")
            
    def process_audio(self, audio_file):
        try:
            # Transcribe audio
            with open(audio_file, 'rb') as af:
                transcript = self.openai.audio.transcriptions.create(
                    model="whisper-1",
                    file=af
                )
            
            user_text = transcript.text
            self.update_chat("You", user_text)
            
            # Get AI response
            messages = self.chat_history[-4:] # Keep last 4 messages for context
            messages.append({"role": "user", "content": user_text})
            
            response = self.openai.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages
            )
            
            assistant_response = response.choices[0].message.content
            self.update_chat("Assistant", assistant_response)
            
            # Convert to speech
            speech = self.openai.audio.speech.create(
                model="tts-1",
                voice="nova",
                input=assistant_response
            )
            
            # Play response
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as temp_speech:
                speech.stream_to_file(temp_speech.name)
                pygame.mixer.music.load(temp_speech.name)
                pygame.mixer.music.play()
            
            self.status_var.set("Ready")
            
        except Exception as e:
            self.status_var.set("Error processing")
            self.update_chat("System", f"Error: {str(e)}")
            
def main():
    root = tk.Tk()
    app = VoiceAssistant(root)
    root.mainloop()

if __name__ == "__main__":
    main()