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

# Log at startup if no documents are available
if not doc_processor.documents:
    print("No documents found in the database. The chatbot will operate in general knowledge mode until manuals are uploaded.")

@app.route('/api/health', methods=['GET'])
def health_check():
    """
    Health check endpoint to verify the server is running
    and the model is loaded correctly
    """
    return jsonify({
        'status': 'ok',
        'model': DEFAULT_LLM_MODEL,
        'timestamp': time.time(),
        'has_documents': len(doc_processor.documents) > 0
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
            'response': "Hello! I'm Pravus, your electronic manuals assistant. I can help answer questions about electronic devices. You can upload specific device manuals for personalized answers, or ask general questions about electronics.",
            'sources': [],
            'timestamp': time.time()
        })
    
    if any(help_query in lower_msg for help_query in ['what can you do', 'what can you help with', 'how can you help']):
        has_manuals = len(doc_processor.documents) > 0
        base_response = "I can help you with information about electronic devices and manuals. I can answer questions about device setup, troubleshooting, specifications, and general usage."
        
        if has_manuals:
            additional_info = f" I currently have {len(doc_processor.metadata)} manuals in my database that I can reference to answer specific questions."
        else:
            additional_info = " Please upload one or more manuals using the upload button for more specific assistance with your devices."
            
        return jsonify({
            'response': base_response + additional_info,
            'sources': [],
            'timestamp': time.time()
        })
    
    # Check if we have any documents in the vector store
    have_documents = len(doc_processor.documents) > 0
    
    # If asking about a specific document but none are uploaded
    if not have_documents and any(doc_term in lower_msg for doc_term in ['manual', 'guide', 'document', 'instruction']):
        return jsonify({
            'response': "I don't have any manuals in my database yet. You can upload one or more manuals using the upload button, and I'll be able to provide specific assistance. In the meantime, I can try to help with general questions about electronic devices.",
            'sources': [],
            'timestamp': time.time()
        })
    
    # Search for relevant context in all uploaded manuals if we have any
    context_docs = []
    if have_documents:
        context_docs = doc_processor.similarity_search(
            query=user_message,
            brand=brand,
            model=model
        )
    
    # Generate a response using the LLM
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

@app.route('/api/upload/bulk', methods=['POST'])
def upload_bulk_files():
    """
    Handle multiple file uploads with metadata
    """
    try:
        if 'files[]' not in request.files:
            print("Error: No files part in request")
            return jsonify({'error': 'No files part'}), 400
        
        files = request.files.getlist('files[]')
        
        if not files or all(file.filename == '' for file in files):
            print("Error: No selected files")
            return jsonify({'error': 'No selected files'}), 400
        
        results = []
        errors = []
        
        for file in files:
            try:
                # Get metadata from form fields - each file can have its own metadata
                # with format: field_name_fileindex (e.g., brand_0, model_0)
                file_index = files.index(file)
                metadata = {}
                for field in MANUAL_FIELDS:
                    field_key = f"{field}_{file_index}"
                    if field_key in request.form:
                        metadata[field] = request.form[field_key]
                
                # Save file to a temporary location
                filename = secure_filename(file.filename)
                temp_dir = tempfile.mkdtemp()
                temp_path = os.path.join(temp_dir, filename)
                file.save(temp_path)
                
                # Process the PDF and add to vector store
                file_id = doc_processor.process_pdf(temp_path, metadata)
                
                # Get the stored metadata
                file_metadata = doc_processor.metadata[file_id]
                
                results.append({
                    'success': True,
                    'file_id': file_id,
                    'filename': file_metadata['filename'],
                    'brand': file_metadata.get('brand', 'Unknown'),
                    'model': file_metadata.get('model', 'Unknown'),
                    'timestamp': file_metadata['timestamp']
                })
                
                # Clean up temporary file
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                if os.path.exists(temp_dir):
                    os.rmdir(temp_dir)
                    
            except Exception as e:
                print(f"Error processing file {file.filename}: {str(e)}")
                print(traceback.format_exc())
                errors.append({
                    'filename': file.filename,
                    'error': str(e)
                })
        
        return jsonify({
            'success': True,
            'processed_files': results,
            'errors': errors,
            'message': f'Successfully processed {len(results)} files, {len(errors)} errors'
        })
        
    except Exception as e:
        print(f"Unexpected error in upload_bulk_files: {str(e)}")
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
    Mark a file as deleted (hide from UI but keep embeddings)
    """
    # Check if the file exists
    if file_id not in doc_processor.metadata:
        return jsonify({'error': 'File not found'}), 404
    
    filename = doc_processor.metadata[file_id]['filename']
    
    # Mark the file as deleted
    success = doc_processor.delete_document(file_id)
    
    if success:
        return jsonify({
            'success': True,
            'message': f'Successfully removed {filename} from view'
        })
    else:
        return jsonify({
            'error': f'Failed to remove {filename} from view'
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