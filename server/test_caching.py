#!/usr/bin/env python3
"""
Test script to verify caching and duplicate detection functionality
"""

import requests
import json

BASE_URL = "http://localhost:5000/api"

def test_get_files():
    """Test the /api/files endpoint"""
    print("Testing /api/files endpoint...")
    
    try:
        response = requests.get(f"{BASE_URL}/files")
        if response.status_code == 200:
            print(f"Raw response: {response.text}")
            files = response.json()
            print(f"Parsed JSON: {files}")
            print(f"Type: {type(files)}")
            
            if isinstance(files, list):
                print(f"✅ Found {len(files)} files in database:")
                for i, file in enumerate(files):
                    print(f"  File {i}: {type(file)} - {file}")
                    if isinstance(file, dict):
                        print(f"    - {file.get('name', 'Unknown')} (Brand: {file.get('brand', 'N/A')}, Model: {file.get('model', 'N/A')})")
                    else:
                        print(f"    - Error: Expected dict, got {type(file)}")
                return files
            else:
                print(f"❌ Expected list, got {type(files)}")
                return []
        else:
            print(f"❌ Failed to get files: {response.status_code}")
            return []
    except Exception as e:
        print(f"❌ Error getting files: {str(e)}")
        import traceback
        print(traceback.format_exc())
        return []

def test_database_stats():
    """Test the /api/database/stats endpoint"""
    print("\nTesting /api/database/stats endpoint...")
    
    try:
        response = requests.get(f"{BASE_URL}/database/stats")
        if response.status_code == 200:
            stats = response.json()
            print(f"✅ Database stats:")
            print(f"  - Total documents: {stats.get('total_documents', 0)}")
            print(f"  - Total manuals: {stats.get('total_manuals', 0)}")
            print(f"  - Languages: {stats.get('documents_by_language', {})}")
            print(f"  - Is empty: {stats.get('is_empty', True)}")
            return stats
        else:
            print(f"❌ Failed to get stats: {response.status_code}")
            return {}
    except Exception as e:
        print(f"❌ Error getting stats: {str(e)}")
        return {}

def check_duplicates():
    """Check for duplicate manuals in the database"""
    print("\nChecking for duplicates...")
    
    files = test_get_files()
    
    # Group by brand-model combination
    brand_model_combos = {}
    for file in files:
        brand = file.get('brand', 'Unknown')
        model = file.get('model', 'Unknown')
        key = f"{brand}-{model}"
        
        if key not in brand_model_combos:
            brand_model_combos[key] = []
        brand_model_combos[key].append(file)
    
    # Check for duplicates
    duplicates_found = False
    for key, file_list in brand_model_combos.items():
        if len(file_list) > 1:
            duplicates_found = True
            print(f"❌ Duplicate found for {key}: {len(file_list)} entries")
            for file in file_list:
                print(f"    - {file.get('name', 'Unknown')} (ID: {file.get('file_id', 'N/A')})")
    
    if not duplicates_found:
        print("✅ No duplicates found!")
    
    return not duplicates_found

def main():
    """Main test function"""
    print("=== Pravus.AI Caching Test ===\n")
    
    # Test basic endpoints
    files = test_get_files()
    stats = test_database_stats()
    
    # Check for duplicates
    no_duplicates = check_duplicates()
    
    print(f"\n=== Test Summary ===")
    print(f"Files endpoint: {'✅' if files is not None else '❌'}")
    print(f"Stats endpoint: {'✅' if stats else '❌'}")
    print(f"No duplicates: {'✅' if no_duplicates else '❌'}")
    
    if files and not no_duplicates:
        print(f"\n⚠️  Duplicates detected! Consider clearing database and re-uploading.")
        print(f"   Database stats show {stats.get('total_manuals', 0)} manuals total.")

if __name__ == "__main__":
    main() 