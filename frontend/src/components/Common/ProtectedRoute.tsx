// frontend/src/components/Common/ProtectedRoute.tsx

import React from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuthStore } from '../../store/authStore';
import { Loading } from './Loading';

interface ProtectedRouteProps {
  allowedRoles?: Array<'student' | 'teacher' | 'admin'>;
  redirectTo?: string;
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({
  allowedRoles = ['student', 'teacher', 'admin'],
  redirectTo = '/login',
}) => {
  const location = useLocation();
  const { user, isAuthenticated, isLoading, checkAuth } = useAuthStore();
  const [isChecking, setIsChecking] = React.useState(true);

  // Kiểm tra xác thực khi component được mount
  React.useEffect(() => {
    const initAuth = async () => {
      await checkAuth();
      setIsChecking(false);
    };
    initAuth();
  }, [checkAuth]);

  // Hiển thị loading trong khi đang kiểm tra xác thực
  if (isLoading || isChecking) {
    return <Loading fullScreen text="Đang kiểm tra xác thực..." />;
  }

  // Chuyển hướng đến trang đăng nhập nếu chưa xác thực
  if (!isAuthenticated || !user) {
    return <Navigate to={redirectTo} state={{ from: location }} replace />;
  }

  // Kiểm tra quyền truy cập dựa trên role
  if (allowedRoles.length > 0 && !allowedRoles.includes(user.role)) {
    const dashboardPath = `/${user.role}/dashboard`;
    return <Navigate to={dashboardPath} replace />;
  }

  // Cho phép truy cập route con
  return <Outlet />;
};

export default ProtectedRoute;