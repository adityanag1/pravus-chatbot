# Pravus.AI Chatbot

A React and Flask application for interacting with electronic manuals.

## Project Structure

The project consists of two parts:
- `src/`: React frontend
- `server/`: Flask backend API

## Setup and Installation

### Requirements
- Node.js (v14+ recommended)
- Python (v3.8+ recommended)
- npm or yarn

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

3. Install the required packages:
```bash
pip install -r requirements.txt
```

4. Run the Flask server:
```bash
python app.py
```

The backend API will run on http://localhost:5000

## Features

- Chat interface for interacting with electronic manuals
- Upload and manage multiple PDF documents
- Dark/light mode toggle
- Responsive design for desktop and mobile

## API Endpoints

### Chat
- `POST /api/chat` - Send a message and get a response

### File Management
- `POST /api/upload` - Upload a file
- `GET /api/files` - Get list of all uploaded files
- `DELETE /api/files/<file_id>` - Delete a specific file

## Future Improvements

- Integrate with a real LLM for more sophisticated responses
- Add user authentication
- Implement file parsing to extract text from PDFs
- Add search functionality across documents

