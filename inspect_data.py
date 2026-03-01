"""
Data Inspection Script.
Examines the structure of all three data files to understand their format.
"""

import json
import openpyxl
import os

print("=" * 60)
print("  DATA INSPECTION")
print("=" * 60)

# ─── Inspect chunks.json ───
print("\n[1/3] Inspecting chunks.json...")
chunks_path = "./data/chunks.json"
if os.path.exists(chunks_path):
    with open(chunks_path, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    print(f"      Total chunks: {len(chunks)}")
    print(f"      First chunk keys: {list(chunks[0].keys())}")
    print(f"      First chunkId: {chunks[0]['chunkId']}")
    print(f"      Last chunkId: {chunks[-1]['chunkId']}")
    print(f"      Content preview (first 200 chars): {chunks[0]['content'][:200]}...")
    print("      ✅ chunks.json loaded successfully")
else:
    print(f"      ❌ File not found: {chunks_path}")

# ─── Inspect LO.xlsx ───
print("\n[2/3] Inspecting LO.xlsx...")
lo_path = "./data/LO.xlsx"
if os.path.exists(lo_path):
    wb = openpyxl.load_workbook(lo_path)
    print(f"      Sheet names: {wb.sheetnames}")
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        print(f"\n      Sheet: '{sheet_name}'")
        print(f"      Rows: {ws.max_row}, Columns: {ws.max_column}")
        # Print header row
        headers = [cell.value for cell in ws[1]]
        print(f"      Headers: {headers}")
        # Print first 3 data rows
        for row_idx in range(2, min(5, ws.max_row + 1)):
            row_data = [cell.value for cell in ws[row_idx]]
            print(f"      Row {row_idx}: {row_data}")
    print("      ✅ LO.xlsx loaded successfully")
else:
    print(f"      ❌ File not found: {lo_path}")

# ─── Inspect test_lo.xlsx ───
print("\n[3/3] Inspecting test_lo.xlsx...")
test_lo_path = "./data/test_lo.xlsx"
if os.path.exists(test_lo_path):
    wb = openpyxl.load_workbook(test_lo_path)
    print(f"      Sheet names: {wb.sheetnames}")
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        print(f"\n      Sheet: '{sheet_name}'")
        print(f"      Rows: {ws.max_row}, Columns: {ws.max_column}")
        headers = [cell.value for cell in ws[1]]
        print(f"      Headers: {headers}")
        for row_idx in range(2, min(5, ws.max_row + 1)):
            row_data = [cell.value for cell in ws[row_idx]]
            print(f"      Row {row_idx}: {row_data}")
    print("      ✅ test_lo.xlsx loaded successfully")
else:
    print(f"      ❌ File not found: {test_lo_path}")

print("\n" + "=" * 60)
print("  INSPECTION COMPLETE")
print("=" * 60)