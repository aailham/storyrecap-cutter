import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinterdnd2 import TkinterDnD, DND_FILES
import json
import threading
import os
import subprocess
import webbrowser
from moviepy.video.io.ffmpeg_tools import ffmpeg_extract_subclip
import google.generativeai as genai
from gemini_client import GeminiClient
import imageio_ffmpeg # To get the ffmpeg executable path

# Set theme
ctk.set_appearance_mode("Dark")  # Force Dark Mode
ctk.set_default_color_theme("blue")

CONFIG_FILE = os.path.expanduser("~/.storyrecap_cutter_config.json")

class StoryRecapCutterApp(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        super().__init__()
        
        # Window setup
        self.title("StoryRecap Cutter")
        self.geometry("800x750")
        self.resizable(False, False)
        
        self.TkdndVersion = TkinterDnD._require(self)

        self.video_path = None
        self.output_folder = None
        self.uploaded_video_file = None # Cache for uploaded video object
        
        config = self.load_config()
        self.api_key = config.get("api_key")
        self.model_name = config.get("model_name", "gemini-2.0-flash") # Default to 2.0 Flash
        
        # Configure grid layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Main Container (Card)
        # Main Container (Card)
        self.main_frame = ctk.CTkFrame(self, corner_radius=15)
        self.main_frame.grid(row=0, column=0, padx=30, pady=30, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(4, weight=1) # Tabview expands (shifted to row 4)

        # 1. Header
        self.header_label = ctk.CTkLabel(self.main_frame, text="🎬 StoryRecap Cutter", font=ctk.CTkFont(family="Helvetica", size=28, weight="bold"))
        self.header_label.grid(row=0, column=0, padx=20, pady=(30, 5), sticky="w")
        
        self.subtitle_label = ctk.CTkLabel(self.main_frame, text="AI-Powered Video Clipper & Scriptwriter", font=ctk.CTkFont(family="Helvetica", size=14), text_color="gray")
        self.subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="w")

        # Buttons Frame (Top Right)
        self.header_btn_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.header_btn_frame.grid(row=0, column=0, padx=20, pady=(30, 5), sticky="e")
        
        # Settings Button
        self.settings_button = ctk.CTkButton(self.header_btn_frame, text="⚙️ Settings", 
                                         command=self.show_settings_dialog,
                                         font=ctk.CTkFont(size=12, weight="bold"),
                                         fg_color="transparent", border_width=1, text_color=("gray10", "gray90"), width=100)
        self.settings_button.pack(side="right", padx=5)

        # New Buttons Frame (Above Drop Zone)
        self.mid_btn_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.mid_btn_frame.grid(row=2, column=0, padx=20, pady=(0, 10), sticky="ew")
        
        # Center the buttons in mid_btn_frame
        self.mid_btn_frame.grid_columnconfigure(0, weight=1)
        self.mid_btn_frame.grid_columnconfigure(4, weight=1)

        # Instructions 1 Button
        self.instr_button = ctk.CTkButton(self.mid_btn_frame, text="INSTRUKSI 1 📝", 
                                         command=lambda: self.show_instructions("Instruksi 1"),
                                         font=ctk.CTkFont(size=12, weight="bold"),
                                         fg_color="transparent", border_width=1, text_color=("gray10", "gray90"), width=120)
        self.instr_button.grid(row=0, column=1, padx=5)

        # Instructions 2 Button
        self.instr2_button = ctk.CTkButton(self.mid_btn_frame, text="INSTRUKSI 2 📝", 
                                         command=lambda: self.show_instructions("Instruksi 2"),
                                         font=ctk.CTkFont(size=12, weight="bold"),
                                         fg_color="transparent", border_width=1, text_color=("gray10", "gray90"), width=120)
        self.instr2_button.grid(row=0, column=2, padx=5)

        # Link Button
        self.link_button = ctk.CTkButton(self.mid_btn_frame, text="Buat .json Clip-Cut Disini ↗", 
                                         command=lambda: webbrowser.open("https://aistudio.google.com/prompts/new_chat"),
                                         font=ctk.CTkFont(size=12, weight="bold"),
                                         fg_color="transparent", border_width=1, text_color=("gray10", "gray90"))
        self.link_button.grid(row=0, column=3, padx=5)

        # 2. Drop Zone (Global)
        self.drop_frame = ctk.CTkFrame(self.main_frame, fg_color=("gray90", "gray20"), corner_radius=10, border_width=2, border_color=("gray70", "gray30"))
        self.drop_frame.grid(row=3, column=0, padx=20, pady=(0, 20), sticky="ew")
        self.drop_frame.grid_columnconfigure(0, weight=1)

        self.path_label = ctk.CTkLabel(self.drop_frame, text="📂 Drag & Drop Video Here\nor click to browse", font=ctk.CTkFont(size=16))
        self.path_label.grid(row=0, column=0, padx=20, pady=(20, 5))

        self.browse_button = ctk.CTkButton(self.drop_frame, text="Browse Files", command=self.select_video, width=150)
        self.browse_button.grid(row=1, column=0, padx=20, pady=(5, 20))

        # 3. Tabs
        self.tabview = ctk.CTkTabview(self.main_frame)
        self.tabview.grid(row=4, column=0, padx=20, pady=(0, 20), sticky="nsew")
        
        self.tab_script = self.tabview.add("📝 Script Generator")
        self.tab_cutter = self.tabview.add("✂️ Video Cutter")
        
        self.setup_script_tab()
        self.setup_cutter_tab()

        # Progress Bar (Global Bottom)
        self.progress_bar = ctk.CTkProgressBar(self.main_frame, height=10)
        self.progress_bar.grid(row=5, column=0, padx=0, pady=(0, 0), sticky="ew")
        self.progress_bar.set(0)
        self.progress_bar.grid_remove() # Hide initially

        # Enable Drag & Drop
        self.drop_target_register(DND_FILES)
        self.dnd_bind('<<Drop>>', self.drop_video)

    def setup_script_tab(self):
        tab = self.tab_script
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        # Controls Frame (Centered)
        ctrl_frame = ctk.CTkFrame(tab, fg_color="transparent")
        ctrl_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        
        # Center the content inside ctrl_frame
        ctrl_frame.grid_columnconfigure(0, weight=1) # Spacer left
        ctrl_frame.grid_columnconfigure(4, weight=1) # Spacer right

        # Tone Selector (Left)
        self.custom_prompt = None # Initialize custom prompt
        self.tone_var = ctk.StringVar(value="🍿 Santai & Jenaka")
        self.tone_var.trace("w", self.on_tone_change) # Reset custom prompt on change
        tones = ["🍿 Santai & Jenaka", "👻 Misterius & Mencekam", "😭 Dramatis & Emosional", "💥 Action & Energik", "🎓 Formal & Edukatif"]
        self.tone_menu = ctk.CTkOptionMenu(ctrl_frame, values=tones, variable=self.tone_var, width=180, height=40)
        self.tone_menu.grid(row=0, column=1, padx=(0, 5))

        # Edit Prompt Button
        self.edit_prompt_btn = ctk.CTkButton(ctrl_frame, text="✏️", width=40, height=40, 
                                             command=self.open_prompt_editor,
                                             fg_color="#444444", hover_color="#555555")
        self.edit_prompt_btn.grid(row=0, column=2, padx=(0, 10))

        # Generate Button (Center)
        self.gen_script_btn = ctk.CTkButton(ctrl_frame, text="🤖 GENERATE SCRIPT", 
                                            command=self.start_script_generation,
                                            font=ctk.CTkFont(size=14, weight="bold"),
                                            fg_color="#2B2B2B", hover_color="#404040", 
                                            border_width=1, border_color="#555555",
                                            width=200, height=40)
        self.gen_script_btn.grid(row=0, column=3, padx=(0, 10))

        # Save Button (Right)
        self.save_script_btn = ctk.CTkButton(ctrl_frame, text="💾 Save to .txt", command=self.save_script, width=120, height=40, fg_color="transparent", border_width=1, text_color=("gray10", "gray90"))
        self.save_script_btn.grid(row=0, column=4, padx=(0, 10))

        # Reset Button (Far Right)
        self.reset_btn = ctk.CTkButton(ctrl_frame, text="🔄", width=40, height=40, 
                                       command=self.manual_reset,
                                       fg_color="#444444", hover_color="#555555")
        self.reset_btn.grid(row=0, column=5)

        # Status Label for Tab 1
        self.status_label_script = ctk.CTkLabel(tab, text="Ready to generate", text_color="gray", anchor="w")
        self.status_label_script.grid(row=2, column=0, padx=10, pady=(0, 5), sticky="w")

        # Text Area
        self.script_textbox = ctk.CTkTextbox(tab, font=ctk.CTkFont(family="Georgia", size=14), wrap="word")
        self.script_textbox.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self.script_textbox.insert("0.0", "Script will appear here after generation...")

    def setup_cutter_tab(self):
        tab = self.tab_cutter
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(2, weight=1)

        # Output Folder Selection
        output_frame = ctk.CTkFrame(tab, fg_color="transparent")
        output_frame.grid(row=0, column=0, padx=10, pady=(10, 5), sticky="ew")
        
        self.output_label = ctk.CTkLabel(output_frame, text="Output: [Same as Source]", text_color="gray", anchor="w")
        self.output_label.pack(side="left", padx=(0, 10))
        
        self.change_output_btn = ctk.CTkButton(output_frame, text="📂 Change Folder", command=self.select_output_folder, width=100, height=24, font=ctk.CTkFont(size=11))
        self.change_output_btn.pack(side="left")

        # JSON Input Area
        json_label = ctk.CTkLabel(tab, text="Paste JSON Timestamps:", font=ctk.CTkFont(size=14, weight="bold"), anchor="w")
        json_label.grid(row=1, column=0, padx=10, pady=(10, 5), sticky="w")

        self.json_textbox = ctk.CTkTextbox(tab, width=600, height=150, font=ctk.CTkFont(family="Consolas", size=12))
        self.json_textbox.grid(row=2, column=0, padx=10, pady=(0, 20), sticky="nsew")
        
        self.placeholder_text = "Paste the JSON from Gemini here...\nFormat: [{'start_time': '00:00:10', 'end_time': '00:00:20', 'script_segment': 'Topic Name'}, ...]"
        self.json_textbox.insert("0.0", self.placeholder_text)
        self.json_textbox.configure(text_color="gray") # Initial placeholder color

        # Bind focus events for placeholder behavior
        self.json_textbox.bind("<FocusIn>", self.on_enter_json)
        self.json_textbox.bind("<FocusOut>", self.on_leave_json)

        # Action Section
        action_frame = ctk.CTkFrame(tab, fg_color="transparent")
        action_frame.grid(row=3, column=0, padx=10, pady=10, sticky="ew")
        action_frame.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(action_frame, text="Ready to process", text_color="gray", anchor="w")
        self.status_label.grid(row=0, column=0, sticky="w")

        # Buttons Container
        action_btn_frame = ctk.CTkFrame(action_frame, fg_color="transparent")
        action_btn_frame.grid(row=0, column=1, sticky="e")

        # Analyze Button
        self.analyze_button = ctk.CTkButton(action_btn_frame, text="🤖 ANALYZE & CUT", 
                                            command=self.start_analysis,
                                            font=ctk.CTkFont(size=14, weight="bold"),
                                            fg_color="#2B2B2B", hover_color="#404040", 
                                            border_width=1, border_color="#555555",
                                            width=160, height=40)
        self.analyze_button.pack(side="left", padx=(0, 10))

        self.cut_button = ctk.CTkButton(action_btn_frame, text="CUT CLIPS", command=self.start_processing, width=150, height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.cut_button.pack(side="left", padx=(0, 10))

        self.open_folder_button = ctk.CTkButton(action_btn_frame, text="📂 Open Folder", command=self.open_output_folder, width=120, height=40, fg_color="transparent", border_width=1, text_color=("gray10", "gray90"))
        self.open_folder_button.pack(side="left", padx=(10, 0))

    def start_script_generation(self):
        if not self.video_path:
            messagebox.showwarning("Warning", "Please select a video file first.")
            return
        
        if not self.api_key:
            messagebox.showwarning("Warning", "Please configure your Gemini API Key in Settings first.")
            self.show_settings_dialog()
            return

        self.gen_script_btn.configure(state="disabled")
        self.progress_bar.grid()
        self.progress_bar.set(0) # Reset
        
        threading.Thread(target=self.run_script_thread, daemon=True).start()

    def on_tone_change(self, *args):
        self.custom_prompt = None # Reset custom prompt when tone changes
        # Auto-enable Generate button when tone changes (Failsafe)
        if hasattr(self, 'gen_script_btn'):
            self.gen_script_btn.configure(state="normal")

    def get_prompt_for_tone(self, tone):
        base_prompt = """Tonton film ini. Bertindaklah sebagai narator YouTube "Alur Film" profesional."""
        
        if tone == "👻 Misterius & Mencekam":
            specific_prompt = """Tugasmu:
Buat naskah alur cerita yang MENCEKAM dan PENUH TEKA-TEKI.
1.  **Intro (Hook)**: Mulai dengan kalimat yang bikin merinding atau pertanyaan misterius. Rangkum teror utama film ini dalam 2-3 kalimat.
2.  **Isi Cerita**: Ceritakan secara kronologis. Fokus pada ATMOSFER dan KETAKUTAN karakter. Deskripsikan suara, bayangan, dan perasaan terancam dengan detail. Gali psikologis karakter saat menghadapi teror.
3.  **Detail Unik**: Perhatikan detail janggal, penampakan sekilas, atau simbolisme mengerikan yang mungkin dilewatkan penonton biasa.
4.  **Outro**: Berikan kesimpulan yang menyisakan rasa tidak nyaman atau pertanyaan filosofis tentang ketakutan.

Gaya Bahasa: Nada serius, perlahan, dan penuh ketegangan. Gunakan kalimat yang membangun rasa penasaran dan takut. Jangan melucu. Buat penonton merasa tidak nyaman dan waspada.
Target Durasi: Buat naskah yang cukup detail untuk video durasi 15-30 menit."""

        elif tone == "😭 Dramatis & Emosional":
            specific_prompt = """Tugasmu:
Buat naskah alur cerita yang MENYENTUH HATI dan MENGURAS AIR MATA.
1.  **Intro (Hook)**: Mulai dengan kalimat puitis atau emosional tentang cinta/kehidupan. Rangkum konflik batin utama film ini dalam 2-3 kalimat.
2.  **Isi Cerita**: Ceritakan secara kronologis. Fokus UTAMA pada PERASAAN dan HUBUNGAN antar karakter. Gali gejolak batin, kesedihan, kebahagiaan, dan kekecewaan mereka sedalam mungkin.
3.  **Detail Unik**: Perhatikan bahasa tubuh, tatapan mata, atau keheningan yang mengandung makna emosional mendalam.
4.  **Outro**: Berikan renungan mendalam tentang pelajaran hidup atau cinta dari kisah ini.

Gaya Bahasa: Puitis, mendalam, dan menyentuh hati. Gunakan kata-kata yang menggugah empati (sedih, haru, bahagia, kecewa). Nada bicara lembut dan penuh perasaan.
Target Durasi: Buat naskah yang cukup detail untuk video durasi 15-30 menit."""

        elif tone == "💥 Action & Energik":
            specific_prompt = """Tugasmu:
Buat naskah alur cerita yang SERU, TEGANG, dan MEMACU ADRENALIN.
1.  **Intro (Hook)**: Mulai dengan deskripsi situasi genting atau ledakan aksi. Rangkum misi atau ancaman utama film ini dalam 2-3 kalimat.
2.  **Isi Cerita**: Ceritakan secara kronologis. Fokus pada KOREOGRAFI AKSI dan STRATEGI. Deskripsikan pertarungan, kejar-kejaran, dan taktik dengan dinamis. Jelaskan juga taruhan nyawa yang dihadapi karakter.
3.  **Detail Unik**: Perhatikan detail senjata, teknik bertarung, atau manuver cerdas yang mungkin dilewatkan penonton biasa.
4.  **Outro**: Berikan kesimpulan tentang siapa pemenangnya dan dampak dari pertempuran tersebut.

Gaya Bahasa: Cepat, tegas, dan bersemangat! Gunakan kalimat-kalimat pendek yang "punchy". Gunakan kata kerja yang kuat dan dinamis (menghajar, meledakkan, menyergap). Jangan bertele-tele.
Target Durasi: Buat naskah yang cukup detail untuk video durasi 15-30 menit."""

        elif tone == "🎓 Formal & Edukatif":
            specific_prompt = """Tugasmu:
Buat naskah alur cerita yang JELAS, LOGIS, dan MENAMBAH WAWASAN.
1.  **Intro (Hook)**: Mulai dengan fakta menarik atau premis unik film ini. Rangkum pertanyaan besar yang diajukan film ini dalam 2-3 kalimat.
2.  **Isi Cerita**: Ceritakan secara kronologis. Fokus pada PLOT dan KONSEP. Jelaskan logika cerita, teknologi (jika Sci-Fi), atau konteks sejarah (jika Biografi) dengan runtut. Analisa keputusan karakter secara rasional.
3.  **Detail Unik**: Perhatikan detail ilmiah, referensi sejarah, atau foreshadowing cerdas yang disusun oleh pembuat film.
4.  **Outro**: Berikan analisis objektif tentang pesan film dan relevansinya dengan dunia nyata.

Gaya Bahasa: Objektif, informatif, dan analitis. Nada bicara tenang, berwibawa, dan terpercaya. Gunakan bahasa Indonesia yang baik dan benar, hindari bahasa gaul.
Target Durasi: Buat naskah yang cukup detail untuk video durasi 15-30 menit."""

        else: # Default: 🍿 Santai & Jenaka
            specific_prompt = """Tugasmu:
Buat naskah alur cerita yang MENARIK dan MENGHIBUR.
1.  **Intro (Hook)**: Mulai dengan kalimat yang bikin penasaran, rangkum konflik utama film ini dalam 2-3 kalimat untuk menahan penonton.
2.  **Isi Cerita**: Ceritakan secara kronologis. JANGAN cuma jelaskan visual, tapi gali MOTIVASI dan PERASAAN karakter. Kenapa mereka melakukan itu? Apa yang mereka rasakan?
3.  **Detail Unik**: Perhatikan detail kecil atau ekspresi mikro yang mungkin dilewatkan penonton biasa.
4.  **Outro**: Berikan kesimpulan singkat atau pesan moral dari film ini.

Gaya Bahasa: Bahasa Indonesia sehari-hari yang luwes, akrab (seperti ngobrol sama teman), seru, dan sedikit jenaka. Gunakan kata-kata santai tapi tetap sopan. Boleh selipkan sedikit humor atau celetukan ringan untuk mencairkan suasana. Hindari bahasa kaku/baku.
Target Durasi: Buat naskah yang cukup detail untuk video durasi 15-30 menit."""

        json_instruction = """
PENTING: Di akhir respons, berikan JSON list berisi timestamp untuk cutting video.
Format JSON:
[
  {"start_time": "HH:MM:SS", "end_time": "HH:MM:SS", "script_segment": "Ringkasan adegan..."}
]"""

        return f"{base_prompt}\n\n{specific_prompt}\n\n{json_instruction}"

    def open_prompt_editor(self):
        # Create Toplevel window
        editor = ctk.CTkToplevel(self)
        editor.title("Edit Prompt")
        editor.geometry("600x500")
        editor.grab_set() # Modal

        # Get current prompt (custom or default)
        current_prompt = self.custom_prompt if self.custom_prompt else self.get_prompt_for_tone(self.tone_var.get())

        # Textbox
        textbox = ctk.CTkTextbox(editor, font=ctk.CTkFont(size=12), wrap="word")
        textbox.pack(fill="both", expand=True, padx=10, pady=10)
        textbox.insert("0.0", current_prompt)

        # Save Button
        def save_prompt():
            self.custom_prompt = textbox.get("0.0", "end").strip()
            editor.destroy()
            self.update_status("Custom prompt saved!")

        save_btn = ctk.CTkButton(editor, text="Save Prompt", command=save_prompt)
        save_btn.pack(pady=10)

    def run_script_thread(self):
        try:
            client = GeminiClient(self.api_key)
            # Pass existing uploaded file if available
            if self.uploaded_video_file:
                self.update_status("Reusing uploaded video...")
            else:
                self.update_status("Uploading video to Gemini...")
            
            # Select Prompt
            if self.custom_prompt:
                prompt = self.custom_prompt
                print("Using CUSTOM prompt.")
            else:
                prompt = self.get_prompt_for_tone(self.tone_var.get())
                print(f"Using DEFAULT prompt for {self.tone_var.get()}.")
            
            script_result, video_file = client.analyze_video(self.video_path, prompt, self.model_name, existing_video_file=self.uploaded_video_file, progress_callback=self.update_progress_callback)
            
            # Store the uploaded file object for reuse
            self.uploaded_video_file = video_file
            
            self.update_progress_callback(1.0, "Script generation complete!")
            self.after(0, lambda: self.finish_script_generation(script_result))
            
        except Exception as e:
            self.update_status(f"Script Error: {str(e)}")
            print(f"Script Error Traceback: {e}")
            self.after(0, lambda: messagebox.showerror("Script Error", str(e)))
            # self.after(0, self.reset_ui) # Moved to finally
        finally:
            # Ensure UI is reset no matter what happens
            self.after(0, self.reset_ui)

    def update_progress_callback(self, progress, message=""):
        # Ensure UI updates happen on the main thread
        self.after(0, lambda: self._update_progress_ui(progress, message))

    def _update_progress_ui(self, progress, message):
        self.progress_bar.set(progress)
        if message:
            # Update status label based on current tab
            if self.tabview.get() == "📝 Script Generator":
                self.status_label_script.configure(text=message)
            elif self.tabview.get() == "✂️ Video Cutter":
                self.status_label.configure(text=message)

    def manual_reset(self):
        self.script_textbox.delete("1.0", "end")
        self.script_textbox.insert("0.0", "Script will appear here after generation...")
        self.update_status("Ready to generate (Video cached).")
        # Force re-enable buttons
        self.reset_ui()

    def finish_script_generation(self, script_text):
        self.script_textbox.delete("1.0", "end")
        self.script_textbox.insert("0.0", script_text)
        self.update_status("Script generation complete!")
        self.reset_ui()

    def save_script(self):
        script_content = self.script_textbox.get("1.0", "end-1c")
        if not script_content.strip() or script_content == "Script will appear here after generation...":
            messagebox.showwarning("Warning", "No script to save.")
            return
            
        file_path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text Files", "*.txt")])
        if file_path:
            try:
                with open(file_path, "w") as f:
                    f.write(script_content)
                messagebox.showinfo("Success", "Script saved successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Could not save file: {e}")

    def reset_ui(self):
        self.progress_bar.stop()
        self.progress_bar.grid_remove()
        self.cut_button.configure(state="normal")
        self.analyze_button.configure(state="normal")
        self.gen_script_btn.configure(state="normal")

    def select_video(self):
        filename = filedialog.askopenfilename(title="Select Video File", filetypes=[("Video Files", "*.mp4 *.mov *.mkv *.avi")])
        if filename:
            self.video_path = filename
            self.uploaded_video_file = None # Reset cache when new video selected
            self.path_label.configure(text=f"✅ {os.path.basename(filename)}", text_color=("#2CC985", "#2CC985"))
            self.update_status("Video loaded successfully.")
            
            # Clear previous results
            self.script_textbox.delete("1.0", "end")
            self.script_textbox.insert("0.0", "Script will appear here after generation...")
            self.json_textbox.delete("1.0", "end")
            self.json_textbox.insert("0.0", self.placeholder_text)
            self.json_textbox.configure(text_color="gray")

    def select_output_folder(self):
        folder = filedialog.askdirectory(title="Select Output Folder")
        if folder:
            self.output_folder = folder
            self.output_label.configure(text=f"Output: .../{os.path.basename(folder)}", text_color=("#2CC985", "#2CC985"))

    def drop_video(self, event):
        # Get dropped file path (remove curly braces if present - common in Tkinter DnD)
        file_path = event.data
        if file_path.startswith('{') and file_path.endswith('}'):
            file_path = file_path[1:-1]
            
        if os.path.isfile(file_path):
            # Check extension
            _, ext = os.path.splitext(file_path)
            if ext.lower() in ['.mp4', '.mov', '.mkv', '.avi']:
                self.video_path = file_path
                self.uploaded_video_file = None # Reset cache when new video dropped
                self.path_label.configure(text=f"✅ {os.path.basename(file_path)}", text_color=("#2CC985", "#2CC985"))
                self.update_status("Video selected via Drag & Drop.")
                
                # Clear previous results
                self.script_textbox.delete("1.0", "end")
                self.script_textbox.insert("0.0", "Script will appear here after generation...")
                self.json_textbox.delete("1.0", "end")
                self.json_textbox.insert("0.0", self.placeholder_text)
                self.json_textbox.configure(text_color="gray")
            else:
                messagebox.showerror("Error", "Invalid file type. Please drop a video file.")

    def on_enter_json(self, event):
        if self.json_textbox.get("1.0", "end-1c") == self.placeholder_text:
            self.json_textbox.delete("1.0", "end")
            self.json_textbox.configure(text_color=("black", "white")) # Restore normal color

    def on_leave_json(self, event):
        if not self.json_textbox.get("1.0", "end-1c").strip():
            self.json_textbox.insert("0.0", self.placeholder_text)
            self.json_textbox.configure(text_color="gray") # Dim color for placeholder

    def open_output_folder(self):
        if self.output_folder:
            target_dir = self.output_folder
        elif self.video_path:
            target_dir = os.path.dirname(self.video_path)
        else:
            messagebox.showinfo("Info", "Please select a video or output folder first.")
            return

        try:
            subprocess.run(["open", target_dir], check=True)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open folder:\n{e}")

    def start_processing(self):
        if not self.video_path:
            messagebox.showerror("Error", "Please select a source video first.")
            return

        json_text = self.json_textbox.get("1.0", "end-1c")
        try:
            # Basic cleanup if user pasted extra text
            start_idx = json_text.find('[')
            end_idx = json_text.rfind(']') + 1
            if start_idx != -1 and end_idx != -1:
                json_text = json_text[start_idx:end_idx]
            
            timestamps = json.loads(json_text)
            if not isinstance(timestamps, list):
                raise ValueError("JSON must be a list of objects.")
        except Exception as e:
            messagebox.showerror("JSON Error", f"Invalid JSON format:\n{e}")
            return

        self.cut_button.configure(state="disabled")
        self.status_label.configure(text="Processing... Please wait.")
        self.progress_bar.grid() # Show progress bar
        self.progress_bar.set(0) # Reset

        # Run in separate thread
        thread = threading.Thread(target=self.process_video, args=(timestamps,))
        thread.start()

    def process_video(self, timestamps):
        try:
            # Determine output directory
            if self.output_folder:
                output_dir = self.output_folder
            else:
                output_dir = os.path.dirname(self.video_path)
            
            # Helper to convert HH:MM:SS or MM:SS to seconds
            def time_to_seconds(time_str):
                parts = list(map(float, time_str.split(':')))
                if len(parts) == 3:
                    return parts[0] * 3600 + parts[1] * 60 + parts[2]
                elif len(parts) == 2:
                    return parts[0] * 60 + parts[1]
                else:
                    return parts[0]

            # 1. Cut clips
            self.update_status(f"Cutting {len(timestamps)} clips...")
            total_clips = len(timestamps)
            
            for i, clip_data in enumerate(timestamps):
                # Update progress
                progress = (i / total_clips)
                self.update_progress_callback(progress, f"Cutting clip {i+1} of {total_clips}...")
                
                start_str = clip_data['start_time']
                end_str = clip_data['end_time']
                start = time_to_seconds(start_str)
                end = time_to_seconds(end_str)
                
                # Sanitize time string for filename (replace : with -)
                safe_start_time = start_str.replace(':', '-')
                
                # Get script_segment (default to empty if not present)
                script_segment = clip_data.get('script_segment', '')
                # Sanitize segment name (keep only alphanumeric, dashes, underscores)
                safe_segment = "".join([c for c in script_segment if c.isalnum() or c in (' ', '-', '_')]).strip().replace(' ', '_')
                # Limit length to avoid too long filenames
                safe_segment = safe_segment[:50]
                
                suffix = f"_{safe_segment}" if safe_segment else ""
                
                # Force MP4 output
                output_filename = os.path.join(output_dir, f"clip_{i+1:03d}_{safe_start_time}{suffix}.mp4")
                
                # Use subprocess to call FFmpeg directly
                # This is safer than moviepy because we can exclude subtitles (-map 0:v -map 0:a)
                # which often cause errors when converting MKV -> MP4
                duration = end - start
                ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe() # Get bundled/installed ffmpeg path
                cmd = [
                    ffmpeg_exe, "-y",
                    "-ss", str(start),
                    "-i", self.video_path,
                    "-t", str(duration),
                    "-map", "0:v", "-map", "0:a", # Only copy Video and Audio (ignore incompatible subtitles)
                    "-c", "copy", # Stream copy (fast, no re-encode)
                    output_filename
                ]
                
                # Run command and capture output to avoid popup windows or hanging
                try:
                    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                except subprocess.CalledProcessError as e:
                    if e.returncode == 234:
                        print(f"Ignored FFmpeg warning (exit code 234) for clip {i+1}")
                    else:
                        raise e

            self.update_progress_callback(1.0, f"Done! Saved {len(timestamps)} clips.")
            
            # Auto-open removed as requested
            # try:
            #     subprocess.run(["open", output_dir], check=True)
            # except Exception as e:
            #     print(f"Could not open folder: {e}")

            # Custom Success Dialog with "Open Folder" button
            self.show_success_dialog(output_dir, len(timestamps))

        except Exception as e:
            self.update_status(f"Error: {str(e)}")
            messagebox.showerror("Processing Error", str(e))
        finally:
            self.after(0, self.reset_ui)

    def show_success_dialog(self, output_dir, count):
        # Create a custom top-level window
        dialog = ctk.CTkToplevel(self)
        dialog.title("Success")
        dialog.geometry("400x200")
        dialog.resizable(False, False)
        
        # Make it modal
        dialog.transient(self)
        dialog.grab_set()
        
        # Center the dialog
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() // 2) - (dialog.winfo_width() // 2)
        y = self.winfo_y() + (self.winfo_height() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")

        # Message
        label = ctk.CTkLabel(dialog, text=f"✅ Successfully saved {count} clips!", font=ctk.CTkFont(size=16, weight="bold"))
        label.pack(pady=(30, 10))
        
        sub_label = ctk.CTkLabel(dialog, text=f"Location:\n{os.path.basename(output_dir)}", text_color="gray")
        sub_label.pack(pady=(0, 20))

        # Buttons Frame
        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(pady=10)

        def open_folder():
            try:
                subprocess.run(["open", output_dir], check=True)
                dialog.destroy()
            except Exception as e:
                print(e)

        open_btn = ctk.CTkButton(btn_frame, text="📂 Open Folder", command=open_folder, width=120)
        open_btn.pack(side="left", padx=10)

        ok_btn = ctk.CTkButton(btn_frame, text="OK", command=dialog.destroy, width=80, fg_color="transparent", border_width=1, text_color=("gray10", "gray90"))
        ok_btn.pack(side="left", padx=10)

    def show_instructions(self, prompt_type="Instruksi 1"):
        # Create a custom top-level window
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"{prompt_type} Prompt")
        dialog.geometry("600x500") # Increased height for longer text
        
        # Make it modal
        dialog.transient(self)
        
        # Center the dialog
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() // 2) - (dialog.winfo_width() // 2)
        y = self.winfo_y() + (self.winfo_height() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")

        label = ctk.CTkLabel(dialog, text=f"Copy {prompt_type} ini untuk AI:", font=ctk.CTkFont(size=14, weight="bold"))
        label.pack(pady=(20, 10), padx=20, anchor="w")

        if prompt_type == "Instruksi 1":
            prompt_text = """Tonton film ini. Bertindaklah sebagai narator YouTube "Alur Film" kelas atas.
Tugasmu:
Ceritakan alurnya secara kronologis tapi fokus pada EMOSI KARAKTER. Jelaskan mengapa mereka melakukan itu (motivasi tersembunyi), bukan cuma apa yang mereka lakukan.
Deteksi momen-momen tokoh dalam film, keadaan sekitar, latar belakang, atau apapun yang menarik dari sebuah moment di video itu untuk dijelaskan ke penonton. 
Gaya bahasa: Storytelling alur cerita, dengan bahasa sehari hari yang akrab dan sedikit jenaka"""
        else:
            prompt_text = """Dari video yang diupload, sekarang Tugasmu adalah menjadi Video Editor.
Tonton video film tersebut dengan teliti, jangan sampai salah buat section, sesuaikan dengan naskah dan paragraf pada naskah, lalu cari Timestamp (Waktu Mulai - Waktu Akhir) yang paling relevan untuk memvisualisasikan setiap paragraf naskah ini.
Format Output WAJIB JSON seperti ini:
[
{
"section_id": 1,
"script_segment": "Intro - Wajah lelah Musa tua di gurun",
"start_time": "00:00:10",
"end_time": "00:00:25"
},
{
"section_id": 2,
"script_segment": "Part 1 - Bayi di sungai Nil",
"start_time": "00:05:30",
"end_time": "00:06:15"
}
... dan seterusnya
]"""

        textbox = ctk.CTkTextbox(dialog, width=550, height=350, font=ctk.CTkFont(size=13))
        textbox.pack(pady=10, padx=20)
        textbox.insert("0.0", prompt_text)
        
        copy_btn = ctk.CTkButton(dialog, text="Copy to Clipboard", command=lambda: self.copy_to_clipboard(prompt_text, dialog))
        copy_btn.pack(pady=10)

    def copy_to_clipboard(self, text, dialog):
        self.clipboard_clear()
        self.clipboard_append(text)
        dialog.destroy()
        messagebox.showinfo("Copied", "Instruksi berhasil disalin!")

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_config(self, api_key, model_name):
        self.api_key = api_key
        self.model_name = model_name
        with open(CONFIG_FILE, "w") as f:
            json.dump({"api_key": api_key, "model_name": model_name}, f)

    def show_settings_dialog(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Settings")
        dialog.geometry("500x350")
        dialog.transient(self)
        
        # Center
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() // 2) - (dialog.winfo_width() // 2)
        y = self.winfo_y() + (self.winfo_height() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")

        # API Key Section
        ctk.CTkLabel(dialog, text="Gemini API Key", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(20, 5))
        entry = ctk.CTkEntry(dialog, width=400, placeholder_text="Paste your Google Gemini API Key here...")
        entry.pack(pady=5)
        if self.api_key:
            entry.insert(0, self.api_key)
            
        link_label = ctk.CTkLabel(dialog, text="Get API Key: aistudio.google.com/app/apikey", text_color="#58a6ff", cursor="hand2")
        link_label.pack(pady=(0, 15))
        link_label.bind("<Button-1>", lambda e: webbrowser.open("https://aistudio.google.com/app/apikey"))

        # Model Selection Section
        ctk.CTkLabel(dialog, text="AI Model", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(10, 5))
        
        # Updated models based on available list
        models = ["gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-2.5-flash", "gemini-3-pro-preview"]
        model_var = ctk.StringVar(value=self.model_name)
        model_menu = ctk.CTkOptionMenu(dialog, values=models, variable=model_var, width=200)
        model_menu.pack(pady=5)

        def save():
            key = entry.get().strip()
            model = model_var.get()
            if key:
                self.save_config(key, model)
                messagebox.showinfo("Success", f"Settings saved!\nModel: {model}")
                dialog.destroy()
            else:
                messagebox.showwarning("Warning", "Please enter an API Key.")

        ctk.CTkButton(dialog, text="Save Settings", command=save).pack(pady=20)

    def start_analysis(self):
        if not self.video_path:
            messagebox.showwarning("Warning", "Please select a video file first.")
            return
        
        if not self.api_key:
            messagebox.showwarning("Warning", "Please configure your Gemini API Key in Settings first.")
            self.show_settings_dialog()
            return

        self.analyze_button.configure(state="disabled")
        self.cut_button.configure(state="disabled")
        self.progress_bar.grid()
        self.progress_bar.set(0)
        
        threading.Thread(target=self.run_analysis_thread, daemon=True).start()

    def run_analysis_thread(self):
        try:
            client = GeminiClient(self.api_key)
            
            # Pass existing uploaded file if available
            if self.uploaded_video_file:
                self.update_status("Reusing uploaded video...")
            else:
                self.update_status("Uploading video to Gemini...")
            
            # Check if there is a script in the Script Generator tab
            script_content = self.script_textbox.get("1.0", "end-1c").strip()
            has_script = script_content and script_content != "Script will appear here after generation..."

            if has_script:
                print("Using generated script for analysis...")
                prompt = f"""Dari video yang diupload, sekarang Tugasmu adalah menjadi Video Editor.
Berikut adalah NASKAH CERITA yang sudah dibuat untuk video ini:
---
{script_content}
---
Tugasmu:
Tonton video film tersebut dengan teliti, cari Timestamp (Waktu Mulai - Waktu Akhir) yang paling relevan untuk memvisualisasikan SETIAP BAGIAN dari naskah di atas.
Pastikan visual yang dipilih benar-benar menggambarkan apa yang diceritakan di naskah.
Format Output WAJIB JSON seperti ini:
[
{{
"section_id": 1,
"script_segment": "Kutipan kalimat awal dari naskah...",
"start_time": "00:00:10",
"end_time": "00:00:25"
}},
...
]"""
            else:
                # Default Prompt (Instruksi 2)
                prompt = """Dari video yang diupload, sekarang Tugasmu adalah menjadi Video Editor.
Tonton video film tersebut dengan teliti, jangan sampai salah buat section, sesuaikan dengan naskah dan paragraf pada naskah, lalu cari Timestamp (Waktu Mulai - Waktu Akhir) yang paling relevan untuk memvisualisasikan setiap paragraf naskah ini.
Format Output WAJIB JSON seperti ini:
[
{
"section_id": 1,
"script_segment": "Intro - Wajah lelah Musa tua di gurun",
"start_time": "00:00:10",
"end_time": "00:00:25"
},
...
]"""
            
            json_result, video_file = client.analyze_video(self.video_path, prompt, self.model_name, existing_video_file=self.uploaded_video_file, progress_callback=self.update_progress_callback)
            
            # Store the uploaded file object for reuse
            self.uploaded_video_file = video_file
            
            # Clean up JSON (remove markdown backticks if any)
            json_result = json_result.replace("```json", "").replace("```", "").strip()
            
            # Update UI
            self.after(0, lambda: self.finish_analysis(json_result))
            
        except Exception as e:
            self.update_status(f"Analysis Error: {str(e)}")
            messagebox.showerror("Analysis Error", str(e))
            self.after(0, self.reset_ui)

    def finish_analysis(self, json_text):
        self.json_textbox.delete("1.0", "end")
        self.json_textbox.insert("0.0", json_text)
        self.json_textbox.configure(text_color=("black", "white")) # Ensure normal color
        
        self.update_status("Analysis complete! Review JSON and click CUT CLIPS.")
        self.reset_ui()
        
        # Optional: Auto-start cutting?
        # self.start_processing() 

    def update_status(self, text):
        self.after(0, lambda: self._update_status_labels(text))

    def _update_status_labels(self, text):
        self.status_label.configure(text=text)
        if hasattr(self, 'status_label_script'):
            self.status_label_script.configure(text=text)

    def update_progress_callback(self, value, text):
        self.after(0, lambda: self._update_progress_ui(value, text))

    def _update_progress_ui(self, value, text):
        self.progress_bar.set(value)
        percent = int(value * 100)
        full_text = f"{text} ({percent}%)"
        self.status_label.configure(text=full_text)
        if hasattr(self, 'status_label_script'):
            self.status_label_script.configure(text=full_text)

    def reset_ui(self):
        self.progress_bar.stop()
        self.progress_bar.grid_remove() # Hide progress bar
        self.cut_button.configure(state="normal")
        self.analyze_button.configure(state="normal")

if __name__ == "__main__":
    app = StoryRecapCutterApp()
    app.mainloop()
