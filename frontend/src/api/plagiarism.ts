// frontend/src/api/plagiarism.ts

import api from './client';

// ================= ENUMS =================

export type PlagiarismLevel = 'none' | 'low' | 'medium' | 'high' | 'very_high';

// ================= REQUEST SCHEMAS =================

export interface PlagiarismCheckRequest {
  problem_id: number;
  submission_ids?: number[];
  threshold?: number;
}

export interface PlagiarismScanRequest {
  problem_id?: number;
  auto_scan?: boolean;
  threshold?: number;
}

export interface PlagiarismFilter {
  problem_id?: number;
  min_similarity?: number;
  max_similarity?: number;
  level?: PlagiarismLevel;
  is_reviewed?: boolean;
  from_date?: string;
  to_date?: string;
}

export interface ReviewReportRequest {
  is_reviewed: boolean;
  action_taken?: 'warning' | 'grade_zero' | 'meeting' | 'none';
  notes?: string;
}

// ================= RESPONSE SCHEMAS =================

export interface SubmissionInfo {
  id: number;
  username: string;
  full_name?: string;
  student_id?: string;
  class_name?: string;
  submitted_at: string;
  score: number;
  status?: string;
}

export interface MatchedNodeInfo {
  node_type: string;
  line_start: number;
  line_end: number;
  similarity: number;
  code_snippet_1?: string;
  code_snippet_2?: string;
}

export interface PlagiarismReport {
  id: number;
  problem_id: number;
  problem_title?: string;
  submission_id_1: number;
  submission_id_2: number;
  submission_1?: SubmissionInfo;
  submission_2?: SubmissionInfo;
  username_1?: string;
  username_2?: string;
  similarity_score: number;
  similarity_percentage: number;
  structure_similarity?: number;
  token_similarity?: number;
  text_similarity?: number;
  level: PlagiarismLevel;
  level_display?: string;
  level_color?: string;
  risk_level?: string;
  matched_nodes?: MatchedNodeInfo[];
  report_data?: Record<string, any>;
  is_reviewed: boolean;
  reviewer_id?: number;
  reviewer_notes?: string;
  action_taken?: string;
  detected_at: string;
  reviewed_at?: string;
}

export interface PlagiarismPairResponse {
  submission_1: SubmissionInfo;
  submission_2: SubmissionInfo;
  similarity: number;
  similarity_percentage: number;
  level: PlagiarismLevel;
  level_display?: string;
  level_color?: string;
}

export interface PlagiarismSummary {
  problem_id: number;
  problem_title: string;
  total_submissions: number;
  total_pairs_checked: number;
  high_risk_count: number;
  medium_risk_count: number;
  low_risk_count: number;
  very_high_count?: number;
  very_low_count?: number;
  total_flagged?: number;
  plagiarism_rate?: number;
  total_pairs?: number;
  reports: PlagiarismReport[];
}

export interface PlagiarismStats {
  total_problems_scanned: number;
  total_plagiarism_cases: number;
  total_submissions_checked: number;
  high_risk_cases: number;
  medium_risk_cases: number;
  low_risk_cases: number;
  average_similarity: number;
  max_similarity: number;
  top_plagiarized_problems: Array<{
    problem_id: number;
    title: string;
    plagiarism_count: number;
  }>;
  top_plagiarized_students: Array<{
    user_id: number;
    username: string;
    full_name: string;
    plagiarism_flags: number;
  }>;
  recent_reports: PlagiarismReport[];
}

// ================= PI 3.2: METHOD COMPARISON =================

export interface MethodComparisonDetail {
  detections: number;
  unique_detections: number;
  average_similarity: number;
  precision: number;
  recall: number;
  f1_score: number;
  description: string;
  advantages: string[];
  disadvantages: string[];
}

export interface PlagiarismComparisonResponse {
  problem_id?: number;
  problem_title?: string;
  ast_method: MethodComparisonDetail;
  text_method: MethodComparisonDetail;
  both_methods_detected: number;
  total_comparisons: number;
  ast_better_count: number;
  text_better_count: number;
  conclusion: string;
  recommendation: string;
  sample_size: number;
}

// ================= TEACHER DASHBOARD =================

export interface WeeklyTrend {
  week: string;
  plagiarism_count: number;
  average_similarity: number;
}

export interface TeacherPlagiarismDashboard {
  period_days: number;
  summary: {
    total_plagiarism_reports: number;
    high_risk_cases: number;
    medium_risk_cases: number;
    low_risk_cases: number;
  };
  top_problems: Array<{
    problem_id: number;
    title: string;
    plagiarism_count: number;
  }>;
  top_students: Array<{
    user_id: number;
    username: string;
    full_name: string;
    plagiarism_flags: number;
  }>;
  weekly_trend: WeeklyTrend[];
  recommendation: string;
  class_summary?: Record<string, any>;
  problem_ranking?: Array<Record<string, any>>;
  student_ranking?: Array<Record<string, any>>;
  risk_distribution?: Record<string, number>;
  recommendations?: string[];
}

// ================= COMPARE TWO SUBMISSIONS RESPONSE =================

export interface CompareSubmissionsResponse {
  submission_1: {
    id: number;
    username: string;
    status: string;
  };
  submission_2: {
    id: number;
    username: string;
    status: string;
  };
  similarity_scores: {
    ast_based: number;
    ast_percentage: number;
    text_based: number;
    text_percentage: number;
    overall_risk: string;
  };
  analysis: string;
}

// ================= RUN DETECTION RESPONSE =================

export interface RunDetectionResponse {
  message: string;
  problem_id: number;
  threshold: number;
  status: string;
  task_id?: string;
}

// ================= PLAGIARISM API CALLS =================

export const plagiarismApi = {
  /**
   * Get plagiarism reports for a problem
   * GET /plagiarism/reports/{problem_id}
   */
  getReports: (
    problemId: number,
    params?: {
      threshold?: number;
      min_score?: number;
      user_id?: number;
      page?: number;
      page_size?: number;
    }
  ): Promise<PlagiarismSummary> => {
    return api.get(`/plagiarism/reports/${problemId}`, { params });
  },

  /**
   * Get single plagiarism report detail
   * GET /plagiarism/reports/detail/{report_id}
   */
  getReportDetail: (reportId: number): Promise<PlagiarismReport> => {
    return api.get(`/plagiarism/reports/detail/${reportId}`);
  },

  /**
   * Run plagiarism detection (with body)
   * POST /plagiarism/detect
   */
  runDetection: (data: PlagiarismCheckRequest): Promise<RunDetectionResponse> => {
    return api.post('/plagiarism/detect', data);
  },

  /**
   * Run plagiarism detection for specific problem (path param)
   * POST /plagiarism/detect/{problem_id}
   */
  runDetectionForProblem: (
    problemId: number,
    threshold?: number
  ): Promise<RunDetectionResponse> => {
    return api.post(`/plagiarism/detect/${problemId}`, null, { params: { threshold } });
  },

  /**
   * Compare two submissions using both AST and text-based methods
   * POST /plagiarism/compare
   */
  compareSubmissions: (
    submissionId1: number,
    submissionId2: number
  ): Promise<CompareSubmissionsResponse> => {
    return api.post('/plagiarism/compare', null, {
      params: {
        submission_id_1: submissionId1,
        submission_id_2: submissionId2,
      },
    });
  },

  /**
   * Compare AST-based vs Text-based plagiarism detection (PI 3.2)
   * GET /plagiarism/compare/{problem_id}
   */
  compareMethods: (
    problemId: number,
    sampleSize?: number
  ): Promise<PlagiarismComparisonResponse> => {
    return api.get(`/plagiarism/compare/${problemId}`, {
      params: { sample_size: sampleSize },
    });
  },

  /**
   * Get plagiarism dashboard for teacher
   * GET /plagiarism/dashboard/overview
   */
  getDashboard: (days?: number): Promise<TeacherPlagiarismDashboard> => {
    return api.get('/plagiarism/dashboard/overview', { params: { days } });
  },

  /**
   * Get global plagiarism statistics (admin only)
   * GET /plagiarism/stats/global
   */
  getGlobalStats: (params?: {
    from_date?: string;
    to_date?: string;
  }): Promise<PlagiarismStats> => {
    return api.get('/plagiarism/stats/global', { params });
  },

  /**
   * Review a plagiarism report (teacher)
   * PUT /plagiarism/reports/{report_id}
   */
  reviewReport: (
    reportId: number,
    data: ReviewReportRequest
  ): Promise<{ success: boolean; message: string }> => {
    return api.put(`/plagiarism/reports/${reportId}`, data);
  },

  /**
   * Get all plagiarism reports (admin/teacher)
   * GET /plagiarism/reports
   */
  getAllReports: (params?: {
    page?: number;
    page_size?: number;
    problem_id?: number;
    level?: PlagiarismLevel;
    is_reviewed?: boolean;
  }): Promise<{
    items: PlagiarismReport[];
    total: number;
    page: number;
    page_size: number;
    total_pages: number;
  }> => {
    return api.get('/plagiarism/reports', { params });
  },

  /**
   * Delete a plagiarism report (admin only)
   * DELETE /plagiarism/reports/{report_id}
   */
  deleteReport: (reportId: number): Promise<{ success: boolean }> => {
    return api.delete(`/plagiarism/reports/${reportId}`);
  },

  /**
   * Get plagiarism statistics for a problem
   * GET /plagiarism/stats/problem/{problem_id}
   */
  getProblemPlagiarismStats: (problemId: number): Promise<{
    problem_id: number;
    problem_title: string;
    total_reports: number;
    high_risk_count: number;
    medium_risk_count: number;
    low_risk_count: number;
    average_similarity: number;
    top_offenders: Array<{ user_id: number; username: string; count: number }>;
  }> => {
    return api.get(`/plagiarism/stats/problem/${problemId}`);
  },

  /**
   * Get plagiarism trend over time
   * GET /plagiarism/trend
   */
  getPlagiarismTrend: (params?: {
    days?: number;
    problem_id?: number;
  }): Promise<{
    trend: Array<{ date: string; count: number; avg_similarity: number }>;
    summary: { total: number; average: number; peak_date: string };
  }> => {
    return api.get('/plagiarism/trend', { params });
  },
};

// ================= EXPORT ALL TYPES =================

export type {
  PlagiarismLevel as PlagiarismLevelEnum,
  PlagiarismCheckRequest as PlagiarismCheckRequestType,
  PlagiarismScanRequest as PlagiarismScanRequestType,
  PlagiarismFilter as PlagiarismFilterType,
  ReviewReportRequest as ReviewReportRequestType,
  SubmissionInfo as SubmissionInfoType,
  MatchedNodeInfo as MatchedNodeInfoType,
  PlagiarismReport as PlagiarismReportType,
  PlagiarismPairResponse as PlagiarismPairResponseType,
  PlagiarismSummary as PlagiarismSummaryType,
  PlagiarismStats as PlagiarismStatsType,
  MethodComparisonDetail as MethodComparisonDetailType,
  PlagiarismComparisonResponse as PlagiarismComparisonResponseType,
  WeeklyTrend as WeeklyTrendType,
  TeacherPlagiarismDashboard as TeacherPlagiarismDashboardType,
  CompareSubmissionsResponse as CompareSubmissionsResponseType,
  RunDetectionResponse as RunDetectionResponseType,
};

// ================= HELPER FUNCTIONS =================

export const PlagiarismHelpers = {
  /**
   * Get risk level from similarity score
   */
  getRiskLevel: (score: number): PlagiarismLevel => {
    if (score >= 0.85) return 'very_high';
    if (score >= 0.7) return 'high';
    if (score >= 0.5) return 'medium';
    if (score >= 0.3) return 'low';
    return 'none';
  },

  /**
   * Get color for UI based on level
   */
  getLevelColor: (level: PlagiarismLevel): string => {
    const colors: Record<PlagiarismLevel, string> = {
      none: 'success',
      low: 'info',
      medium: 'warning',
      high: 'danger',
      very_high: 'dark',
    };
    return colors[level];
  },

  /**
   * Get display name in Vietnamese
   */
  getLevelDisplayName: (level: PlagiarismLevel): string => {
    const names: Record<PlagiarismLevel, string> = {
      none: 'Không có đạo văn',
      low: 'Đạo văn mức độ thấp',
      medium: 'Đạo văn trung bình',
      high: 'Đạo văn cao',
      very_high: 'Đạo văn rất cao',
    };
    return names[level];
  },
};

console.log('✅ Plagiarism API module loaded successfully');