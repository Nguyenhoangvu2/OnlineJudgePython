// frontend/src/api/stats.ts

import api from './client';

export interface DashboardStats {
  total_users: number;
  total_problems: number;
  total_submissions: number;
  accepted_submissions: number;
  active_users: number;
  acceptance_rate: number;
  problems_by_difficulty: Record<string, number>;
  flagged_submissions?: number;
  high_risk_submissions?: number;
  average_plagiarism_score?: number;
  plagiarism_rate?: number;
  students_count?: number;
  teachers_count?: number;
  admins_count?: number;
  top_plagiarism_students?: Array<{
    user_id: number;
    username: string;
    flagged_count: number;
  }>;
}

export interface UserStats {
  username: string;
  full_name?: string;
  total_submissions: number;
  accepted_submissions: number;
  solved_problems: number;
  acceptance_rate: number;
  average_score?: number;
  plagiarism_flags?: number;
  average_plagiarism_score?: number;
  plagiarism_risk_level?: string;
  solved_by_difficulty?: {
    easy: number;
    medium: number;
    hard: number;
  };
}

export interface ProblemStats {
  title: string;
  difficulty: string;
  total_submissions: number;
  accepted_submissions: number;
  acceptance_rate: number;
  plagiarized_submissions?: number;
  plagiarism_rate?: number;
}

export interface DailyActivity {
  date: string;
  submissions: number;
  accepted: number;
}

export interface SubmissionStats {
  daily_stats: DailyActivity[];
  plagiarism_trend?: Array<{ date: string; plagiarized_count: number }>;
}

export interface TeacherDashboardStats {
  total_students: number;
  total_submissions: number;
  total_problems?: number;
  acceptance_rate: number;
  students_with_plagiarism: number;
  total_plagiarism_flags: number;
  plagiarism_rate: number;
  high_risk_students?: number;
  medium_risk_students?: number;
  low_risk_students?: number;
  no_risk_students?: number;
  top_plagiarism_problems: Array<{
    problem_id: number;
    title: string;
    plagiarism_count: number;
    total_submissions?: number;
  }>;
  weekly_plagiarism_trend: Array<{ date: string; count: number }>;
  risk_distribution: Record<string, number>;
}

export interface PlagiarismComparisonResponse {
  problem_id?: number;
  problem_title?: string;
  ast_method: {
    detections: number;
    unique_detections: number;
    average_similarity: number;
    precision: number;
    description: string;
  };
  text_method: {
    detections: number;
    unique_detections: number;
    average_similarity: number;
    precision: number;
    description: string;
  };
  both_methods_detected: number;
  total_comparisons: number;
  ast_better_count: number;
  text_better_count: number;
  conclusion: string;
  recommendation: string;
  sample_size: number;
}

export interface PlagiarismProblemReport {
  problem_id: number;
  problem_title: string;
  threshold: number;
  total_submissions: number;
  flagged_pairs: number;
  flagged_percentage: number;
  suspicious_pairs: Array<{
    submission_id_1: number;
    submission_id_2: number;
    user_id_1: number;
    user_id_2: number;
    username_1: string;
    username_2: string;
    similarity_score: number;
    risk_level: string;
    detected_at: string;
  }>;
  repeat_offenders: Array<{
    user_id: number;
    username: string;
    flag_count: number;
  }>;
}

// Statistics API calls
export const statsApi = {
  // Get dashboard statistics
  getDashboardStats: (): Promise<DashboardStats> => {
    return api.get('/stats/dashboard');  // ✅ SỬA: đúng endpoint
  },

  // Get teacher dashboard (teacher/admin)
  getTeacherDashboard: (): Promise<TeacherDashboardStats> => {
    return api.get('/stats/teacher/dashboard');  // ✅ SỬA
  },

  // Get user statistics
  getUserStats: (userId: number): Promise<UserStats> => {
    return api.get(`/stats/user/${userId}`);  // ✅ SỬA
  },

  // Get problem statistics
  getProblemStats: (problemId: number): Promise<ProblemStats> => {
    return api.get(`/stats/problem/${problemId}`);  // ✅ SỬA
  },

  // Get daily submission statistics
  getDailyStats: (days?: number, includePlagiarism: boolean = true): Promise<SubmissionStats> => {
    return api.get('/stats/submissions/daily', { 
      params: { days, include_plagiarism: includePlagiarism } 
    });  // ✅ SỬA
  },

  // Get plagiarism report for a problem (teacher only)
  getPlagiarismReport: (problemId: number, threshold?: number): Promise<PlagiarismProblemReport> => {
    return api.get(`/stats/plagiarism/problem/${problemId}`, { 
      params: { threshold: threshold || 0.7 } 
    });  // ✅ SỬA
  },

  // Compare plagiarism methods (AST vs Text-based) - PI 3.2
  comparePlagiarismMethods: (problemId?: number, sampleSize?: number): Promise<PlagiarismComparisonResponse> => {
    return api.get('/stats/plagiarism/comparison', {
      params: { problem_id: problemId, sample_size: sampleSize || 50 }
    });  // ✅ SỬA
  },
};