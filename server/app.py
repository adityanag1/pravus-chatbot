from flask import Flask, request, jsonify
from flask_cors import CORS
import time

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# In-memory storage for uploaded files
uploaded_files = {}

@app.route('/api/chat', methods=['POST'])
def chat():
    """
    Process a chat message and return a response
    """
    data = request.json
    
    if not data or 'message' not in data:
        return jsonify({'error': 'No message provided'}), 400
    
    user_message = data['message']
    
    # Simulate processing time
    time.sleep(1)
    
    # Simple response logic - in a real app, this would connect to LLM or other processing
    if 'manual' in user_message.lower() or 'document' in user_message.lower():
        if uploaded_files:
            response = f"I've analyzed the {len(uploaded_files)} uploaded manuals and found relevant information to your question about {user_message}."
        else:
            response = "You haven't uploaded any manuals yet. Please upload a manual for me to analyze."
    elif 'hello' in user_message.lower() or 'hi' in user_message.lower():
        response = "Hello! I'm Pravus, your electronic manuals assistant. How can I help you today?"
    else:
        response = "I'm analyzing the electronic manuals for information related to your query. Based on the available documentation, I'd need more specific information to properly answer your question."
    
    return jsonify({
        'response': response,
        'timestamp': time.time()
    })

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """
    Handle file uploads
    """
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    # In a real application, save the file to disk/cloud storage
    # For this example, we'll just store the filename in memory
    file_id = str(time.time())
    uploaded_files[file_id] = {
        'name': file.filename,
        'timestamp': time.time()
    }
    
    # Simulate processing delay
    time.sleep(1)
    
    return jsonify({
        'success': True,
        'file_id': file_id,
        'filename': file.filename,
        'message': f'Successfully uploaded {file.filename}'
    })

@app.route('/api/files', methods=['GET'])
def get_files():
    """
    Return list of uploaded files
    """
    return jsonify({
        'files': list(uploaded_files.values())
    })

@app.route('/api/files/<file_id>', methods=['DELETE'])
def delete_file(file_id):
    """
    Delete a file by ID
    """
    if file_id in uploaded_files:
        filename = uploaded_files[file_id]['name']
        del uploaded_files[file_id]
        return jsonify({
            'success': True,
            'message': f'Successfully deleted {filename}'
        })
    else:
        return jsonify({'error': 'File not found'}), 404

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000) 