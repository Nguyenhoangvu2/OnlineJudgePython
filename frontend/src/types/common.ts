// frontend/src/types/common.ts

// Pagination
export interface PaginationParams {
  page: number;
  page_size: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// API Response
export interface ApiResponse<T = any> {
  success: boolean;
  message?: string;
  data?: T;
  error?: string;
  timestamp?: string;
}

// Error types
export interface ValidationError {
  field: string;
  message: string;
  code?: string;
}

export interface ApiError {
  detail: string;
  code?: string;
  errors?: ValidationError[];
}

// Filter types
export interface DateRange {
  from_date?: string;
  to_date?: string;
}

export interface SortParams {
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

// Status types
export type LoadingStatus = 'idle' | 'loading' | 'success' | 'error';

// Difficulty levels
export type Difficulty = 'easy' | 'medium' | 'hard';

// Submission status
export type SubmissionStatus = 
  | 'pending'
  | 'judging'
  | 'accepted'
  | 'wrong_answer'
  | 'time_limit_exceeded'
  | 'memory_limit_exceeded'
  | 'runtime_error'
  | 'compilation_error'
  | 'internal_error';

// User roles
export type UserRole = 'student' | 'teacher' | 'admin';

// Plagiarism levels
export type PlagiarismLevel = 'none' | 'low' | 'medium' | 'high' | 'very_high';