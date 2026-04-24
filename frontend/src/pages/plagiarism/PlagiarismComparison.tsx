// frontend/src/pages/plagiarism/PlagiarismComparison.tsx

import React, { useEffect, useState } from 'react';
import { Container, Row, Col, Card, Button, Form, Alert, Spinner, Table, Badge } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';
import { FaArrowLeft, FaChartBar, FaCode, FaFileAlt, FaSync, FaExclamationTriangle } from 'react-icons/fa';
import { useStatsStore } from '../../store/statsStore';
import { useProblemStore } from '../../store/problemStore';
import { showToast } from '../../components/Common/Toast';

export const PlagiarismComparison: React.FC = () => {
  const navigate = useNavigate();
  const { problems, fetchProblems, isLoading: problemsLoading } = useProblemStore();
  const { plagiarismComparison, comparePlagiarismMethods, isLoading } = useStatsStore();
  
  const [selectedProblemId, setSelectedProblemId] = useState<number | undefined>(undefined);
  const [sampleSize, setSampleSize] = useState(50);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadProblems = async () => {
      try {
        await fetchProblems({ page: 1, page_size: 100 });
      } catch (err) {
        setError('Không thể tải danh sách bài tập');
        showToast({ message: 'Không thể tải danh sách bài tập', type: 'error' });
      }
    };
    loadProblems();
  }, [fetchProblems]);

  const handleCompare = async () => {
    if (!selectedProblemId) {
      showToast({ message: 'Vui lòng chọn một bài tập', type: 'warning' });
      return;
    }
    
    setError(null);
    try {
      await comparePlagiarismMethods(selectedProblemId, sampleSize);
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || 'Có lỗi xảy ra khi so sánh';
      setError(errorMsg);
      showToast({ message: errorMsg, type: 'error' });
    }
  };

  const getMethodBadge = (precision: number) => {
    if (precision >= 80) return 'success';
    if (precision >= 60) return 'warning';
    return 'danger';
  };

  const comparison = plagiarismComparison;

  // Kiểm tra dữ liệu đầy đủ
  const hasValidData = comparison && comparison.ast_method && comparison.text_method;

  // Kiểm tra có bài nộp không
  const hasNoSubmissions = comparison && comparison.total_comparisons === 0;

  return (
    <Container fluid className="py-4">
      {/* Header */}
      <Row className="mb-4">
        <Col>
          <Button
            variant="outline-secondary"
            size="sm"
            onClick={() => navigate(-1)}
            className="mb-2"
          >
            <FaArrowLeft className="me-1" />
            Quay lại
          </Button>
          <h2 className="mb-1">So sánh phương pháp: AST vs Dựa trên văn bản</h2>
          <p className="text-muted">
            So sánh hiệu quả của phương pháp phát hiện đạo văn dựa trên AST và dựa trên văn bản
          </p>
        </Col>
      </Row>

      {/* Error Alert */}
      {error && (
        <Row className="mb-4">
          <Col>
            <Alert variant="danger" onClose={() => setError(null)} dismissible>
              <FaExclamationTriangle className="me-2" />
              {error}
            </Alert>
          </Col>
        </Row>
      )}

      {/* Cài đặt */}
      <Row className="mb-4">
        <Col md={6}>
          <Card className="shadow-sm">
            <Card.Body>
              <Form.Group className="mb-3">
                <Form.Label>Chọn bài tập</Form.Label>
                <Form.Select
                  value={selectedProblemId || ''}
                  onChange={(e) => setSelectedProblemId(e.target.value ? parseInt(e.target.value) : undefined)}
                  disabled={problemsLoading}
                >
                  <option value="">-- Chọn một bài tập --</option>
                  {problems.map((problem) => (
                    <option key={problem.id} value={problem.id}>
                      {problem.title} (ID: {problem.id})
                    </option>
                  ))}
                </Form.Select>
                {problemsLoading && (
                  <Form.Text className="text-muted">
                    <Spinner as="span" animation="border" size="sm" className="me-1" />
                    Đang tải danh sách bài tập...
                  </Form.Text>
                )}
              </Form.Group>
              <Form.Group className="mb-3">
                <Form.Label>Kích thước mẫu: {sampleSize} bài nộp</Form.Label>
                <Form.Range
                  min={10}
                  max={200}
                  step={10}
                  value={sampleSize}
                  onChange={(e) => setSampleSize(parseInt(e.target.value))}
                />
                <div className="d-flex justify-content-between">
                  <span className="text-muted small">Nhỏ hơn = Nhanh hơn</span>
                  <span className="text-muted small">Lớn hơn = Chính xác hơn</span>
                </div>
              </Form.Group>
              <div className="d-flex gap-2">
                <Button
                  variant="primary"
                  onClick={handleCompare}
                  disabled={isLoading || !selectedProblemId}
                  className="flex-grow-1"
                >
                  {isLoading ? (
                    <>
                      <Spinner as="span" animation="border" size="sm" className="me-2" />
                      Đang phân tích...
                    </>
                  ) : (
                    <>
                      <FaChartBar className="me-2" />
                      So sánh phương pháp
                    </>
                  )}
                </Button>
                <Button
                  variant="outline-secondary"
                  onClick={handleCompare}
                  disabled={isLoading || !selectedProblemId}
                >
                  <FaSync />
                </Button>
              </div>
            </Card.Body>
          </Card>
        </Col>
        <Col md={6}>
          <Card className="shadow-sm h-100">
            <Card.Body>
              <h6 className="mb-3">📖 So sánh này là gì?</h6>
              <p className="small text-muted">
                Tính năng này so sánh hai phương pháp phát hiện đạo văn:
              </p>
              <ul className="small text-muted">
                <li>
                  <strong>Phát hiện dựa trên AST:</strong> Phân tích Cây cú pháp trừu tượng của mã nguồn,
                  bỏ qua tên biến, chú thích và định dạng. Tốt hơn trong việc phát hiện các điểm tương đồng
                  về cấu trúc.
                </li>
                <li className="mt-2">
                  <strong>Phát hiện dựa trên văn bản:</strong> So sánh mã nguồn thô bằng các thuật toán
                  khớp chuỗi. Tốt hơn trong việc phát hiện sao chép chính xác nhưng dễ bị ảnh hưởng bởi
                  các kỹ thuật che giấu đơn giản.
                </li>
              </ul>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Kết quả */}
      {comparison && (
        <>
          {/* Không có bài nộp */}
          {hasNoSubmissions ? (
            <Row className="mb-4">
              <Col>
                <Alert variant="info">
                  <FaExclamationTriangle className="me-2" />
                  Bài tập này chưa có đủ bài nộp để so sánh (cần ít nhất 2 bài nộp được chấp nhận).
                </Alert>
              </Col>
            </Row>
          ) : hasValidData ? (
            <>
              {/* Thẻ tóm tắt */}
              <Row className="mb-4">
                <Col md={4}>
                  <Card className="shadow-sm text-center">
                    <Card.Body>
                      <h3 className="text-primary mb-0">{comparison.sample_size}</h3>
                      <small className="text-muted">Bài nộp được phân tích</small>
                    </Card.Body>
                  </Card>
                </Col>
                <Col md={4}>
                  <Card className="shadow-sm text-center">
                    <Card.Body>
                      <h3 className="text-warning mb-0">{comparison.total_comparisons}</h3>
                      <small className="text-muted">Cặp được so sánh</small>
                    </Card.Body>
                  </Card>
                </Col>
                <Col md={4}>
                  <Card className="shadow-sm text-center">
                    <Card.Body>
                      <h3 className="text-success mb-0">{comparison.both_methods_detected}</h3>
                      <small className="text-muted">Cả hai phương pháp đồng thuận</small>
                    </Card.Body>
                  </Card>
                </Col>
              </Row>

              {/* Bảng so sánh */}
              <Row className="mb-4">
                <Col>
                  <Card className="shadow-sm">
                    <Card.Header className="bg-white border-bottom">
                      <strong>📊 So sánh kết quả phát hiện</strong>
                    </Card.Header>
                    <Card.Body className="p-0">
                      <div className="table-responsive">
                        <Table className="mb-0">
                          <thead className="table-light">
                            <tr>
                              <th>Chỉ số</th>
                              <th className="text-primary">Phương pháp dựa trên AST</th>
                              <th className="text-info">Phương pháp dựa trên văn bản</th>
                              <th>Người chiến thắng</th>
                            </tr>
                          </thead>
                          <tbody>
                            <tr>
                              <td>Tổng số phát hiện</td>
                              <td className="fw-bold text-primary">{comparison.ast_method.detections}</td>
                              <td className="fw-bold text-info">{comparison.text_method.detections}</td>
                              <td>
                                {comparison.ast_method.detections > comparison.text_method.detections ? (
                                  <Badge bg="primary">AST</Badge>
                                ) : comparison.text_method.detections > comparison.ast_method.detections ? (
                                  <Badge bg="info">Văn bản</Badge>
                                ) : (
                                  <Badge bg="secondary">Hòa</Badge>
                                )}
                              </td>
                            </tr>
                            <tr>
                              <td>Phát hiện độc nhất</td>
                              <td className="fw-bold text-primary">{comparison.ast_method.unique_detections}</td>
                              <td className="fw-bold text-info">{comparison.text_method.unique_detections}</td>
                              <td>
                                {comparison.ast_method.unique_detections > comparison.text_method.unique_detections ? (
                                  <Badge bg="primary">AST</Badge>
                                ) : comparison.text_method.unique_detections > comparison.ast_method.unique_detections ? (
                                  <Badge bg="info">Văn bản</Badge>
                                ) : (
                                  <Badge bg="secondary">Hòa</Badge>
                                )}
                              </td>
                            </tr>
                            <tr>
                              <td>Độ tương đồng trung bình</td>
                              <td className="fw-bold text-primary">{comparison.ast_method.average_similarity}%</td>
                              <td className="fw-bold text-info">{comparison.text_method.average_similarity}%</td>
                              <td>-</td>
                            </tr>
                            <tr>
                              <td>Độ chính xác</td>
                              <td className="fw-bold text-primary">
                                <Badge bg={getMethodBadge(comparison.ast_method.precision)}>
                                  {comparison.ast_method.precision.toFixed(1)}%
                                </Badge>
                              </td>
                              <td className="fw-bold text-info">
                                <Badge bg={getMethodBadge(comparison.text_method.precision)}>
                                  {comparison.text_method.precision.toFixed(1)}%
                                </Badge>
                              </td>
                              <td>
                                {comparison.ast_method.precision > comparison.text_method.precision ? (
                                  <Badge bg="primary">AST</Badge>
                                ) : comparison.text_method.precision > comparison.ast_method.precision ? (
                                  <Badge bg="info">Văn bản</Badge>
                                ) : (
                                  <Badge bg="secondary">Hòa</Badge>
                                )}
                              </td>
                            </tr>
                          </tbody>
                        </Table>
                      </div>
                    </Card.Body>
                  </Card>
                </Col>
              </Row>

              {/* Kết luận & Đề xuất */}
              <Row className="mb-4">
                <Col md={6}>
                  <Card className="shadow-sm h-100">
                    <Card.Header className="bg-white border-bottom">
                      <strong>📊 Kết luận</strong>
                    </Card.Header>
                    <Card.Body>
                      <p className="mb-0">{comparison.conclusion}</p>
                    </Card.Body>
                  </Card>
                </Col>
                <Col md={6}>
                  <Card className="shadow-sm h-100">
                    <Card.Header className="bg-white border-bottom">
                      <strong>💡 Đề xuất</strong>
                    </Card.Header>
                    <Card.Body>
                      <p className="mb-0">{comparison.recommendation}</p>
                    </Card.Body>
                  </Card>
                </Col>
              </Row>

              {/* Chi tiết phương pháp */}
              <Row>
                <Col md={6}>
                  <Card className="shadow-sm h-100">
                    <Card.Header className="bg-white border-bottom">
                      <FaCode className="me-2 text-primary" />
                      <strong>Phương pháp dựa trên AST</strong>
                    </Card.Header>
                    <Card.Body>
                      <p className="small">{comparison.ast_method.description}</p>
                      <div className="mt-3">
                        <strong>Ưu điểm:</strong>
                        <ul className="small mt-2">
                          <li>✓ Kháng với việc đổi tên biến</li>
                          <li>✓ Bỏ qua định dạng mã và chú thích</li>
                          <li>✓ Phát hiện điểm tương đồng về cấu trúc</li>
                          <li>✓ Tỷ lệ dương tính giả thấp hơn</li>
                        </ul>
                      </div>
                    </Card.Body>
                  </Card>
                </Col>
                <Col md={6}>
                  <Card className="shadow-sm h-100">
                    <Card.Header className="bg-white border-bottom">
                      <FaFileAlt className="me-2 text-info" />
                      <strong>Phương pháp dựa trên văn bản</strong>
                    </Card.Header>
                    <Card.Body>
                      <p className="small">{comparison.text_method.description}</p>
                      <div className="mt-3">
                        <strong>Ưu điểm:</strong>
                        <ul className="small mt-2">
                          <li>✓ Đơn giản và nhanh để tính toán</li>
                          <li>✓ Phát hiện sao chép chính xác</li>
                          <li>✓ Không cần phân tích cú pháp</li>
                          <li>✓ Tốt cho việc phát hiện đạo văn tầm thường</li>
                        </ul>
                      </div>
                    </Card.Body>
                  </Card>
                </Col>
              </Row>
            </>
          ) : (
            <Row className="mb-4">
              <Col>
                <Alert variant="warning">
                  Dữ liệu so sánh không đầy đủ. Vui lòng thử lại.
                </Alert>
              </Col>
            </Row>
          )}
        </>
      )}

      {/* Không có kết quả */}
      {!comparison && !isLoading && (
        <Row>
          <Col>
            <Card className="shadow-sm">
              <Card.Body className="text-center py-5 text-muted">
                <FaChartBar size={48} className="mb-3 opacity-50" />
                <h5>Chưa có dữ liệu so sánh</h5>
                <p>Chọn một bài tập và nhấn "So sánh phương pháp" để xem kết quả</p>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      )}

      {/* Trạng thái tải */}
      {isLoading && !comparison && (
        <Row>
          <Col>
            <Card className="shadow-sm">
              <Card.Body className="text-center py-5">
                <Spinner animation="border" variant="primary" />
                <p className="mt-3 text-muted">Đang phân tích bài nộp và so sánh phương pháp...</p>
                <small className="text-muted">Thao tác này có thể mất vài phút</small>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      )}
    </Container>
  );
};

export default PlagiarismComparison;