// frontend/src/components/Users/UserDetail.tsx

import React from 'react';
import { Card, Row, Col, Badge, Button } from 'react-bootstrap';
import { FaEnvelope, FaPhone, FaCalendarAlt, FaGraduationCap, FaBook, FaCheckCircle, FaExclamationTriangle } from 'react-icons/fa';
import { User, UserStatistics } from '../../types/user';
import { formatDate, formatNumber, getUserRoleDisplay } from '../../utils/formatters';

interface UserDetailProps {
  user: User;
  stats?: UserStatistics | null;
  onEdit?: () => void;
  onClose?: () => void;
}

export const UserDetail: React.FC<UserDetailProps> = ({ user, stats, onEdit, onClose }) => {
  const roleDisplay = getUserRoleDisplay(user.role);

  // Lấy màu sắc cho mức độ rủi ro
  const getRiskLevelColor = (level: string) => {
    switch (level) {
      case 'HIGH': return 'danger';
      case 'MEDIUM': return 'warning';
      case 'LOW': return 'info';
      default: return 'success';
    }
  };

  return (
    <Card className="shadow-sm">
      <Card.Header className="bg-primary text-white d-flex justify-content-between align-items-center">
        <h5 className="mb-0">Chi tiết người dùng</h5>
        <div>
          {onEdit && (
            <Button variant="light" size="sm" onClick={onEdit} className="me-2">
              Sửa
            </Button>
          )}
          {onClose && (
            <Button variant="outline-light" size="sm" onClick={onClose}>
              Đóng
            </Button>
          )}
        </div>
      </Card.Header>
      <Card.Body>
        <Row>
          <Col md={6}>
            <h6 className="text-muted mb-3">Thông tin cơ bản</h6>
            <div className="mb-2">
              <strong>Tên đăng nhập:</strong> {user.username}
            </div>
            <div className="mb-2">
              <strong>Họ và tên:</strong> {user.full_name || 'N/A'}
            </div>
            <div className="mb-2">
              <strong>Email:</strong> <FaEnvelope className="me-1" /> {user.email}
            </div>
            <div className="mb-2">
              <strong>Điện thoại:</strong> <FaPhone className="me-1" /> {user.phone || 'N/A'}
            </div>
            <div className="mb-2">
              <strong>Vai trò:</strong> <Badge bg={roleDisplay.color}>{roleDisplay.label}</Badge>
            </div>
            <div className="mb-2">
              <strong>Trạng thái:</strong>{' '}
              <Badge bg={user.is_active ? 'success' : 'danger'}>
                {user.is_active ? 'Hoạt động' : 'Không hoạt động'}
              </Badge>
            </div>
            <div className="mb-2">
              <strong>Đã xác thực:</strong>{' '}
              <Badge bg={user.is_verified ? 'success' : 'warning'}>
                {user.is_verified ? 'Đã xác thực' : 'Chờ xác thực'}
              </Badge>
            </div>
          </Col>

          <Col md={6}>
            <h6 className="text-muted mb-3">Thông tin học tập</h6>
            <div className="mb-2">
              <strong>Mã số sinh viên:</strong> {user.student_id || 'N/A'}
            </div>
            <div className="mb-2">
              <strong>Lớp:</strong> {user.class_name || 'N/A'}
            </div>
            <div className="mb-2">
              <strong>Chuyên ngành:</strong> {user.major || 'N/A'}
            </div>
            <div className="mb-2">
              <strong>Năm nhập học:</strong> {user.enrollment_year || 'N/A'}
            </div>
            <div className="mb-2">
              <strong>Ngày tạo:</strong> <FaCalendarAlt className="me-1" /> {formatDate(user.created_at)}
            </div>
            <div className="mb-2">
              <strong>Đăng nhập lần cuối:</strong> {user.last_login ? formatDate(user.last_login) : 'Chưa bao giờ'}
            </div>
            <div className="mb-2">
              <strong>Số lần đăng nhập:</strong> {user.login_count || 0}
            </div>
          </Col>
        </Row>

        {stats && (
          <>
            <hr />
            <h6 className="text-muted mb-3">Thống kê bài nộp</h6>
            <Row>
              <Col md={3}>
                <div className="text-center p-3 border rounded">
                  <div className="text-muted small">Tổng số bài nộp</div>
                  <div className="h4 mb-0">{formatNumber(stats.total_submissions)}</div>
                </div>
              </Col>
              <Col md={3}>
                <div className="text-center p-3 border rounded">
                  <div className="text-muted small">Đã chấp nhận</div>
                  <div className="h4 mb-0 text-success">{formatNumber(stats.accepted_submissions)}</div>
                </div>
              </Col>
              <Col md={3}>
                <div className="text-center p-3 border rounded">
                  <div className="text-muted small">Bài đã giải</div>
                  <div className="h4 mb-0 text-primary">{formatNumber(stats.solved_problems)}</div>
                </div>
              </Col>
              <Col md={3}>
                <div className="text-center p-3 border rounded">
                  <div className="text-muted small">Tỷ lệ chấp nhận</div>
                  <div className="h4 mb-0">{stats.acceptance_rate.toFixed(1)}%</div>
                </div>
              </Col>
            </Row>

            <h6 className="text-muted mt-4 mb-3">Thống kê đạo văn</h6>
            <Row>
              <Col md={4}>
                <div className="text-center p-3 border rounded">
                  <div className="text-muted small">Bài nộp bị gắn cờ</div>
                  <div className="h4 mb-0 text-warning">{stats.plagiarism.flagged_submissions}</div>
                </div>
              </Col>
              <Col md={4}>
                <div className="text-center p-3 border rounded">
                  <div className="text-muted small">Rủi ro cao</div>
                  <div className="h4 mb-0 text-danger">{stats.plagiarism.high_risk_submissions}</div>
                </div>
              </Col>
              <Col md={4}>
                <div className="text-center p-3 border rounded">
                  <div className="text-muted small">Mức độ rủi ro</div>
                  <div className="h4 mb-0">
                    <Badge bg={getRiskLevelColor(stats.plagiarism.risk_level)}>
                      {stats.plagiarism.risk_level === 'HIGH' ? 'CAO' :
                       stats.plagiarism.risk_level === 'MEDIUM' ? 'TRUNG BÌNH' :
                       stats.plagiarism.risk_level === 'LOW' ? 'THẤP' : 'KHÔNG'}
                    </Badge>
                  </div>
                </div>
              </Col>
            </Row>
          </>
        )}
      </Card.Body>
    </Card>
  );
};

export default UserDetail;