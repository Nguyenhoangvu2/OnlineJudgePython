// frontend/src/utils/formatters.ts

import { DIFFICULTY_LEVELS, SUBMISSION_STATUS, PLAGIARISM_LEVELS, USER_ROLES } from './constants';

// Format date
export const formatDate = (date: string | Date, format: 'full' | 'date' | 'time' = 'full'): string => {
  if (!date) return 'N/A';
  
  const d = new Date(date);
  if (isNaN(d.getTime())) return 'Invalid date';
  
  const day = d.getDate().toString().padStart(2, '0');
  const month = (d.getMonth() + 1).toString().padStart(2, '0');
  const year = d.getFullYear();
  const hours = d.getHours().toString().padStart(2, '0');
  const minutes = d.getMinutes().toString().padStart(2, '0');
  const seconds = d.getSeconds().toString().padStart(2, '0');
  
  switch (format) {
    case 'date':
      return `${day}/${month}/${year}`;
    case 'time':
      return `${hours}:${minutes}:${seconds}`;
    default:
      return `${day}/${month}/${year} ${hours}:${minutes}:${seconds}`;
  }
};

// Format relative time (e.g., "2 hours ago")
export const formatRelativeTime = (date: string | Date): string => {
  const now = new Date();
  const past = new Date(date);
  const diffMs = now.getTime() - past.getTime();
  const diffSec = Math.floor(diffMs / 1000);
  const diffMin = Math.floor(diffSec / 60);
  const diffHour = Math.floor(diffMin / 60);
  const diffDay = Math.floor(diffHour / 24);
  const diffMonth = Math.floor(diffDay / 30);
  const diffYear = Math.floor(diffDay / 365);
  
  if (diffYear > 0) return `${diffYear} năm trước`;
  if (diffMonth > 0) return `${diffMonth} tháng trước`;
  if (diffDay > 0) return `${diffDay} ngày trước`;
  if (diffHour > 0) return `${diffHour} giờ trước`;
  if (diffMin > 0) return `${diffMin} phút trước`;
  return `${diffSec} giây trước`;
};

// Format file size
export const formatFileSize = (bytes: number): string => {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(2))} ${sizes[i]}`;
};

// Format duration (ms to readable string)
export const formatDuration = (ms: number): string => {
  if (ms < 1000) return `${ms}ms`;
  const seconds = ms / 1000;
  if (seconds < 60) return `${seconds.toFixed(2)}s`;
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = (seconds % 60).toFixed(0);
  return `${minutes}m ${remainingSeconds}s`;
};

// Format memory usage (KB to MB/GB)
export const formatMemory = (kb: number): string => {
  if (!kb) return '0 KB';
  if (kb < 1024) return `${kb} KB`;
  if (kb < 1024 * 1024) return `${(kb / 1024).toFixed(2)} MB`;
  return `${(kb / (1024 * 1024)).toFixed(2)} GB`;
};

// Format score (0-100)
export const formatScore = (score: number): string => {
  return `${Math.round(score)}/100`;
};

// Format percentage
export const formatPercentage = (value: number, decimals: number = 1): string => {
  return `${value.toFixed(decimals)}%`;
};

// Format number with thousand separators
export const formatNumber = (num: number): string => {
  return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
};

// Get difficulty display
export const getDifficultyDisplay = (difficulty: string) => {
  const level = DIFFICULTY_LEVELS[difficulty as keyof typeof DIFFICULTY_LEVELS];
  return level || { label: difficulty, color: 'secondary', icon: '⚪' };
};

// Get submission status display
export const getSubmissionStatusDisplay = (status: string) => {
  const info = SUBMISSION_STATUS[status as keyof typeof SUBMISSION_STATUS];
  return info || { label: status, color: 'secondary', icon: '❓' };
};

// Get plagiarism level display
export const getPlagiarismLevelDisplay = (level: string) => {
  const info = PLAGIARISM_LEVELS[level as keyof typeof PLAGIARISM_LEVELS];
  return info || { label: level, color: 'secondary', threshold: 0 };
};

// Get user role display
export const getUserRoleDisplay = (role: string) => {
  const info = USER_ROLES[role as keyof typeof USER_ROLES];
  return info || { label: role, color: 'secondary' };
};

// Truncate text
export const truncateText = (text: string, maxLength: number = 100): string => {
  if (!text) return '';
  if (text.length <= maxLength) return text;
  return `${text.substring(0, maxLength)}...`;
};

// Capitalize first letter
export const capitalize = (str: string): string => {
  if (!str) return '';
  return str.charAt(0).toUpperCase() + str.slice(1).toLowerCase();
};

// Convert to slug
export const toSlug = (str: string): string => {
  return str
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[đĐ]/g, 'd')
    .replace(/[^a-z0-9\s-]/g, '')
    .replace(/\s+/g, '-')
    .replace(/--+/g, '-')
    .trim();
};