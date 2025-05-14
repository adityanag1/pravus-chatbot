import os
import time
import tempfile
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
    Process a chat message and return a response based on uploaded manuals
    """
    data = request.json
    
    if not data or 'message' not in data:
        return jsonify({'error': 'No message provided'}), 400
    
    user_message = data['message']
    brand = data.get('brand')
    model = data.get('model')
    
    # Search for relevant context in the uploaded manuals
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
        model=model
    )
    
    # Add timestamp to the response
    response_data['timestamp'] = time.time()
    
    return jsonify(response_data)

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """
    Handle file uploads with metadata
    
    """
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    # Get metadata from form fields
    metadata = {}
    for field in MANUAL_FIELDS:
        if field in request.form:
            metadata[field] = request.form[field]
    
    # Save file to a temporary location
    filename = secure_filename(file.filename)
    temp_dir = tempfile.mkdtemp()
    temp_path = os.path.join(temp_dir, filename)
    file.save(temp_path)
    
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
        return jsonify({
            'error': f'Error processing file: {str(e)}'
        }), 500
    finally:
        # Clean up temporary file
        if os.path.exists(temp_path):
            os.remove(temp_path)
        if os.path.exists(temp_dir):
            os.rmdir(temp_dir)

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

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000) 