// frontend/src/pages/submissions/SubmissionList.tsx

import React, { useEffect, useState } from 'react';
import { Container, Row, Col, Card, Table, Badge, Form, Button } from 'react-bootstrap';
import { Link, useNavigate } from 'react-router-dom';
import { FaCode, FaFilter, FaTimes } from 'react-icons/fa';
import { useSubmissionStore } from '../../store/submissionStore';
import { useAuthStore } from '../../store/authStore';
import { Pagination } from '../../components/Common';
import { formatDate, formatRelativeTime, getSubmissionStatusDisplay } from '../../utils/formatters';

export const SubmissionList: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuthStore();
  const { submissions, total, page, pageSize, totalPages, isLoading, fetchSubmissions, setPage } = useSubmissionStore();
  
  const [statusFilter, setStatusFilter] = useState('');
  const [problemFilter, setProblemFilter] = useState('');
  const [showFilters, setShowFilters] = useState(false);

  useEffect(() => {
    fetchSubmissions({
      page,
      page_size: pageSize,
      status: statusFilter || undefined,
      problem_id: problemFilter ? parseInt(problemFilter) : undefined,
    });
  }, [page, pageSize, statusFilter, problemFilter]);

  const handleViewSubmission = (id: number) => {
    navigate(`/submissions/${id}`);
  };

  const getStatusBadge = (status: string) => {
    const display = getSubmissionStatusDisplay(status);
    return <Badge bg={display.color}>{display.label}</Badge>;
  };

  const clearFilters = () => {
    setStatusFilter('');
    setProblemFilter('');
    setPage(1);
  };

  const hasActiveFilters = statusFilter !== '' || problemFilter !== '';

  return (
    <Container fluid className="py-4">
      {/* Header */}
      <Row className="mb-4">
        <Col>
          <h2 className="mb-1">Bài nộp của tôi</h2>
          <p className="text-muted">Xem tất cả bài nộp mã của bạn và kết quả tương ứng</p>
        </Col>
      </Row>

      {/* Bộ lọc */}
      <Row className="mb-4">
        <Col>
          <div className="d-flex gap-2 flex-wrap">
            <Button 
              variant="outline-secondary" 
              size="sm" 
              onClick={() => setShowFilters(!showFilters)}
            >
              <FaFilter className="me-1" />
              Bộ lọc
            </Button>
            {hasActiveFilters && (
              <Button variant="outline-danger" size="sm" onClick={clearFilters}>
                <FaTimes className="me-1" />
                Xóa bộ lọc
              </Button>
            )}
          </div>
        </Col>
      </Row>

      {/* Bảng bộ lọc */}
      {showFilters && (
        <Row className="mb-4">
          <Col md={4}>
            <Form.Group>
              <Form.Label>Trạng thái</Form.Label>
              <Form.Select
                value={statusFilter}
                onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
              >
                <option value="">Tất cả trạng thái</option>
                <option value="pending">Đang chờ</option>
                <option value="judging">Đang chấm</option>
                <option value="accepted">Chấp nhận</option>
                <option value="wrong_answer">Sai kết quả</option>
                <option value="time_limit_exceeded">Quá thời gian</option>
                <option value="memory_limit_exceeded">Quá bộ nhớ</option>
                <option value="runtime_error">Lỗi thực thi</option>
                <option value="compilation_error">Lỗi biên dịch</option>
                <option value="internal_error">Lỗi hệ thống</option>
              </Form.Select>
            </Form.Group>
          </Col>
          <Col md={4}>
            <Form.Group>
              <Form.Label>ID Bài tập</Form.Label>
              <Form.Control
                type="number"
                placeholder="Nhập ID bài tập"
                value={problemFilter}
                onChange={(e) => { setProblemFilter(e.target.value); setPage(1); }}
              />
            </Form.Group>
          </Col>
        </Row>
      )}

      {/* Thống kê */}
      <Row className="mb-3">
        <Col>
          <p className="text-muted">
            Hiển thị <strong>{submissions.length}</strong> trong số <strong>{total}</strong> bài nộp
          </p>
        </Col>
      </Row>

      {/* Bảng bài nộp */}
      <Row>
        <Col>
          <Card className="shadow-sm">
            <Card.Body className="p-0">
              <div className="table-responsive">
                <Table hover className="mb-0">
                  <thead className="table-light">
                    <tr>
                      <th>ID</th>
                      <th>Bài tập</th>
                      <th>Trạng thái</th>
                      <th>Điểm</th>
                      <th>Thời gian</th>
                      <th>Bộ nhớ</th>
                      <th>Nộp lúc</th>
                    </tr>
                  </thead>
                  <tbody>
                    {isLoading ? (
                      <tr>
                        <td colSpan={7} className="text-center py-5">
                          <div className="spinner-border text-primary" role="status">
                            <span className="visually-hidden">Đang tải...</span>
                          </div>
                        </td>
                      </tr>
                    ) : submissions.length === 0 ? (
                      <tr>
                        <td colSpan={7} className="text-center py-5 text-muted">
                          <FaCode size={40} className="mb-3 opacity-50" />
                          <p className="mb-2">Chưa có bài nộp nào</p>
                          <Link to="/problems" className="btn btn-primary btn-sm">
                            Duyệt bài tập
                          </Link>
                        </td>
                      </tr>
                    ) : (
                      submissions.map((sub) => (
                        <tr 
                          key={sub.id} 
                          style={{ cursor: 'pointer' }}
                          onClick={() => handleViewSubmission(sub.id)}
                          className="align-middle"
                        >
                          <td className="fw-mono">#{sub.id}</td>
                          <td>
                            <Link 
                              to={`/problems/${sub.problem_id}`} 
                              onClick={(e) => e.stopPropagation()}
                              className="text-decoration-none fw-medium"
                            >
                              {sub.problem_title || `Bài tập #${sub.problem_id}`}
                            </Link>
                          </td>
                          <td>{getStatusBadge(sub.status)}</td>
                          <td className="fw-semibold">{Math.round(sub.score)}%</td>
                          <td className="text-muted">{sub.execution_time ? `${sub.execution_time}ms` : '-'}</td>
                          <td className="text-muted">{sub.memory_used ? `${sub.memory_used} KB` : '-'}</td>
                          <td className="text-muted" title={formatDate(sub.submitted_at)}>
                            {formatRelativeTime(sub.submitted_at)}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </Table>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Phân trang */}
      {totalPages > 1 && (
        <Row className="mt-4">
          <Col>
            <Pagination
              currentPage={page}
              totalPages={totalPages}
              onPageChange={setPage}
            />
          </Col>
        </Row>
      )}
    </Container>
  );
};

export default SubmissionList;