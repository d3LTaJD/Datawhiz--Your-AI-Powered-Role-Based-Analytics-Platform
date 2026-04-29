import requests
import json

# Test complete flow: upload -> quality -> clean -> transform -> dashboard
BASE = 'http://localhost:5000'

# Step 1: Upload
print("="*50)
print("STEP 1: Upload")
csv_data = b"""Row ID,Order ID,Order Date,Ship Date,Ship Mode,Customer ID,Customer Name,Segment,Country,City,State,Postal Code,Region,Product ID,Category,Sub-Category,Product Name,Sales,Quantity,Discount,Profit
1,CA-2016-152156,11/8/2016,11/11/2016,Second Class,CG-12520,Claire Gute,Consumer,United States,Henderson,Kentucky,42420,South,FUR-BO-10001798,Furniture,Bookcases,Bush Somerset Collection Bookcase,261.96,2,0,41.91
2,CA-2016-152156,11/8/2016,11/11/2016,Second Class,CG-12520,Claire Gute,Consumer,United States,Henderson,Kentucky,42420,South,FUR-CH-10000454,Furniture,Chairs,Hon Deluxe Fabric Upholstered Stacking Chairs,731.94,3,0,219.58
3,CA-2016-138688,6/12/2016,6/16/2016,Second Class,DV-13045,Darrin Van Huff,Corporate,United States,Los Angeles,California,90036,West,OFF-LA-10000240,Office Supplies,Labels,Self-Adhesive Address Labels for Typewriters by Universal,14.62,2,0,6.87
4,US-2015-108966,10/11/2015,10/18/2015,Standard Class,SO-20335,Sean ODonnell,Consumer,United States,Fort Lauderdale,Florida,33311,South,FUR-TA-10000577,Furniture,Tables,Bretford CR4500 Series Slim Rectangular Table,957.58,5,0.45,-383.03
5,US-2015-108966,10/11/2015,10/18/2015,Standard Class,SO-20335,Sean ODonnell,Consumer,United States,Fort Lauderdale,Florida,33311,South,OFF-ST-10000760,Office Supplies,Storage,Eldon Fold N Roll Cart System,22.37,2,0.2,2.52
"""

files = {'files': ('superstore_test.csv', csv_data, 'text/csv')}
r = requests.post(f'{BASE}/api/upload', files=files, timeout=30)
data = r.json()
print(f"Status: {r.status_code}, Success: {data.get('success')}")
filename = data.get('merged_file', {}).get('filename')
print(f"Filename: {filename}")
print(f"Rows: {data.get('merged_file', {}).get('total_rows')}, Cols: {data.get('merged_file', {}).get('total_columns')}")

# Step 2: Quality Check
print("\n" + "="*50)
print("STEP 2: Quality Check")
r = requests.post(f'{BASE}/api/business/quality-check', json={'filename': filename}, timeout=30)
data = r.json()
print(f"Status: {r.status_code}, Success: {data.get('success')}")
if data.get('quality_report'):
    print(f"Quality Score: {data['quality_report'].get('quality_score')}")

# Step 3: Clean Data
print("\n" + "="*50)
print("STEP 3: Clean Data")
r = requests.post(f'{BASE}/api/business/clean-data', json={'filename': filename, 'options': {'handle_missing': 'fill', 'fill_method': 'mean', 'remove_duplicates': True}}, timeout=30)
data = r.json()
print(f"Status: {r.status_code}, Success: {data.get('success')}")
cleaned_file = data.get('cleaned_file')
print(f"Cleaned file: {cleaned_file}")

# Step 4: Transform Data
print("\n" + "="*50)
print("STEP 4: Transform Data")
r = requests.post(f'{BASE}/api/business/transform-data', json={'filename': cleaned_file, 'options': {'add_business_metrics': True, 'add_date_features': True, 'encode_categoricals': True}}, timeout=30)
data = r.json()
print(f"Status: {r.status_code}, Success: {data.get('success')}")
transformed_file = data.get('transformed_file')
print(f"Transformed file: {transformed_file}")
print(f"New columns: {data.get('new_columns')}")

# Step 5: Dashboard
print("\n" + "="*50)
print("STEP 5: Dashboard")
r = requests.get(f'{BASE}/api/analytics/dashboard/complete', timeout=60)
data = r.json()
print(f"Status: {r.status_code}, Success: {data.get('success')}")
if data.get('data'):
    print(f"KPIs: {len(data['data'].get('kpis', []))}")
    print(f"Widgets: {len(data['data'].get('widgets', []))}")
    print(f"Total Rows: {data['data'].get('total_rows')}")
else:
    print(f"Error: {data.get('error')}")

print("\n" + "="*50)
print("FULL PIPELINE TEST COMPLETE!")
