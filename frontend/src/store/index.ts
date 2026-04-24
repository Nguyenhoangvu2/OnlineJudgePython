// frontend/src/store/index.ts

export { useAuthStore } from './authStore';
export { useProblemStore } from './problemStore';
export { useSubmissionStore } from './submissionStore';
export { usePlagiarismStore } from './plagiarismStore';
export { useStatsStore } from './statsStore';
export { useUserStore } from './userStore';
export { useAdminStore } from './adminStore';

// Convenience exports
export type { AuthState } from './authStore';
export type { ProblemState } from './problemStore';
export type { SubmissionState } from './submissionStore';
export type { PlagiarismState } from './plagiarismStore';
export type { StatsState } from './statsStore';
export type { UserState } from './userStore';
export type { AdminState } from './adminStore';