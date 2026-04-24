// frontend/src/store/authStore.ts

import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';
import { authApi } from '../api/auth';
import type { UserResponse } from '../api/auth';

interface RegisterData {
  username: string;
  email: string;
  password: string;
  full_name?: string;
  student_id?: string;
  class_name?: string;
  phone?: string;
  role?: 'student' | 'teacher';
}

// ✅ DÙNG export type thay vì interface (hoặc dùng interface rồi export lại)
export type AuthState = {
  // State
  user: UserResponse | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;

  // Actions
  login: (username: string, password: string) => Promise<boolean>;
  register: (data: RegisterData) => Promise<boolean>;
  logout: () => Promise<void>;
  refreshTokenAction: () => Promise<boolean>;
  updateUser: (user: UserResponse) => void;
  clearError: () => void;
  checkAuth: () => Promise<boolean>;
};

export const useAuthStore = create<AuthState>()(
  devtools(
    persist(
      (set, get) => ({
        // State khởi tạo
        user: null,
        accessToken: null,
        refreshToken: null,
        isAuthenticated: false,
        isLoading: false,
        error: null,

        // Đăng nhập
        login: async (username: string, password: string) => {
          set({ isLoading: true, error: null });
          try {
            const response = await authApi.login({ username, password });
            set({
              user: response.user || null,
              accessToken: response.access_token,
              refreshToken: response.refresh_token,
              isAuthenticated: true,
              isLoading: false,
              error: null,
            });
            localStorage.setItem('access_token', response.access_token);
            localStorage.setItem('refresh_token', response.refresh_token);
            return true;
          } catch (error: any) {
            set({
              isLoading: false,
              error: error.response?.data?.detail || 'Đăng nhập thất bại',
              isAuthenticated: false,
            });
            return false;
          }
        },

        // Đăng ký
        register: async (data: RegisterData) => {
          set({ isLoading: true, error: null });
          try {
            await authApi.register(data);
            set({ isLoading: false });
            return true;
          } catch (error: any) {
            set({
              isLoading: false,
              error: error.response?.data?.detail || 'Đăng ký thất bại',
            });
            return false;
          }
        },

        // Đăng xuất
        logout: async () => {
          set({ isLoading: true });
          try {
            await authApi.logout();
          } catch (error) {
            // Bỏ qua lỗi đăng xuất
          } finally {
            localStorage.removeItem('access_token');
            localStorage.removeItem('refresh_token');
            set({
              user: null,
              accessToken: null,
              refreshToken: null,
              isAuthenticated: false,
              isLoading: false,
              error: null,
            });
          }
        },

        // Làm mới token
        refreshTokenAction: async () => {
          const { refreshToken } = get();
          if (!refreshToken) return false;

          set({ isLoading: true });
          try {
            const response = await authApi.refreshToken(refreshToken);
            set({
              accessToken: response.access_token,
              refreshToken: response.refresh_token,
              isLoading: false,
            });
            localStorage.setItem('access_token', response.access_token);
            localStorage.setItem('refresh_token', response.refresh_token);
            return true;
          } catch (error) {
            set({ isLoading: false });
            return false;
          }
        },

        // Cập nhật thông tin người dùng
        updateUser: (user: UserResponse) => {
          set({ user });
        },

        // Xóa lỗi
        clearError: () => {
          set({ error: null });
        },

        // Kiểm tra xác thực
        checkAuth: async () => {
          const { accessToken, refreshTokenAction } = get();
          if (!accessToken) {
            return false;
          }

          try {
            const user = await authApi.getMe();
            set({ user, isAuthenticated: true });
            return true;
          } catch (error) {
            const refreshed = await refreshTokenAction();
            if (refreshed) {
              try {
                const user = await authApi.getMe();
                set({ user, isAuthenticated: true });
                return true;
              } catch {
                set({ isAuthenticated: false });
                return false;
              }
            }
            set({ isAuthenticated: false });
            return false;
          }
        },
      }),
      {
        name: 'auth-storage',
        partialize: (state) => ({
          accessToken: state.accessToken,
          refreshToken: state.refreshToken,
          user: state.user,
          isAuthenticated: state.isAuthenticated,
        }),
      }
    ),
    { name: 'AuthStore' }
  )
);

// ✅ KHÔNG CẦN export type lại vì đã export type ở trên
// Chỉ cần export useAuthStore là đủ