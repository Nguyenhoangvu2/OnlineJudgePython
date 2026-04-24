// frontend/src/types/problem.ts

import { Difficulty, PaginatedResponse } from './common';

export interface TestCase {
  input_data: string;
  expected_output: string;
  is_sample?: boolean;
  weight?: number;
  description?: string;
}

export interface ProblemCreate {
  title: string;
  description: string;
  input_description?: string;
  output_description?: string;
  sample_input?: string;
  sample_output?: string;
  explanation?: string;
  constraints?: string;
  time_limit?: number;
  memory_limit?: number;
  cpu_limit?: number;  // ✅ THÊM
  difficulty: Difficulty;
  tags?: string;
  default_score?: number;
  is_public?: boolean;
  testcases: TestCase[];
}

export interface ProblemUpdate {
  title?: string;
  description?: string;
  input_description?: string;
  output_description?: string;
  sample_input?: string;
  sample_output?: string;
  explanation?: string;
  constraints?: string;
  time_limit?: number;
  memory_limit?: number;
  cpu_limit?: number;  // ✅ THÊM
  difficulty?: Difficulty;
  tags?: string;
  default_score?: number;
  is_public?: boolean;
}

export interface ProblemFilters {
  page?: number;
  page_size?: number;
  difficulty?: Difficulty;
  search?: string;
  tag?: string;
  is_public?: boolean;
  min_acceptance_rate?: number;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

export interface SampleTestCase {
  input: string;
  output: string;
  description?: string;
}

export interface ProblemResponse {
  id: number;
  title: string;
  description: string;
  short_description?: string;
  input_description?: string;
  output_description?: string;
  sample_input?: string;
  sample_output?: string;
  explanation?: string;
  constraints?: string;
  time_limit: number;
  memory_limit: number;
  cpu_limit: number;  // ✅ THÊM
  difficulty: Difficulty;
  difficulty_display?: string;
  difficulty_icon?: string;
  tags?: string;
  tags_list?: string[];
  total_submissions: number;
  accepted_submissions: number;
  acceptance_rate: number;
  solved_count?: number;
  default_score?: number;
  is_public: boolean;
  is_featured?: boolean;
  created_by: number;
  creator_name?: string;
  created_at: string;
  updated_at?: string;
  sample_testcases?: SampleTestCase[];
  plagiarism_rate?: number;
}

export interface ProblemStatistics {
  problem_id: number;
  problem_title: string;
  total_submissions: number;
  accepted_submissions: number;
  acceptance_rate: number;
  testcase_count?: number;
  sample_testcase_count?: number;
  hidden_testcase_count?: number;
  status_breakdown: Record<string, number>;
  best_execution_time_ms?: number;
  best_memory_usage_kb?: number;
  plagiarism_count?: number;
  plagiarism_rate?: number;
}

export interface ProblemListResponse extends PaginatedResponse<ProblemResponse> {}

export interface ProblemSubmission {
  id: number;
  problem_id: number;
  problem_title: string;
  status: string;
  score: number;
  execution_time?: number;
  memory_used?: number;
  submitted_at: string;
  has_plagiarism?: boolean;
}

export interface ProblemSubmissionListResponse extends PaginatedResponse<ProblemSubmission> {}

// ✅ THÊM: All submissions response (teacher view)
export interface AllSubmissionItem {
  id: number;
  user_id: number;
  username: string;
  full_name?: string;
  status: string;
  score: number;
  execution_time?: number;
  memory_used?: number;
  submitted_at: string;
  has_plagiarism?: boolean;
}

export interface AllSubmissionsResponse extends PaginatedResponse<AllSubmissionItem> {}

// ✅ THÊM: Plagiarism report types
export type PlagiarismLevel = 'none' | 'low' | 'medium' | 'high' | 'very_high';

export interface ProblemPlagiarismReport {
  id: number;
  submission_id_1: number;
  submission_id_2: number;
  username_1: string;
  username_2: string;
  similarity_score: number;
  similarity_percentage: number;
  level: PlagiarismLevel;
  detected_at: string;
  is_reviewed: boolean;
}

export interface ProblemPlagiarismResponse {
  problem_id: number;
  problem_title: string;
  total_reports: number;
  high_risk: number;
  medium_risk: number;
  low_risk: number;
  reports: ProblemPlagiarismReport[];
}

// ✅ THÊM: Test case response
export interface TestCaseResponse {
  id: number;
  input_data: string;
  expected_output: string;
  is_sample: boolean;
  is_hidden: boolean;
  weight: number;
  description?: string;
  sort_order: number;
}

// ✅ THÊM: Rejudge response
export interface RejudgeResponse {
  message: string;
  problem_id: number;
  submission_count: number;
}

// ✅ THÊM: Plagiarism scan response
export interface PlagiarismScanResponse {
  message: string;
  problem_id: number;
  threshold: number;
  task_id: string;
  status: string;
}