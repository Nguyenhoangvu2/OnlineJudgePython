// frontend/src/pages/plagiarism/PlagiarismReport.tsx

import React, { useEffect, useState } from 'react';
import { Container, Row, Col, Card, Table, Badge, Button, Form, Alert, Spinner, Pagination } from 'react-bootstrap';
import { useParams, useNavigate } from 'react-router-dom';
import { FaArrowLeft, FaChartLine, FaEye, FaCheckCircle, FaExclamationTriangle } from 'react-icons/fa';
import { usePlagiarismStore } from '../../store/plagiarismStore';
import { showToast } from '../../components/Common/Toast';
import { formatDate, formatRelativeTime } from '../../utils/formatters';
import type { PlagiarismLevel } from '../../types/plagiarism';

export const PlagiarismReport: React.FC = () => {
  const { problemId } = useParams<{ problemId: string }>();
  const navigate = useNavigate();
  
  const {
    summary,
    reports,
    pagination,
    isLoading,
    error,
    fetchReports,
    runDetection,
    clearError,
  } = usePlagiarismStore();
  
  const [threshold, setThreshold] = useState(0.7);
  const [showDetails, setShowDetails] = useState<number | null>(null);
  const [detecting, setDetecting] = useState(false);
  const [detectionError, setDetectionError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const pageSize = 20;

  useEffect(() => {
    if (problemId) {
      fetchReports(parseInt(problemId), { threshold, page, page_size: pageSize });
    }
  }, [problemId, threshold, page, pageSize, fetchReports]);

  const handleRunDetection = async () => {
    if (!problemId) return;
    
    setDetecting(true);
    setDetectionError(null);
    
    try {
      const result = await runDetection(parseInt(problemId), undefined, threshold);
      if (result) {
        showToast({ message: 'Đã bắt đầu phát hiện đạo văn', type: 'success' });
        // Poll for results
        let retries = 0;
        const interval = setInterval(async () => {
          await fetchReports(parseInt(problemId), { threshold, page, page_size: pageSize });
          retries++;
          if (retries > 10 || (summary && summary.total_pairs_checked > 0)) {
            clearInterval(interval);
            setDetecting(false);
          }
        }, 3000);
      } else {
        setDetectionError('Không thể bắt đầu quá trình phát hiện đạo văn');
        showToast({ message: 'Không thể bắt đầu phát hiện đạo văn', type: 'error' });
      }
    } catch (error) {
      setDetectionError('Có lỗi xảy ra khi chạy phát hiện đạo văn');
      showToast({ message: 'Có lỗi xảy ra', type: 'error' });
    } finally {
      setDetecting(false);
    }
  };

  const getRiskBadge = (level: PlagiarismLevel) => {
    const config: Record<PlagiarismLevel, { color: string; label: string }> = {
      very_high: { color: 'danger', label: 'NGHIÊM TRỌNG' },
      high: { color: 'danger', label: 'CAO' },
      medium: { color: 'warning', label: 'TRUNG BÌNH' },
      low: { color: 'info', label: 'THẤP' },
      none: { color: 'success', label: 'KHÔNG' },
    };
    const { color, label } = config[level] || { color: 'secondary', label: String(level).toUpperCase() };
    return <Badge bg={color}>{label}</Badge>;
  };

  const getSimilarityColor = (score: number) => {
    if (score >= 0.7) return 'text-danger fw-bold';
    if (score >= 0.5) return 'text-warning fw-bold';
    if (score >= 0.3) return 'text-info';
    return 'text-secondary';
  };

  const formatSimilarityPercentage = (score: number) => {
    return Math.round(score * 100);
  };

  // ✅ SỬA: Tính toán repeat offenders từ reports (dùng username_1, username_2 thay vì user_id)
  const repeatOffenders = () => {
    const offenderCount: Record<string, { username: string; count: number }> = {};
    reports.forEach((report) => {
      // Dùng username làm key vì không có user_id trong interface
      if (report.username_1) {
        const key = report.username_1;
        offenderCount[key] = offenderCount[key] || { username: report.username_1, count: 0 };
        offenderCount[key].count++;
      }
      if (report.username_2) {
        const key = report.username_2;
        offenderCount[key] = offenderCount[key] || { username: report.username_2, count: 0 };
        offenderCount[key].count++;
      }
    });
    return Object.values(offenderCount)
      .filter(o => o.count >= 2)
      .sort((a, b) => b.count - a.count)
      .map((o, idx) => ({ ...o, id: idx }));
  };

  const offenders = repeatOffenders();

  // Loading state
  if (isLoading && !summary) {
    return (
      <Container className="py-5 text-center">
        <Spinner animation="border" variant="primary" />
        <p className="mt-3 text-muted">Đang tải báo cáo đạo văn...</p>
      </Container>
    );
  }

  // Error state
  if (error) {
    return (
      <Container className="py-5">
        <Alert variant="danger" onClose={clearError} dismissible>
          <FaExclamationTriangle className="me-2" />
          {error}
        </Alert>
        <Button variant="outline-primary" onClick={() => navigate(-1)}>
          <FaArrowLeft className="me-1" />
          Quay lại
        </Button>
      </Container>
    );
  }

  return (
    <Container fluid className="py-4">
      {/* Header */}
      <Row className="mb-4">
        <Col>
          <div className="d-flex justify-content-between align-items-center flex-wrap gap-3">
            <div>
              <Button
                variant="outline-secondary"
                size="sm"
                onClick={() => navigate(-1)}
                className="mb-2"
              >
                <FaArrowLeft className="me-1" />
                Quay lại
              </Button>
              <h2 className="mb-1">Báo cáo đạo văn</h2>
              <p className="text-muted mb-0">
                {summary?.problem_title || `Bài tập #${problemId}`}
              </p>
            </div>
            <Button
              variant="primary"
              onClick={handleRunDetection}
              disabled={detecting}
            >
              {detecting ? (
                <>
                  <Spinner as="span" animation="border" size="sm" className="me-2" />
                  Đang quét...
                </>
              ) : (
                <>
                  <FaChartLine className="me-2" />
                  Chạy phát hiện
                </>
              )}
            </Button>
          </div>
        </Col>
      </Row>

      {/* Detection Error */}
      {detectionError && (
        <Row className="mb-4">
          <Col>
            <Alert variant="danger" onClose={() => setDetectionError(null)} dismissible>
              {detectionError}
            </Alert>
          </Col>
        </Row>
      )}

      {/* Settings */}
      <Row className="mb-4">
        <Col md={4}>
          <Card className="shadow-sm">
            <Card.Body>
              <Form.Label>Ngưỡng tương đồng</Form.Label>
              <Form.Range
                min={0.3}
                max={0.9}
                step={0.05}
                value={threshold}
                onChange={(e) => setThreshold(parseFloat(e.target.value))}
              />
              <div className="d-flex justify-content-between mt-2">
                <span className="text-muted small">Thấp hơn = Nhiều phát hiện hơn</span>
                <span className="fw-bold">{Math.round(threshold * 100)}%</span>
                <span className="text-muted small">Cao hơn = Chính xác hơn</span>
              </div>
            </Card.Body>
          </Card>
        </Col>
        <Col md={8}>
          <Card className="shadow-sm">
            <Card.Body>
              <div className="d-flex justify-content-around text-center flex-wrap gap-3">
                <div>
                  <div className="h4 mb-0 text-primary">{summary?.total_submissions || 0}</div>
                  <small className="text-muted">Bài nộp đã kiểm tra</small>
                </div>
                <div>
                  <div className="h4 mb-0 text-warning">{summary?.total_pairs_checked || 0}</div>
                  <small className="text-muted">Cặp đã kiểm tra</small>
                </div>
                <div>
                  <div className="h4 mb-0 text-danger">
                    {summary?.plagiarism_rate?.toFixed(1) || 0}%
                  </div>
                  <small className="text-muted">Tỷ lệ đạo văn</small>
                </div>
                <div>
                  <div className="h4 mb-0 text-danger">{summary?.high_risk_count || 0}</div>
                  <small className="text-muted">Rủi ro cao</small>
                </div>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Repeat Offenders - ✅ SỬA: dùng id thay vì user_id */}
      {offenders.length > 0 && (
        <Row className="mb-4">
          <Col>
            <Card className="shadow-sm">
              <Card.Header className="bg-white border-bottom">
                <strong>⚠️ Vi phạm nhiều lần</strong>
              </Card.Header>
              <Card.Body className="p-0">
                <div className="table-responsive">
                  <Table hover className="mb-0">
                    <thead className="table-light">
                      <tr>
                        <th>Sinh viên</th>
                        <th>Số lần vi phạm</th>
                        <th>Thao tác</th>
                      </tr>
                    </thead>
                    <tbody>
                      {offenders.map((offender) => (
                        <tr key={offender.id}>
                          <td>
                            <strong>{offender.username}</strong>
                          </td>
                          <td>
                            <Badge bg="danger">{offender.count} vi phạm</Badge>
                          </td>
                          <td>
                            <Button
                              variant="outline-primary"
                              size="sm"
                              onClick={() => navigate(`/admin/users?search=${encodeURIComponent(offender.username)}`)}
                            >
                              <FaEye className="me-1" />
                              Xem sinh viên
                            </Button>
                          </td>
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

      {/* Suspicious Pairs */}
      <Row>
        <Col>
          <Card className="shadow-sm">
            <Card.Header className="bg-white border-bottom d-flex justify-content-between align-items-center">
              <strong>Cặp bài nộp đáng ngờ</strong>
              <small className="text-muted">
                {reports.length} cặp được tìm thấy
              </small>
            </Card.Header>
            <Card.Body className="p-0">
              {reports.length === 0 ? (
                <div className="text-center py-5 text-muted">
                  <FaCheckCircle size={40} className="mb-3 text-success" />
                  <p>Không phát hiện đạo văn với ngưỡng hiện tại</p>
                  <small>Thử giảm ngưỡng để xem thêm kết quả</small>
                </div>
              ) : (
                <>
                  <div className="table-responsive">
                    <Table hover className="mb-0">
                      <thead className="table-light">
                        <tr>
                          <th>Sinh viên 1</th>
                          <th>Sinh viên 2</th>
                          <th>Độ tương đồng</th>
                          <th>Mức độ rủi ro</th>
                          <th>Phát hiện lúc</th>
                          <th>Thao tác</th>
                        </tr>
                      </thead>
                      <tbody>
                        {reports.map((report, idx) => {
                          const similarityPercentage = formatSimilarityPercentage(report.similarity_score);
                          return (
                            <React.Fragment key={report.id}>
                              <tr
                                style={{ cursor: 'pointer' }}
                                onClick={() => setShowDetails(showDetails === idx ? null : idx)}
                              >
                                <td>
                                  <strong>{report.username_1 || `User #${report.submission_id_1}`}</strong>
                                  <br />
                                  <small className="text-muted">ID: {report.submission_id_1}</small>
                                </td>
                                <td>
                                  <strong>{report.username_2 || `User #${report.submission_id_2}`}</strong>
                                  <br />
                                  <small className="text-muted">ID: {report.submission_id_2}</small>
                                </td>
                                <td className={getSimilarityColor(report.similarity_score)}>
                                  <strong>{similarityPercentage}%</strong>
                                </td>
                                <td>{getRiskBadge(report.level)}</td>
                                <td className="text-muted small">
                                  {formatRelativeTime(report.detected_at)}
                                </td>
                                <td>
                                  <Button
                                    variant="outline-secondary"
                                    size="sm"
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      setShowDetails(showDetails === idx ? null : idx);
                                    }}
                                  >
                                    <FaEye className="me-1" />
                                    Chi tiết
                                  </Button>
                                </td>
                              </tr>
                              {showDetails === idx && (
                                <tr>
                                  <td colSpan={6} className="bg-light">
                                    <div className="p-3">
                                      <Row>
                                        <Col md={6}>
                                          <strong>Bài nộp #{report.submission_id_1}</strong>
                                          <div className="text-muted small mt-1">
                                            Nộp lúc: {formatDate(report.detected_at)}
                                          </div>
                                          <Button
                                            variant="outline-primary"
                                            size="sm"
                                            className="mt-2"
                                            onClick={() => navigate(`/submissions/${report.submission_id_1}`)}
                                          >
                                            Xem bài nộp
                                          </Button>
                                        </Col>
                                        <Col md={6}>
                                          <strong>Bài nộp #{report.submission_id_2}</strong>
                                          <div className="text-muted small mt-1">
                                            Nộp lúc: {formatDate(report.detected_at)}
                                          </div>
                                          <Button
                                            variant="outline-primary"
                                            size="sm"
                                            className="mt-2"
                                            onClick={() => navigate(`/submissions/${report.submission_id_2}`)}
                                          >
                                            Xem bài nộp
                                          </Button>
                                        </Col>
                                      </Row>
                                      <hr />
                                      <div className="text-muted small">
                                        <strong>Phương pháp phát hiện:</strong> Phân tích tương đồng dựa trên AST (Cây cú pháp trừu tượng)
                                        <br />
                                        <strong>Độ tương đồng cấu trúc:</strong> {report.structure_similarity ? Math.round(report.structure_similarity * 100) : 'N/A'}%
                                        {report.token_similarity && (
                                          <> | <strong>Token similarity:</strong> {Math.round(report.token_similarity * 100)}%</>
                                        )}
                                      </div>
                                    </div>
                                  </td>
                                </tr>
                              )}
                            </React.Fragment>
                          );
                        })}
                      </tbody>
                    </Table>
                  </div>
                  
                  {/* Pagination */}
                  {pagination && pagination.total_pages > 1 && (
                    <div className="d-flex justify-content-center p-3">
                      <Pagination>
                        <Pagination.Prev 
                          onClick={() => setPage(p => Math.max(1, p - 1))}
                          disabled={page === 1}
                        />
                        {[...Array(Math.min(5, pagination.total_pages))].map((_, i) => {
                          let pageNum = page;
                          if (pagination.total_pages <= 5) {
                            pageNum = i + 1;
                          } else if (page <= 3) {
                            pageNum = i + 1;
                          } else if (page >= pagination.total_pages - 2) {
                            pageNum = pagination.total_pages - 4 + i;
                          } else {
                            pageNum = page - 2 + i;
                          }
                          return (
                            <Pagination.Item
                              key={pageNum}
                              active={pageNum === page}
                              onClick={() => setPage(pageNum)}
                            >
                              {pageNum}
                            </Pagination.Item>
                          );
                        })}
                        <Pagination.Next
                          onClick={() => setPage(p => Math.min(pagination.total_pages, p + 1))}
                          disabled={page === pagination.total_pages}
                        />
                      </Pagination>
                    </div>
                  )}
                </>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Info Alert */}
      <Row className="mt-4">
        <Col>
          <Alert variant="info" className="small">
            <strong>Về tính năng phát hiện đạo văn:</strong> Hệ thống này sử dụng phân tích AST (Cây cú pháp trừu tượng) 
            để so sánh cấu trúc mã nguồn, có khả năng chống lại việc đổi tên biến và thay đổi định dạng mã. 
            Điểm tương đồng thể hiện mức độ giống nhau về cấu trúc giữa các bài giải.
          </Alert>
        </Col>
      </Row>
    </Container>
  );
};

export default PlagiarismReport;