import os
import zipfile
import tempfile
import re
import string
import tkinter as tk
from tkinter import filedialog, messagebox
import threading

def clean_filename(filename):
    """Remove invalid characters for safe file naming."""
    valid_chars = "-_.() %s%s" % (string.ascii_letters, string.digits)
    cleaned = ''.join(c for c in filename if c in valid_chars)
    # Replace spaces with underscores for cleaner names
    return cleaned.strip()

class KnxConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("KNXPROJ to KNXPROD Converter")
        self.root.geometry("600x400")
        
        self.knxproj_path = tk.StringVar()
        self.output_dir = tk.StringVar()
        
        self.setup_ui()
        
    def setup_ui(self):
        # Input file selection
        tk.Label(self.root, text="KNXPROJ File:").pack(anchor="w", padx=10, pady=(10, 0))
        input_frame = tk.Frame(self.root)
        input_frame.pack(fill="x", padx=10)
        tk.Entry(input_frame, textvariable=self.knxproj_path, state="readonly").pack(side="left", fill="x", expand=True)
        tk.Button(input_frame, text="Browse...", command=self.browse_input).pack(side="right", padx=(5, 0))
        
        # Output directory selection
        tk.Label(self.root, text="Output Directory:").pack(anchor="w", padx=10, pady=(10, 0))
        output_frame = tk.Frame(self.root)
        output_frame.pack(fill="x", padx=10)
        tk.Entry(output_frame, textvariable=self.output_dir, state="readonly").pack(side="left", fill="x", expand=True)
        tk.Button(output_frame, text="Browse...", command=self.browse_output).pack(side="right", padx=(5, 0))
        
        # Convert button
        self.convert_btn = tk.Button(self.root, text="Convert", command=self.start_conversion, bg="green", fg="white", font=("Arial", 12, "bold"))
        self.convert_btn.pack(pady=20, fill="x", padx=150)
        
        # Log text area
        tk.Label(self.root, text="Log:").pack(anchor="w", padx=10)
        self.log_area = tk.Text(self.root, height=10, state="disabled")
        self.log_area.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
    def log(self, message):
        self.log_area.config(state="normal")
        self.log_area.insert(tk.END, message + "\n")
        self.log_area.see(tk.END)
        self.log_area.config(state="disabled")
        self.root.update_idletasks()
        
    def browse_input(self):
        filename = filedialog.askopenfilename(filetypes=[("KNX Project Files", "*.knxproj"), ("All Files", "*.*")])
        if filename:
            self.knxproj_path.set(filename)
            if not self.output_dir.get():
                self.output_dir.set(os.path.dirname(filename))
                
    def browse_output(self):
        dirname = filedialog.askdirectory()
        if dirname:
            self.output_dir.set(dirname)
            
    def start_conversion(self):
        input_path = self.knxproj_path.get()
        out_dir = self.output_dir.get()
        
        if not input_path:
            messagebox.showwarning("Warning", "Please select a KNXPROJ file.")
            return
            
        if not out_dir:
            messagebox.showwarning("Warning", "Please select an output directory.")
            return
            
        self.convert_btn.config(state="disabled")
        self.log_area.config(state="normal")
        self.log_area.delete(1.0, tk.END)
        self.log_area.config(state="disabled")
        
        # Run conversion in a separate thread so GUI doesn't freeze
        threading.Thread(target=self.extract_and_convert, args=(input_path, out_dir), daemon=True).start()

    def extract_and_convert(self, knxproj_path, output_dir):
        if not os.path.exists(knxproj_path):
            self.log(f"Error: File '{knxproj_path}' does not exist.")
            self.convert_btn.config(state="normal")
            return

        if not knxproj_path.lower().endswith('.knxproj'):
            self.log(f"Warning: '{knxproj_path}' does not have a .knxproj extension.")

        with tempfile.TemporaryDirectory() as temp_dir:
            self.log(f"Extracting '{os.path.basename(knxproj_path)}' to temporary directory...")
            
            try:
                with zipfile.ZipFile(knxproj_path, 'r') as zip_ref:
                    zip_ref.extractall(temp_dir)
            except zipfile.BadZipFile:
                self.log("Error: The provided file is not a valid ZIP/KNXPROJ archive.")
                self.convert_btn.config(state="normal")
                return
                
            self.log("Extraction complete. Searching for manufacturer data...")
            
            master_xml_path = os.path.join(temp_dir, 'knx_master.xml')
            if not os.path.exists(master_xml_path):
                self.log("Error: 'knx_master.xml' not found in the project.")
                self.convert_btn.config(state="normal")
                return
                
            try:
                with open(master_xml_path, 'r', encoding='utf-8') as f:
                    master_xml_content = f.read()
            except Exception as e:
                self.log(f"Warning: Could not read knx_master.xml for names ({e})")
                master_xml_content = ""
                
            manufacturers = []
            for item in os.listdir(temp_dir):
                item_path = os.path.join(temp_dir, item)
                if os.path.isdir(item_path) and item.startswith('M-') and len(item) == 6:
                    manufacturers.append(item)
                    
            if not manufacturers:
                self.log("No manufacturer product folders (M-xxxx) found in the project.")
                self.convert_btn.config(state="normal")
                return
                
            self.log(f"Found {len(manufacturers)} manufacturer(s). Processing...")
            
            for m_folder in manufacturers:
                self.log(f"\n--- Analyzing {m_folder} ---")
                
                m_name = m_folder
                match_m = re.search(r'<Manufacturer[^>]*Id="' + m_folder + r'"[^>]*Name="([^"]+)"', master_xml_content)
                if match_m:
                    m_name = match_m.group(1).strip()
                    self.log(f"  Manufacturer: {m_name}")
                
                device_name = ""
                hardware_xml_path = os.path.join(temp_dir, m_folder, 'Hardware.xml')
                if os.path.exists(hardware_xml_path):
                    try:
                        with open(hardware_xml_path, 'r', encoding='utf-8') as f:
                            hw_content = f.read()
                        
                        match_p = re.search(r'<Product[^>]*OrderNumber="([^"]+)"', hw_content)
                        if match_p:
                            device_name = match_p.group(1).strip()
                        else:
                            match_h = re.search(r'<Hardware[^>]*Name="([^"]+)"', hw_content)
                            if match_h:
                                device_name = match_h.group(1).strip()
                                
                        if device_name:
                            self.log(f"  Device found: {device_name}")
                    except Exception as e:
                        self.log(f"  Warning: Could not read Hardware.xml ({e})")
                        
                safe_m_name = clean_filename(m_name).replace(' ', '_')
                safe_device_name = clean_filename(device_name).replace(' ', '_')
                
                if safe_device_name:
                    output_filename = f"{safe_m_name}_{safe_device_name}.knxprod"
                else:
                    output_filename = f"{safe_m_name}_Products.knxprod"
                    
                output_path = os.path.join(output_dir, output_filename)
                self.log(f"  Saving as: {output_filename}")
                
                with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as prod_zip:
                    prod_zip.write(master_xml_path, 'knx_master.xml')
                    
                    m_folder_path = os.path.join(temp_dir, m_folder)
                    file_count = 0
                    for root, dirs, files in os.walk(m_folder_path):
                        for file in files:
                            file_path = os.path.join(root, file)
                            arcname = os.path.relpath(file_path, temp_dir)
                            prod_zip.write(file_path, arcname)
                            file_count += 1
                            
                    sig_file = f"{m_folder}.signature"
                    sig_path = os.path.join(temp_dir, sig_file)
                    if os.path.exists(sig_path):
                        prod_zip.write(sig_path, sig_file)
                        file_count += 1

                    for bagages_name in ['Bagages', 'Baggages']:
                        bagages_path = os.path.join(temp_dir, bagages_name)
                        if os.path.exists(bagages_path) and os.path.isdir(bagages_path):
                            self.log(f"  Found '{bagages_name}' folder, including its contents...")
                            for root, dirs, files in os.walk(bagages_path):
                                for file in files:
                                    file_path = os.path.join(root, file)
                                    arcname = os.path.relpath(file_path, temp_dir)
                                    prod_zip.write(file_path, arcname)
                                    file_count += 1
                            break
                        
                self.log(f"  Successfully packed {file_count + 1} files into the archive.")
                
        self.log("\nAll conversions completed successfully!")
        self.convert_btn.config(state="normal")
        messagebox.showinfo("Success", "Conversion completed successfully!")

if __name__ == "__main__":
    root = tk.Tk()
    app = KnxConverterApp(root)
    root.mainloop()
