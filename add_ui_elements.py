# Script to add UI elements to converter tab
import re

# Read the file
with open('d:/Projects/BANKZIP/BankZip/gui/app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the bank selection section and add Auto-Detect button
bank_selection_pattern = r'(self\.bank_option_menu = ctk\.CTkOptionMenu\(tab, values=\[[\s\S]*?\], width=250\)\s+self\.bank_option_menu\.grid\(row=0, column=1, columnspan=2, padx=15, pady=12, sticky="ew"\))'

replacement = r'''\1
        
        # Auto-Detect button (v1.1)
        self.btn_auto_detect = ctk.CTkButton(tab, text="🔍 Auto-Detect", 
                                            command=self.auto_detect_bank,
                                            width=120, height=32,
                                            fg_color="#2B7A0B", hover_color="#1f5708")
        self.btn_auto_detect.grid(row=0, column=3, padx=(5, 15), pady=12)
        accessibility.create_tooltip(self.btn_auto_detect, "Automatically detect bank from PDF")'''

content = re.sub(bank_selection_pattern, replacement, content)

# Add Recent Files dropdown after bank selection
recent_files_code = '''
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
'''

# Insert after bank selection (before File/Folder Selection)
file_folder_pattern = r'(\s+# File/Folder Selection)'
content = re.sub(file_folder_pattern, recent_files_code + r'\1', content, count=1)

# Update row numbers for subsequent elements (shift by 1)
content = content.replace('row=1, column=0, columnspan=3, padx=15, pady=8, sticky="w")\n        \n        ctk.CTkRadioButton(radio_frame, text="Single File"', 
                          'row=2, column=0, columnspan=4, padx=15, pady=8, sticky="w")\n        \n        ctk.CTkRadioButton(radio_frame, text="Single File"')
content = content.replace('row=2, column=0, columnspan=2, padx=15, pady=10, sticky="ew")\n        accessibility.create_tooltip(self.entry_path',
                          'row=3, column=0, columnspan=2, padx=15, pady=10, sticky="ew")\n        accessibility.create_tooltip(self.entry_path')
content = content.replace('row=2, column=2, padx=(5, 15), pady=10, sticky="e")\n        accessibility.create_tooltip(browse_btn',
                          'row=3, column=2, padx=(5, 15), pady=10, sticky="e")\n        accessibility.create_tooltip(browse_btn')
content = content.replace('row=3, column=0, columnspan=3, padx=15, pady=20, sticky="ew")\n        accessibility.create_tooltip(self.btn_convert',
                          'row=4, column=0, columnspan=4, padx=15, pady=20, sticky="ew")\n        accessibility.create_tooltip(self.btn_convert')
content = content.replace('row=4, column=0, columnspan=3, padx=15, pady=(10, 5), sticky="ew")',
                          'row=5, column=0, columnspan=4, padx=15, pady=(10, 5), sticky="ew")')
content = content.replace('row=5, column=0, columnspan=3, padx=15, pady=(0, 15))',
                          'row=6, column=0, columnspan=4, padx=15, pady=(0, 15))')

# Write back
with open('d:/Projects/BANKZIP/BankZip/gui/app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ UI elements added successfully!")
