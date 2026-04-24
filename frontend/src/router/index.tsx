// frontend/src/router/index.tsx

import React, { lazy, Suspense } from 'react';
import { createBrowserRouter, Navigate } from 'react-router-dom';
import { PrivateRoute } from './PrivateRoute';
import { Loading } from '../components/Common';
import { Layout } from '../components/Layout';

// Lazy load pages để cải thiện hiệu suất
// Trang xác thực
const Login = lazy(() => import('../pages/auth/Login'));
const Register = lazy(() => import('../pages/auth/Register'));
const ForgotPassword = lazy(() => import('../pages/auth/ForgotPassword'));
const ResetPassword = lazy(() => import('../pages/auth/ResetPassword'));

// Trang dashboard
const StudentDashboard = lazy(() => import('../pages/dashboard/StudentDashboard'));
const TeacherDashboard = lazy(() => import('../pages/dashboard/TeacherDashboard'));
const AdminDashboard = lazy(() => import('../pages/dashboard/AdminDashboard'));

// Trang bài tập
const ProblemList = lazy(() => import('../pages/problems/ProblemList'));
const ProblemDetail = lazy(() => import('../pages/problems/ProblemDetail'));
const ProblemCreate = lazy(() => import('../pages/problems/ProblemCreate'));

// Trang bài nộp
const SubmissionList = lazy(() => import('../pages/submissions/SubmissionList'));
const SubmissionDetail = lazy(() => import('../pages/submissions/SubmissionDetail'));

// Trang đạo văn
const PlagiarismReport = lazy(() => import('../pages/plagiarism/PlagiarismReport'));
const PlagiarismComparison = lazy(() => import('../pages/plagiarism/PlagiarismComparison'));

// Trang người dùng
const UserListPage = lazy(() => import('../pages/users/UserListPage'));
const UserDetailPage = lazy(() => import('../pages/users/UserDetailPage'));
const PendingTeachersPage = lazy(() => import('../pages/users/PendingTeachersPage'));

// Trang hồ sơ
const Profile = lazy(() => import('../pages/profile/Profile'));

// Wrapper cho các component lazy loaded
const withSuspense = (Component: React.LazyExoticComponent<React.ComponentType<any>>) => (
  <Suspense fallback={<Loading fullScreen text="Đang tải..." />}>
    <Component />
  </Suspense>
);

export const router = createBrowserRouter([
  // Các route công khai
  {
    path: '/login',
    element: withSuspense(Login),
  },
  {
    path: '/register',
    element: withSuspense(Register),
  },
  {
    path: '/forgot-password',
    element: withSuspense(ForgotPassword),
  },
  {
    path: '/reset-password',
    element: withSuspense(ResetPassword),
  },

  // Các route được bảo vệ với Layout
  {
    element: <PrivateRoute />,
    children: [
      {
        element: <Layout />,
        children: [
          // Dashboard - chuyển hướng dựa theo vai trò
          {
            path: '/',
            element: <Navigate to="/dashboard" replace />,
          },
          {
            path: '/dashboard',
            element: <Navigate to="/student/dashboard" replace />,
          },
          {
            path: '/student/dashboard',
            element: withSuspense(StudentDashboard),
          },
          {
            path: '/teacher/dashboard',
            element: withSuspense(TeacherDashboard),
          },
          {
            path: '/admin/dashboard',
            element: withSuspense(AdminDashboard),
          },

          // Bài tập
          {
            path: '/problems',
            element: withSuspense(ProblemList),
          },
          {
            path: '/problems/create',
            element: withSuspense(ProblemCreate),
          },
          {
            path: '/problems/:id',
            element: withSuspense(ProblemDetail),
          },

          // Bài nộp
          {
            path: '/submissions',
            element: withSuspense(SubmissionList),
          },
          {
            path: '/submissions/:id',
            element: withSuspense(SubmissionDetail),
          },

          // Đạo văn
          {
            path: '/plagiarism/report/:problemId',
            element: withSuspense(PlagiarismReport),
          },
          {
            path: '/plagiarism/comparison',
            element: withSuspense(PlagiarismComparison),
          },
          {
            path: '/plagiarism',
            element: <Navigate to="/plagiarism/comparison" replace />,
          },

          // Quản trị viên - Quản lý người dùng
          {
            path: '/admin/users',
            element: withSuspense(UserListPage),
          },
          {
            path: '/admin/users/:id',
            element: withSuspense(UserDetailPage),
          },
          {
            path: '/admin/users/pending',
            element: withSuspense(PendingTeachersPage),
          },

          // Hồ sơ
          {
            path: '/profile',
            element: withSuspense(Profile),
          },
        ],
      },
    ],
  },

  // Bắt tất cả - chuyển hướng về dashboard
  {
    path: '*',
    element: <Navigate to="/dashboard" replace />,
  },
]);

export default router;