/**
 * API service for communicating with the backend
 */

const API_URL = 'http://localhost:5000/api';

export interface ChatResponse {
  response: string;
  sources?: Array<{
    filename: string;
    brand: string;
    model: string;
    page: number | string;
  }>;
  timestamp: number;
}

export interface FileUploadResponse {
  success: boolean;
  file_id: string;
  filename: string;
  brand: string;
  model: string;
  timestamp: string;
  message: string;
}

export interface FileData {
  name: string;
  brand: string;
  model: string;
  timestamp: string | number;
  file_id: string;
}

export interface ManualMetadata {
  brand?: string;
  model?: string;
  product_type?: string;
  year?: string;
  language?: string;
}

/**
 * Send a message to the backend and get a response
 */
export const sendMessage = async (
  message: string,
  brand?: string,
  model?: string
): Promise<ChatResponse> => {
  try {
    const response = await fetch(`${API_URL}/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ message, brand, model }),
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
 * Upload a file to the backend with metadata
 */
export const uploadFile = async (
  file: File,
  metadata: ManualMetadata
): Promise<FileUploadResponse> => {
  try {
    const formData = new FormData();
    formData.append('file', file);
    
    // Add metadata to form data
    Object.entries(metadata).forEach(([key, value]) => {
      if (value) {
        formData.append(key, value);
      }
    });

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

/**
 * Get all available brands
 */
export const getBrands = async (): Promise<string[]> => {
  try {
    const response = await fetch(`${API_URL}/brands`);

    if (!response.ok) {
      throw new Error(`Error: ${response.status}`);
    }

    const data = await response.json();
    return data.brands;
  } catch (error) {
    console.error('Failed to get brands:', error);
    throw error;
  }
};

/**
 * Get models for a specific brand
 */
export const getModels = async (brand?: string): Promise<string[]> => {
  try {
    const url = brand 
      ? `${API_URL}/models?brand=${encodeURIComponent(brand)}`
      : `${API_URL}/models`;
      
    const response = await fetch(url);

    if (!response.ok) {
      throw new Error(`Error: ${response.status}`);
    }

    const data = await response.json();
    return data.models;
  } catch (error) {
    console.error('Failed to get models:', error);
    throw error;
  }
}; 