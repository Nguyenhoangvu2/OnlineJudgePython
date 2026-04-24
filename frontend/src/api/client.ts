// frontend/src/api/client.ts

import axios, { AxiosInstance, InternalAxiosRequestConfig, AxiosError } from 'axios';
import toast from 'react-hot-toast';

// Create axios instance - CÓ /api/v1 trong baseURL
const api: AxiosInstance = axios.create({
  baseURL: 'http://localhost:8000/api/v1',  // ✅ SỬA: thêm /api/v1
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

// Request interceptor - add token
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor - handle errors and token refresh
api.interceptors.response.use(
  (response) => response.data,
  async (error: AxiosError) => {
    const originalRequest = error.config as any;
    
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      
      try {
        const refreshToken = localStorage.getItem('refresh_token');
        if (refreshToken) {
          // ✅ SỬA: dùng api instance thay vì axios trực tiếp
          const response = await api.post('/auth/refresh', { refresh_token: refreshToken });
          
          localStorage.setItem('access_token', response.data.access_token);
          localStorage.setItem('refresh_token', response.data.refresh_token);
          
          originalRequest.headers.Authorization = `Bearer ${response.data.access_token}`;
          return api(originalRequest);
        }
      } catch (refreshError) {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        window.location.href = '/login';
        toast.error('Session expired. Please login again.');
      }
    }
    
    // Handle rate limiting
    if (error.response?.status === 429) {
      toast.error('Quá nhiều yêu cầu. Vui lòng thử lại sau.');
    }
    
    // Handle server errors
    if (error.response?.status && error.response.status >= 500) {
      toast.error('Lỗi máy chủ. Vui lòng thử lại sau.');
    }
    
    // Handle network errors
    if (error.code === 'ECONNABORTED') {
      toast.error('Request timeout. Please try again.');
    }
    
    if (error.message === 'Network Error') {
      toast.error('Cannot connect to server. Please check your connection.');
    }
    
    return Promise.reject(error);
  }
);

export default api;