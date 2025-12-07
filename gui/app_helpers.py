    # ===== NEW FEATURE METHODS =====
    
    def update_recent_files_menu(self):
        """Update recent files dropdown with latest files"""
        try:
            recent_mgr = get_recent_files_manager()
            recent_list = recent_mgr.get_display_list()
            
            if recent_list:
                values = [item["text"] for item in recent_list]
                self.recent_files_menu.configure(values=values)
                self.recent_files_var.set(values[0] if values else "No recent files")
                self.recent_files_data = {item["text"]: item["data"] for item in recent_list}
            else:
                self.recent_files_menu.configure(values=["No recent files"])
                self.recent_files_var.set("No recent files")
                self.recent_files_data = {}
        except Exception as e:
            print(f"Error updating recent files: {e}")
    
    def load_recent_file(self, selection):
        """Load selected recent file"""
        if selection == "No recent files" or not hasattr(self, 'recent_files_data'):
            return
        
        if selection in self.recent_files_data:
            data = self.recent_files_data[selection]
            self.entry_path.delete(0, 'end')
            self.entry_path.insert(0, data["file_path"])
            self.bank_option_menu.set(data["bank"])
            self.radio_var.set(0)  # Single file mode
    
    def clear_recent_files(self):
        """Clear all recent files"""
        recent_mgr = get_recent_files_manager()
        recent_mgr.clear()
        self.update_recent_files_menu()
        messagebox.showinfo("Success", "Recent files cleared!")
    
    def auto_detect_bank(self):
        """Auto-detect bank from selected PDF"""
        pdf_path = self.entry_path.get().strip()
        
        if not pdf_path:
            messagebox.showwarning("Warning", "Please select a PDF file first.")
            return
        
        if not os.path.exists(pdf_path):
            messagebox.showerror("Error", "File not found.")
            return
        
        if not pdf_path.lower().endswith('.pdf'):
            messagebox.showwarning("Warning", "Please select a PDF file.")
            return
        
        # Show detecting message
        self.btn_auto_detect.configure(text="🔍 Detecting...", state="disabled")
        
        def detect():
            try:
                detector = get_bank_detector()
                result = detector.detect_bank(pdf_path)
                
                if result["bank"]:
                    self.after(0, lambda: self.on_bank_detected(result))
                else:
                    self.after(0, lambda: messagebox.showinfo(
                        "Detection Failed",
                        "Could not detect bank from PDF.\\n\\nPlease select manually."
                    ))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Error", f"Detection failed: {str(e)}"))
            finally:
                self.after(0, lambda: self.btn_auto_detect.configure(text="🔍 Auto-Detect", state="normal"))
        
        threading.Thread(target=detect, daemon=True).start()
    
    def on_bank_detected(self, result):
        """Handle bank detection result"""
        bank = result["bank"]
        confidence = result["confidence"]
        
        self.bank_option_menu.set(bank)
        
        msg = f"✅ Detected: {bank}\\n\\nConfidence: {confidence}%"
        if confidence < 70:
            msg += "\\n\\n⚠️ Low confidence - please verify"
        
        messagebox.showinfo("Bank Detected", msg)
        self.btn_auto_detect.configure(text="🔍 Auto-Detect", state="normal")
    
    def show_error_dialog(self, error_data):
        """Show user-friendly error dialog with retry option"""
        error_logger = get_error_logger()
        friendly = error_logger.get_user_friendly_message(error_data)
        
        # Create custom dialog
        dialog = ctk.CTkToplevel(self)
        dialog.title(friendly["title"])
        dialog.geometry("500x400")
        dialog.transient(self)
        dialog.grab_set()
        
        # Center dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (400 // 2)
        dialog.geometry(f"+{x}+{y}")
        
        # Content
        main_frame = ctk.CTkFrame(dialog)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Error icon and message
        ctk.CTkLabel(main_frame, text="❌", font=ctk.CTkFont(size=48)).pack(pady=(0, 10))
        ctk.CTkLabel(main_frame, text=friendly["message"], 
                    font=ctk.CTkFont(size=14, weight="bold"),
                    wraplength=450).pack(pady=10)
        
        # Possible causes
        causes_frame = ctk.CTkFrame(main_frame)
        causes_frame.pack(fill="x", pady=10)
        ctk.CTkLabel(causes_frame, text="Possible Causes:", 
                    font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=10, pady=5)
        for cause in friendly["causes"]:
            ctk.CTkLabel(causes_frame, text=f"• {cause}", 
                        font=ctk.CTkFont(size=11)).pack(anchor="w", padx=20, pady=2)
        
        # Actions
        actions_frame = ctk.CTkFrame(main_frame)
        actions_frame.pack(fill="x", pady=10)
        ctk.CTkLabel(actions_frame, text="Suggested Actions:", 
                    font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=10, pady=5)
        for action in friendly["actions"]:
            ctk.CTkLabel(actions_frame, text=f"• {action}", 
                        font=ctk.CTkFont(size=11)).pack(anchor="w", padx=20, pady=2)
        
        # Buttons
        btn_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        btn_frame.pack(fill="x", pady=20)
        
        ctk.CTkButton(btn_frame, text="Retry", command=lambda: [dialog.destroy(), self.start_conversion()],
                     width=100, height=35).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="View Log", command=lambda: self.open_log_folder(),
                     width=100, height=35, fg_color="transparent", border_width=2).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Close", command=dialog.destroy,
                     width=100, height=35, fg_color="gray").pack(side="right", padx=5)
    
    def open_log_folder(self):
        """Open logs folder"""
        log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
        if os.path.exists(log_dir):
            os.startfile(log_dir)
        else:
            messagebox.showinfo("Info", "No logs found yet.")
