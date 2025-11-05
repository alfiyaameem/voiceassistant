# Disable pygame welcome message
import os
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"

import customtkinter as ctk
from datetime import datetime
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

# Set CustomTkinter appearance
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ModernVoiceAssistant:
    def __init__(self):
        self.window = ctk.CTk()
        self.window.title("AI Voice Assistant")
        self.window.geometry("1000x600")
        self.window.minsize(800, 500)
        
        # Initialize OpenAI
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            self.openai = OpenAI(api_key=api_key)
        else:
            self.openai = None
        
        # Initialize audio
        pygame.mixer.init()
        
        # Chat history
        self.chat_history = []
        
        # Audio settings
        self.sample_rate = 44100
        self.recording_duration = 5
        self.is_recording = False
        
        self.setup_gui()
        
        # Show initial status
        if not api_key:
            self.update_chat("System", "Please set your OpenAI API key in the settings panel")
        
    def setup_gui(self):
        # Create main layout
        self.create_sidebar()
        self.create_main_area()
        self.create_status_bar()
        
    def create_sidebar(self):
        # Sidebar frame
        sidebar = ctk.CTkFrame(self.window, width=200, corner_radius=0)
        sidebar.pack(side="left", fill="y", padx=0, pady=0)
        sidebar.pack_propagate(False)
        
        # App title
        title_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        title_frame.pack(fill="x", padx=15, pady=(15,5))
        
        title_label = ctk.CTkLabel(
            title_frame, 
            text="Voice Assistant",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title_label.pack(side="left")
        
        # Settings section
        settings_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        settings_frame.pack(fill="x", padx=15, pady=10)
        
        # Recording duration slider
        duration_label = ctk.CTkLabel(
            settings_frame,
            text="Recording Duration (s):",
            font=ctk.CTkFont(size=12)
        )
        duration_label.pack(pady=(0,5))
        
        self.duration_slider = ctk.CTkSlider(
            settings_frame,
            from_=1,
            to=10,
            number_of_steps=9,
            command=self.update_duration
        )
        self.duration_slider.set(5)
        self.duration_slider.pack(fill="x")
        
        # Theme switch
        theme_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        theme_frame.pack(fill="x", pady=(15,5))
        
        theme_label = ctk.CTkLabel(
            theme_frame,
            text="Dark Mode:",
            font=ctk.CTkFont(size=12)
        )
        theme_label.pack(side="left")
        
        self.theme_switch = ctk.CTkSwitch(
            theme_frame,
            text="",
            command=self.toggle_theme,
            onvalue=True,
            offvalue=False
        )
        self.theme_switch.select()
        self.theme_switch.pack(side="right")
        
        # Clear chat button
        clear_button = ctk.CTkButton(
            settings_frame,
            text="Clear Chat",
            command=self.clear_chat,
            height=32
        )
        clear_button.pack(fill="x", pady=(15,5))
        
        # API key section
        api_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        api_frame.pack(fill="x", pady=(15,5))
        
        api_label = ctk.CTkLabel(
            api_frame,
            text="OpenAI API Key:",
            font=ctk.CTkFont(size=12)
        )
        api_label.pack(pady=(0,5))
        
        self.api_entry = ctk.CTkEntry(
            api_frame,
            placeholder_text="Enter API Key",
            show="•"
        )
        self.api_entry.pack(fill="x")
        
        save_api_button = ctk.CTkButton(
            api_frame,
            text="Save Key",
            command=self.save_api_key,
            height=32
        )
        save_api_button.pack(fill="x", pady=(5,0))
        
    def create_main_area(self):
        # Main content area
        main_area = ctk.CTkFrame(self.window, fg_color="transparent")
        main_area.pack(side="left", fill="both", expand=True, padx=20, pady=20)
        
        # Chat display
        self.chat_display = ctk.CTkTextbox(
            main_area,
            wrap="word",
            font=ctk.CTkFont(size=12),
            height=200
        )
        self.chat_display.pack(fill="both", expand=True, pady=(0,10))
        
        # Controls frame
        controls = ctk.CTkFrame(main_area, fg_color="transparent")
        controls.pack(fill="x", pady=(0,10))
        
        # Record button
        self.record_button = ctk.CTkButton(
            controls,
            text="🎤 Start Recording",
            command=self.toggle_recording,
            height=40,
            font=ctk.CTkFont(size=14),
            fg_color="#2B7539",
            hover_color="#1E5C2C"
        )
        self.record_button.pack(side="left", padx=(0,10))
        
        # Status label
        self.status_label = ctk.CTkLabel(
            controls,
            text="Ready",
            font=ctk.CTkFont(size=12)
        )
        self.status_label.pack(side="left")
        
    def create_status_bar(self):
        # Status bar
        self.status_bar = ctk.CTkFrame(self.window, height=25, corner_radius=0)
        self.status_bar.pack(side="bottom", fill="x")
        
        # Status text
        self.status_text = ctk.CTkLabel(
            self.status_bar,
            text="System Ready",
            font=ctk.CTkFont(size=10),
            fg_color="transparent"
        )
        self.status_text.pack(side="left", padx=10)
        
    def update_duration(self, value):
        self.recording_duration = int(value)
        
    def toggle_theme(self):
        if self.theme_switch.get():
            ctk.set_appearance_mode("dark")
        else:
            ctk.set_appearance_mode("light")
            
    def clear_chat(self):
        self.chat_display.delete("0.0", "end")
        self.chat_history.clear()
        
    def save_api_key(self):
        api_key = self.api_entry.get().strip()  # Remove any whitespace
        if api_key:
            # Validate API key format
            if not api_key.startswith(('sk-', 'sk-org-')):
                self.show_message("Error: Invalid API key format. Should start with 'sk-'")
                self.update_chat("System", "Invalid API key format. Please check your key.")
                return
                
            try:
                # Test the API key with a minimal API call
                test_client = OpenAI(api_key=api_key)
                test_client.models.list()  # This is a light API call to test the key
                
                # If successful, save the key
                os.environ["OPENAI_API_KEY"] = api_key
                self.openai = OpenAI(api_key=api_key)
                self.show_message("API key saved and verified successfully!")
                self.update_chat("System", "API key successfully configured. Ready to help!")
                
            except Exception as e:
                error_msg = str(e)
                if "insufficient_quota" in error_msg:
                    self.show_message("Error: This API key has no available credits")
                    self.update_chat("System", "This API key has no available credits. Please add credits to your OpenAI account or use a different key.")
                else:
                    self.show_message(f"Error testing API key: {error_msg}")
                    self.update_chat("System", f"Error with API key: {error_msg}")
        else:
            self.show_message("Please enter an API key")
        
    def show_message(self, message):
        self.status_text.configure(text=message)
        
    def update_chat(self, role, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {role}: {message}\n\n"
        self.chat_display.insert("end", formatted_message)
        self.chat_display.see("end")
        self.chat_history.append({"role": "user" if role == "You" else "assistant", "content": message})
        
    def toggle_recording(self):
        if not self.is_recording:
            self.start_recording()
            
    def start_recording(self):
        if not self.is_recording:
            self.is_recording = True
            self.record_button.configure(
                state="disabled",
                text="🎙️ Recording...",
                fg_color="#C75D5D",
                hover_color="#A94B4B"
            )
            self.status_label.configure(text="Recording...")
            threading.Thread(target=self.record_audio, daemon=True).start()
            
    def record_audio(self):
        try:
            # Record audio
            audio_data = sd.rec(
                int(self.recording_duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=1,
                dtype=np.float32
            )
            
            # Show countdown
            for i in range(self.recording_duration):
                self.window.after(0, self.status_label.configure, 
                                {"text": f"Recording... {self.recording_duration - i}s"})
                sd.sleep(1000)
            
            sd.wait()
            self.window.after(0, self.status_label.configure, {"text": "Processing..."})
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_audio:
                sf.write(temp_audio.name, audio_data, self.sample_rate)
                self.process_audio(temp_audio.name)
                
        except Exception as e:
            self.window.after(0, self.show_message, f"Error recording audio: {str(e)}")
        finally:
            self.is_recording = False
            self.window.after(0, self.record_button.configure, {
                "state": "normal",
                "text": "🎤 Start Recording",
                "fg_color": "#2B7539",
                "hover_color": "#1E5C2C"
            })
            
    def process_audio(self, audio_file):
        try:
            if not os.getenv("OPENAI_API_KEY"):
                self.update_chat("System", "Please set your OpenAI API key in the settings panel")
                return

            self.status_label.configure(text="Converting speech to text...")
            # Transcribe audio using Whisper
            with open(audio_file, 'rb') as af:
                transcript = self.openai.audio.transcriptions.create(
                    model="whisper-1",
                    file=af
                )
            
            user_text = transcript.text
            self.update_chat("You", user_text)
            
            # Generate AI response
            self.status_label.configure(text="Generating response...")
            messages = self.chat_history[-4:]  # Keep last 4 messages for context
            messages.append({"role": "user", "content": user_text})
            
            response = self.openai.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages
            )
            
            assistant_response = response.choices[0].message.content
            self.update_chat("Assistant", assistant_response)
            
            # Convert response to speech
            self.status_label.configure(text="Converting to speech...")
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
                while pygame.mixer.music.get_busy():
                    pygame.time.Clock().tick(10)
            
            self.status_label.configure(text="Ready")
            
        except Exception as e:
            self.show_message(f"Error: {str(e)}")
            self.update_chat("System", f"Error: {str(e)}")
            self.status_label.configure(text="Error occurred")
            
    def run(self):
        self.window.mainloop()

if __name__ == "__main__":
    app = ModernVoiceAssistant()
    app.run()