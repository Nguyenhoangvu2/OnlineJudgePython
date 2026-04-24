// frontend/src/api/submissions.ts

import api from './client';

export interface SubmissionCreate {
  problem_id: number;
  code: string;
  language?: string;
}

export interface TestResult {
  testcase_id: number;
  status: string;
  passed: boolean;
  execution_time?: number;
  memory_used?: number;
  actual_output?: string;
  expected_output?: string;
  error_message?: string;
}

export interface SubmissionResponse {
  id: number;
  user_id: number;
  username?: string;
  problem_id: number;
  problem_title?: string;
  code: string;
  language: string;
  status: 'pending' | 'judging' | 'accepted' | 'wrong_answer' | 'time_limit_exceeded' | 'memory_limit_exceeded' | 'runtime_error' | 'compilation_error' | 'internal_error';
  score: number;
  execution_time?: number;
  memory_used?: number;
  passed_testcases: number;
  total_testcases: number;
  error_message?: string;
  plagiarism_score?: number;
  plagiarism_risk?: string;
  submitted_at: string;
  judged_at?: string;
  test_results?: TestResult[];
}

export interface SubmissionListResponse {
  items: SubmissionResponse[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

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

// Submissions API calls
export const submissionsApi = {
  // Create submission
  createSubmission: (data: SubmissionCreate): Promise<SubmissionResponse> => {
    return api.post('/submissions', data);
  },

  // Get submissions (with filters)
  getSubmissions: (params?: {
    page?: number;
    page_size?: number;
    problem_id?: number;
    status?: string;
    user_id?: number;
  }): Promise<SubmissionListResponse> => {
    return api.get('/submissions', { params });
  },

  // Get single submission (CHỈ GIỮ LẠI 1 HÀM)
  getSubmission: (id: number): Promise<SubmissionResponse> => {
    return api.get(`/submissions/${id}`);
  },

  // Rejudge submission (teacher/admin)
  rejudgeSubmission: (id: number): Promise<RejudgeResponse> => {
    return api.post(`/submissions/${id}/rejudge`);
  },

  // Get user submission statistics (⚠️ BACKEND CHƯA CÓ ENDPOINT NÀY)
  // TẠM THỜI COMMENT HOẶC XÓA
  // getUserStats: (userId: number): Promise<UserSubmissionStats> => {
  //   return api.get(`/submissions/stats/user/${userId}`);
  // },

  // Get problem submission statistics (sử dụng stats API)
  getProblemStats: (problemId: number): Promise<UserSubmissionStats> => {
    return api.get(`/stats/problem/${problemId}`);
  },
};