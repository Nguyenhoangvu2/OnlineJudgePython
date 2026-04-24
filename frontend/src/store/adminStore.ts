// frontend/src/store/adminStore.ts

import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import { adminApi } from '../api/admin';
import type { SystemHealth, ServerResources, SystemStats, TopUser, PlagiarismOverview, AdminPendingTeachersResponse, BackupsResponse, SystemLogsResponse } from '../api/admin';

// ✅ ĐỔI interface thành export interface
export interface AdminState {
  // State
  systemHealth: SystemHealth | null;
  systemStats: SystemStats | null;
  serverResources: ServerResources | null;
  topUsers: TopUser[];
  pendingTeachers: AdminPendingTeachersResponse | null;
  plagiarismOverview: PlagiarismOverview | null;
  backups: BackupsResponse | null;
  logs: SystemLogsResponse | null;
  isLoading: boolean;
  error: string | null;

  // Actions
  fetchSystemHealth: () => Promise<void>;
  fetchSystemStats: (days?: number) => Promise<void>;
  fetchServerResources: () => Promise<void>;
  fetchTopUsers: (limit?: number, sortBy?: string) => Promise<void>;
  fetchPendingTeachers: () => Promise<void>;
  approveTeacher: (userId: number) => Promise<boolean>;
  rejectTeacher: (userId: number) => Promise<boolean>;
  fetchPlagiarismOverview: (days?: number) => Promise<void>;
  fetchBackups: () => Promise<void>;
  createBackup: () => Promise<boolean>;
  restoreBackup: (filename: string) => Promise<boolean>;
  fetchLogs: (level?: string, lines?: number) => Promise<void>;
  clearCache: (cacheType: string) => Promise<boolean>;
  clearError: () => void;
  reset: () => void;
}

const initialState = {
  systemHealth: null,
  systemStats: null,
  serverResources: null,
  topUsers: [],
  pendingTeachers: null,
  plagiarismOverview: null,
  backups: null,
  logs: null,
  isLoading: false,
  error: null,
};

export const useAdminStore = create<AdminState>()(
  devtools(
    (set, get) => ({
      ...initialState,

      // Lấy thông tin sức khỏe hệ thống
      fetchSystemHealth: async () => {
        set({ isLoading: true, error: null });
        try {
          const health = await adminApi.getSystemHealth();
          set({ systemHealth: health, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy thông tin sức khỏe hệ thống',
          });
        }
      },

      // Lấy thống kê hệ thống
      fetchSystemStats: async (days) => {
        set({ isLoading: true, error: null });
        try {
          const stats = await adminApi.getSystemStats(days);
          set({ systemStats: stats, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy thống kê hệ thống',
          });
        }
      },

      // Lấy tài nguyên máy chủ
      fetchServerResources: async () => {
        set({ isLoading: true, error: null });
        try {
          const resources = await adminApi.getServerResources();
          set({ serverResources: resources, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy tài nguyên máy chủ',
          });
        }
      },

      // Lấy danh sách người dùng hàng đầu
      fetchTopUsers: async (limit, sortBy) => {
        set({ isLoading: true, error: null });
        try {
          const users = await adminApi.getTopUsers(limit, sortBy);
          set({ topUsers: users, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy danh sách người dùng hàng đầu',
          });
        }
      },

      // Lấy danh sách giáo viên đang chờ duyệt
      fetchPendingTeachers: async () => {
        set({ isLoading: true, error: null });
        try {
          const teachers = await adminApi.getPendingTeachers();
          set({ pendingTeachers: teachers, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy danh sách giáo viên đang chờ',
          });
        }
      },

      // Phê duyệt giáo viên
      approveTeacher: async (userId) => {
        set({ isLoading: true, error: null });
        try {
          await adminApi.approveTeacher(userId);
          set({ isLoading: false });
          await get().fetchPendingTeachers();
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể phê duyệt giáo viên',
          });
          return false;
        }
      },

      // Từ chối giáo viên
      rejectTeacher: async (userId) => {
        set({ isLoading: true, error: null });
        try {
          await adminApi.rejectTeacher(userId);
          set({ isLoading: false });
          await get().fetchPendingTeachers();
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể từ chối giáo viên',
          });
          return false;
        }
      },

      // Lấy tổng quan đạo văn
      fetchPlagiarismOverview: async (days) => {
        set({ isLoading: true, error: null });
        try {
          const overview = await adminApi.getPlagiarismOverview(days);
          set({ plagiarismOverview: overview, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy tổng quan đạo văn',
          });
        }
      },

      // Lấy danh sách sao lưu
      fetchBackups: async () => {
        set({ isLoading: true, error: null });
        try {
          const backups = await adminApi.listBackups();
          set({ backups: backups, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy danh sách sao lưu',
          });
        }
      },

      // Tạo sao lưu mới
      createBackup: async () => {
        set({ isLoading: true, error: null });
        try {
          await adminApi.createBackup();
          set({ isLoading: false });
          await get().fetchBackups();
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể tạo sao lưu',
          });
          return false;
        }
      },

      // Khôi phục từ sao lưu
      restoreBackup: async (filename) => {
        set({ isLoading: true, error: null });
        try {
          await adminApi.restoreBackup(filename);
          set({ isLoading: false });
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể khôi phục sao lưu',
          });
          return false;
        }
      },

      // Lấy nhật ký hệ thống
      fetchLogs: async (level, lines) => {
        set({ isLoading: true, error: null });
        try {
          const logs = await adminApi.getSystemLogs(level, lines);
          set({ logs: logs, isLoading: false });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy nhật ký hệ thống',
          });
        }
      },

      // Xóa bộ nhớ đệm
      clearCache: async (cacheType) => {
        set({ isLoading: true, error: null });
        try {
          await adminApi.clearCache(cacheType);
          set({ isLoading: false });
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể xóa bộ nhớ đệm',
          });
          return false;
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
    { name: 'AdminStore' }
  )
);