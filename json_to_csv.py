import json
import csv
import os

def get_element_value(elements, ele_id):
    """Helper to find an element value in the pyedi elements dictionary."""
    if ele_id not in elements:
        return ""
    
    val_obj = elements[ele_id]
    if isinstance(val_obj, dict):
        if val_obj.get('composite'):
            return "|".join(val_obj.get('components', []))
        return val_obj.get('value', '')
    return str(val_obj)

def get_composite_component(elements, ele_id, index):
    """Helper to find a specific component of a composite element."""
    if ele_id not in elements:
        return ""
    
    val_obj = elements[ele_id]
    if isinstance(val_obj, dict) and val_obj.get('composite'):
        components = val_obj.get('components', [])
        if index < len(components):
            return components[index]
    return ""

def extract_pyedi_relational_tables(json_data):
    tables = {
        "subscribers": [],
        "providers": [],
        "claims_header": [],
        "diagnoses": [],
        "service_lines": []
    }

    try:
        # Navigate to the first transaction
        transaction = json_data['transactions'][0]
        segments = transaction['segments']
        
        # In pyedi, segments are in a flat list with metadata about their purpose
        
        # 1. PROVIDER (Look for NM1 in Billing Provider context)
        # Usually NM101='85'
        for seg in segments:
            if seg['segment_id'] == 'NM1' and get_element_value(seg['elements'], 'NM101') == '85':
                tables["providers"].append({
                    "ProviderNPI": get_element_value(seg['elements'], 'NM109'),
                    "ProviderName": get_element_value(seg['elements'], 'NM103'),
                    "Context": "Billing"
                })
                billing_npi = get_element_value(seg['elements'], 'NM109')

        # 2. SUBSCRIBER (Look for NM1 in Insured/Subscriber context)
        # Usually NM101='IL'
        for seg in segments:
            if seg['segment_id'] == 'NM1' and get_element_value(seg['elements'], 'NM101') == 'IL':
                # Find the matching DMG segment (demographics)
                # In this simple script, we just assume the next few segments
                tables["subscribers"].append({
                    "planMemberID": get_element_value(seg['elements'], 'NM109'),
                    "FirstName": get_element_value(seg['elements'], 'NM104'),
                    "LastName": get_element_value(seg['elements'], 'NM103')
                })
                member_id = get_element_value(seg['elements'], 'NM109')

        # 3. CLAIM HEADER (Look for CLM)
        for seg in segments:
            if seg['segment_id'] == 'CLM':
                claim_id = get_element_value(seg['elements'], 'CLM01')
                tables["claims_header"].append({
                    "ClaimNumber": claim_id,
                    "planMemberID": member_id,
                    "TotalAmount": get_element_value(seg['elements'], 'CLM02'),
                    "POS": get_composite_component(seg['elements'], 'CLM05', 0)
                })

        # 4. DIAGNOSIS (Look for HI)
        for seg in segments:
            if seg['segment_id'] == 'HI':
                tables["diagnoses"].append({
                    "ClaimNumber": claim_id,
                    "DiagnosisCode": get_composite_component(seg['elements'], 'HI01', 1),
                    "Qualifier": get_composite_component(seg['elements'], 'HI01', 0)
                })

        # 5. SERVICE LINES (Look for SV1 and DTP)
        # For simplicity, we loop through and pair SV1 with its DTP
        current_sv1 = None
        for seg in segments:
            if seg['segment_id'] == 'SV1':
                current_sv1 = seg
            elif seg['segment_id'] == 'DTP' and current_sv1:
                tables["service_lines"].append({
                    "ClaimNumber": claim_id,
                    "ProcedureCode": get_composite_component(current_sv1['elements'], 'SV101', 1),
                    "ServiceDate": get_element_value(seg['elements'], 'DTP03'),
                    "LineAmount": get_element_value(current_sv1['elements'], 'SV102')
                })
                current_sv1 = None

    except Exception as e:
        print(f"Pyedi Parsing Error: {e}")
        import traceback
        traceback.print_exc()
        
    return tables

def write_tables_to_csv(tables, output_dir):
    for table_name, data in tables.items():
        if not data: continue
        file_path = os.path.join(output_dir, f"{table_name}_pyedi.csv")
        with open(file_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        print(f"Created Table: {file_path}")

if __name__ == "__main__":
    project_dir = "/home/mi/Desktop/pharma_bricks/pyedi"
    with open(os.path.join(project_dir, "claim_data_pyedi.json"), 'r') as f:
        data = json.load(f)
    
    tables = extract_pyedi_relational_tables(data)
    write_tables_to_csv(tables, project_dir)
