import pandas as pd

def run_local_parser():
    print("Starting Local EDI Parsing Engine...")
    
    try:
        with open("sample.edi", "r") as file:
            raw_edi = file.read().replace('\n', '')
    except FileNotFoundError:
        print("Error: sample.edi not found!")
        return

    # Split the raw text into individual segments using the '~' delimiter
    segments = raw_edi.split('~')
    
    providers = []
    subscribers = []
    claims = []
    
    current_npi = None
    current_sub_id = None
    current_sub_name = None

    print("Traversing EDI segments...")
    for segment in segments:
        # Split each segment into its data elements using the '*' delimiter
        elements = segment.split('*')
        segment_id = elements[0]

        # 1. EXTRACT PROVIDER (Loop 2010AA usually follows HL*...*20)
        # NM1*85 indicates the Billing Provider
        if segment_id == 'NM1' and len(elements) > 9 and elements[1] == '85':
            current_npi = elements[9]
            providers.append({
                "Provider_NPI": current_npi,
                "Name": elements[3]
            })

        # 2. EXTRACT SUBSCRIBER (Loop 2010BA)
        # NM1*IL indicates the Subscriber
        elif segment_id == 'NM1' and len(elements) > 9 and elements[1] == 'IL':
            current_sub_id = elements[9]
            current_sub_name = elements[3]
            subscribers.append({
                "Subscriber_ID": current_sub_id,
                "Name": current_sub_name,
                "Provider_NPI": current_npi  # Foreign Key Link
            })

        # 3. EXTRACT CLAIMS (Loop 2300)
        # CLM indicates the start of a specific claim
        elif segment_id == 'CLM' and len(elements) > 2:
            claim_id = elements[1]
            amount = elements[2]
            claims.append({
                "Claim_ID": claim_id,
                "Amount": amount,
                "Subscriber_ID": current_sub_id  # Foreign Key Link
            })

    # Output Layer: Generate the CSVs
    print("\nGenerating Relational CSVs...")
    pd.DataFrame(providers).to_csv("Providers.csv", index=False)
    pd.DataFrame(subscribers).to_csv("Subscribers.csv", index=False)
    pd.DataFrame(claims).to_csv("Claims.csv", index=False)
    
    print("✅ Success! Check your folder for Providers.csv, Subscribers.csv, and Claims.csv")

if __name__ == "__main__":
    run_local_parser()