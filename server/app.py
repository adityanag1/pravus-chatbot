import os
import time
import tempfile
import traceback
from typing import Dict, Any
from datetime import datetime

from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename

from document_processor import DocumentProcessor
from llm_service import LLMService
from config import UPLOAD_FOLDER, MAX_CONTENT_LENGTH, MANUAL_FIELDS, DEFAULT_LLM_MODEL

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Initialize services
doc_processor = DocumentProcessor()
llm_service = LLMService()

# Check if we have any documents, if not, initialize with sample data
if not doc_processor.documents:
    print("No documents found in the database. Initializing with sample data...")
    try:
        # Create test directory if it doesn't exist
        test_dir = os.path.join(os.path.dirname(__file__), 'test_data')
        os.makedirs(test_dir, exist_ok=True)
        
        # Create a sample manual if it doesn't exist
        sample_file = os.path.join(test_dir, 'sample_manual.txt')
        if not os.path.exists(sample_file):
            print("Creating sample manual text file...")
            with open(sample_file, 'w', encoding='utf-8') as f:
                f.write("""
                # Universal Electronic Device Manual
                
                ## Introduction
                This universal guide covers common features and troubleshooting steps for most electronic devices. While specific details may vary by brand and model, these general principles apply to most modern electronics.
                
                ## Basic Operations
                
                ### Power Operations
                - **Turning On**: Press and hold the power button for 2-3 seconds until you see the startup screen or indicator light.
                - **Turning Off**: Press and hold the power button for 3-5 seconds. You may need to confirm shutdown on touchscreen devices.
                - **Restart/Reset**: If the device is unresponsive, press and hold the power button for 10-15 seconds to force a restart.
                
                ### Battery Management
                - Most rechargeable devices perform best when kept between 20% and 80% charge.
                - Lithium-ion batteries don't have "memory effect" - it's fine to charge them before they're fully depleted.
                - If a device won't turn on, connect it to power and wait 5-10 minutes before trying again.
                - Battery life naturally degrades over time - most batteries maintain optimal performance for 2-3 years.
                
                ### Connectivity
                - **Wi-Fi**: Go to Settings → Network/Wi-Fi, enable Wi-Fi, and select your network.
                - **Bluetooth**: Go to Settings → Bluetooth, enable Bluetooth, and pair with your device.
                - If devices won't pair, try turning Bluetooth off and on again on both devices.
                
                ## Troubleshooting
                
                ### Device Won't Turn On
                1. Ensure the battery is charged by connecting to power
                2. Try a different charging cable and power adapter
                3. Press and hold the power button for 10+ seconds
                4. Look for physical reset buttons (may require a paperclip)
                5. Check for visible damage to the charging port
                
                ### Device Running Slowly
                1. Close unused applications running in the background
                2. Restart the device completely
                3. Check available storage space - devices need 10-15% free space to operate efficiently
                4. Remove unnecessary files and applications
                5. Check for and install system updates
                
                ### Overheating Issues
                1. Remove any case or covering temporarily
                2. Close demanding applications
                3. Avoid using the device while charging
                4. Keep devices out of direct sunlight
                5. Ensure ventilation areas aren't blocked
                
                ### Screen Problems
                1. Adjust brightness settings
                2. Clean the screen with appropriate screen cleaner
                3. Check for and remove screen protectors that may be damaged
                4. For touchscreen issues, restart the device
                5. Look for physical damage that may require professional repair
                
                ## Maintenance Tips
                
                ### Cleaning
                - Use microfiber cloths for screens and displays
                - Compressed air can remove dust from ports and openings
                - Never spray cleaner directly onto a device - apply to cloth first
                - Isopropyl alcohol (70%+) works well for disinfecting exteriors
                
                ### Software Updates
                - Keep your device updated with the latest software
                - Updates often contain security patches and performance improvements
                - Most devices can check for updates in Settings → System → Software Update
                
                ### Data Backup
                - Regularly back up important data to cloud services or external storage
                - Most smartphones can be set to automatically back up photos and data
                - Consider a scheduled backup routine for computers and tablets
                
                ## General Specifications
                - **Average Battery Capacities**:
                  - Smartphones: 3000-5000mAh
                  - Tablets: 5000-8000mAh
                  - Laptops: 40-100Wh
                - **Typical Charging Times**:
                  - Fast charging: 1-2 hours for full charge
                  - Standard charging: 2-4 hours for full charge
                - **Storage Capabilities**:
                  - Budget devices: 32-64GB
                  - Mid-range devices: 128-256GB
                  - Premium devices: 256GB-1TB
                """)
        
        # Create sample metadata
        sample_metadata = {
            'brand': 'Sample Brand',
            'model': 'Sample Model',
            'product_type': 'Electronic Device',
            'year': '2023',
            'language': 'English'
        }
        
        try:
            # Process the sample file
            file_id = doc_processor.process_pdf(sample_file, sample_metadata)
            print(f"Successfully initialized database with sample manual (ID: {file_id})")
            
            # Verify documents were loaded
            if doc_processor.documents:
                print(f"Successfully loaded {len(doc_processor.documents)} document chunks")
            else:
                print("WARNING: Sample initialization completed but no documents were loaded")
                raise Exception("No documents loaded after processing sample file")
        except Exception as e:
            print(f"Error processing sample file: {str(e)}")
            print("Creating emergency fallback document...")
            
            # Create an emergency fallback document directly
            from langchain.schema import Document
            
            fallback_doc = Document(
                page_content="""
                # Emergency Electronic Device Guide
                
                ## Basic Instructions
                - Power on: Hold power button for 2-3 seconds
                - Power off: Hold power button for 5+ seconds
                - Reset: Hold power button for 10+ seconds
                
                ## Common Troubleshooting
                - Dead battery: Charge for 30 minutes before trying again
                - Frozen screen: Force restart with power button
                - Connectivity issues: Toggle airplane mode or restart device
                """,
                metadata={
                    'brand': 'System',
                    'model': 'Default',
                    'page': 1,
                    'file_id': 'emergency',
                    'filename': 'emergency_guide.txt',
                    'timestamp': datetime.now().isoformat()
                }
            )
            
            # Add document directly to the processor
            doc_processor.documents = [fallback_doc]
            doc_processor.metadata = {
                'emergency': {
                    'brand': 'System',
                    'model': 'Default',
                    'filename': 'emergency_guide.txt',
                    'path': os.path.join(doc_processor.upload_dir, 'emergency_guide.txt'),
                    'timestamp': datetime.now().isoformat(),
                    'num_pages': 1,
                    'num_chunks': 1
                }
            }
            
            # Try to save this minimal state
            try:
                doc_processor._save_state()
                print("Emergency fallback document created and saved")
            except Exception as save_error:
                print(f"Error saving emergency fallback: {str(save_error)}")
    except Exception as e:
        print(f"Error initializing sample data: {str(e)}")
        print(traceback.format_exc())

@app.route('/api/health', methods=['GET'])
def health_check():
    """
    Health check endpoint to verify the server is running
    and the model is loaded correctly
    """
    return jsonify({
        'status': 'ok',
        'model': DEFAULT_LLM_MODEL,
        'timestamp': time.time()
    })

@app.route('/api/chat', methods=['POST'])
def chat():
    """
    Process a chat message and return a response based on uploaded manuals.
    Works even if user hasn't explicitly uploaded a manual.
    """
    data = request.json
    
    if not data or 'message' not in data:
        return jsonify({'error': 'No message provided'}), 400
    
    user_message = data['message']
    brand = data.get('brand')
    model = data.get('model')
    
    # For general greetings and basic questions, provide helpful responses
    # without requiring manual context
    lower_msg = user_message.lower()
    if any(greeting in lower_msg for greeting in ['hello', 'hi ', 'hey', 'greetings']):
        return jsonify({
            'response': "Hello! I'm Pravus, your electronic manuals assistant. I can help answer questions about electronic devices. You can ask me specific questions like 'How do I turn on the device?' or 'What does this error message mean?'",
            'sources': [],
            'timestamp': time.time()
        })
    
    if any(help_query in lower_msg for help_query in ['what can you do', 'what can you help with', 'how can you help']):
        return jsonify({
            'response': "I can help you with information about electronic devices and manuals. I can answer questions about device setup, troubleshooting, specifications, and general usage. For the best results, try asking specific questions about electronic devices or upload your own manual for personalized assistance.",
            'sources': [],
            'timestamp': time.time()
        })
    
    # Even if no documents in vector store, we should still try to provide a helpful response
    # using the LLM API directly, rather than returning an error
    have_documents = len(doc_processor.documents) > 0
    
    # Search for relevant context in all uploaded manuals if we have any
    context_docs = []
    if have_documents:
        context_docs = doc_processor.similarity_search(
            query=user_message,
            brand=brand,
            model=model
        )
    
    # Generate a response using the LLM, even if we don't have specific manual context
    # This allows the model to answer generic questions from its own knowledge
    response_data = llm_service.generate_response(
        question=user_message,
        context_docs=context_docs,
        brand=brand,
        model=model,
        use_fallback=not have_documents
    )
    
    # Add timestamp to the response
    response_data['timestamp'] = time.time()
    
    return jsonify(response_data)

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """
    Handle file uploads with metadata
    """
    try:
        if 'file' not in request.files:
            print("Error: No file part in request")
            return jsonify({'error': 'No file part'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            print("Error: No selected file")
            return jsonify({'error': 'No selected file'}), 400
        
        # Get metadata from form fields
        metadata = {}
        for field in MANUAL_FIELDS:
            if field in request.form:
                metadata[field] = request.form[field]
        
        # Debug: Print metadata
        print(f"Processing file: {file.filename} with metadata: {metadata}")
        
        # Save file to a temporary location
        filename = secure_filename(file.filename)
        temp_dir = tempfile.mkdtemp()
        temp_path = os.path.join(temp_dir, filename)
        file.save(temp_path)
        
        print(f"File saved temporarily at: {temp_path}")
        
        try:
            # Process the PDF and add to vector store
            file_id = doc_processor.process_pdf(temp_path, metadata)
            
            # Get the stored metadata
            file_metadata = doc_processor.metadata[file_id]
            
            return jsonify({
                'success': True,
                'file_id': file_id,
                'filename': file_metadata['filename'],
                'brand': file_metadata.get('brand', 'Unknown'),
                'model': file_metadata.get('model', 'Unknown'),
                'timestamp': file_metadata['timestamp'],
                'message': f'Successfully uploaded and processed {file_metadata["filename"]}'
            })
        except Exception as e:
            print(f"Error processing file: {str(e)}")
            print(traceback.format_exc())
            return jsonify({
                'error': f'Error processing file: {str(e)}'
            }), 500
        finally:
            # Clean up temporary file
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                if os.path.exists(temp_dir):
                    os.rmdir(temp_dir)
            except Exception as e:
                print(f"Error cleaning up temporary files: {str(e)}")
    except Exception as e:
        print(f"Unexpected error in upload_file: {str(e)}")
        print(traceback.format_exc())
        return jsonify({
            'error': f'Server error: {str(e)}'
        }), 500

@app.route('/api/files', methods=['GET'])
def get_files():
    """
    Return list of uploaded files with metadata
    """
    manuals = doc_processor.get_all_manuals()
    
    # Convert to the format expected by the frontend
    files = []
    for manual in manuals:
        files.append({
            'name': manual['filename'],
            'brand': manual.get('brand', 'Unknown'),
            'model': manual.get('model', 'Unknown'),
            'timestamp': manual['timestamp'],
            'file_id': manual['file_id']
        })
    
    return jsonify({
        'files': files
    })

@app.route('/api/files/<file_id>', methods=['DELETE'])
def delete_file(file_id):
    """
    Delete a file by ID
    """
    # Check if the file exists
    if file_id not in doc_processor.metadata:
        return jsonify({'error': 'File not found'}), 404
    
    filename = doc_processor.metadata[file_id]['filename']
    
    # Delete the file and its embeddings
    success = doc_processor.delete_document(file_id)
    
    if success:
        return jsonify({
            'success': True,
            'message': f'Successfully deleted {filename}'
        })
    else:
        return jsonify({
            'error': f'Failed to delete {filename}'
        }), 500

@app.route('/api/brands', methods=['GET'])
def get_brands():
    """
    Return a list of all unique brands in the system
    """
    manuals = doc_processor.get_all_manuals()
    brands = sorted(list(set(manual.get('brand', 'Unknown') for manual in manuals)))
    
    return jsonify({
        'brands': brands
    })

@app.route('/api/models', methods=['GET'])
def get_models():
    """
    Return a list of all models, optionally filtered by brand
    """
    brand = request.args.get('brand')
    manuals = doc_processor.get_all_manuals()
    
    if brand:
        # Filter by brand
        filtered_manuals = [m for m in manuals if m.get('brand') == brand]
        models = sorted(list(set(manual.get('model', 'Unknown') for manual in filtered_manuals)))
    else:
        models = sorted(list(set(manual.get('model', 'Unknown') for manual in manuals)))
    
    return jsonify({
        'models': models
    })

@app.route('/api/test/pdf', methods=['GET'])
def test_pdf_processing():
    """
    Test endpoint to verify PDF processing works
    """
    try:
        # Path to a test PDF to include with the application
        test_file = os.path.join(os.path.dirname(__file__), 'test_data', 'sample.pdf')
        
        if not os.path.exists(test_file):
            # If no test file exists, create a directory and a simple text file for testing
            test_dir = os.path.join(os.path.dirname(__file__), 'test_data')
            os.makedirs(test_dir, exist_ok=True)
            
            test_file = os.path.join(test_dir, 'sample.txt')
            with open(test_file, 'w') as f:
                f.write("This is a test document for testing the PDF processing functionality.")
            
            print(f"Created test file at {test_file}")
        
        # Test metadata
        test_metadata = {
            'brand': 'Test Brand',
            'model': 'Test Model',
            'product_type': 'Test',
            'year': '2023',
            'language': 'English'
        }
        
        # Process the test file
        file_id = doc_processor.process_pdf(test_file, test_metadata)
        
        return jsonify({
            'success': True,
            'message': 'PDF processing test successful',
            'file_id': file_id,
            'test_file': test_file
        })
    except Exception as e:
        print(f"Error in test_pdf_processing: {str(e)}")
        print(traceback.format_exc())
        return jsonify({
            'success': False,
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000) 