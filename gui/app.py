import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import time
import os
import sys

# Add parent directory to path to import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import license, excel_merger, accessibility
from utils.error_logger import get_error_logger
from utils.recent_files import get_recent_files_manager
from utils.bank_detector import get_bank_detector
from backend import converter

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("BankZip - PDF to Excel Converter")
        
        # Auto-detect screen size and set responsive window dimensions
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        
        # Calculate window size as percentage of screen (80% width, 85% height)
        window_width = int(screen_width * 0.75)
        window_height = int(screen_height * 0.80)
        
        # Set minimum and maximum constraints
        min_width = 850
        min_height = 650
        max_width = 1400
        max_height = 1000
        
        # Apply constraints
        window_width = max(min_width, min(window_width, max_width))
        window_height = max(min_height, min(window_height, max_height))
        
        # Center window on screen
        x_position = (screen_width - window_width) // 2
        y_position = (screen_height - window_height) // 2
        
        self.geometry(f"{window_width}x{window_height}+{x_position}+{y_position}")
        self.minsize(min_width, min_height)  # Minimum window size for responsiveness

        # Check License
        self.license_status = license.check_license()
        if self.license_status["status"] == "expired":
            self.show_license_dialog("Trial Expired")
        
        # Keyboard shortcuts for accessibility
        self.bind("<Control-o>", lambda e: self.browse_path())
        self.bind("<Control-m>", lambda e: self.tabview.set("Excel Merger"))
        self.bind("<Control-c>", lambda e: self.tabview.set("PDF Converter"))
        self.bind("<F1>", lambda e: self.show_about_dialog())
        self.bind("<Control-l>", lambda e: self.show_license_dialog() if self.license_status["status"] != "licensed" else None)
        
        # Bind window resize event for responsive behavior
        self.bind("<Configure>", self.on_window_resize)
        
        # Configure responsive grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Main Container - Fully Responsive
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        main_container.grid_columnconfigure(0, weight=1)
        main_container.grid_rowconfigure(1, weight=1)  # Tab area expands

        # ===== HEADER SECTION =====
        header_frame = ctk.CTkFrame(main_container, height=70)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header_frame.grid_columnconfigure(2, weight=1)  # Middle column expands
        header_frame.grid_propagate(False)
        
        # Logo (left side)
        try:
            logo_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "logo.png")
            if os.path.exists(logo_path):
                from PIL import Image
                logo_image = Image.open(logo_path)
                # Resize logo to fit header
                logo_image = logo_image.resize((50, 50), Image.Resampling.LANCZOS)
                self.logo_photo = ctk.CTkImage(light_image=logo_image, dark_image=logo_image, size=(50, 50))
                logo_label = ctk.CTkLabel(header_frame, image=self.logo_photo, text="")
                logo_label.grid(row=0, column=0, padx=(15, 10), pady=10, sticky="w")
            else:
                # Fallback if logo not found
                logo_label = ctk.CTkLabel(header_frame, text="🏦", font=ctk.CTkFont(size=32))
                logo_label.grid(row=0, column=0, padx=(15, 10), pady=10, sticky="w")
        except Exception as e:
            # Fallback emoji if PIL not available or error
            logo_label = ctk.CTkLabel(header_frame, text="🏦", font=ctk.CTkFont(size=32))
            logo_label.grid(row=0, column=0, padx=(15, 10), pady=10, sticky="w")
        
        # App Title
        title_label = ctk.CTkLabel(header_frame, text="BankZip", 
                                   font=ctk.CTkFont(size=26, weight="bold"))
        title_label.grid(row=0, column=1, padx=5, pady=10, sticky="w")
        
        # License Status Badge (right side)
        status_color = "green" if self.license_status["status"] == "licensed" else "orange"
        self.label_license = ctk.CTkLabel(header_frame, 
                                         text=self.license_status["message"],
                                         font=ctk.CTkFont(size=11),
                                         text_color=status_color,
                                         fg_color=("gray85", "gray20"),
                                         corner_radius=6,
                                         padx=12, pady=6)
        self.label_license.grid(row=0, column=3, padx=15, pady=10, sticky="e")

        # ===== TABVIEW SECTION (Main Content - Fully Responsive) =====
        self.tabview = ctk.CTkTabview(main_container)
        self.tabview.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        
        # Create tabs
        self.tab_converter = self.tabview.add("PDF Converter")
        self.tab_merger = self.tabview.add("Excel Merger")
        
        # Configure tab responsiveness - CRITICAL for scaling
        self.tab_converter.grid_columnconfigure(0, weight=1)
        self.tab_converter.grid_rowconfigure(4, weight=1)
        
        self.tab_merger.grid_columnconfigure(0, weight=1)
        self.tab_merger.grid_rowconfigure(2, weight=1)
        
        # Setup tabs
        self.setup_converter_tab()
        self.setup_merger_tab()
        
        # ===== FOOTER SECTION (Compact) =====
        footer_frame = ctk.CTkFrame(main_container, fg_color="transparent", height=40)
        footer_frame.grid(row=2, column=0, sticky="ew")
        footer_frame.grid_columnconfigure(1, weight=1)
        
        # Left: License button (if needed)
        if self.license_status["status"] != "licensed":
            self.btn_license = ctk.CTkButton(footer_frame, text="🔑 Enter License", 
                                            command=lambda: self.show_license_dialog(), 
                                            fg_color="transparent", 
                                            border_width=2,
                                            width=130,
                                            height=32)
            self.btn_license.grid(row=0, column=0, padx=5, sticky="w")
        
        # Center: Version info (subtle)
        version_label = ctk.CTkLabel(footer_frame, 
                                     text="v1.0.0",
                                     font=ctk.CTkFont(size=9),
                                     text_color="gray")
        version_label.grid(row=0, column=1, padx=5)
        
        # Right: About button
        about_btn = ctk.CTkButton(footer_frame, text="ℹ️ About", 
                                 command=self.show_about_dialog,
                                 fg_color="transparent", 
                                 border_width=2,
                                 width=100,
                                 height=32)
        about_btn.grid(row=0, column=2, padx=5, sticky="e")
    
    def on_window_resize(self, event):
        """Handle window resize for responsive behavior"""
        # Only process resize events for the main window
        if event.widget == self:
            width = event.width
            height = event.height
            
            # Adjust font sizes based on window size for better responsiveness
            # This is optional but enhances UX on different screen sizes
            pass  # CustomTkinter handles most scaling automatically

    def setup_converter_tab(self):
        """Setup PDF to Excel converter tab - Fully Responsive"""
        tab = self.tab_converter
        
        # Configure responsive columns and rows
        tab.grid_columnconfigure(0, weight=0)  # Labels don't expand
        tab.grid_columnconfigure(1, weight=1)  # Input fields expand
        tab.grid_columnconfigure(2, weight=0)  # Buttons stay fixed
        tab.grid_columnconfigure(3, weight=0)  # Auto-detect button
        tab.grid_rowconfigure(5, weight=1)  # Progress area can expand vertically
        
        # Bank Selection with Auto-Detect
        ctk.CTkLabel(tab, text="Select Bank:", font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=0, column=0, padx=15, pady=12, sticky="w")
        self.bank_option_menu = ctk.CTkOptionMenu(tab, values=[
            "HDFC", "ICICI", "SBI", "Axis", "Kotak", "IDFC", "Bank of Maharashtra", 
            "Federal", "Equitas", "PNB", "Fino", "Slice", "Indian Post Payment Bank", 
            "KVB", "Indian Bank", "Canara", "Bandhan"
        ], width=200)
        self.bank_option_menu.grid(row=0, column=1, padx=5, pady=12, sticky="ew")
        
        # Auto-Detect button
        self.btn_auto_detect = ctk.CTkButton(tab, text="🔍 Auto-Detect", 
                                            command=self.auto_detect_bank,
                                            width=120, height=32,
                                            fg_color="#2B7A0B", hover_color="#1f5708")
        self.btn_auto_detect.grid(row=0, column=2, columnspan=2, padx=(5, 15), pady=12, sticky="e")
        accessibility.create_tooltip(self.btn_auto_detect, "Automatically detect bank from PDF")
        
        # Recent Files dropdown
        recent_frame = ctk.CTkFrame(tab, fg_color="transparent")
        recent_frame.grid(row=1, column=0, columnspan=4, padx=15, pady=8, sticky="ew")
        recent_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(recent_frame, text="Recent:", font=ctk.CTkFont(size=11)).grid(
            row=0, column=0, padx=(0, 10), sticky="w")
        
        self.recent_files_var = ctk.StringVar(value="No recent files")
        self.recent_files_menu = ctk.CTkOptionMenu(recent_frame, 
                                                   variable=self.recent_files_var,
                                                   values=["No recent files"],
                                                   command=self.load_recent_file,
                                                   width=200)
        self.recent_files_menu.grid(row=0, column=1, padx=5, sticky="ew")
        
        self.btn_clear_recent = ctk.CTkButton(recent_frame, text="🗑️ Clear", 
                                             command=self.clear_recent_files,
                                             width=80, height=28,
                                             fg_color="transparent", border_width=1)
        self.btn_clear_recent.grid(row=0, column=2, padx=5)
        accessibility.create_tooltip(self.btn_clear_recent, "Clear recent files list")
        
        # Load recent files on startup
        self.update_recent_files_menu()
        
        # Auto-Detect button (v1.1)
        self.btn_auto_detect = ctk.CTkButton(tab, text="🔍 Auto-Detect", 
                                            command=self.auto_detect_bank,
                                            width=120, height=32,
                                            fg_color="#2B7A0B", hover_color="#1f5708")
        self.btn_auto_detect.grid(row=0, column=3, padx=(5, 15), pady=12)
        accessibility.create_tooltip(self.btn_auto_detect, "Automatically detect bank from PDF")
        # Recent Files dropdown (v1.1)
        recent_frame = ctk.CTkFrame(tab, fg_color="transparent")
        recent_frame.grid(row=1, column=0, columnspan=4, padx=15, pady=8, sticky="ew")
        recent_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(recent_frame, text="Recent:", font=ctk.CTkFont(size=11)).grid(
            row=0, column=0, padx=(0, 10), sticky="w")
        
        self.recent_files_var = ctk.StringVar(value="No recent files")
        self.recent_files_menu = ctk.CTkOptionMenu(recent_frame, 
                                                   variable=self.recent_files_var,
                                                   values=["No recent files"],
                                                   command=self.load_recent_file,
                                                   width=200)
        self.recent_files_menu.grid(row=0, column=1, padx=5, sticky="ew")
        
        self.btn_clear_recent = ctk.CTkButton(recent_frame, text="Clear", 
                                             command=self.clear_recent_files,
                                             width=80, height=28,
                                             fg_color="transparent", border_width=1)
        self.btn_clear_recent.grid(row=0, column=2, padx=5)
        
        # Load recent files
        self.update_recent_files_menu()


        # File/Folder Selection
        self.radio_var = ctk.IntVar(value=0)
        radio_frame = ctk.CTkFrame(tab, fg_color="transparent")
        radio_frame.grid(row=2, column=0, columnspan=4, padx=15, pady=8, sticky="w")
        
        ctk.CTkRadioButton(radio_frame, text="Single File", variable=self.radio_var, value=0, 
                          command=self.toggle_input_mode).pack(side="left", padx=(0, 20))
        ctk.CTkRadioButton(radio_frame, text="Batch Folder", variable=self.radio_var, value=1, 
                          command=self.toggle_input_mode).pack(side="left")

        # Path entry - expands with window
        self.entry_path = ctk.CTkEntry(tab, placeholder_text="Select file or folder...", height=36)
        self.entry_path.grid(row=3, column=0, columnspan=2, padx=15, pady=10, sticky="ew")
        accessibility.create_tooltip(self.entry_path, "Path to PDF file or folder containing PDFs")

        browse_btn = ctk.CTkButton(tab, text="📁 Browse", command=self.browse_path, width=120, height=36)
        browse_btn.grid(row=3, column=2, padx=(5, 15), pady=10, sticky="e")
        accessibility.create_tooltip(browse_btn, "Browse for files (Ctrl+O)")

        # Convert Button - expands horizontally
        self.btn_convert = ctk.CTkButton(tab, text="⚡ Convert to Excel", command=self.start_conversion, 
                                        height=50, font=ctk.CTkFont(size=16, weight="bold"),
                                        fg_color="#1f6aa5", hover_color="#174d7a")
        self.btn_convert.grid(row=4, column=0, columnspan=4, padx=15, pady=20, sticky="ew")
        accessibility.create_tooltip(self.btn_convert, "Convert selected PDF(s) to Excel format")

        # Progress - expands horizontally
        self.progress_bar = ctk.CTkProgressBar(tab, height=20)
        self.progress_bar.grid(row=5, column=0, columnspan=4, padx=15, pady=(10, 5), sticky="ew")
        self.progress_bar.set(0)

        self.label_status = ctk.CTkLabel(tab, text="Ready", font=ctk.CTkFont(size=11))
        self.label_status.grid(row=6, column=0, columnspan=4, padx=15, pady=(0, 15))

    def setup_merger_tab(self):
        """Setup Excel merger tab - Fully Responsive"""
        tab = self.tab_merger
        
        # Configure responsive grid
        tab.grid_columnconfigure(0, weight=1)  # Main column expands
        tab.grid_rowconfigure(2, weight=1)  # File list expands vertically
        
        # Title
        ctk.CTkLabel(tab, text="Merge Multiple Excel Files", 
                    font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, padx=15, pady=15, sticky="w")
        
        # File list label
        ctk.CTkLabel(tab, text="Selected Files:", font=ctk.CTkFont(size=12)).grid(
            row=1, column=0, padx=15, pady=(5, 2), sticky="w")
        
        # File list - expands both horizontally and vertically
        self.merger_listbox = ctk.CTkTextbox(tab, height=120)
        self.merger_listbox.grid(row=2, column=0, padx=15, pady=5, sticky="nsew")
        self.merger_files = []
        
        # Buttons
        btn_frame = ctk.CTkFrame(tab, fg_color="transparent")
        btn_frame.grid(row=3, column=0, padx=15, pady=10, sticky="ew")
        btn_frame.grid_columnconfigure(0, weight=1)
        
        # Center the buttons
        inner_btn_frame = ctk.CTkFrame(btn_frame, fg_color="transparent")
        inner_btn_frame.grid(row=0, column=0)
        
        ctk.CTkButton(inner_btn_frame, text="➕ Add Files", command=self.add_merger_files, 
                     width=140, height=36).pack(side="left", padx=5)
        ctk.CTkButton(inner_btn_frame, text="🗑️ Clear List", command=self.clear_merger_files, 
                     width=140, height=36).pack(side="left", padx=5)
        
        # Merge mode
        mode_label = ctk.CTkLabel(tab, text="Merge Mode:", font=ctk.CTkFont(size=13, weight="bold"))
        mode_label.grid(row=4, column=0, padx=15, pady=(15, 5), sticky="w")
        
        self.merge_mode_var = ctk.StringVar(value="separate")
        
        radio_frame = ctk.CTkFrame(tab, fg_color="transparent")
        radio_frame.grid(row=5, column=0, padx=30, pady=5, sticky="w")
        
        ctk.CTkRadioButton(radio_frame, text="📄 Separate Sheets (Each file = 1 sheet)", 
                          variable=self.merge_mode_var, value="separate",
                          font=ctk.CTkFont(size=12)).pack(anchor="w", pady=3)
        ctk.CTkRadioButton(radio_frame, text="📊 Consolidated Sheet (All data merged)", 
                          variable=self.merge_mode_var, value="consolidated",
                          font=ctk.CTkFont(size=12)).pack(anchor="w", pady=3)
        
        # MERGE BUTTON - expands horizontally
        self.btn_merge = ctk.CTkButton(tab, text="🔀 MERGE EXCEL FILES", command=self.start_merge, 
                                      height=50, font=ctk.CTkFont(size=16, weight="bold"),
                                      fg_color="#2B7A0B", hover_color="#1f5708")
        self.btn_merge.grid(row=6, column=0, padx=15, pady=20, sticky="ew")
        accessibility.create_tooltip(self.btn_merge, "Merge selected Excel files using chosen mode")
        
        self.merger_status = ctk.CTkLabel(tab, text="Ready", font=ctk.CTkFont(size=11))
        self.merger_status.grid(row=7, column=0, padx=15, pady=(0, 10))
        
        # Keyboard shortcut hint
        hint_label = ctk.CTkLabel(tab, text="💡 Tip: Use Ctrl+C for Converter, Ctrl+M for Merger, F1 for About",
                                 font=ctk.CTkFont(size=9), text_color="gray")
        hint_label.grid(row=8, column=0, padx=15, pady=(0, 15))

    def add_merger_files(self):
        """Add files to merger list"""
        files = filedialog.askopenfilenames(filetypes=[("Excel Files", "*.xlsx;*.xls")])
        if files:
            self.merger_files.extend(files)
            self.update_merger_listbox()
    
    def clear_merger_files(self):
        """Clear merger file list"""
        self.merger_files = []
        self.update_merger_listbox()
    
    def update_merger_listbox(self):
        """Update the merger listbox display"""
        self.merger_listbox.delete("1.0", "end")
        for i, file in enumerate(self.merger_files, 1):
            self.merger_listbox.insert("end", f"{i}. {os.path.basename(file)}\n")
    
    def start_merge(self):
        """Start Excel merge operation"""
        if not self.merger_files:
            messagebox.showwarning("Warning", "Please add files to merge.")
            return
        
        output_path = filedialog.asksaveasfilename(defaultextension=".xlsx", 
                                                   filetypes=[("Excel Files", "*.xlsx")])
        if not output_path:
            return
        
        self.btn_merge.configure(state="disabled")
        self.merger_status.configure(text="Merging...")
        
        threading.Thread(target=self.run_merge, args=(output_path,)).start()
    
    def run_merge(self, output_path):
        """Run merge operation in background"""
        try:
            mode = self.merge_mode_var.get()
            if mode == "separate":
                excel_merger.merge_excel_files(self.merger_files, output_path)
            else:
                excel_merger.merge_statements_to_single_sheet(self.merger_files, output_path)
            
            self.after(0, lambda: messagebox.showinfo("Success", f"Files merged successfully!\n\n{output_path}"))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self.after(0, self.reset_merger_ui)
    
    def reset_merger_ui(self):
        """Reset merger UI"""
        self.btn_merge.configure(state="normal")
        self.merger_status.configure(text="Ready")

    def toggle_input_mode(self):
        self.entry_path.delete(0, "end")

    def browse_path(self):
        if self.radio_var.get() == 0:
            path = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
        else:
            path = filedialog.askdirectory()
        
        if path:
            self.entry_path.delete(0, "end")
            self.entry_path.insert(0, path)

    def show_license_dialog(self, title="Enter License"):
        dialog = ctk.CTkInputDialog(text="Please enter your license key:", title=title)
        key = dialog.get_input()
        if key:
            if license.validate_license(key):
                license.save_license(key)
                self.license_status = license.check_license()
                self.label_license.configure(text=self.license_status["message"], text_color="green")
                if hasattr(self, "btn_license"):
                    self.btn_license.destroy()
                messagebox.showinfo("Success", "License activated successfully!")
            else:
                messagebox.showerror("Error", "Invalid License Key")
    
    def show_about_dialog(self):
        """Display About dialog with version and legal information"""
        try:
            from utils import version
            
            about_text = f"""
╔══════════════════════════════════════════════════════════╗
║                        {version.APP_NAME}                           ║
║          {version.APP_DESCRIPTION}          ║
╚══════════════════════════════════════════════════════════╝

Version: {version.VERSION}
Build Date: {version.BUILD_DATE}

{version.COPYRIGHT}

Proprietor: {version.PROPRIETOR}
Contact: {version.EMAIL}

License Model: {version.LICENSE_MODEL}

─────────────────────────────────────────────────────────

INTELLECTUAL PROPERTY
{version.INTELLECTUAL_PROPERTY}

GOVERNMENT USE
{version.GOVERNMENT_CLAUSE}

─────────────────────────────────────────────────────────

This is proprietary software protected by copyright law.
Unauthorized copying, distribution, or reverse engineering
is strictly prohibited.

For full license terms, see LICENSE.txt
            """
            
            messagebox.showinfo("About BankZip", about_text.strip())
        except Exception as e:
            messagebox.showinfo("About BankZip", 
                              "BankZip v1.0.0\nCopyright © 2025 Sivaprakash A S\nAll Rights Reserved")

    def start_conversion(self):
        # Check license again
        self.license_status = license.check_license()
        if self.license_status["status"] == "expired":
            self.show_license_dialog("Trial Expired")
            return

        path = self.entry_path.get()
        bank = self.bank_option_menu.get()

        if not path:
            messagebox.showwarning("Warning", "Please select a file or folder.")
            return

        self.btn_convert.configure(state="disabled")
        self.label_status.configure(text="Converting...")
        self.progress_bar.set(0)

        # Run in separate thread
        threading.Thread(target=self.run_conversion, args=(path, bank)).start()

    def run_conversion(self, path, bank):
        try:
            # Simulate progress or hook into converter callback
            def progress_callback(value, message):
                self.progress_bar.set(value)
                self.label_status.configure(text=message)
            
            results = converter.convert(path, bank, progress_callback)
            
            license.increment_trial_use()
            
            # Format results message
            msg = "\n".join(results)
            if "Error" in msg:
                self.after(0, lambda: messagebox.showwarning("Conversion Completed with Issues", msg))
            else:
                self.after(0, lambda: messagebox.showinfo("Success", f"Conversion completed!\n\n{msg}"))
                
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self.after(0, self.reset_ui)

    def reset_ui(self):
        self.btn_convert.configure(state="normal")
        self.label_status.configure(text="Ready")
        self.progress_bar.set(0)
        # Update trial status display if needed
        self.license_status = license.check_license()
        self.label_license.configure(text=self.license_status["message"])
    
    # === V1.1 FEATURE METHODS ===
    def update_recent_files_menu(self):
        """Update recent files dropdown"""
        try:
            recent_mgr = get_recent_files_manager()
            recent_list = recent_mgr.get_display_list()
            if recent_list:
                values = [item["text"] for item in recent_list]
                if hasattr(self, 'recent_files_menu'):
                    self.recent_files_menu.configure(values=values)
                    self.recent_files_var.set(values[0])
                    self.recent_files_data = {item["text"]: item["data"] for item in recent_list}
        except:
            pass
    
    def load_recent_file(self, selection):
        """Load selected recent file"""
        if selection == "No recent files" or not hasattr(self, 'recent_files_data'):
            return
        if selection in self.recent_files_data:
            data = self.recent_files_data[selection]
            self.entry_path.delete(0, 'end')
            self.entry_path.insert(0, data["file_path"])
            self.bank_option_menu.set(data["bank"])
    
    def clear_recent_files(self):
        """Clear recent files"""
        recent_mgr = get_recent_files_manager()
        recent_mgr.clear()
        self.update_recent_files_menu()
        messagebox.showinfo("Success", "Recent files cleared!")
    
    def auto_detect_bank(self):
        """Auto-detect bank from PDF"""
        pdf_path = self.entry_path.get().strip()
        if not pdf_path or not os.path.exists(pdf_path):
            messagebox.showwarning("Warning", "Please select a valid PDF file first.")
            return
        if hasattr(self, 'btn_auto_detect'):
            self.btn_auto_detect.configure(text="🔍 Detecting...", state="disabled")
        def detect():
            try:
                detector = get_bank_detector()
                result = detector.detect_bank(pdf_path)
                if result["bank"]:
                    def update_ui():
                        self.bank_option_menu.set(result["bank"])
                        msg = f"✅ Detected: {result['bank']}\\n\\nConfidence: {result['confidence']}%"
                        messagebox.showinfo("Bank Detected", msg)
                        if hasattr(self, 'btn_auto_detect'):
                            self.btn_auto_detect.configure(text="🔍 Auto-Detect", state="normal")
                    self.after(0, update_ui)
                else:
                    self.after(0, lambda: messagebox.showinfo("Detection Failed", "Could not detect bank."))
                    if hasattr(self, 'btn_auto_detect'):
                        self.after(0, lambda: self.btn_auto_detect.configure(text="🔍 Auto-Detect", state="normal"))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Error", f"Detection failed: {str(e)}"))
        threading.Thread(target=detect, daemon=True).start()

if __name__ == "__main__":
    app = App()
    app.mainloop()
