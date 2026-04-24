// frontend/src/router/routes.ts

export const routes = {
  // Các route công khai
  home: '/',
  login: '/login',
  register: '/register',
  forgotPassword: '/forgot-password',
  resetPassword: '/reset-password',
  
  // Các route dashboard
  studentDashboard: '/student/dashboard',
  teacherDashboard: '/teacher/dashboard',
  adminDashboard: '/admin/dashboard',
  dashboard: '/dashboard',
  
  // Các route bài tập
  problems: '/problems',
  problemDetail: (id: number) => `/problems/${id}`,
  problemCreate: '/problems/create',
  problemEdit: (id: number) => `/problems/${id}/edit`,
  
  // Các route bài nộp
  submissions: '/submissions',
  submissionDetail: (id: number) => `/submissions/${id}`,
  
  // Các route đạo văn
  plagiarism: '/plagiarism',
  plagiarismReport: (problemId: number) => `/plagiarism/report/${problemId}`,
  plagiarismComparison: '/plagiarism/comparison',
  
  // Các route người dùng (quản trị viên)
  users: '/admin/users',
  userDetail: (id: number) => `/admin/users/${id}`,
  userCreate: '/admin/users/create',
  pendingTeachers: '/admin/users/pending',
  
  // Route hồ sơ
  profile: '/profile',
  
  // Route cài đặt
  settings: '/settings',
};

export default routes;