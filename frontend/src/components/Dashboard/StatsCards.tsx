// frontend/src/components/Dashboard/StatsCards.tsx

import React from 'react';
import { Row, Col, Card } from 'react-bootstrap';
import { FaUsers, FaBook, FaCode, FaCheckCircle, FaExclamationTriangle, FaChartLine } from 'react-icons/fa';
import { formatNumber } from '../../utils/formatters';

interface StatsCardsProps {
  stats: {
    total_users?: number;
    total_problems?: number;
    total_submissions?: number;
    accepted_submissions?: number;
    plagiarism_reports?: number;
    acceptance_rate?: number;
  };
  variant?: 'student' | 'teacher' | 'admin';
  loading?: boolean;
}

// Cấu hình thẻ thống kê cho từng vai trò
const cardConfig = {
  student: [
    { key: 'solved_problems', label: 'Bài đã giải', icon: FaCheckCircle, color: 'success', bg: 'success-light' },
    { key: 'total_submissions', label: 'Bài nộp', icon: FaCode, color: 'primary', bg: 'primary-light' },
    { key: 'acceptance_rate', label: 'Tỷ lệ chấp nhận', icon: FaChartLine, color: 'info', bg: 'info-light', suffix: '%' },
    { key: 'plagiarism_flags', label: 'Cảnh báo đạo văn', icon: FaExclamationTriangle, color: 'warning', bg: 'warning-light' },
  ],
  teacher: [
    { key: 'total_students', label: 'Học sinh', icon: FaUsers, color: 'primary', bg: 'primary-light' },
    { key: 'total_problems', label: 'Bài tập', icon: FaBook, color: 'success', bg: 'success-light' },
    { key: 'total_submissions', label: 'Bài nộp', icon: FaCode, color: 'info', bg: 'info-light' },
    { key: 'plagiarism_rate', label: 'Tỷ lệ đạo văn', icon: FaExclamationTriangle, color: 'warning', bg: 'warning-light', suffix: '%' },
  ],
  admin: [
    { key: 'total_users', label: 'Người dùng', icon: FaUsers, color: 'primary', bg: 'primary-light' },
    { key: 'total_problems', label: 'Bài tập', icon: FaBook, color: 'success', bg: 'success-light' },
    { key: 'total_submissions', label: 'Bài nộp', icon: FaCode, color: 'info', bg: 'info-light' },
    { key: 'plagiarism_rate', label: 'Tỷ lệ đạo văn', icon: FaExclamationTriangle, color: 'warning', bg: 'warning-light', suffix: '%' },
  ],
};

export const StatsCards: React.FC<StatsCardsProps> = ({ stats, variant = 'student', loading = false }) => {
  const config = cardConfig[variant];

  // Lấy giá trị thống kê tương ứng
  const getValue = (key: string) => {
    const value = stats[key as keyof typeof stats];
    if (value === undefined || value === null) return 0;
    if (key === 'acceptance_rate' || key === 'plagiarism_rate') return value;
    return formatNumber(value);
  };

  // Hiển thị trạng thái loading
  if (loading) {
    return (
      <Row className="g-4">
        {[1, 2, 3, 4].map((i) => (
          <Col md={3} key={i}>
            <Card className="shadow-sm">
              <Card.Body className="text-center py-4">
                <div className="placeholder-glow">
                  <div className="placeholder rounded-circle mx-auto mb-3" style={{ width: '48px', height: '48px' }}></div>
                  <div className="placeholder w-75 mx-auto mb-2"></div>
                  <div className="placeholder w-50 mx-auto"></div>
                </div>
              </Card.Body>
            </Card>
          </Col>
        ))}
      </Row>
    );
  }

  return (
    <Row className="g-4">
      {config.map((item) => (
        <Col md={3} key={item.key}>
          <Card className={`shadow-sm border-0 h-100 ${item.bg}`}>
            <Card.Body className="text-center py-4">
              <div className={`rounded-circle bg-${item.color} bg-opacity-25 d-inline-flex p-3 mb-3`}>
                <item.icon size={24} className={`text-${item.color}`} />
              </div>
              <h2 className="mb-2 fw-bold">{getValue(item.key)}</h2>
              <div className="text-muted small">{item.label}</div>
              {item.suffix && getValue(item.key) !== 0 && (
                <div className="text-muted small">{item.suffix}</div>
              )}
            </Card.Body>
          </Card>
        </Col>
      ))}
    </Row>
  );
};

export default StatsCards;