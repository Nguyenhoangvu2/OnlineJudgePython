// frontend/src/utils/constants.ts

// API endpoints
export const API_BASE_URL = (import.meta as any).env?.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';
export const WS_BASE_URL = (import.meta as any).env?.VITE_WS_BASE_URL || 'ws://localhost:8000';
export const APP_NAME = 'Online Judge System';
export const APP_VERSION = '1.0.0';

// Pagination defaults
export const DEFAULT_PAGE = 1;
export const DEFAULT_PAGE_SIZE = 20;
export const PAGE_SIZE_OPTIONS = [10, 20, 50, 100];

// Code editor defaults
export const DEFAULT_CODE = `# Welcome to Online Judge Python
# Write your solution here

def solve():
    # Your code here
    pass

if __name__ == "__main__":
    solve()
`;

export const SUPPORTED_LANGUAGES = [
  { value: 'python', label: 'Python 3', extension: '.py', defaultCode: DEFAULT_CODE },
  { value: 'javascript', label: 'JavaScript', extension: '.js', defaultCode: '// Write your solution here' },
  { value: 'typescript', label: 'TypeScript', extension: '.ts', defaultCode: '// Write your solution here' },
  { value: 'java', label: 'Java', extension: '.java', defaultCode: '// Write your solution here' },
  { value: 'cpp', label: 'C++', extension: '.cpp', defaultCode: '// Write your solution here' },
  { value: 'c', label: 'C', extension: '.c', defaultCode: '// Write your solution here' },
];

// Difficulty levels
export const DIFFICULTY_LEVELS = {
  easy: { label: 'Dễ', color: 'success', icon: '🟢' },
  medium: { label: 'Trung bình', color: 'warning', icon: '🟡' },
  hard: { label: 'Khó', color: 'danger', icon: '🔴' },
};

// Submission status
export const SUBMISSION_STATUS = {
  pending: { label: 'Đang chờ', color: 'secondary', icon: '⏳' },
  judging: { label: 'Đang chấm', color: 'info', icon: '⚙️' },
  accepted: { label: 'Chấp nhận', color: 'success', icon: '✅' },
  wrong_answer: { label: 'Sai kết quả', color: 'danger', icon: '❌' },
  time_limit_exceeded: { label: 'Quá thời gian', color: 'warning', icon: '⏰' },
  memory_limit_exceeded: { label: 'Quá bộ nhớ', color: 'warning', icon: '💾' },
  runtime_error: { label: 'Lỗi thực thi', color: 'danger', icon: '🐛' },
  compilation_error: { label: 'Lỗi biên dịch', color: 'danger', icon: '🔧' },
  internal_error: { label: 'Lỗi hệ thống', color: 'dark', icon: '💥' },
};

// Plagiarism levels
export const PLAGIARISM_LEVELS = {
  none: { label: 'Không có đạo văn', color: 'success', threshold: 0 },
  low: { label: 'Đạo văn thấp', color: 'info', threshold: 0.3 },
  medium: { label: 'Đạo văn trung bình', color: 'warning', threshold: 0.5 },
  high: { label: 'Đạo văn cao', color: 'danger', threshold: 0.7 },
  very_high: { label: 'Đạo văn rất cao', color: 'dark', threshold: 0.85 },
};

// User roles
export const USER_ROLES = {
  student: { label: 'Sinh viên', color: 'primary' },
  teacher: { label: 'Giảng viên', color: 'warning' },
  admin: { label: 'Quản trị viên', color: 'danger' },
};

// Toast durations
export const TOAST_DURATION = {
  short: 2000,
  normal: 4000,
  long: 6000,
};

// Local storage keys
export const STORAGE_KEYS = {
  ACCESS_TOKEN: 'access_token',
  REFRESH_TOKEN: 'refresh_token',
  USER: 'user',
  THEME: 'theme',
  LANGUAGE: 'language',
  CODE_PREFIX: 'code_',
};

// Theme options
export const THEMES = {
  light: 'light',
  dark: 'dark',
  system: 'system',
};

// Date formats
export const DATE_FORMATS = {
  full: 'DD/MM/YYYY HH:mm:ss',
  date: 'DD/MM/YYYY',
  time: 'HH:mm:ss',
  relative: 'relative',
};

// Code limits
export const MAX_CODE_SIZE = 1024 * 100; // 100KB
export const MAX_CODE_LINES = 1000;

// Rate limits
export const RATE_LIMITS = {
  login: { limit: 10, window: 300 }, // 10 attempts per 5 minutes
  register: { limit: 5, window: 3600 }, // 5 attempts per hour
  submission: { limit: 30, window: 60 }, // 30 submissions per minute
};

// Chart colors
export const CHART_COLORS = {
  primary: '#0d6efd',
  success: '#198754',
  danger: '#dc3545',
  warning: '#ffc107',
  info: '#0dcaf0',
  dark: '#212529',
  gray: '#6c757d',
};