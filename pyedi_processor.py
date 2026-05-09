import json
import os
import sys

# Add the project directory to sys.path so we can import pyedi correctly if needed
# but since it's installed in venv, it should work.
from pyedi.core.parser import X12Parser

def convert_edi_with_pyedi(edi_file_path, output_json_path):
    if not os.path.exists(edi_file_path):
        print(f"Error: Input file {edi_file_path} not found.")
        return

    print(f"Processing with pyedi.X12Parser: {edi_file_path}")
    
    try:
        # Initialize the parser
        parser = X12Parser()
        
        # Parse the EDI file
        # The result is already a dictionary!
        result = parser.parse(edi_file_path)
        
        # Save as JSON
        with open(output_json_path, 'w') as json_file:
            json.dump(result, json_file, indent=4)
            
        print(f"Successfully created JSON: {output_json_path}")
        
    except Exception as e:
        print(f"Error during pyedi conversion: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    input_file = "/home/mi/Desktop/pharma_bricks/sample_837.edi"
    output_file = "/home/mi/Desktop/pharma_bricks/pyedi/claim_data_pyedi.json"
    
    convert_edi_with_pyedi(input_file, output_file)
