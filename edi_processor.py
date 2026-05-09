import json
import xmltodict
import subprocess
import os

def convert_edi_to_json(edi_file_path, output_json_path, venv_bin_path):
    if not os.path.exists(edi_file_path):
        print(f"Error: Input file {edi_file_path} not found.")
        return

    print(f"Converting EDI file: {edi_file_path}")
    
    try:
        # Step 1: Use the x12xml script from the venv to convert EDI to XML
        # We capture stdout which contains the XML
        cmd = [os.path.join(venv_bin_path, "x12xml"), edi_file_path]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        # Even if exit code is 1, if we have XML in stdout, we use it
        xml_content = result.stdout
        
        if not xml_content or "<x12simple>" not in xml_content:
            print("Error: XML conversion failed.")
            print(f"Stderr: {result.stderr}")
            return

        # Step 2: Convert the XML string into a Python Dictionary
        # Note: We use xmltodict to parse the x12simple structure
        data_dict = xmltodict.parse(xml_content)
        
        # Step 3: Save the dictionary as a JSON file
        with open(output_json_path, 'w') as json_file:
            json.dump(data_dict, json_file, indent=4)
            
        print(f"Successfully created JSON: {output_json_path}")
        
    except Exception as e:
        print(f"Error during conversion: {e}")

if __name__ == "__main__":
    project_dir = "/home/mi/Desktop/pharma_bricks/EDI_Project"
    venv_bin = os.path.join(project_dir, "venv/bin")
    input_file = "/home/mi/Desktop/pharma_bricks/sample_837.edi"
    output_file = os.path.join(project_dir, "claim_data.json")
    
    convert_edi_to_json(input_file, output_file, venv_bin)
