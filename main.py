import tkinter as tk
from tkinter import ttk, messagebox
import pyttsx3
import sounddevice as sd
import soundfile as sf
import numpy as np
import threading
import tempfile
import os
import time

class TextToVirtualMic:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("nikos very cool tts thing")
        self.root.geometry("820x720")
        self.root.configure(bg="#1e1b2e")

        self.is_speaking = False
        self.stop_event = threading.Event()
        self.loudness_var = tk.IntVar(value=100)

        self.setup_style()
        self.create_widgets()

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background="#1e1b2e", foreground="#e0d4ff")
        style.configure("TLabel", background="#1e1b2e", foreground="#e0d4ff", font=("Arial", 10))
        style.configure("TButton", background="#6b4fa3", foreground="white", font=("Arial", 10, "bold"))
        style.map("TButton", background=[("active", "#8a6bd1")])
        style.configure("TCombobox", fieldbackground="#2a2540", background="#2a2540", foreground="#e0d4ff")
        style.configure("Horizontal.TScale", background="#1e1b2e", troughcolor="#2a2540")

        self.root.option_add("*TCombobox*Listbox.background", "#2a2540")
        self.root.option_add("*TCombobox*Listbox.foreground", "#e0d4ff")

    def create_widgets(self):
        title = tk.Label(self.root, text="nikos cool tts thing", 
                        font=("Arial", 22, "bold"), bg="#1e1b2e", fg="#c4a1ff")
        title.pack(pady=20)
        tk.Label(self.root, text="input", 
                 bg="#1e1b2e", fg="#b8a2ff").pack(anchor="w", padx=30, pady=(10,2))
        self.mic_var = tk.StringVar()
        self.mic_combo = ttk.Combobox(self.root, textvariable=self.mic_var, state="readonly", width=65)
        self.mic_combo.pack(pady=4, padx=30, fill="x")
        tk.Label(self.root, text="output device", 
                 bg="#1e1b2e", fg="#b8a2ff").pack(anchor="w", padx=30, pady=(18,2))
        self.output_var = tk.StringVar()
        self.output_combo = ttk.Combobox(self.root, textvariable=self.output_var, state="readonly", width=65)
        self.output_combo.pack(pady=4, padx=30, fill="x")

        ttk.Button(self.root, text="Refresh Devices", command=self.refresh_devices).pack(pady=12)
        slider_frame = tk.Frame(self.root, bg="#1e1b2e")
        slider_frame.pack(pady=10, padx=30, fill="x")

        tk.Label(slider_frame, text="loudness", bg="#1e1b2e", fg="#c4a1ff", 
                 font=("Arial", 11, "bold")).pack(anchor="w")

        self.loudness_slider = ttk.Scale(slider_frame, from_=50, to=250, 
                                        orient="horizontal", variable=self.loudness_var,
                                        length=400)
        self.loudness_slider.pack(pady=4, fill="x")

        self.loudness_label = tk.Label(slider_frame, text="100%", bg="#1e1b2e", fg="#e0d4ff", 
                                       font=("Arial", 10))
        self.loudness_label.pack(anchor="w")
        self.loudness_var.trace("w", self.update_loudness_label)
        tk.Label(self.root, text="type below", 
                 bg="#1e1b2e", fg="#b8a2ff").pack(anchor="w", padx=30, pady=(15,4))
        
        self.text_area = tk.Text(self.root, height=13, font=("Consolas", 11), 
                                bg="#2a2540", fg="#e0d4ff", insertbackground="#c4a1ff",
                                relief="flat", padx=10, pady=10)
        self.text_area.pack(pady=6, padx=30, fill="both", expand=True)
        btn_frame = tk.Frame(self.root, bg="#1e1b2e")
        btn_frame.pack(pady=20)

        self.speak_btn = ttk.Button(btn_frame, text="talk it", command=self.start_speaking, width=18)
        self.speak_btn.pack(side="left", padx=8)

        self.stop_btn = ttk.Button(btn_frame, text="stop it", command=self.stop_speaking, 
                                   state="disabled", width=12)
        self.stop_btn.pack(side="left", padx=8)
        self.status_var = tk.StringVar(value="Ready")
        self.status_label = tk.Label(self.root, textvariable=self.status_var, 
                                    bg="#1e1b2e", fg="#9d8cff", font=("Arial", 10))
        self.status_label.pack(pady=10)

        self.text_area.insert("1.0", "Type here...")

        self.refresh_devices()

    def update_loudness_label(self, *args):
        value = self.loudness_var.get()
        self.loudness_label.config(text=f"{value}%")

    def refresh_devices(self):
        try:
            devices = sd.query_devices()
            output_list = [f"{i}: {dev['name']}" for i, dev in enumerate(devices) 
                          if dev['max_output_channels'] > 0]

            self.mic_combo['values'] = output_list
            self.output_combo['values'] = output_list

            if output_list:
                for i, dev in enumerate(output_list):
                    if any(k in dev.lower() for k in ["cable", "virtual", "vb-audio", "blackhole"]):
                        self.mic_combo.current(i)
                        break
                else:
                    self.mic_combo.current(0)

                for i, dev in enumerate(output_list):
                    if not any(k in dev.lower() for k in ["cable", "virtual", "blackhole"]):
                        self.output_combo.current(i)
                        break
                else:
                    self.output_combo.current(1 if len(output_list) > 1 else 0)
        except Exception as e:
            self.status_var.set(f"Device error: {str(e)}")

    def get_device_indices(self):
        try:
            mic = int(self.mic_var.get().split(":")[0])
            out = int(self.output_var.get().split(":")[0])
            return mic, out
        except:
            return None, None

    def start_speaking(self):
        text = self.text_area.get("1.0", tk.END).strip()
        if not text:
            messagebox.showwarning("Empty", "Please type something.")
            return

        mic_idx, out_idx = self.get_device_indices()
        if mic_idx is None or out_idx is None:
            messagebox.showwarning("Devices", "Please select both devices.")
            return

        if self.is_speaking:
            return

        self.stop_event.clear()
        self.is_speaking = True
        self.speak_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_var.set("Speaking...")

        loudness = self.loudness_var.get()

        threading.Thread(target=self.speak_thread, args=(text, mic_idx, out_idx, loudness), 
                         daemon=True).start()

    def speak_thread(self, text, mic_idx, out_idx, loudness):
        temp_path = None
        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', 170)
            engine.setProperty('volume', 1.0)

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                temp_path = tmp.name

            engine.save_to_file(text, temp_path)
            engine.runAndWait()
            del engine

            if self.stop_event.is_set():
                return

            self.root.after(0, lambda: self.status_var.set("Playing..."))

            data, samplerate = sf.read(temp_path, dtype='float32')
            if len(data.shape) == 1:
                data = np.column_stack((data, data))
            gain = loudness / 100.0
            mic_data = np.clip(data * gain, -1.0, 1.0)

            def play_to_device(dev_idx, audio_data):
                try:
                    if not self.stop_event.is_set():
                        sd.play(audio_data.copy(), samplerate, device=dev_idx, blocking=True)
                except:
                    pass

            t_mic = threading.Thread(target=play_to_device, args=(mic_idx, mic_data), daemon=True)
            t_out = threading.Thread(target=play_to_device, args=(out_idx, data), daemon=True)

            t_mic.start()
            t_out.start()

            while (t_mic.is_alive() or t_out.is_alive()) and not self.stop_event.is_set():
                time.sleep(0.1)

            sd.stop()

            if not self.stop_event.is_set():
                self.root.after(0, lambda: self.status_var.set("Done"))

        except Exception as e:
            self.root.after(0, lambda: self.status_var.set("Error"))
            print("Error:", e)
        finally:
            if temp_path and os.path.exists(temp_path):
                try:
                    os.unlink(temp_path)
                except:
                    pass
            self.root.after(0, self.reset_ui)

    def stop_speaking(self):
        self.stop_event.set()
        sd.stop()
        self.status_var.set("Stopping...")

    def reset_ui(self):
        self.is_speaking = False
        self.speak_btn.config(state="normal")
        self.stop_btn.config(state="disabled")

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = TextToVirtualMic()
    app.run()
