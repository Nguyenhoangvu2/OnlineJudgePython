// frontend/src/pages/submissions/SubmissionDetail.tsx

import React, { useEffect, useState } from 'react';
import { Container, Row, Col, Card, Badge, Button, Alert, Table } from 'react-bootstrap';
import { Link, useParams, useNavigate } from 'react-router-dom';
import { FaArrowLeft, FaCode, FaCopy, FaDownload, FaCheckCircle, FaTimesCircle } from 'react-icons/fa';
import { useSubmissionStore } from '../../store/submissionStore';
import { useAuthStore } from '../../store/authStore';
import { Loading, showToast } from '../../components/Common';
import { MonacoEditor } from '../../components/CodeEditor/MonacoEditor';
import { formatDate, formatRelativeTime, getSubmissionStatusDisplay } from '../../utils/formatters';

export const SubmissionDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuthStore();
  const { currentSubmission, isLoading, fetchSubmissionById } = useSubmissionStore();
  const [showFullCode, setShowFullCode] = useState(false);

  useEffect(() => {
    if (id) {
      fetchSubmissionById(parseInt(id));
    }
  }, [id]);

  const handleCopyCode = () => {
    if (currentSubmission?.code) {
      navigator.clipboard.writeText(currentSubmission.code);
      showToast({ message: 'Đã sao chép mã!', type: 'success' });
    }
  };

  const handleDownloadCode = () => {
    if (currentSubmission?.code) {
      const blob = new Blob([currentSubmission.code], { type: 'text/plain' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `submission_${id}.py`;
      a.click();
      URL.revokeObjectURL(url);
    }
  };

  const getStatusBadge = (status: string) => {
    const display = getSubmissionStatusDisplay(status);
    return <Badge bg={display.color} className="px-3 py-2">{display.label}</Badge>;
  };

  const getScoreColor = (score: number) => {
    if (score === 100) return 'success';
    if (score >= 70) return 'warning';
    return 'danger';
  };

  if (isLoading || !currentSubmission) {
    return <Loading fullScreen text="Đang tải bài nộp..." />;
  }

  // Kiểm tra quyền truy cập
  if (currentSubmission.user_id !== user?.id && user?.role !== 'admin' && user?.role !== 'teacher') {
    return (
      <Container className="py-5">
        <Alert variant="danger">
          <FaTimesCircle className="me-2" />
          Bạn không có quyền xem bài nộp này.
        </Alert>
        <Button variant="outline-secondary" onClick={() => navigate('/submissions')}>
          <FaArrowLeft className="me-1" />
          Quay lại danh sách bài nộp
        </Button>
      </Container>
    );
  }

  const isAccepted = currentSubmission.status === 'accepted';

  return (
    <Container fluid className="py-4">
      {/* Nút Quay lại */}
      <Row className="mb-3">
        <Col>
          <Button variant="outline-secondary" size="sm" onClick={() => navigate('/submissions')}>
            <FaArrowLeft className="me-1" />
            Quay lại danh sách bài nộp
          </Button>
        </Col>
      </Row>

      {/* Header */}
      <Row className="mb-4">
        <Col>
          <div className="d-flex justify-content-between align-items-start flex-wrap gap-3">
            <div>
              <h2 className="mb-2">Bài nộp #{currentSubmission.id}</h2>
              <div className="d-flex gap-2 flex-wrap">
                {getStatusBadge(currentSubmission.status)}
                <Badge bg={getScoreColor(currentSubmission.score)} className="px-3 py-2">
                  Điểm: {Math.round(currentSubmission.score)}%
                </Badge>
                {currentSubmission.execution_time && (
                  <Badge bg="info" className="px-3 py-2">
                    Thời gian: {currentSubmission.execution_time}ms
                  </Badge>
                )}
                {currentSubmission.memory_used && (
                  <Badge bg="info" className="px-3 py-2">
                    Bộ nhớ: {currentSubmission.memory_used} KB
                  </Badge>
                )}
              </div>
            </div>
            <div className="d-flex gap-2">
              <Button variant="outline-primary" size="sm" onClick={handleCopyCode}>
                <FaCopy className="me-1" />
                Sao chép mã
              </Button>
              <Button variant="outline-secondary" size="sm" onClick={handleDownloadCode}>
                <FaDownload className="me-1" />
                Tải xuống
              </Button>
            </div>
          </div>
        </Col>
      </Row>

      {/* Thông báo kết quả */}
      {isAccepted ? (
        <Row className="mb-4">
          <Col>
            <Alert variant="success">
              <FaCheckCircle className="me-2" />
              <strong>Chấp nhận!</strong> Bài giải của bạn đã vượt qua tất cả các bộ test.
            </Alert>
          </Col>
        </Row>
      ) : currentSubmission.status === 'wrong_answer' && (
        <Row className="mb-4">
          <Col>
            <Alert variant="danger">
              <FaTimesCircle className="me-2" />
              <strong>Sai kết quả</strong> Bài giải của bạn cho ra kết quả sai ở một số bộ test.
            </Alert>
          </Col>
        </Row>
      )}

      {/* Thông tin bài tập & Người dùng */}
      <Row className="mb-4">
        <Col md={6}>
          <Card className="shadow-sm h-100">
            <Card.Header className="bg-white border-bottom">
              <strong>Thông tin bài tập</strong>
            </Card.Header>
            <Card.Body>
              <div className="mb-2">
                <strong>Bài tập:</strong>{' '}
                <Link to={`/problems/${currentSubmission.problem_id}`}>
                  {currentSubmission.problem_title || `Bài tập #${currentSubmission.problem_id}`}
                </Link>
              </div>
              <div className="mb-2">
                <strong>Số bộ test vượt qua:</strong>{' '}
                {currentSubmission.passed_testcases} / {currentSubmission.total_testcases}
              </div>
              {currentSubmission.error_message && (
                <div className="mt-2">
                  <strong>Thông báo lỗi:</strong>
                  <pre className="bg-dark text-danger p-2 rounded mt-1 mb-0" style={{ fontSize: '12px' }}>
                    <code>{currentSubmission.error_message}</code>
                  </pre>
                </div>
              )}
            </Card.Body>
          </Card>
        </Col>
        <Col md={6}>
          <Card className="shadow-sm h-100">
            <Card.Header className="bg-white border-bottom">
              <strong>Thông tin bài nộp</strong>
            </Card.Header>
            <Card.Body>
              <div className="mb-2">
                <strong>Ngôn ngữ:</strong> {currentSubmission.language || 'Python'}
              </div>
              <div className="mb-2">
                <strong>Nộp lúc:</strong> {formatDate(currentSubmission.submitted_at)}
              </div>
              <div className="mb-2">
                <strong>Thời gian tương đối:</strong> {formatRelativeTime(currentSubmission.submitted_at)}
              </div>
              {currentSubmission.judged_at && (
                <div className="mb-2">
                  <strong>Chấm lúc:</strong> {formatDate(currentSubmission.judged_at)}
                </div>
              )}
              <div className="mb-2">
                <strong>Độ dài mã:</strong> {currentSubmission.code?.length || 0} ký tự
              </div>
              {currentSubmission.plagiarism_score && (
                <div className="mb-2">
                  <strong>Điểm đạo văn:</strong>{' '}
                  <Badge bg="warning" text="dark">
                    {(currentSubmission.plagiarism_score * 100).toFixed(1)}%
                  </Badge>
                </div>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Bảng kết quả test */}
      {currentSubmission.test_results && currentSubmission.test_results.length > 0 && (
        <Row className="mb-4">
          <Col>
            <Card className="shadow-sm">
              <Card.Header className="bg-white border-bottom">
                <strong>Kết quả bộ test</strong>
              </Card.Header>
              <Card.Body className="p-0">
                <div className="table-responsive">
                  <Table hover size="sm" className="mb-0">
                    <thead className="table-light">
                      <tr>
                        <th>#</th>
                        <th>Trạng thái</th>
                        <th>Thời gian (ms)</th>
                        <th>Bộ nhớ (KB)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {currentSubmission.test_results.map((result, idx) => (
                        <tr key={idx}>
                          <td>{idx + 1}</td>
                          <td>
                            <Badge bg={result.passed ? 'success' : 'danger'}>
                              {result.passed ? 'Đạt' : 'Không đạt'}
                            </Badge>
                          </td>
                          <td>{result.execution_time?.toFixed(2) || '-'}</td>
                          <td>{result.memory_used || '-'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </Table>
                </div>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      )}

      {/* Phần mã nguồn */}
      <Row>
        <Col>
          <Card className="shadow-sm">
            <Card.Header className="bg-white border-bottom d-flex justify-content-between align-items-center">
              <strong>Mã nguồn</strong>
              <Button
                variant="link"
                size="sm"
                onClick={() => setShowFullCode(!showFullCode)}
                className="text-decoration-none"
              >
                {showFullCode ? 'Thu gọn' : 'Xem toàn bộ mã'}
              </Button>
            </Card.Header>
            <Card.Body className="p-0">
              {showFullCode ? (
                <MonacoEditor
                  code={currentSubmission.code}
                  onChange={() => {}}
                  language="python"
                  readOnly={true}
                  height="400px"
                  showToolbar={false}
                />
              ) : (
                <pre className="bg-dark text-light p-3 mb-0" style={{ maxHeight: '300px', overflow: 'auto' }}>
                  <code>{currentSubmission.code.slice(0, 1000)}{currentSubmission.code.length > 1000 && '...'}</code>
                </pre>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default SubmissionDetail;