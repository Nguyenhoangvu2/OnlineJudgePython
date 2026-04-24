// frontend/src/store/submissionStore.ts

import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import { submissionsApi } from '../api/submissions';
import type { SubmissionResponse, SubmissionCreate, UserSubmissionStats } from '../api/submissions';

// ✅ ĐỔI interface thành export interface
export interface SubmissionState {
  // State
  submissions: SubmissionResponse[];
  currentSubmission: SubmissionResponse | null;
  userStats: UserSubmissionStats | null;
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
  isLoading: boolean;
  error: string | null;

  // Actions
  fetchSubmissions: (params?: { page?: number; page_size?: number; problem_id?: number; status?: string; user_id?: number }) => Promise<void>;
  fetchSubmissionById: (id: number) => Promise<SubmissionResponse | null>;
  createSubmission: (data: SubmissionCreate) => Promise<SubmissionResponse | null>;
  rejudgeSubmission: (id: number) => Promise<boolean>;
  fetchUserStats: (userId: number) => Promise<UserSubmissionStats | null>;
  setPage: (page: number) => void;
  clearError: () => void;
  reset: () => void;
}

const initialState = {
  submissions: [],
  currentSubmission: null,
  userStats: null,
  total: 0,
  page: 1,
  pageSize: 20,
  totalPages: 0,
  isLoading: false,
  error: null,
};

export const useSubmissionStore = create<SubmissionState>()(
  devtools(
    (set, get) => ({
      ...initialState,

      // Lấy danh sách bài nộp
      fetchSubmissions: async (params) => {
        set({ isLoading: true, error: null });
        try {
          const response = await submissionsApi.getSubmissions(params);
          set({
            submissions: response.items,
            total: response.total,
            page: response.page,
            pageSize: response.page_size,
            totalPages: response.total_pages,
            isLoading: false,
          });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy danh sách bài nộp',
          });
        }
      },

      // Lấy chi tiết bài nộp theo ID
      fetchSubmissionById: async (id) => {
        set({ isLoading: true, error: null, currentSubmission: null });
        try {
          const submission = await submissionsApi.getSubmission(id);
          set({ currentSubmission: submission, isLoading: false });
          return submission;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không tìm thấy bài nộp',
          });
          return null;
        }
      },

      // Tạo bài nộp mới
      createSubmission: async (data) => {
        set({ isLoading: true, error: null });
        try {
          const submission = await submissionsApi.createSubmission(data);
          set({ isLoading: false });
          return submission;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể tạo bài nộp',
          });
          return null;
        }
      },

      // Chấm lại bài nộp
      rejudgeSubmission: async (id) => {
        set({ isLoading: true, error: null });
        try {
          await submissionsApi.rejudgeSubmission(id);
          set({ isLoading: false });
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể chấm lại bài nộp',
          });
          return false;
        }
      },

      // Lấy thống kê bài nộp của người dùng
      fetchUserStats: async (userId) => {
        set({ isLoading: true, error: null });
        try {
          const stats = await submissionsApi.getUserStats(userId);
          set({ userStats: stats, isLoading: false });
          return stats;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy thống kê bài nộp',
          });
          return null;
        }
      },

      // Đặt trang hiện tại
      setPage: (page) => {
        set({ page });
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
    { name: 'SubmissionStore' }
  )
);