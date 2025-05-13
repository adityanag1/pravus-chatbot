/**
 * API service for communicating with the backend
 */

const API_URL = 'http://localhost:5000/api';

export interface ChatResponse {
  response: string;
  timestamp: number;
}

export interface FileUploadResponse {
  success: boolean;
  file_id: string;
  filename: string;
  message: string;
}

export interface FileData {
  name: string;
  timestamp: number;
  file_id?: string;
}

/**
 * Send a message to the backend and get a response
 */
export const sendMessage = async (message: string): Promise<ChatResponse> => {
  try {
    const response = await fetch(`${API_URL}/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ message }),
    });

    if (!response.ok) {
      throw new Error(`Error: ${response.status}`);
    }

    return await response.json();
  } catch (error) {
    console.error('Failed to send message:', error);
    throw error;
  }
};

/**
 * Upload a file to the backend
 */
export const uploadFile = async (file: File): Promise<FileUploadResponse> => {
  try {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_URL}/upload`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      throw new Error(`Error: ${response.status}`);
    }

    return await response.json();
  } catch (error) {
    console.error('Failed to upload file:', error);
    throw error;
  }
};

/**
 * Get list of uploaded files
 */
export const getFiles = async (): Promise<FileData[]> => {
  try {
    const response = await fetch(`${API_URL}/files`);

    if (!response.ok) {
      throw new Error(`Error: ${response.status}`);
    }

    const data = await response.json();
    return data.files;
  } catch (error) {
    console.error('Failed to get files:', error);
    throw error;
  }
};

/**
 * Delete a file by ID
 */
export const deleteFile = async (fileId: string): Promise<{ success: boolean; message: string }> => {
  try {
    const response = await fetch(`${API_URL}/files/${fileId}`, {
      method: 'DELETE',
    });

    if (!response.ok) {
      throw new Error(`Error: ${response.status}`);
    }

    return await response.json();
  } catch (error) {
    console.error('Failed to delete file:', error);
    throw error;
  }
}; 