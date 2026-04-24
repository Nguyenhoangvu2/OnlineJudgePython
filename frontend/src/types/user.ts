// frontend/src/types/user.ts

import { UserRole } from './common';  // ✅ Import từ common

// ✅ ĐẢM BẢO EXPORT
export type { UserRole };

export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string | null;
  role: UserRole;
  is_active: boolean;
  is_verified: boolean;
  student_id?: string;
  class_name?: string;
  major?: string;
  enrollment_year?: number;
  phone?: string;
  avatar_url?: string;
  created_at: string;
  updated_at?: string;
  last_login?: string;
  login_count?: number;
  last_login_ip?: string;
  created_ip?: string;
}

export interface UserCreate {
  username: string;
  email: string;
  password: string;
  full_name?: string;
  student_id?: string;
  class_name?: string;
  phone?: string;
  role?: 'student' | 'teacher';
}

export interface UserUpdate {
  full_name?: string;
  phone?: string;
  student_id?: string;
  class_name?: string;
  avatar_url?: string;
  role?: 'student' | 'teacher' | 'admin';  // ✅ THÊM role vào UserUpdate

}

export interface UserStatistics {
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

export interface UserFilters {
  page?: number;
  page_size?: number;
  role?: UserRole;
  search?: string;
  is_active?: boolean;
  is_verified?: boolean;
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

export interface UserRoleUpdate {
  role: UserRole;
}

export interface UserStatusUpdate {
  is_active: boolean;
  reason?: string;
}

export interface ChangePasswordRequest {
  old_password: string;
  new_password: string;
  confirm_password: string;
}