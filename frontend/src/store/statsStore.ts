// frontend/src/store/statsStore.ts

import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import { statsApi } from '../api/stats';
import type { DashboardStats, TeacherDashboardStats, UserStats, ProblemStats, SubmissionStats, PlagiarismComparisonResponse, PlagiarismProblemReport } from '../api/stats';

// ✅ ĐỔI interface thành export interface
export interface StatsState {
  // State
  dashboardStats: DashboardStats | null;
  teacherDashboard: TeacherDashboardStats | null;
  userStats: UserStats | null;
  problemStats: ProblemStats | null;
  submissionStats: SubmissionStats | null;
  plagiarismComparison: PlagiarismComparisonResponse | null;
  plagiarismReport: PlagiarismProblemReport | null;
  isLoading: boolean;
  error: string | null;

  // Actions
  fetchDashboardStats: () => Promise<void>;
  fetchTeacherDashboard: () => Promise<void>;
  fetchUserStats: (userId: number) => Promise<UserStats | null>;
  fetchProblemStats: (problemId: number) => Promise<ProblemStats | null>;
  fetchDailyStats: (days?: number, includePlagiarism?: boolean) => Promise<void>;
  fetchPlagiarismReport: (problemId: number, threshold?: number) => Promise<void>;
  comparePlagiarismMethods: (problemId?: number, sampleSize?: number) => Promise<PlagiarismComparisonResponse | null>;
  clearError: () => void;
  reset: () => void;
}

const initialState = {
  dashboardStats: null,
  teacherDashboard: null,
  userStats: null,
  problemStats: null,
  submissionStats: null,
  plagiarismComparison: null,
  plagiarismReport: null,
  isLoading: false,
  error: null,
};

export const useStatsStore = create<StatsState>()(
  devtools(
    (set, get) => ({
      ...initialState,

      // Lấy thống kê dashboard tổng quan
      fetchDashboardStats: async () => {
        set({ isLoading: true, error: null });
        try {
          const stats = await statsApi.getDashboardStats();
          set({ dashboardStats: stats, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy thống kê dashboard',
          });
        }
      },

      // Lấy thống kê dashboard giáo viên
      fetchTeacherDashboard: async () => {
        set({ isLoading: true, error: null });
        try {
          const dashboard = await statsApi.getTeacherDashboard();
          set({ teacherDashboard: dashboard, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy thống kê dashboard giáo viên',
          });
        }
      },

      // Lấy thống kê người dùng
      fetchUserStats: async (userId) => {
        set({ isLoading: true, error: null });
        try {
          const stats = await statsApi.getUserStats(userId);
          set({ userStats: stats, isLoading: false });
          return stats;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy thống kê người dùng',
          });
          return null;
        }
      },

      // Lấy thống kê bài tập
      fetchProblemStats: async (problemId) => {
        set({ isLoading: true, error: null });
        try {
          const stats = await statsApi.getProblemStats(problemId);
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

      // Lấy thống kê hàng ngày
      fetchDailyStats: async (days, includePlagiarism) => {
        set({ isLoading: true, error: null });
        try {
          const stats = await statsApi.getDailyStats(days, includePlagiarism);
          set({ submissionStats: stats, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy thống kê hàng ngày',
          });
        }
      },

      // Lấy báo cáo đạo văn cho bài tập
      fetchPlagiarismReport: async (problemId, threshold) => {
        set({ isLoading: true, error: null });
        try {
          const report = await statsApi.getPlagiarismReport(problemId, threshold);
          set({ plagiarismReport: report, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy báo cáo đạo văn',
          });
        }
      },

      // So sánh phương pháp phát hiện đạo văn
      comparePlagiarismMethods: async (problemId, sampleSize) => {
        set({ isLoading: true, error: null });
        try {
          const comparison = await statsApi.comparePlagiarismMethods(problemId, sampleSize);
          set({ plagiarismComparison: comparison, isLoading: false });
          return comparison;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể so sánh phương pháp',
          });
          return null;
        }
      },

      // Xóa lỗi
      clearError: () => {
        set({ error: null });
      },

      // Đặt lại state về giá trị ban đầu
      reset: () => {
        set(initialState);
      },
    }),
    { name: 'StatsStore' }
  )
);