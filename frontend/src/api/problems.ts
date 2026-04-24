// frontend/src/api/problems.ts

import api from './client';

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
  difficulty: 'easy' | 'medium' | 'hard';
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
  difficulty?: 'easy' | 'medium' | 'hard';
  tags?: string;
  default_score?: number;
  is_public?: boolean;
}

export interface SampleTestCaseResponse {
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
  difficulty: string;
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
  sample_testcases?: SampleTestCaseResponse[];
  plagiarism_rate?: number;
}

export interface ProblemListResponse {
  items: ProblemResponse[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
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

export interface ProblemSubmissionListResponse {
  items: Array<{
    id: number;
    problem_id: number;
    problem_title: string;
    status: string;
    score: number;
    execution_time?: number;
    memory_used?: number;
    submitted_at: string;
    has_plagiarism?: boolean;
  }>;
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// ✅ THÊM: Response cho teacher xem all submissions
export interface AllSubmissionsResponse {
  items: Array<{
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
  }>;
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// ✅ THÊM: Response cho plagiarism reports
export interface ProblemPlagiarismResponse {
  problem_id: number;
  problem_title: string;
  total_reports: number;
  high_risk: number;
  medium_risk: number;
  low_risk: number;
  reports: Array<{
    id: number;
    submission_id_1: number;
    submission_id_2: number;
    username_1: string;
    username_2: string;
    similarity_score: number;
    similarity_percentage: number;
    level: string;
    detected_at: string;
    is_reviewed: boolean;
  }>;
}

// ✅ THÊM: Response cho test cases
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

// Problems API calls
export const problemsApi = {
  // Get list of problems (public)
  getProblems: (params?: {
    page?: number;
    page_size?: number;
    difficulty?: string;
    search?: string;
  }): Promise<ProblemListResponse> => {
    return api.get('/problems/', { params });
  },

  // Get single problem
  getProblem: (id: number): Promise<ProblemResponse> => {
    return api.get(`/problems/${id}`);
  },

  // Create problem (teacher/admin)
  createProblem: (data: ProblemCreate): Promise<ProblemResponse> => {
    return api.post('/problems', data);
  },

  // Update problem (teacher/admin)
  updateProblem: (id: number, data: ProblemUpdate): Promise<ProblemResponse> => {
    return api.put(`/problems/${id}`, data);
  },

  // Delete problem (teacher/admin)
  deleteProblem: (id: number): Promise<void> => {
    return api.delete(`/problems/${id}`);
  },

  // Get problem statistics
  getProblemStats: (id: number): Promise<ProblemStatistics> => {
    return api.get(`/problems/${id}/stats`);
  },

  // Get problem submissions (for current user)
  getProblemSubmissions: (id: number, params?: {
    page?: number;
    page_size?: number;
    status?: string;
  }): Promise<ProblemSubmissionListResponse> => {
    return api.get(`/problems/${id}/submissions`, { params });
  },

  // ✅ THÊM: Get all submissions for a problem (teacher only)
  getAllSubmissions: (id: number, params?: {
    page?: number;
    page_size?: number;
    user_id?: number;
    status?: string;
  }): Promise<AllSubmissionsResponse> => {
    return api.get(`/problems/${id}/submissions/all`, { params });
  },

  // Get my problems (teacher's own problems)
  getMyProblems: (params?: {
    page?: number;
    page_size?: number;
  }): Promise<ProblemListResponse> => {
    return api.get('/problems/my/problems', { params });
  },

  // ✅ THÊM: Rejudge all submissions for a problem (teacher only)
  rejudgeProblem: (id: number): Promise<{
    message: string;
    problem_id: number;
    submission_count: number;
  }> => {
    return api.post(`/problems/${id}/rejudge`);
  },

  // ✅ THÊM: Get plagiarism reports for a problem (teacher only)
  getPlagiarismReports: (id: number, params?: {
    min_score?: number;
    page?: number;
    page_size?: number;
  }): Promise<ProblemPlagiarismResponse> => {
    return api.get(`/problems/${id}/plagiarism`, { params });
  },

  // ✅ THÊM: Trigger plagiarism scan for a problem (teacher only)
  triggerPlagiarismScan: (id: number, threshold?: number): Promise<{
    message: string;
    problem_id: number;
    threshold: number;
    task_id: string;
    status: string;
  }> => {
    return api.post(`/problems/${id}/plagiarism/scan`, null, { 
      params: { threshold } 
    });
  },

  // ✅ THÊM: Get test cases for a problem
  getTestCases: (id: number, includeHidden?: boolean): Promise<TestCaseResponse[]> => {
    return api.get(`/problems/${id}/testcases`, { 
      params: { include_hidden: includeHidden } 
    });
  },
};