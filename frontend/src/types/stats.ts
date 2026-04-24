// frontend/src/types/stats.ts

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
  plagiarized?: number;
}

export interface SubmissionStats {
  daily_stats: DailyActivity[];
  plagiarism_trend?: Array<{ date: string; plagiarized_count: number }>;
}

export interface ActivityStats {
  date: string;
  active_users: number;
  new_users: number;
  submissions: number;
  accepted_submissions: number;
  plagiarism_flags: number;
}

export interface SystemStats {
  total_users: number;
  total_problems: number;
  total_submissions: number;
  total_plagiarism_reports: number;
  storage_used_mb: number;
  api_requests_today: number;
  average_response_time_ms: number;
  celery_workers?: number;  // ✅ PHẢI CÓ DÒNG NÀY
}