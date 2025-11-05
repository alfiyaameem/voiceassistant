import os
import tkinter as tk
from tkinter import ttk, scrolledtext
import customtkinter as ctk
from PIL import Image, ImageTk
import sounddevice as sd
import soundfile as sf
import numpy as np
import tempfile
import threading
from datetime import datetime

class ModernVoiceAssistant:
    def __init__(self):
        # Initialize window
        self.window = ctk.CTk()
        self.window.title("AI Voice Assistant")
        self.window.geometry("1000x600")
        ctk.set_appearance_mode("dark")
        
        # Configure grid
        self.window.grid_columnconfigure(1, weight=1)
        self.window.grid_rowconfigure(0, weight=1)
        
        self.create_sidebar()
        self.create_main_area()
        self.create_status_bar()
        
        # Audio settings
        self.recording = False
        self.sample_rate = 44100
        self.audio_length = 5  # seconds
        
        # Initialize conversation history
        self.conversation = []
        
    def create_sidebar(self):
        # Sidebar frame
        sidebar = ctk.CTkFrame(self.window, width=200, corner_radius=0)
        sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        sidebar.grid_rowconfigure(4, weight=1)
        
        # App name
        app_name = ctk.CTkLabel(
            sidebar, text="Voice Assistant",
            font=ctk.CTkFont(size=20, weight="bold"))
        app_name.grid(row=0, column=0, padx=20, pady=(20,10))
        
        # Settings button
        settings_btn = ctk.CTkButton(
            sidebar, text="⚙️ Settings",
            command=self.show_settings)
        settings_btn.grid(row=1, column=0, padx=20, pady=10)
        
        # History button
        history_btn = ctk.CTkButton(
            sidebar, text="📜 History",
            command=self.show_history)
        history_btn.grid(row=2, column=0, padx=20, pady=10)
        
        # API Key button
        api_btn = ctk.CTkButton(
            sidebar, text="🔑 Set API Key",
            command=self.set_api_key)
        api_btn.grid(row=3, column=0, padx=20, pady=10)
        
        # Theme switch
        self.theme_switch = ctk.CTkSwitch(
            sidebar, text="Dark Mode",
            command=self.toggle_theme,
            onvalue=True, offvalue=False)
        self.theme_switch.select()  # Default to dark mode
        self.theme_switch.grid(row=5, column=0, padx=20, pady=(10, 20))
        
    def create_main_area(self):
        # Main content area
        main = ctk.CTkFrame(self.window)
        main.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(0, weight=1)
        
        # Chat display
        self.chat_display = ctk.CTkTextbox(
            main,
            font=ctk.CTkFont(size=12),
            wrap="word")
        self.chat_display.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10,5))
        
        # Control frame
        controls = ctk.CTkFrame(main)
        controls.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        controls.grid_columnconfigure(1, weight=1)
        
        # Record button
        self.record_btn = ctk.CTkButton(
            controls,
            text="🎤 Record",
            width=120,
            font=ctk.CTkFont(size=14),
            command=self.toggle_recording)
        self.record_btn.grid(row=0, column=0, padx=5, pady=5)
        
        # Time slider
        self.time_slider = ctk.CTkSlider(
            controls,
            from_=1, to=10,
            number_of_steps=9,
            command=self.update_time)
        self.time_slider.grid(row=0, column=1, padx=10, pady=5, sticky="ew")
        self.time_slider.set(5)  # Default to 5 seconds
        
        # Time label
        self.time_label = ctk.CTkLabel(
            controls,
            text="5s",
            width=30)
        self.time_label.grid(row=0, column=2, padx=5, pady=5)
        
        # Clear button
        clear_btn = ctk.CTkButton(
            controls,
            text="🗑️ Clear",
            width=100,
            command=self.clear_chat)
        clear_btn.grid(row=0, column=3, padx=5, pady=5)
        
    def create_status_bar(self):
        # Status bar
        self.status_bar = ctk.CTkFrame(self.window)
        self.status_bar.grid(row=1, column=1, sticky="ew", padx=20, pady=(0,20))
        self.status_bar.grid_columnconfigure(0, weight=1)
        
        # Status label
        self.status_label = ctk.CTkLabel(
            self.status_bar,
            text="Ready")
        self.status_label.grid(row=0, column=0, sticky="w", padx=10, pady=5)
        
        # API Status
        self.api_status = ctk.CTkLabel(
            self.status_bar,
            text="⭕ API Not Configured")
        self.api_status.grid(row=0, column=1, sticky="e", padx=10, pady=5)
        
    def update_chat(self, speaker, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.chat_display.insert("end", f"[{timestamp}] {speaker}: {message}\n\n")
        self.chat_display.see("end")
        self.conversation.append({
            "timestamp": timestamp,
            "speaker": speaker,
            "message": message
        })
        
    def toggle_recording(self):
        if not self.recording:
            self.start_recording()
        else:
            self.stop_recording()
            
    def start_recording(self):
        self.recording = True
        self.record_btn.configure(text="⏺️ Recording...", fg_color="#b30000")
        threading.Thread(target=self.record_audio, daemon=True).start()
        
    def stop_recording(self):
        self.recording = False
        self.record_btn.configure(text="🎤 Record", fg_color=["#3B8ED0", "#1F6AA5"])
        
    def record_audio(self):
        try:
            duration = int(self.time_slider.get())
            self.status_label.configure(text="Recording audio...")
            
            # Record audio
            audio_data = sd.rec(
                int(duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=1,
                dtype=np.float32
            )
            
            # Show countdown
            for i in range(duration):
                if not self.recording:
                    sd.stop()
                    break
                self.status_label.configure(text=f"Recording... {duration - i}s")
                sd.sleep(1000)
            
            sd.wait()
            
            # Save recording
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_audio:
                sf.write(temp_audio.name, audio_data, self.sample_rate)
                self.update_chat("System", f"Audio recorded and saved ({duration}s)")
            
            self.status_label.configure(text="Ready")
            
        except Exception as e:
            self.status_label.configure(text="Error recording audio")
            self.update_chat("System", f"Error: {str(e)}")
        finally:
            self.stop_recording()
            
    def update_time(self, value):
        self.time_label.configure(text=f"{int(value)}s")
        self.audio_length = int(value)
        
    def clear_chat(self):
        self.chat_display.delete("0.0", "end")
        self.conversation = []
        
    def toggle_theme(self):
        if self.theme_switch.get():
            ctk.set_appearance_mode("dark")
        else:
            ctk.set_appearance_mode("light")
            
    def show_settings(self):
        settings = ctk.CTkToplevel(self.window)
        settings.title("Settings")
        settings.geometry("400x300")
        settings.grab_set()  # Make it modal
        
        # Add settings options here
        ctk.CTkLabel(settings, text="Settings", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=20)
        
    def show_history(self):
        history = ctk.CTkToplevel(self.window)
        history.title("Conversation History")
        history.geometry("600x400")
        
        # Add history display here
        history_text = ctk.CTkTextbox(history, font=ctk.CTkFont(size=12))
        history_text.pack(fill="both", expand=True, padx=20, pady=20)
        
        for conv in self.conversation:
            history_text.insert("end", 
                f"[{conv['timestamp']}] {conv['speaker']}: {conv['message']}\n\n")
        
    def set_api_key(self):
        dialog = ctk.CTkInputDialog(
            text="Enter your OpenAI API Key:",
            title="API Key Configuration")
        api_key = dialog.get_input()
        if api_key:
            # Here you would normally save the API key securely
            self.api_status.configure(text="✅ API Configured")
            self.update_chat("System", "API Key has been configured")
            
    def run(self):
        self.window.mainloop()

if __name__ == "__main__":
    app = ModernVoiceAssistant()
    app.run()