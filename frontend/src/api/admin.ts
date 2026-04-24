// frontend/src/api/admin.ts

import api from './client';

// ================= INTERFACES =================

export interface SystemHealth {
  status: string;
  timestamp: string;
  components: {
    api: string;
    database: {
      status: string;
      latency: string;
      version?: string;
    };
    docker: {
      status: string;
      workers: number;
    };
    redis: string;
    queue: {
      pending_tasks: number;
    };
  };
}

export interface SystemStats {
  period_days: number;
  users: {
    total: number;
    students: number;
    teachers: number;
    admins: number;
    pending_teachers: number;
    active_users_last_X_days: number;
  };
  problems: {
    total: number;
  };
  submissions: {
    total: number;
    accepted: number;
    acceptance_rate: number;
    last_X_days: number;
  };
  plagiarism: {
    total_reports: number;
    high_risk: number;
    medium_risk: number;
    low_risk: number;
    students_flagged: number;
    top_problems: Array<{
      problem_id: number;
      title: string;
      reports: number;
    }>;
    plagiarism_rate: number;
  };
}

export interface TopUser {
  id: number;
  username: string;
  full_name: string;
  role?: string;
  submission_count?: number;
  solved_count?: number;
  acceptance_rate?: number;
  plagiarism_flags?: number;
  average_similarity?: number;
  risk_level?: string;
}

export interface ServerResources {
  timestamp: string;
  cpu: {
    percent: number;
    cores: number;
    frequency_mhz: number | null;
    load_average: number[] | null;
  };
  memory: {
    total_mb: number;
    available_mb: number;
    used_mb: number;
    percent: number;
  };
  disk: {
    total_gb: number;
    used_gb: number;
    free_gb: number;
    percent: number;
  };
}

export interface PlagiarismOverview {
  period_days: number;
  summary: {
    total_plagiarism_reports: number;
    high_risk_cases: number;
    medium_risk_cases: number;
    low_risk_cases: number;
  };
  top_students?: Array<{
    user_id: number;
    username: string;
    full_name: string;
    plagiarism_flags: number;
  }>;
  repeat_offenders?: Array<{
    user_id: number;
    username: string;
    full_name: string;
    plagiarism_flags: number;
    average_similarity: number;
  }>;
  top_problems?: Array<{
    problem_id: number;
    title: string;
    reports: number;
  }>;
  recommendations?: string[];
}

// ✅ ĐỔI TÊN ĐỂ TRÁNH CONFLICT VỚI users.ts
export interface AdminPendingTeachersResponse {
  total: number;
  teachers: Array<{
    id: number;
    username: string;
    email: string;
    full_name: string | null;
    created_at: string;
    created_ip?: string;
  }>;
}

export interface BackupInfo {
  filename: string;
  size_mb: number;
  created_at: string;
}

export interface BackupsResponse {
  backups: BackupInfo[];
  total: number;
  backup_directory: string;
}

export interface SystemLogsResponse {
  logs: string[];
  total_lines: number;
  showing: number;
  log_file: string;
}

// ================= API CALLS =================

export const adminApi = {
  // System health
  getSystemHealth: (): Promise<SystemHealth> => {
    return api.get('/admin/health');  // ✅ SỬA: bỏ /api/v1
  },

  // System statistics
  getSystemStats: (days?: number): Promise<SystemStats> => {  // ✅ THÊM TYPE
    return api.get('/admin/stats', { params: { days } });  // ✅ SỬA
  },

  // Top users
  getTopUsers: (limit?: number, sortBy?: string): Promise<TopUser[]> => {  // ✅ THÊM TYPE
    return api.get('/admin/stats/top-users', { 
      params: { limit, sort_by: sortBy } 
    });  // ✅ SỬA
  },

  // Pending teachers
  getPendingTeachers: (): Promise<AdminPendingTeachersResponse> => {  // ✅ DÙNG TÊN MỚI
    return api.get('/admin/pending-teachers');  // ✅ SỬA
  },

  // Approve teacher
  approveTeacher: (userId: number): Promise<{ message: string; user_id: number; username: string }> => {
    return api.post(`/admin/approve-teacher/${userId}`);  // ✅ SỬA
  },

  // Reject teacher
  rejectTeacher: (userId: number): Promise<{ message: string }> => {
    return api.delete(`/admin/reject-teacher/${userId}`);  // ✅ SỬA
  },

  // Server resources
  getServerResources: (): Promise<ServerResources> => {
    return api.get('/admin/resources');  // ✅ SỬA
  },

  // System logs
  getSystemLogs: (level?: string, lines?: number): Promise<SystemLogsResponse> => {
    return api.get('/admin/logs', { params: { level, lines } });  // ✅ SỬA
  },

  // Create backup
  createBackup: (): Promise<{ message: string; filename: string; status: string }> => {
    return api.post('/admin/backup');  // ✅ SỬA
  },

  // List backups
  listBackups: (): Promise<BackupsResponse> => {
    return api.get('/admin/backups');  // ✅ SỬA
  },

  // Restore backup
  restoreBackup: (filename: string): Promise<{ message: string; filename: string; status: string }> => {
    return api.post(`/admin/restore/${filename}`);  // ✅ SỬA
  },

  // Clear cache
  clearCache: (cacheType: string): Promise<{ message: string; cache_type: string; cleared: string[] }> => {
    return api.post('/admin/clear-cache', null, { params: { cache_type: cacheType } });  // ✅ SỬA
  },

  // Plagiarism overview
  getPlagiarismOverview: (days?: number): Promise<PlagiarismOverview> => {
    return api.get('/admin/plagiarism-overview', { params: { days } });  // ✅ SỬA
  },
};