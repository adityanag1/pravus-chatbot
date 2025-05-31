#!/usr/bin/env python3
"""
Script to remove duplicate manuals from the database
"""

import requests
import json

BASE_URL = "http://172.20.16.58:5000/api"

def get_files():
    """Get all files from the database"""
    try:
        response = requests.get(f"{BASE_URL}/files")
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Failed to get files: {response.status_code}")
            return []
    except Exception as e:
        print(f"Error getting files: {str(e)}")
        return []

def delete_file(file_id):
    """Delete a file by ID"""
    try:
        response = requests.delete(f"{BASE_URL}/files/{file_id}")
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Failed to delete file {file_id}: {response.status_code}")
            return None
    except Exception as e:
        print(f"Error deleting file {file_id}: {str(e)}")
        return None

def clear_duplicates():
    """Remove duplicate manuals, keeping only the first occurrence"""
    print("=== Clearing Duplicate Manuals ===\n")
    
    files = get_files()
    if not files:
        print("No files found or error getting files.")
        return
    
    print(f"Found {len(files)} files total:")
    for file in files:
        print(f"  - {file.get('name', 'Unknown')} ({file.get('brand', 'N/A')}-{file.get('model', 'N/A')}) - ID: {file.get('file_id', 'N/A')}")
    
    # Group files by brand-model combination
    brand_model_groups = {}
    for file in files:
        brand = file.get('brand', 'Unknown')
        model = file.get('model', 'Unknown')
        key = f"{brand}-{model}"
        
        if key not in brand_model_groups:
            brand_model_groups[key] = []
        brand_model_groups[key].append(file)
    
    print(f"\nFound {len(brand_model_groups)} unique brand-model combinations:")
    
    deleted_count = 0
    kept_count = 0
    
    for key, file_list in brand_model_groups.items():
        print(f"\n{key}: {len(file_list)} files")
        
        if len(file_list) > 1:
            # Keep the first file (oldest timestamp)
            file_list.sort(key=lambda x: x.get('timestamp', ''))
            first_file = file_list[0]
            duplicates = file_list[1:]
            
            print(f"  ✅ Keeping: {first_file.get('name', 'Unknown')} (ID: {first_file.get('file_id', 'N/A')}) - {first_file.get('timestamp', 'N/A')}")
            kept_count += 1
            
            for duplicate in duplicates:
                print(f"  🗑️  Deleting: {duplicate.get('name', 'Unknown')} (ID: {duplicate.get('file_id', 'N/A')}) - {duplicate.get('timestamp', 'N/A')}")
                
                result = delete_file(duplicate.get('file_id'))
                if result and result.get('success'):
                    print(f"     ✅ Deleted successfully")
                    deleted_count += 1
                else:
                    print(f"     ❌ Failed to delete")
        else:
            print(f"  ✅ No duplicates for {key}")
            kept_count += 1
    
    print(f"\n=== Summary ===")
    print(f"Files kept: {kept_count}")
    print(f"Files deleted: {deleted_count}")
    print(f"Total processed: {kept_count + deleted_count}")
    
    # Verify results
    print(f"\nVerifying results...")
    final_files = get_files()
    print(f"Final file count: {len(final_files)}")

if __name__ == "__main__":
    clear_duplicates() 