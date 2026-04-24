// frontend/src/api/users.ts

import api from './client';

export interface User {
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
}

export interface UserStatsResponse {
  user_id: number;
  username: string;
  email: string;
  role: string;
  total_submissions: number;
  accepted_submissions: number;
  solved_problems: number;
  acceptance_rate: number;
  plagiarism: {
    flagged_submissions: number;
    high_risk_submissions: number;
    average_similarity_score: number;
    risk_level: string;
    most_plagiarized_submission?: {
      submission_id: number;
      similarity_score: number;
      problem_id: number;
    };
  };
}

export interface UserListResponse {
  items: User[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface PendingTeacher {
  id: number;
  username: string;
  email: string;
  full_name: string | null;
  created_at: string;
  created_ip?: string;
}

export interface PendingTeachersResponse {
  total: number;
  teachers: PendingTeacher[];
}

export const usersApi = {
  // Get list of users (admin only)
  getUsers: (params?: {
    page?: number;
    page_size?: number;
    role?: string;
    search?: string;
  }): Promise<UserListResponse> => {
    return api.get('/users', { params });  // ✅ SỬA: bỏ /api/v1
  },

  // Get single user
  getUser: (id: number): Promise<User> => {
    return api.get(`/users/${id}`);  // ✅ SỬA
  },

  // Update user role (admin only)
  updateUserRole: (id: number, role: string): Promise<User> => {
    return api.put(`/users/${id}/role`, null, { params: { role } });  // ✅ SỬA
  },

  // Toggle user active status (admin only)
  toggleUserActive: (id: number): Promise<{ message: string }> => {
    return api.post(`/users/${id}/toggle-active`);  // ✅ SỬA
  },

  // Get pending teachers (admin only)
  getPendingTeachers: (): Promise<PendingTeachersResponse> => {
    return api.get('/admin/pending-teachers');  // ✅ SỬA
  },

  // Get user statistics (teacher/admin)
  getUserStats: (id: number): Promise<UserStatsResponse> => {
    return api.get(`/users/${id}/stats`);  // ✅ SỬA
  },

  // Get current user profile
  getMe: (): Promise<User> => {
    return api.get('/auth/me');  // ✅ Dùng auth API
  },

  // Update user profile (sử dụng endpoint /users/me)
  updateProfile: (data: { 
    full_name?: string; 
    phone?: string; 
    student_id?: string; 
    class_name?: string;
    avatar_url?: string;
  }): Promise<User> => {
    // Backend cần có endpoint PUT /users/me
    return api.put('/users/me', data);  // ✅ SỬA: dùng /users/me
  },

  // Approve teacher (admin only)
  approveTeacher: (userId: number): Promise<{ message: string; user_id: number; username: string }> => {
    return api.post(`/admin/approve-teacher/${userId}`);  // ✅ SỬA
  },

  // Reject teacher (admin only)
  rejectTeacher: (userId: number): Promise<{ message: string }> => {
    return api.delete(`/admin/reject-teacher/${userId}`);  // ✅ SỬA
  },
};