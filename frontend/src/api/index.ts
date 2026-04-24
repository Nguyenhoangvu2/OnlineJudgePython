// frontend/src/api/index.ts

// Export all API modules
export { default as api } from './client';
export * from './auth';
export * from './problems';
export * from './submissions';
export * from './plagiarism';
export * from './stats';
export * from './users';
export * from './admin';

// Convenience exports (optional - vì đã có export * ở trên)
export { authApi } from './auth';
export { problemsApi } from './problems';
export { submissionsApi } from './submissions';
export { plagiarismApi } from './plagiarism';
export { statsApi } from './stats';
export { usersApi } from './users';
export { adminApi } from './admin';

// Default export for convenience (lazy loading)
const apiModules = {
  api: () => import('./client'),
  auth: () => import('./auth'),
  problems: () => import('./problems'),
  submissions: () => import('./submissions'),
  plagiarism: () => import('./plagiarism'),
  stats: () => import('./stats'),
  users: () => import('./users'),
  admin: () => import('./admin'),
};

export default apiModules;