// frontend/src/api/auth.ts

import api from './client';

export interface LoginRequest {
  username: string;
  password: string;
}

export interface RegisterRequest {
  username: string;
  email: string;
  password: string;
  full_name?: string;
  student_id?: string;
  class_name?: string;
  role?: 'student' | 'teacher';
  phone?: string;
}

export interface UserResponse {
  id: number;
  username: string;
  email: string;
  full_name: string | null;
  role: 'student' | 'teacher' | 'admin';
  is_active: boolean;
  is_verified: boolean;
  student_id?: string;
  class_name?: string;
  phone?: string;
  avatar_url?: string;
  created_at: string;
  last_login?: string;
  login_count?: number;  // ✅ THÊM DÒNG NÀY

}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user?: UserResponse;
}

export interface ChangePasswordRequest {
  old_password: string;
  new_password: string;
  confirm_password: string;
}

export interface ForgotPasswordRequest {
  email: string;
}

export interface ResetPasswordRequest {
  token: string;
  new_password: string;
  confirm_password: string;
}

export interface UpdateProfileRequest {
  full_name?: string;
  phone?: string;
  student_id?: string;
  class_name?: string;
  avatar_url?: string;
}

// Auth API calls
export const authApi = {
  // Đăng ký
  register: (data: RegisterRequest): Promise<UserResponse> => {
    return api.post('/auth/register', data);  // ✅ SỬA: bỏ /api/v1
  },

  // Đăng nhập
  login: (data: LoginRequest): Promise<TokenResponse> => {
    return api.post('/auth/login', data);  // ✅ SỬA
  },

  // Refresh token
  refreshToken: (refreshToken: string): Promise<TokenResponse> => {
    return api.post('/auth/refresh', { refresh_token: refreshToken });  // ✅ SỬA
  },

  // Lấy thông tin user hiện tại
  getMe: (): Promise<UserResponse> => {
    return api.get('/auth/me');  // ✅ SỬA
  },

  // Đổi mật khẩu
  changePassword: (data: ChangePasswordRequest): Promise<{ message: string }> => {
    return api.post('/auth/change-password', data);  // ✅ SỬA
  },

  // Quên mật khẩu
  forgotPassword: (data: ForgotPasswordRequest): Promise<{ message: string }> => {
    return api.post('/auth/forgot-password', data);  // ✅ SỬA
  },

  // Đặt lại mật khẩu
  resetPassword: (data: ResetPasswordRequest): Promise<{ message: string }> => {
    return api.post('/auth/reset-password', data);  // ✅ SỬA
  },

  // Logout
  logout: (): Promise<{ message: string }> => {
    return api.post('/auth/logout');  // ✅ SỬA
  },

  // Cập nhật profile (sử dụng endpoint /users/me hoặc /users/{id})
  updateProfile: (data: UpdateProfileRequest): Promise<UserResponse> => {
    // Backend có endpoint PUT /users/{user_id} nhưng cần user_id
    // Hoặc dùng GET /users/me rồi update
    return api.put('/users/me', data);  // ⚠️ Cần tạo endpoint này trong backend
  },
};