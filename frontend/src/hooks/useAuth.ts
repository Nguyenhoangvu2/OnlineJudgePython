// frontend/src/hooks/useAuth.ts

import { useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { showToast } from '../components/Common/Toast';

export const useAuth = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const {
    user,
    isAuthenticated,
    isLoading,
    error,
    login,
    register,
    logout,
    checkAuth,
    clearError,
  } = useAuthStore();

  // Tự động kiểm tra xác thực khi component được mount
  useEffect(() => {
    if (!isAuthenticated && !isLoading) {
      checkAuth();
    }
  }, []);

  // Xử lý đăng nhập
  const handleLogin = async (username: string, password: string) => {
    const success = await login(username, password);
    if (success) {
      const from = location.state?.from?.pathname || '/dashboard';
      navigate(from, { replace: true });
      showToast({ message: 'Đăng nhập thành công!', type: 'success' });
    } else {
      showToast({ message: error || 'Đăng nhập thất bại', type: 'error' });
    }
    return success;
  };

  // Xử lý đăng ký
  const handleRegister = async (data: {
    username: string;
    email: string;
    password: string;
    full_name?: string;
    student_id?: string;
    class_name?: string;
    phone?: string;
    role?: 'student' | 'teacher';
  }) => {
    const success = await register(data);
    if (success) {
      showToast({ message: 'Đăng ký thành công! Vui lòng đăng nhập.', type: 'success' });
      navigate('/login');
    } else {
      showToast({ message: error || 'Đăng ký thất bại', type: 'error' });
    }
    return success;
  };

  // Xử lý đăng xuất
  const handleLogout = async () => {
    await logout();
    navigate('/login');
    showToast({ message: 'Đăng xuất thành công', type: 'success' });
  };

  // Lấy vai trò người dùng
  const userRole = user?.role || null;

  // Kiểm tra người dùng có vai trò cụ thể không
  const hasRole = (roles: string | string[]) => {
    if (!userRole) return false;
    const roleList = Array.isArray(roles) ? roles : [roles];
    return roleList.includes(userRole);
  };

  // Kiểm tra người dùng có phải admin không
  const isAdmin = userRole === 'admin';

  // Kiểm tra người dùng có phải giáo viên không
  const isTeacher = userRole === 'teacher';

  // Kiểm tra người dùng có phải sinh viên không
  const isStudent = userRole === 'student';

  return {
    user,
    isAuthenticated,
    isLoading,
    error,
    userRole,
    isAdmin,
    isTeacher,
    isStudent,
    hasRole,
    handleLogin,
    handleRegister,
    handleLogout,
    checkAuth,
    clearError,
  };
};

export default useAuth;