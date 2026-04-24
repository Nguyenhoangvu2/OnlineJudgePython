// frontend/src/store/plagiarismStore.ts

import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import { plagiarismApi } from '../api/plagiarism';
import type {
  PlagiarismSummary,
  PlagiarismReport,
  PlagiarismComparisonResponse,
  TeacherPlagiarismDashboard,
  PlagiarismStats,
  CompareSubmissionsResponse,
  RunDetectionResponse,
  ReviewReportRequest,
  PlagiarismLevel,
} from '../api/plagiarism';

// ================= STATE INTERFACE =================

export interface PlagiarismState {
  // State
  reports: PlagiarismReport[];
  currentReport: PlagiarismReport | null;
  summary: PlagiarismSummary | null;
  comparison: PlagiarismComparisonResponse | null;
  dashboard: TeacherPlagiarismDashboard | null;
  globalStats: PlagiarismStats | null;
  trendData: {
    trend: Array<{ date: string; count: number; avg_similarity: number }>;
    summary: { total: number; average: number; peak_date: string };
  } | null;
  isLoading: boolean;
  error: string | null;

  // Pagination
  pagination: {
    page: number;
    page_size: number;
    total: number;
    total_pages: number;
  };

  // Filters
  filters: {
    threshold?: number;
    min_score?: number;
    user_id?: number;
    level?: PlagiarismLevel;
    is_reviewed?: boolean;
    from_date?: string;
    to_date?: string;
  };

  // Actions
  fetchReports: (problemId: number, params?: {
    threshold?: number;
    min_score?: number;
    user_id?: number;
    page?: number;
    page_size?: number;
  }) => Promise<void>;
  
  fetchReportDetail: (reportId: number) => Promise<PlagiarismReport | null>;
  
  runDetection: (problemId: number, submissionIds?: number[], threshold?: number) => Promise<RunDetectionResponse | null>;
  
  compareSubmissions: (submissionId1: number, submissionId2: number) => Promise<CompareSubmissionsResponse | null>;
  
  compareMethods: (problemId: number, sampleSize?: number) => Promise<PlagiarismComparisonResponse | null>;
  
  fetchDashboard: (days?: number) => Promise<void>;
  
  fetchGlobalStats: (params?: { from_date?: string; to_date?: string }) => Promise<void>;
  
  fetchTrend: (params?: { days?: number; problem_id?: number }) => Promise<void>;
  
  reviewReport: (reportId: number, data: ReviewReportRequest) => Promise<{ success: boolean; message: string } | null>;
  
  deleteReport: (reportId: number) => Promise<boolean>;
  
  getProblemPlagiarismStats: (problemId: number) => Promise<{
    problem_id: number;
    problem_title: string;
    total_reports: number;
    high_risk_count: number;
    medium_risk_count: number;
    low_risk_count: number;
    average_similarity: number;
    top_offenders: Array<{ user_id: number; username: string; count: number }>;
  } | null>;
  
  setFilters: (filters: Partial<PlagiarismState['filters']>) => void;
  clearFilters: () => void;
  clearError: () => void;
  reset: () => void;
}

// ================= INITIAL STATE =================

const initialFilters = {
  threshold: undefined,
  min_score: undefined,
  user_id: undefined,
  level: undefined,
  is_reviewed: undefined,
  from_date: undefined,
  to_date: undefined,
};

const initialPagination = {
  page: 1,
  page_size: 50,
  total: 0,
  total_pages: 0,
};

const initialState = {
  reports: [],
  currentReport: null,
  summary: null,
  comparison: null,
  dashboard: null,
  globalStats: null,
  trendData: null,
  isLoading: false,
  error: null,
  pagination: initialPagination,
  filters: initialFilters,
};

// ================= STORE =================

export const usePlagiarismStore = create<PlagiarismState>()(
  devtools(
    (set, get) => ({
      ...initialState,

      // ================= FETCH REPORTS =================
      
      fetchReports: async (problemId, params) => {
        set({ isLoading: true, error: null });
        try {
          const summary = await plagiarismApi.getReports(problemId, params);
          set({
            reports: summary.reports,
            summary: summary,
            pagination: {
              page: params?.page || 1,
              page_size: params?.page_size || 50,
              total: summary.total_pairs || summary.reports.length,
              total_pages: Math.ceil((summary.total_pairs || summary.reports.length) / (params?.page_size || 50)),
            },
            isLoading: false,
          });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy báo cáo đạo văn',
          });
        }
      },

      // ================= FETCH REPORT DETAIL =================
      
      fetchReportDetail: async (reportId) => {
        set({ isLoading: true, error: null });
        try {
          const report = await plagiarismApi.getReportDetail(reportId);
          set({ currentReport: report, isLoading: false });
          return report;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy chi tiết báo cáo',
          });
          return null;
        }
      },

      // ================= RUN DETECTION =================
      
      runDetection: async (problemId, submissionIds, threshold) => {
        set({ isLoading: true, error: null });
        try {
          const result = await plagiarismApi.runDetection({
            problem_id: problemId,
            submission_ids: submissionIds,
            threshold: threshold || 0.7,
          });
          set({ isLoading: false });
          return result;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể chạy phát hiện đạo văn',
          });
          return null;
        }
      },

      // ================= COMPARE SUBMISSIONS =================
      
      compareSubmissions: async (submissionId1, submissionId2) => {
        set({ isLoading: true, error: null });
        try {
          const result = await plagiarismApi.compareSubmissions(submissionId1, submissionId2);
          set({ isLoading: false });
          return result;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể so sánh bài nộp',
          });
          return null;
        }
      },

      // ================= COMPARE METHODS (PI 3.2) =================
      
      compareMethods: async (problemId, sampleSize) => {
        set({ isLoading: true, error: null });
        try {
          const comparison = await plagiarismApi.compareMethods(problemId, sampleSize);
          set({ comparison, isLoading: false });
          return comparison;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể so sánh phương pháp',
          });
          return null;
        }
      },

      // ================= FETCH DASHBOARD =================
      
      fetchDashboard: async (days) => {
        set({ isLoading: true, error: null });
        try {
          const dashboard = await plagiarismApi.getDashboard(days);
          set({ dashboard, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy dữ liệu dashboard',
          });
        }
      },

      // ================= FETCH GLOBAL STATS =================
      
      fetchGlobalStats: async (params) => {
        set({ isLoading: true, error: null });
        try {
          const stats = await plagiarismApi.getGlobalStats(params);
          set({ globalStats: stats, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy thống kê toàn cục',
          });
        }
      },

      // ================= FETCH TREND =================
      
      fetchTrend: async (params) => {
        set({ isLoading: true, error: null });
        try {
          const trendData = await plagiarismApi.getPlagiarismTrend(params);
          set({ trendData, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy dữ liệu xu hướng',
          });
        }
      },

      // ================= REVIEW REPORT =================
      
      reviewReport: async (reportId, data) => {
        set({ isLoading: true, error: null });
        try {
          const result = await plagiarismApi.reviewReport(reportId, data);
          
          // Update local state
          set((state) => ({
            reports: state.reports.map((report) =>
              report.id === reportId
                ? {
                    ...report,
                    is_reviewed: data.is_reviewed,
                    reviewer_notes: data.notes,
                    action_taken: data.action_taken,
                    reviewed_at: new Date().toISOString(),
                  }
                : report
            ),
            currentReport: state.currentReport?.id === reportId
              ? {
                  ...state.currentReport,
                  is_reviewed: data.is_reviewed,
                  reviewer_notes: data.notes,
                  action_taken: data.action_taken,
                  reviewed_at: new Date().toISOString(),
                }
              : state.currentReport,
            summary: state.summary
              ? {
                  ...state.summary,
                  reports: state.summary.reports.map((report) =>
                    report.id === reportId
                      ? {
                          ...report,
                          is_reviewed: data.is_reviewed,
                          reviewer_notes: data.notes,
                          action_taken: data.action_taken,
                          reviewed_at: new Date().toISOString(),
                        }
                      : report
                  ),
                }
              : null,
            isLoading: false,
          }));
          
          return result;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể cập nhật review',
          });
          return null;
        }
      },

      // ================= DELETE REPORT =================
      
      deleteReport: async (reportId) => {
        set({ isLoading: true, error: null });
        try {
          await plagiarismApi.deleteReport(reportId);
          
          // Remove from local state
          set((state) => ({
            reports: state.reports.filter((report) => report.id !== reportId),
            summary: state.summary
              ? {
                  ...state.summary,
                  reports: state.summary.reports.filter((report) => report.id !== reportId),
                }
              : null,
            isLoading: false,
          }));
          
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể xóa báo cáo',
          });
          return false;
        }
      },

      // ================= GET PROBLEM STATS =================
      
      getProblemPlagiarismStats: async (problemId) => {
        set({ isLoading: true, error: null });
        try {
          const stats = await plagiarismApi.getProblemPlagiarismStats(problemId);
          set({ isLoading: false });
          return stats;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy thống kê bài tập',
          });
          return null;
        }
      },

      // ================= FILTERS =================
      
      setFilters: (filters) => {
        set((state) => ({
          filters: { ...state.filters, ...filters },
          pagination: { ...state.pagination, page: 1 }, // Reset page when filters change
        }));
      },

      clearFilters: () => {
        set({ filters: initialFilters, pagination: { ...initialPagination, page: 1 } });
      },

      // ================= UTILITIES =================
      
      clearError: () => {
        set({ error: null });
      },

      reset: () => {
        set(initialState);
      },
    }),
    { name: 'PlagiarismStore' }
  )
);

// ================= SELECTOR HOOKS (tùy chọn) =================

/**
 * Selector hooks để tối ưu re-render
 */
export const usePlagiarismReports = () => usePlagiarismStore((state) => state.reports);
export const usePlagiarismSummary = () => usePlagiarismStore((state) => state.summary);
export const usePlagiarismComparison = () => usePlagiarismStore((state) => state.comparison);
export const usePlagiarismDashboard = () => usePlagiarismStore((state) => state.dashboard);
export const usePlagiarismLoading = () => usePlagiarismStore((state) => state.isLoading);
export const usePlagiarismError = () => usePlagiarismStore((state) => state.error);
export const usePlagiarismPagination = () => usePlagiarismStore((state) => state.pagination);
export const usePlagiarismFilters = () => usePlagiarismStore((state) => state.filters);

// ================= EXPORT =================

export type { PlagiarismState as PlagiarismStoreState };

console.log('✅ Plagiarism Store loaded successfully');