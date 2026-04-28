import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
});

export const uploadVideo = (file, settings) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('settings', JSON.stringify(settings));
  
  return api.post('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
};

export const getStatus = (taskId) => {
  return api.get(`/status/${taskId}`);
};

export const getDownloadUrl = (taskId) => {
  return `${API_BASE_URL}/download/${taskId}`;
};

export default api;
