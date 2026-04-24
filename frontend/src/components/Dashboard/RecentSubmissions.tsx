// frontend/src/components/Dashboard/RecentSubmissions.tsx

import React from 'react';
import { Card, Table, Badge } from 'react-bootstrap';
import { Link } from 'react-router-dom';
import { FaCode } from 'react-icons/fa';
import { formatDate, formatRelativeTime, getSubmissionStatusDisplay } from '../../utils/formatters';

interface Submission {
  id: number;
  problem_id: number;
  problem_title: string;
  status: string;
  score: number;
  execution_time?: number;
  memory_used?: number;
  submitted_at: string;
}

interface RecentSubmissionsProps {
  submissions: Submission[];
  loading?: boolean;
  maxItems?: number;
}

export const RecentSubmissions: React.FC<RecentSubmissionsProps> = ({
  submissions,
  loading = false,
  maxItems = 5,
}) => {
  const displaySubmissions = submissions.slice(0, maxItems);

  // Hiển thị trạng thái loading
  if (loading) {
    return (
      <Card className="shadow-sm h-100">
        <Card.Header className="bg-white border-bottom">
          <h6 className="mb-0 fw-semibold">Bài nộp gần đây</h6>
        </Card.Header>
        <Card.Body>
          <div className="text-center py-4">
            <div className="spinner-border text-primary" role="status">
              <span className="visually-hidden">Đang tải...</span>
            </div>
          </div>
        </Card.Body>
      </Card>
    );
  }

  // Hiển thị thông báo khi chưa có bài nộp nào
  if (displaySubmissions.length === 0) {
    return (
      <Card className="shadow-sm h-100">
        <Card.Header className="bg-white border-bottom">
          <h6 className="mb-0 fw-semibold">Bài nộp gần đây</h6>
        </Card.Header>
        <Card.Body>
          <div className="text-center py-4 text-muted">
            <FaCode size={32} className="mb-2 opacity-50" />
            <p className="mb-0">Chưa có bài nộp nào</p>
            <small>Hãy bắt đầu giải bài tập để xem bài nộp của bạn tại đây</small>
          </div>
        </Card.Body>
      </Card>
    );
  }

  // Hiển thị danh sách bài nộp
  return (
    <Card className="shadow-sm h-100">
      <Card.Header className="bg-white border-bottom d-flex justify-content-between align-items-center">
        <h6 className="mb-0 fw-semibold">Bài nộp gần đây</h6>
        <Link to="/submissions" className="text-primary small">
          Xem tất cả
        </Link>
      </Card.Header>
      <Card.Body className="p-0">
        <div className="table-responsive">
          <Table hover className="mb-0">
            <thead className="table-light">
              <tr>
                <th>Bài tập</th>
                <th>Trạng thái</th>
                <th>Điểm</th>
                <th>Thời gian</th>
                <th>Nộp lúc</th>
              </tr>
            </thead>
            <tbody>
              {displaySubmissions.map((sub) => {
                const statusDisplay = getSubmissionStatusDisplay(sub.status);
                return (
                  <tr key={sub.id}>
                    <td>
                      <Link to={`/problems/${sub.problem_id}`} className="text-decoration-none">
                        {sub.problem_title}
                      </Link>
                    </td>
                    <td>
                      <Badge bg={statusDisplay.color} pill>
                        {statusDisplay.label}
                      </Badge>
                    </td>
                    <td className="fw-semibold">{Math.round(sub.score)}%</td>
                    <td className="text-muted small">
                      {sub.execution_time ? `${sub.execution_time}ms` : '-'}
                    </td>
                    <td className="text-muted small" title={formatDate(sub.submitted_at)}>
                      {formatRelativeTime(sub.submitted_at)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </Table>
        </div>
      </Card.Body>
    </Card>
  );
};

export default RecentSubmissions;