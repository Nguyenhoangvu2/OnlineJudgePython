// frontend/src/store/userStore.ts

import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import { usersApi } from '../api/users';
import type { User, UserStatsResponse, PendingTeachersResponse } from '../api/users';

export interface UserState {
  // State
  users: User[];
  currentUser: User | null;
  userStats: UserStatsResponse | null;
  pendingTeachers: PendingTeachersResponse | null;
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
  isLoading: boolean;
  error: string | null;

  // Bộ lọc
  filters: {
    role?: string;
    search?: string;
  };

  // Actions
  fetchUsers: (params?: { page?: number; page_size?: number; role?: string; search?: string }) => Promise<void>;
  fetchUserById: (id: number) => Promise<User | null>;
  fetchUserStats: (id: number) => Promise<UserStatsResponse | null>;
  fetchPendingTeachers: () => Promise<void>;
  approveTeacher: (userId: number) => Promise<boolean>;
  rejectTeacher: (userId: number) => Promise<boolean>;
  updateUserRole: (id: number, role: string) => Promise<boolean>;
  toggleUserActive: (id: number) => Promise<boolean>;
  deleteUser: (id: number) => Promise<boolean>;  // ✅ THÊM DÒNG NÀY
  updateProfile: (data: { full_name?: string; phone?: string; student_id?: string; class_name?: string; avatar_url?: string }) => Promise<User | null>;
  setFilters: (filters: { role?: string; search?: string }) => void;
  setPage: (page: number) => void;
  clearError: () => void;
  reset: () => void;
}

const initialState = {
  users: [],
  currentUser: null,
  userStats: null,
  pendingTeachers: null,
  total: 0,
  page: 1,
  pageSize: 20,
  totalPages: 0,
  isLoading: false,
  error: null,
  filters: {},
};

export const useUserStore = create<UserState>()(
  devtools(
    (set, get) => ({
      ...initialState,

      // Lấy danh sách người dùng
      fetchUsers: async (params) => {
        set({ isLoading: true, error: null });
        try {
          const response = await usersApi.getUsers(params);
          set({
            users: response.items,
            total: response.total,
            page: response.page,
            pageSize: response.page_size,
            totalPages: response.total_pages,
            isLoading: false,
          });
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể lấy danh sách người dùng',
          });
        }
      },

      // Lấy thông tin người dùng theo ID
      fetchUserById: async (id) => {
        set({ isLoading: true, error: null, currentUser: null });
        try {
          const user = await usersApi.getUser(id);
          set({ currentUser: user, isLoading: false });
          return user;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không tìm thấy người dùng',
          });
          return null;
        }
      },

      // Lấy thống kê người dùng
      fetchUserStats: async (id) => {
        set({ isLoading: true, error: null });
        try {
          const stats = await usersApi.getUserStats(id);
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

      // Lấy danh sách giáo viên đang chờ duyệt
      fetchPendingTeachers: async () => {
        set({ isLoading: true, error: null });
        try {
          const response = await usersApi.getPendingTeachers();
          set({ pendingTeachers: response, isLoading: false });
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
          await usersApi.approveTeacher(userId);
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
          await usersApi.rejectTeacher(userId);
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

      // Cập nhật vai trò người dùng
      updateUserRole: async (id, role) => {
        set({ isLoading: true, error: null });
        try {
          const user = await usersApi.updateUserRole(id, role);
          set({ isLoading: false });
          const { users } = get();
          const updatedUsers = users.map(u => u.id === id ? user : u);
          set({ users: updatedUsers });
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể cập nhật vai trò người dùng',
          });
          return false;
        }
      },

      // Bật/tắt trạng thái hoạt động của người dùng
      toggleUserActive: async (id) => {
        set({ isLoading: true, error: null });
        try {
          await usersApi.toggleUserActive(id);
          set({ isLoading: false });
          const { filters, page, pageSize } = get();
          await get().fetchUsers({ ...filters, page, page_size: pageSize });
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể thay đổi trạng thái người dùng',
          });
          return false;
        }
      },

      // Xóa người dùng
      deleteUser: async (id) => {
        set({ isLoading: true, error: null });
        try {
          // Gọi API delete user (cần thêm vào usersApi nếu chưa có)
          const response = await fetch(`/api/v1/admin/users/${id}`, {
            method: 'DELETE',
            headers: {
              'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
              'Content-Type': 'application/json',
            },
          });
          
          if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Không thể xóa người dùng');
          }
          
          set({ isLoading: false });
          
          // Xóa người dùng khỏi state cục bộ
          const { users } = get();
          const updatedUsers = users.filter(u => u.id !== id);
          set({ users: updatedUsers });
          
          return true;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.message || 'Không thể xóa người dùng',
          });
          return false;
        }
      },

      // Cập nhật hồ sơ người dùng
      updateProfile: async (data) => {
        set({ isLoading: true, error: null });
        try {
          const user = await usersApi.updateProfile(data);
          set({ currentUser: user, isLoading: false });
          return user;
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Không thể cập nhật hồ sơ',
          });
          return null;
        }
      },

      // Đặt bộ lọc
      setFilters: (filters) => {
        set({ filters, page: 1 });
        const { pageSize } = get();
        get().fetchUsers({ ...filters, page: 1, page_size: pageSize });
      },

      // Đặt trang hiện tại
      setPage: (page) => {
        set({ page });
        const { filters, pageSize } = get();
        get().fetchUsers({ ...filters, page, page_size: pageSize });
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
    { name: 'UserStore' }
  )
);