# Pravus.AI Server

This is the backend server for the Pravus.AI chatbot for electronic manuals.

## Setup Instructions

1. Create a virtual environment and install dependencies:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Set up environment variables:
   Create a `.env` file in the server directory with the following content:
   ```
   # Deepseek API configuration
   DEEPSEEK_API_KEY=your_api_key_here
   DEEPSEEK_API_BASE=https://api.deepseek.com/v1

   # Storage paths
   VECTOR_DB_PATH=./vector_db
   UPLOAD_FOLDER=./uploads

   # Upload settings
   MAX_CONTENT_LENGTH=16777216  # 16MB
   ```

   Replace `your_api_key_here` with your actual Deepseek API key.

3. Run the server:
   ```
   python app.py
   ```

## Features

- PDF processing with text extraction
- RAG (Retrieval-Augmented Generation) capabilities
- TF-IDF vectorization for similarity search
- FAISS vector database for fast retrieval
- Persistent storage of uploaded manuals
- Sample manual initialization for empty databases

## Note on API Keys

If the `DEEPSEEK_API_KEY` environment variable is not set, the system will run in fallback mode with limited capabilities. The chatbot will still be able to retrieve information from uploaded manuals but will not have full LLM capabilities. 