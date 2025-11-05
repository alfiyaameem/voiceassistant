import os
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"
import tkinter as tk
from tkinter import ttk, scrolledtext
from dotenv import load_dotenv
import sounddevice as sd
import numpy as np
from openai import OpenAI
import pygame.mixer
import tempfile
import threading
import re
import scipy.io.wavfile as wav

# Initialize pygame mixer
pygame.mixer.init()

# Load environment variables
load_dotenv()

class CombinedAssistantGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Assistant")
        self.root.geometry("800x800")
        
        # Initialize variables
        self.is_recording = False
        self.input_device = None
        self.client = None
        
        # Create main components
        self.create_api_frame()
        self.create_chat_interface()
        self.create_voice_interface()
        
        # Try to initialize OpenAI client
        self.initialize_openai_client()
        
        # Initialize audio
        self.initialize_audio()
        
    def create_api_frame(self):
        """Create API key input frame"""
        api_frame = ttk.LabelFrame(self.root, text="API Configuration")
        api_frame.pack(padx=10, pady=5, fill=tk.X)
        
        # API Key input
        ttk.Label(api_frame, text="OpenAI API Key:").pack(side=tk.LEFT, padx=5)
        self.api_key_var = tk.StringVar(value=os.getenv("OPENAI_API_KEY", ""))
        self.api_key_entry = ttk.Entry(api_frame, textvariable=self.api_key_var, show="*", width=50)
        self.api_key_entry.pack(side=tk.LEFT, padx=5)
        
        # Save button
        self.save_button = ttk.Button(api_frame, text="Save Key", command=self.save_api_key)
        self.save_button.pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.api_status_label = ttk.Label(api_frame, text="")
        self.api_status_label.pack(side=tk.LEFT, padx=5)

    def create_chat_interface(self):
        """Create text chat interface"""
        chat_frame = ttk.LabelFrame(self.root, text="Chat Interface")
        chat_frame.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)
        
        # Chat display
        self.chat_display = scrolledtext.ScrolledText(chat_frame, wrap=tk.WORD, height=20)
        self.chat_display.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)
        
        # Input frame
        input_frame = ttk.Frame(chat_frame)
        input_frame.pack(padx=10, pady=5, fill=tk.X)
        
        # Text input
        self.text_input = ttk.Entry(input_frame)
        self.text_input.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        self.text_input.bind("<Return>", lambda e: self.send_message())
        
        # Send button
        self.send_button = ttk.Button(input_frame, text="Send", command=self.send_message)
        self.send_button.pack(side=tk.RIGHT, padx=5)

    def create_voice_interface(self):
        """Create voice interface"""
        voice_frame = ttk.LabelFrame(self.root, text="Voice Interface")
        voice_frame.pack(padx=10, pady=5, fill=tk.X)
        
        # Record button
        self.record_button = ttk.Button(voice_frame, text="🎤 Start Recording", command=self.toggle_recording)
        self.record_button.pack(pady=10)
        
        # Status label
        self.status_label = ttk.Label(voice_frame, text="Ready")
        self.status_label.pack(pady=5)

    def validate_api_key(self, api_key):
        """Validate API key format and test it with OpenAI API"""
        # Check if key is empty or just whitespace
        if not api_key or api_key.isspace():
            return False, "API key cannot be empty"
        
        # Remove any whitespace
        api_key = api_key.strip()
        
        # Check key format (should start with 'sk-' and be 51 characters long)
        if not re.match(r'^sk-[A-Za-z0-9]{48}$', api_key):
            return False, "Invalid API key format. Should start with 'sk-' and be 51 characters long"
        
        # Test the API key with a minimal API call
        try:
            test_client = OpenAI(api_key=api_key)
            test_client.models.list(limit=1)
            return True, "API key is valid"
        except Exception as e:
            error_msg = str(e).lower()
            if "authentication" in error_msg:
                return False, "Invalid API key. Please check your key and try again"
            elif "rate limit" in error_msg:
                return False, "API key is valid but you've hit your quota limit"
            else:
                return False, f"Error validating API key: {str(e)}"

    def save_api_key(self):
        """Save and validate API key"""
        api_key = self.api_key_var.get().strip()
        
        # Validate the API key
        is_valid, message = self.validate_api_key(api_key)
        
        if is_valid:
            # Save to .env file
            with open(".env", "w") as f:
                f.write(f"OPENAI_API_KEY={api_key}")
            
            # Update client
            self.client = OpenAI(api_key=api_key)
            
            self.api_status_label.config(text="✓ API key saved", foreground="green")
            self.update_chat("System", "API key updated successfully")
        else:
            self.api_status_label.config(text=f"✗ {message}", foreground="red")
            self.update_chat("System", f"API key error: {message}")

    def initialize_openai_client(self):
        """Initialize OpenAI client with API key"""
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            self.client = OpenAI(api_key=api_key)
            self.api_status_label.config(text="✓ API key loaded", foreground="green")
        else:
            self.api_status_label.config(text="⚠ No API key found", foreground="orange")

    def initialize_audio(self):
        """Initialize audio settings"""
        try:
            devices = sd.query_devices()
            # Find the default input device
            for device in devices:
                if device['max_input_channels'] > 0:
                    self.input_device = device['index']
                    break
            
            if self.input_device is None:
                self.update_chat("System", "No input device found")
        except Exception as e:
            self.update_chat("System", f"Error initializing audio: {str(e)}")

    def send_message(self):
        """Send a text message"""
        if not self.client:
            self.update_chat("System", "Please set up your OpenAI API key first")
            return
        
        message = self.text_input.get().strip()
        if not message:
            return
            
        # Clear input
        self.text_input.delete(0, tk.END)
        
        # Add user message to chat
        self.update_chat("You", message)
        
        # Process in separate thread
        threading.Thread(target=self.process_text_message, args=(message,)).start()

    def process_text_message(self, message):
        """Process a text message and get AI response"""
        try:
            # Get AI response
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": message}]
            )
            
            # Get the response text
            response_text = response.choices[0].message.content
            
            # Add to chat and convert to speech
            self.update_chat("Assistant", response_text)
            self.text_to_speech(response_text)
            
        except Exception as e:
            self.update_chat("System", f"Error: {str(e)}")

    def toggle_recording(self):
        """Start or stop recording"""
        if not self.is_recording:
            self.start_recording()
        
    def start_recording(self):
        """Start recording audio"""
        if not self.client:
            self.update_chat("System", "Please set up your OpenAI API key first")
            return
            
        self.is_recording = True
        self.record_button.configure(text="🛑 Stop Recording")
        self.status_label.config(text="Recording...")
        
        # Start recording in a separate thread
        threading.Thread(target=self.record_and_process).start()

    def record_and_process(self):
        """Record and process audio input"""
        try:
            # Record audio
            self.status_label.config(text="Recording... (5 seconds)")
            self.root.update()
            
            try:
                # Test audio levels before recording
                with sd.InputStream(device=self.input_device, channels=1, samplerate=44100) as stream:
                    self.update_chat("System", "Microphone test successful")
                
                # Start recording
                audio = sd.rec(int(5 * 44100), samplerate=44100, channels=1, dtype='float32', device=self.input_device)
                
                # Show recording progress
                for i in range(5):
                    self.status_label.config(text=f"Recording... ({5-i} seconds)")
                    self.root.update()
                    sd.sleep(1000)  # Sleep for 1 second
                
                sd.wait()  # Wait for recording to complete
                
            except Exception as e:
                self.update_chat("System", f"Microphone error: {str(e)}")
                return
            
            self.status_label.config(text="Processing speech to text...")
            self.root.update()
            
            # Save audio to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_audio:
                wav.write(temp_audio.name, 44100, audio)
                
                # Transcribe audio
                with open(temp_audio.name, "rb") as audio_file:
                    try:
                        transcript = self.client.audio.transcriptions.create(
                            model="whisper-1",
                            file=audio_file
                        )
                        user_text = transcript.text
                        self.update_chat("You", user_text)
                    except Exception as e:
                        self.update_chat("System", f"Error in speech recognition: {str(e)}")
                        return
                        
            # Process the transcribed text
            self.process_text_message(user_text)
            
        except Exception as e:
            self.update_chat("System", f"Error: {str(e)}")
        finally:
            self.is_recording = False
            self.record_button.configure(text="🎤 Start Recording")
            self.status_label.config(text="Ready")
            # Clean up temp file
            try:
                os.unlink(temp_audio.name)
            except:
                pass

    def text_to_speech(self, text):
        """Convert text to speech and play it"""
        try:
            self.status_label.config(text="Converting to speech...")
            self.root.update()
            
            speech_response = self.client.audio.speech.create(
                model="tts-1",
                voice="nova",
                input=text
            )
            
            # Save and play the audio response
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as temp_speech:
                speech_response.stream_to_file(temp_speech.name)
                pygame.mixer.music.load(temp_speech.name)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    pygame.time.Clock().tick(10)
                # Clean up temp file
                try:
                    os.unlink(temp_speech.name)
                except:
                    pass
                    
        except Exception as e:
            self.update_chat("System", f"Error in text-to-speech: {str(e)}")

    def update_chat(self, speaker, message):
        """Update chat display with new message"""
        self.chat_display.insert(tk.END, f"{speaker}: {message}\n\n")
        self.chat_display.see(tk.END)

def main():
    root = tk.Tk()
    app = CombinedAssistantGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()