// frontend/src/store/problemStore.ts

import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import { problemsApi } from '../api/problems';
import type { 
  ProblemResponse, 
  ProblemCreate, 
  ProblemUpdate, 
  ProblemStatistics, 
  ProblemSubmissionListResponse,
  AllSubmissionsResponse,
  ProblemPlagiarismResponse,
  TestCaseResponse
} from '../api/problems';

export interface ProblemState {
  // State
  problems: ProblemResponse[];
  currentProblem: ProblemResponse | null;
  problemStats: ProblemStatistics | null;
  problemSubmissions: ProblemSubmissionListResponse | null;
  allSubmissions: AllSubmissionsResponse | null;  // ✅ THÊM
  plagiarismReports: ProblemPlagiarismResponse | null;  // ✅ THÊM
  testCases: TestCaseResponse[];  // ✅ THÊM
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
  isLoading: boolean;
  error: string | null;

  // Actions
  fetchProblems: (params?: { page?: number; page_size?: number; difficulty?: string; search?: string }) => Promise<void>;
  fetchProblemById: (id: number) => Promise<ProblemResponse | null>;
  fetchProblemStats: (id: number) => Promise<ProblemStatistics | null>;
  fetchProblemSubmissions: (id: number, params?: { page?: number; page_size?: number; status?: string }) => Promise<void>;
  fetchAllSubmissions: (id: number, params?: { page?: number; page_size?: number; user_id?: number; status?: string }) => Promise<void>;  // ✅ THÊM
  createProblem: (data: ProblemCreate) => Promise<ProblemResponse | null>;
  updateProblem: (id: number, data: ProblemUpdate) => Promise<ProblemResponse | null>;
  deleteProblem: (id: number) => Promise<boolean>;
  fetchMyProblems: (params?: { page?: number; page_size?: number }) => Promise<void>;
  rejudgeProblem: (id: number) => Promise<boolean>;  // ✅ THÊM
  fetchPlagiarismReports: (id: number, params?: { min_score?: number; page?: number; page_size?: number }) => Promise<void>;  // ✅ THÊM
  triggerPlagiarismScan: (id: number, threshold?: number) => Promise<boolean>;  // ✅ THÊM
  fetchTestCases: (id: number, includeHidden?: boolean) => Promise<void>;  // ✅ THÊM
  setPage: (page: number) => void;
  clearError: () => void;
  reset: () => void;
}

const initialState = {
  problems: [],
  currentProblem: null,
  problemStats: null,
  problemSubmissions: null,
  allSubmissions: null,  // ✅ THÊM
  plagiarismReports: null,  // ✅ THÊM
  testCases: [],  // ✅ THÊM
  total: 0,
  page: 1,
  pageSize: 20,
  totalPages: 0,
  isLoading: false,
  error: null,
};

export const useProblemStore = create<ProblemState>()(
  devtools(
    (set, get) => ({
      ...initialState,

      fetchProblems: async (params) => {
        set({ isLoading: true, error: null });
        try {
          const response = await problemsApi.getProblems(params);
          set({
            problems: response.items,
            total: response.total,
            page: response.page,
            pageSize: response.page_size,
            totalPages: response.total_pages,
            isLoading: false,
          });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy danh sách bài tập',
          });
        }
      },

      fetchProblemById: async (id) => {
        set({ isLoading: true, error: null, currentProblem: null });
        try {
          const problem = await problemsApi.getProblem(id);
          set({ currentProblem: problem, isLoading: false });
          return problem;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không tìm thấy bài tập',
          });
          return null;
        }
      },

      fetchProblemStats: async (id) => {
        set({ isLoading: true, error: null });
        try {
          const stats = await problemsApi.getProblemStats(id);
          set({ problemStats: stats, isLoading: false });
          return stats;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy thống kê bài tập',
          });
          return null;
        }
      },

      fetchProblemSubmissions: async (id, params) => {
        set({ isLoading: true, error: null });
        try {
          const response = await problemsApi.getProblemSubmissions(id, params);
          set({ problemSubmissions: response, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy danh sách bài nộp',
          });
        }
      },

      // ✅ THÊM: Lấy tất cả bài nộp (teacher)
      fetchAllSubmissions: async (id, params) => {
        set({ isLoading: true, error: null });
        try {
          const response = await problemsApi.getAllSubmissions(id, params);
          set({ allSubmissions: response, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy danh sách bài nộp',
          });
        }
      },

      createProblem: async (data) => {
        set({ isLoading: true, error: null });
        try {
          const problem = await problemsApi.createProblem(data);
          set({ isLoading: false });
          return problem;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể tạo bài tập',
          });
          return null;
        }
      },

      updateProblem: async (id, data) => {
        set({ isLoading: true, error: null });
        try {
          const problem = await problemsApi.updateProblem(id, data);
          set({ isLoading: false });
          return problem;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể cập nhật bài tập',
          });
          return null;
        }
      },

      deleteProblem: async (id) => {
        set({ isLoading: true, error: null });
        try {
          await problemsApi.deleteProblem(id);
          set({ isLoading: false });
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể xóa bài tập',
          });
          return false;
        }
      },

      fetchMyProblems: async (params) => {
        set({ isLoading: true, error: null });
        try {
          const response = await problemsApi.getMyProblems(params);
          set({
            problems: response.items,
            total: response.total,
            page: response.page,
            pageSize: response.page_size,
            totalPages: response.total_pages,
            isLoading: false,
          });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy danh sách bài tập của bạn',
          });
        }
      },

      // ✅ THÊM: Chấm lại tất cả bài nộp
      rejudgeProblem: async (id) => {
        set({ isLoading: true, error: null });
        try {
          await problemsApi.rejudgeProblem(id);
          set({ isLoading: false });
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể chấm lại bài tập',
          });
          return false;
        }
      },

      // ✅ THÊM: Lấy báo cáo đạo văn
      fetchPlagiarismReports: async (id, params) => {
        set({ isLoading: true, error: null });
        try {
          const response = await problemsApi.getPlagiarismReports(id, params);
          set({ plagiarismReports: response, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy báo cáo đạo văn',
          });
        }
      },

      // ✅ THÊM: Kích hoạt quét đạo văn
      triggerPlagiarismScan: async (id, threshold) => {
        set({ isLoading: true, error: null });
        try {
          await problemsApi.triggerPlagiarismScan(id, threshold);
          set({ isLoading: false });
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể kích hoạt quét đạo văn',
          });
          return false;
        }
      },

      // ✅ THÊM: Lấy test cases
      fetchTestCases: async (id, includeHidden) => {
        set({ isLoading: true, error: null });
        try {
          const response = await problemsApi.getTestCases(id, includeHidden);
          set({ testCases: response, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy test cases',
          });
        }
      },

      setPage: (page) => {
        set({ page });
      },

      clearError: () => {
        set({ error: null });
      },

      reset: () => {
        set(initialState);
      },
    }),
    { name: 'ProblemStore' }
  )
);

// ✅ THÊM: Selector hooks
export const useAllSubmissions = () => useProblemStore((state) => state.allSubmissions);
export const usePlagiarismReports = () => useProblemStore((state) => state.plagiarismReports);
export const useTestCases = () => useProblemStore((state) => state.testCases);