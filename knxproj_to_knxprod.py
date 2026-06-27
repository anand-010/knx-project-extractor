import os
import sys
import zipfile
import tempfile
import re
import string

def clean_filename(filename):
    """Remove invalid characters for safe file naming."""
    valid_chars = "-_.() %s%s" % (string.ascii_letters, string.digits)
    cleaned = ''.join(c for c in filename if c in valid_chars)
    # Replace spaces with underscores for cleaner names
    return cleaned.strip()

def extract_and_convert(knxproj_path):
    if not os.path.exists(knxproj_path):
        print(f"Error: File '{knxproj_path}' does not exist.")
        return

    if not knxproj_path.lower().endswith('.knxproj'):
        print(f"Warning: '{knxproj_path}' does not have a .knxproj extension.")

    # Get the directory where the output files should be saved
    output_dir = os.path.dirname(os.path.abspath(knxproj_path))
    
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"Extracting '{os.path.basename(knxproj_path)}' to temporary directory...")
        
        try:
            with zipfile.ZipFile(knxproj_path, 'r') as zip_ref:
                zip_ref.extractall(temp_dir)
        except zipfile.BadZipFile:
            print("Error: The provided file is not a valid ZIP/KNXPROJ archive.")
            return
            
        print("Extraction complete. Searching for manufacturer data...")
        
        master_xml_path = os.path.join(temp_dir, 'knx_master.xml')
        if not os.path.exists(master_xml_path):
            print("Error: 'knx_master.xml' not found in the project.")
            return
            
        # Read master xml into memory for quick manufacturer name lookup
        try:
            with open(master_xml_path, 'r', encoding='utf-8') as f:
                master_xml_content = f.read()
        except Exception as e:
            print(f"Warning: Could not read knx_master.xml for names ({e})")
            master_xml_content = ""
            
        # Find all M-xxxx folders
        manufacturers = []
        for item in os.listdir(temp_dir):
            item_path = os.path.join(temp_dir, item)
            if os.path.isdir(item_path) and item.startswith('M-') and len(item) == 6:
                manufacturers.append(item)
                
        if not manufacturers:
            print("No manufacturer product folders (M-xxxx) found in the project.")
            return
            
        print(f"Found {len(manufacturers)} manufacturer(s). Processing...")
        
        for m_folder in manufacturers:
            print(f"\n--- Analyzing {m_folder} ---")
            
            # 1. Get Manufacturer Name
            m_name = m_folder
            match_m = re.search(r'<Manufacturer[^>]*Id="' + m_folder + r'"[^>]*Name="([^"]+)"', master_xml_content)
            if match_m:
                m_name = match_m.group(1).strip()
                print(f"  Manufacturer: {m_name}")
            
            # 2. Get Device/Product Name from Hardware.xml
            device_name = ""
            hardware_xml_path = os.path.join(temp_dir, m_folder, 'Hardware.xml')
            if os.path.exists(hardware_xml_path):
                try:
                    with open(hardware_xml_path, 'r', encoding='utf-8') as f:
                        hw_content = f.read()
                    
                    # Try to get OrderNumber from Product tag
                    match_p = re.search(r'<Product[^>]*OrderNumber="([^"]+)"', hw_content)
                    if match_p:
                        device_name = match_p.group(1).strip()
                    else:
                        # Fallback to Hardware Name
                        match_h = re.search(r'<Hardware[^>]*Name="([^"]+)"', hw_content)
                        if match_h:
                            device_name = match_h.group(1).strip()
                            
                    if device_name:
                        print(f"  Device found: {device_name}")
                except Exception as e:
                    print(f"  Warning: Could not read Hardware.xml ({e})")
                    
            # 3. Construct intelligent filename
            safe_m_name = clean_filename(m_name).replace(' ', '_')
            safe_device_name = clean_filename(device_name).replace(' ', '_')
            
            if safe_device_name:
                output_filename = f"{safe_m_name}_{safe_device_name}.knxprod"
            else:
                output_filename = f"{safe_m_name}_Products.knxprod"
                
            output_path = os.path.join(output_dir, output_filename)
            print(f"  Saving as: {output_filename}")
            
            # 4. Create the new zip file (knxprod)
            with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as prod_zip:
                # 1. Add knx_master.xml
                prod_zip.write(master_xml_path, 'knx_master.xml')
                
                # 2. Add the M-xxxx folder and its contents
                m_folder_path = os.path.join(temp_dir, m_folder)
                file_count = 0
                for root, dirs, files in os.walk(m_folder_path):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, temp_dir)
                        prod_zip.write(file_path, arcname)
                        file_count += 1
                        
                # 3. Add the signature file if it exists
                sig_file = f"{m_folder}.signature"
                sig_path = os.path.join(temp_dir, sig_file)
                if os.path.exists(sig_path):
                    prod_zip.write(sig_path, sig_file)
                    file_count += 1

                # 4. Add the Bagages (or Baggages) folder if it exists at the root
                for bagages_name in ['Bagages', 'Baggages']:
                    bagages_path = os.path.join(temp_dir, bagages_name)
                    if os.path.exists(bagages_path) and os.path.isdir(bagages_path):
                        print(f"  Found '{bagages_name}' folder, including its contents...")
                        for root, dirs, files in os.walk(bagages_path):
                            for file in files:
                                file_path = os.path.join(root, file)
                                arcname = os.path.relpath(file_path, temp_dir)
                                prod_zip.write(file_path, arcname)
                                file_count += 1
                        # We only need to process one of them if both somehow exist
                        break
                    
            print(f"  Successfully packed {file_count + 1} files into the archive.")
            
    print("\nAll conversions completed successfully!")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python knxproj_to_knxprod.py <path_to_knxproj_file>")
        sys.exit(1)
        
    knxproj_file = sys.argv[1]
    extract_and_convert(knxproj_file)
