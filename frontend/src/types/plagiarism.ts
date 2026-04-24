// frontend/src/types/plagiarism.ts

import { PlagiarismLevel } from './common';

// ================= SUBMISSION INFO =================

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

// ================= MATCHED NODE INFO =================

export interface MatchedNodeInfo {
  node_type: string;
  line_start: number;
  line_end: number;
  similarity: number;
  code_snippet_1?: string;
  code_snippet_2?: string;
}

// ================= REQUEST TYPES =================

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

// ================= RESPONSE TYPES =================

export interface PlagiarismReport {
  id: number;
  problem_id: number;
  problem_title?: string;
  submission_id_1: number;
  submission_id_2: number;
  submission_1?: SubmissionInfo;
  submission_2?: SubmissionInfo;
  user_id_1: number;
  user_id_2: number;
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
  total_pairs?: number;
  high_risk_count: number;
  medium_risk_count: number;
  low_risk_count: number;
  very_high_count?: number;
  very_low_count?: number;
  plagiarism_rate?: number;
  reports: PlagiarismReport[];
  pagination?: {
    page: number;
    page_size: number;
    total: number;
    total_pages: number;
  };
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
    full_name?: string;
    flag_count: number;
    plagiarism_flags?: number;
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

export interface MethodComparison {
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
  // Optional fields for extended dashboard
  class_summary?: Record<string, any>;
  problem_ranking?: Array<Record<string, any>>;
  student_ranking?: Array<Record<string, any>>;
  risk_distribution?: Record<string, number>;
  recommendations?: string[];
}

// ================= COMPARE SUBMISSIONS RESPONSE =================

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

// ================= TREND RESPONSE =================

export interface TrendResponse {
  trend: Array<{
    date: string;
    count: number;
    avg_similarity: number;
  }>;
  summary: {
    total: number;
    average: number;
    peak_date: string;
  };
}

// ================= EXPORT ALL =================

export type {
  PlagiarismLevel,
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
  MethodComparison as MethodComparisonType,
  WeeklyTrend as WeeklyTrendType,
  TeacherPlagiarismDashboard as TeacherPlagiarismDashboardType,
  CompareSubmissionsResponse as CompareSubmissionsResponseType,
  RunDetectionResponse as RunDetectionResponseType,
  TrendResponse as TrendResponseType,
};