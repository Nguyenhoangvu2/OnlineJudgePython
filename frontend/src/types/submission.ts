// frontend/src/types/submission.ts

import { SubmissionStatus, PaginatedResponse } from './common';

export interface SubmissionCreate {
  problem_id: number;
  code: string;
  language?: string;
}

export interface TestResult {
  testcase_id: number;
  testcase_order?: number;
  status: SubmissionStatus;
  passed: boolean;
  actual_output?: string;
  expected_output?: string;
  execution_time?: number;
  memory_used?: number;
  error_message?: string;
  points_earned?: number;
}

export interface SubmissionResponse {
  id: number;
  user_id: number;
  username?: string;
  problem_id: number;
  problem_title?: string;
  code: string;
  language: string;
  code_length?: number;
  status: SubmissionStatus;
  score: number;
  execution_time?: number;
  memory_used?: number;
  error_message?: string;
  stderr?: string;
  compiler_output?: string;
  passed_testcases: number;
  total_testcases: number;
  plagiarism_score?: number;
  plagiarism_risk?: string;
  submitted_at: string;
  judged_at?: string;
  test_results?: TestResult[];
}

export interface SubmissionFilters {
  page?: number;
  page_size?: number;
  problem_id?: number;
  user_id?: number;
  status?: SubmissionStatus;
  min_score?: number;
  max_score?: number;
  from_date?: string;
  to_date?: string;
  plagiarism_flagged?: boolean;
}

export interface SubmissionListResponse extends PaginatedResponse<SubmissionResponse> {}

export interface UserSubmissionStats {
  total_submissions: number;
  accepted_submissions: number;
  solved_problems: number;
  acceptance_rate: number;
  status_breakdown: Record<string, number>;
  daily_submissions: Array<{ date: string; count: number }>;
  plagiarism_flags?: number;
  average_score?: number;
  solved_by_difficulty?: {
    easy: number;
    medium: number;
    hard: number;
  };
}

export interface RejudgeResponse {
  message: string;
  submission_id: number;
  task_id?: string;
}

export interface SubmissionQueueStatus {
  queue_length: number;
  pending_submissions: number;
  judging_submissions: number;
  workers_available: number;
  estimated_wait_time_seconds: number;
}