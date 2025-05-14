# Pravus.AI Chatbot

A React and Flask application for interacting with electronic manuals, leveraging advanced retrieval-augmented generation (RAG) capabilities with the Deepseek API.

## Project Structure

The project consists of two parts:
- `src/`: React frontend
- `server/`: Flask backend API with RAG system for manuals

## Features

- Chat interface for interacting with electronic manuals
- Upload and manage multiple PDF manuals
- Lightweight text extraction and TF-IDF embedding from uploaded PDFs
- Manual search by brand and model
- Advanced question answering based on manual contents using Deepseek's API
- Dark/light mode toggle
- Responsive design for desktop and mobile

## Setup and Installation

### Requirements
- Node.js (v14+ recommended)
- Python (v3.8+ recommended)
- npm or yarn
- Deepseek API key (free trial available at https://deepseek.com)

### Frontend Setup

1. Install dependencies:
```bash
cd pravus-chatbot
npm install
```

2. Start the development server:
```bash
npm start
```

The frontend will run on http://localhost:3000

### Backend Setup

1. Set up a virtual environment (recommended):
```bash
cd pravus-chatbot/server
python -m venv venv
```

2. Activate the virtual environment:
- Windows:
```bash
venv\Scripts\activate
```
- macOS/Linux:
```bash
source venv/bin/activate
```

3. Install the required packages (much faster now):
```bash
pip install -r requirements.txt
```

4. Set up your Deepseek API key:
```bash
# On Windows
set DEEPSEEK_API_KEY=your_api_key_here

# On macOS/Linux
export DEEPSEEK_API_KEY=your_api_key_here
```

5. Run the Flask server:
```bash
python app.py
```

The backend API will run on http://localhost:5000

## Usage

### Uploading Manuals

1. Click "Upload Manual" button in the upper right corner
2. Select a PDF file
3. Add metadata like brand, model, etc. when prompted
4. Wait for processing to complete

### Chatting with Pravus

1. Type your question in the chat box
2. Pravus will search through your uploaded manuals for relevant information
3. Responses include source citations so you know which manual provided the answer

## API Endpoints

### Health Check
- `GET /api/health` - Check if the system is running and what model is loaded

### Chat
- `POST /api/chat` - Send a message and get a response based on uploaded manuals

### File Management
- `POST /api/upload` - Upload a file with metadata
- `GET /api/files` - Get list of all uploaded files
- `DELETE /api/files/<file_id>` - Delete a specific file

### Metadata
- `GET /api/brands` - Get list of all brands
- `GET /api/models` - Get list of all models (optionally filtered by brand)

## RAG Implementation Details

The system uses a lightweight retrieval-augmented generation approach:
1. **Document Processing**: PDFs are processed into chunks using LangChain
2. **Embedding**: Text chunks are embedded using scikit-learn's TF-IDF (no large models needed)
3. **Vector Storage**: FAISS is used for efficient vector similarity search
4. **Retrieval**: Relevant manual sections are retrieved based on query similarity
5. **Generation**: Deepseek API generates answers based on retrieved context

## Future Improvements

- Add user authentication
- Support more file formats 
- Implement real-time collaborative analysis
- Add support for multiple languages
- Enhance metadata extraction from documents

