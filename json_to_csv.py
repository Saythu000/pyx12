import json
import csv
import os

# --- Helper Functions ---

def get_list(data):
    """Ensures we have a list to iterate over, even if the source is a single dict."""
    if data is None: return []
    return data if isinstance(data, list) else [data]

def get_element(seg, ele_id):
    """Finds an element value by its @id inside a segment."""
    for ele in get_list(seg.get('ele')):
        if ele.get('@id') == ele_id:
            return ele.get('#text', '')
    return ""

def get_subelement(seg, subele_id):
    """Finds a subelement value by its @id inside a composite segment."""
    for comp in get_list(seg.get('comp')):
        for subele in get_list(comp.get('subele')):
            if subele.get('@id') == subele_id:
                return subele.get('#text', '')
    return ""

def extract_relational_tables(json_data):
    # Initialize our 5 tables
    tables = {
        "subscribers": [],
        "providers": [],
        "claims_header": [],
        "diagnoses": [],
        "service_lines": []
    }

    try:
        # Navigate to the Transaction Set (837)
        st_loop = json_data['x12simple']['loop']['loop']['loop']
        detail_loop = next(l for l in get_list(st_loop.get('loop')) if l['@id'] == 'DETAIL')
        
        # 1. PROVIDER TABLE (from Loop 2000A / 2010AA)
        loop_2000a = detail_loop['loop']
        loop_2010aa = next(l for l in get_list(loop_2000a.get('loop')) if l['@id'] == '2010AA')
        nm1_billing = next(s for s in get_list(loop_2010aa.get('seg')) if s['@id'] == 'NM1')
        
        billing_npi = get_element(nm1_billing, 'NM109')
        tables["providers"].append({
            "ProviderNPI": billing_npi,
            "ProviderName": get_element(nm1_billing, 'NM103'),
            "PracticeAddress": get_element(next(s for s in get_list(loop_2010aa.get('seg')) if s['@id'] == 'N3'), 'N301')
        })

        # 2. SUBSCRIBER TABLE (from Loop 2000B / 2010BA)
        loop_2000b = next(l for l in get_list(loop_2000a.get('loop')) if l['@id'] == '2000B')
        loop_2010ba = next(l for l in get_list(loop_2000b.get('loop')) if l['@id'] == '2010BA')
        nm1_sub = next(s for s in get_list(loop_2010ba.get('seg')) if s['@id'] == 'NM1')
        dmg_sub = next(s for s in get_list(loop_2010ba.get('seg')) if s['@id'] == 'DMG')
        
        member_id = get_element(nm1_sub, 'NM109')
        tables["subscribers"].append({
            "planMemberID": member_id,
            "FirstName": get_element(nm1_sub, 'NM104'),
            "LastName": get_element(nm1_sub, 'NM103'),
            "DOB": get_element(dmg_sub, 'DMG02'),
            "Gender": get_element(dmg_sub, 'DMG03')
        })

        # 3. CLAIM HEADER (from Loop 2300)
        loop_2300 = next(l for l in get_list(loop_2000b.get('loop')) if l['@id'] == '2300')
        clm_seg = next(s for s in get_list(loop_2300.get('seg')) if s['@id'] == 'CLM')
        
        claim_id = get_element(clm_seg, 'CLM01')
        tables["claims_header"].append({
            "ClaimNumber": claim_id,
            "planMemberID": member_id,
            "BillingProviderNPI": billing_npi,
            "TotalAmount": get_element(clm_seg, 'CLM02'),
            "PlaceOfService": get_subelement(clm_seg, 'CLM05-01')
        })

        # 4. DIAGNOSIS TABLE (from Loop 2300 HI)
        hi_seg = next(s for s in get_list(loop_2300.get('seg')) if s['@id'] == 'HI')
        tables["diagnoses"].append({
            "ClaimNumber": claim_id,
            "DiagnosisCode": get_subelement(hi_seg, 'HI01-02'),
            "Qualifier": get_subelement(hi_seg, 'HI01-01')
        })

        # 5. SERVICE LINES (from Loop 2400)
        for loop_2400 in get_list(loop_2300.get('loop')):
            if loop_2400.get('@id') == '2400':
                segs = get_list(loop_2400.get('seg'))
                sv1 = next(s for s in segs if s['@id'] == 'SV1')
                dtp = next(s for s in segs if s['@id'] == 'DTP')
                
                tables["service_lines"].append({
                    "ClaimNumber": claim_id,
                    "ProcedureCode": get_subelement(sv1, 'SV101-02'),
                    "ServiceDate": get_element(dtp, 'DTP03'),
                    "LineAmount": get_element(sv1, 'SV102')
                })

    except Exception as e:
        print(f"Extraction Error: {e}")
    
    return tables

def write_tables_to_csv(tables, output_dir):
    for table_name, data in tables.items():
        if not data: continue
        file_path = os.path.join(output_dir, f"{table_name}.csv")
        with open(file_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        print(f"Created Table: {file_path}")

if __name__ == "__main__":
    project_dir = "/home/mi/Desktop/pharma_bricks/EDI_Project"
    with open(os.path.join(project_dir, "claim_data.json"), 'r') as f:
        claim_json = json.load(f)
    
    extracted_data = extract_relational_tables(claim_json)
    write_tables_to_csv(extracted_data, project_dir)
