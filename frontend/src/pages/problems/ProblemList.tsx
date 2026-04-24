// frontend/src/pages/problems/ProblemList.tsx

import React, { useState, useEffect } from 'react';
import {
  Container,
  Row,
  Col,
  Card,
  Button,
  Badge,
  Form,
  InputGroup,
  Pagination,
  Spinner,
  Alert,
} from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';
import { 
  FaSearch, FaFilter, FaPlus, FaEye, 
  FaChartLine, FaCode, FaCheckCircle, FaClock,
  FaMicrochip, FaShieldAlt  // ✅ THÊM
} from 'react-icons/fa';
import { problemsApi, ProblemResponse } from '../../api/problems';
import { useAuth } from '../../hooks/useAuth';
import { showToast } from '../../components/Common/Toast';

const ProblemList: React.FC = () => {
  const navigate = useNavigate();
  const { isTeacher, isAdmin } = useAuth();
  const [problems, setProblems] = useState<ProblemResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [difficulty, setDifficulty] = useState<string>('');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const pageSize = 12;

  // Stats for each problem (solved status)
  const [solvedMap, setSolvedMap] = useState<Map<number, boolean>>(new Map());

  useEffect(() => {
    fetchProblems();
  }, [page, difficulty, searchTerm]);

  const fetchProblems = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await problemsApi.getProblems({
        page,
        page_size: pageSize,
        difficulty: difficulty || undefined,
        search: searchTerm || undefined,
      });
      
      setProblems(response.items);
      setTotal(response.total);
      setTotalPages(response.total_pages);
      
      await fetchSolvedStatus(response.items);
    } catch (err: any) {
      console.error('Error fetching problems:', err);
      setError(err.response?.data?.detail || 'Không thể tải danh sách bài tập');
      showToast({ message: 'Không thể tải danh sách bài tập', type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const fetchSolvedStatus = async (problemsList: ProblemResponse[]) => {
    try {
      const solved = localStorage.getItem('solved_problems');
      if (solved) {
        const solvedIds = JSON.parse(solved);
        const newMap = new Map();
        problemsList.forEach(p => {
          newMap.set(p.id, solvedIds.includes(p.id));
        });
        setSolvedMap(newMap);
      }
    } catch (err) {
      console.error('Error fetching solved status:', err);
    }
  };

  const getDifficultyColor = (difficulty: string) => {
    switch (difficulty?.toLowerCase()) {
      case 'easy': return 'success';
      case 'medium': return 'warning';
      case 'hard': return 'danger';
      default: return 'secondary';
    }
  };

  const getDifficultyIcon = (difficulty: string) => {
    switch (difficulty?.toLowerCase()) {
      case 'easy': return '🟢';
      case 'medium': return '🟡';
      case 'hard': return '🔴';
      default: return '⚪';
    }
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchProblems();
  };

  const handleDifficultyChange = (value: string) => {
    setDifficulty(value);
    setPage(1);
  };

  const handleReset = () => {
    setSearchTerm('');
    setDifficulty('');
    setPage(1);
  };

  const handlePageChange = (newPage: number) => {
    if (newPage >= 1 && newPage <= totalPages) {
      setPage(newPage);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const renderPagination = () => {
    const items = [];
    const maxVisible = 5;
    let startPage = Math.max(1, page - Math.floor(maxVisible / 2));
    let endPage = Math.min(totalPages, startPage + maxVisible - 1);
    
    if (endPage - startPage + 1 < maxVisible) {
      startPage = Math.max(1, endPage - maxVisible + 1);
    }

    if (startPage > 1) {
      items.push(
        <Pagination.First key="first" onClick={() => handlePageChange(1)} />,
        <Pagination.Prev key="prev" onClick={() => handlePageChange(page - 1)} />
      );
    }

    for (let i = startPage; i <= endPage; i++) {
      items.push(
        <Pagination.Item key={i} active={i === page} onClick={() => handlePageChange(i)}>
          {i}
        </Pagination.Item>
      );
    }

    if (endPage < totalPages) {
      items.push(
        <Pagination.Next key="next" onClick={() => handlePageChange(page + 1)} />,
        <Pagination.Last key="last" onClick={() => handlePageChange(totalPages)} />
      );
    }

    return items;
  };

  if (loading && page === 1) {
    return (
      <Container className="py-5 text-center">
        <Spinner animation="border" variant="primary" />
        <p className="mt-3">Đang tải danh sách bài tập...</p>
      </Container>
    );
  }

  return (
    <Container fluid className="py-4">
      <Row className="mb-4">
        <Col>
          <h1 className="display-5 fw-bold">
            <FaCode className="me-3 text-primary" />
            Danh sách bài tập
          </h1>
          <p className="text-muted">
            Tổng số {total} bài tập • Trang {page} / {totalPages}
          </p>
        </Col>
        {(isTeacher || isAdmin) && (
          <Col xs="auto">
            <Button
              variant="primary"
              onClick={() => navigate('/problems/create')}
              className="shadow-sm"
            >
              <FaPlus className="me-2" />
              Tạo bài tập mới
            </Button>
          </Col>
        )}
      </Row>

      {/* Filters */}
      <Card className="mb-4 shadow-sm">
        <Card.Body>
          <Form onSubmit={handleSearch}>
            <Row className="g-3">
              <Col md={6}>
                <InputGroup>
                  <InputGroup.Text>
                    <FaSearch />
                  </InputGroup.Text>
                  <Form.Control
                    type="text"
                    placeholder="Tìm kiếm theo tên bài tập..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                  />
                </InputGroup>
              </Col>
              <Col md={4}>
                <InputGroup>
                  <InputGroup.Text>
                    <FaFilter />
                  </InputGroup.Text>
                  <Form.Select
                    value={difficulty}
                    onChange={(e) => handleDifficultyChange(e.target.value)}
                  >
                    <option value="">Tất cả độ khó</option>
                    <option value="easy">Dễ</option>
                    <option value="medium">Trung bình</option>
                    <option value="hard">Khó</option>
                  </Form.Select>
                </InputGroup>
              </Col>
              <Col md={2}>
                <Button type="submit" variant="primary" className="w-100">
                  <FaSearch className="me-2" />
                  Tìm kiếm
                </Button>
              </Col>
            </Row>
          </Form>
          
          {(searchTerm || difficulty) && (
            <div className="mt-3">
              <Button variant="link" onClick={handleReset} className="p-0">
                Xóa bộ lọc
              </Button>
            </div>
          )}
        </Card.Body>
      </Card>

      {/* Error Alert */}
      {error && (
        <Alert variant="danger" className="mb-4" onClose={() => setError(null)} dismissible>
          <Alert.Heading>Lỗi!</Alert.Heading>
          <p>{error}</p>
        </Alert>
      )}

      {/* Problems Grid */}
      {problems.length === 0 && !loading ? (
        <Card className="text-center py-5 shadow-sm">
          <Card.Body>
            <FaCode size={64} className="text-muted mb-3" />
            <h4>Không có bài tập nào</h4>
            <p className="text-muted">
              {searchTerm || difficulty
                ? 'Không tìm thấy bài tập nào phù hợp với bộ lọc'
                : 'Hiện tại chưa có bài tập nào được đăng'}
            </p>
            {(searchTerm || difficulty) && (
              <Button variant="outline-primary" onClick={handleReset}>
                Xóa bộ lọc
              </Button>
            )}
          </Card.Body>
        </Card>
      ) : (
        <>
          <Row xs={1} md={2} lg={3} className="g-4">
            {problems.map((problem) => (
              <Col key={problem.id}>
                <Card 
                  className="h-100 shadow-sm problem-card"
                  style={{ cursor: 'pointer' }}
                  onClick={() => navigate(`/problems/${problem.id}`)}
                >
                  <Card.Body>
                    <div className="d-flex justify-content-between align-items-start mb-3">
                      <Badge 
                        bg={getDifficultyColor(problem.difficulty)}
                        className="px-3 py-2"
                      >
                        {getDifficultyIcon(problem.difficulty)} {problem.difficulty_display || problem.difficulty}
                      </Badge>
                      {solvedMap.get(problem.id) && (
                        <Badge bg="success" className="px-3 py-2">
                          <FaCheckCircle className="me-1" />
                          Đã giải
                        </Badge>
                      )}
                    </div>
                    
                    <h5 className="card-title mb-2">
                      {problem.id}. {problem.title}
                    </h5>
                    
                    {problem.short_description && (
                      <p className="text-muted small mb-3">
                        {problem.short_description.length > 100 
                          ? problem.short_description.substring(0, 100) + '...' 
                          : problem.short_description}
                      </p>
                    )}
                    
                    <div className="mt-3">
                      <div className="d-flex justify-content-between align-items-center mb-2">
                        <small className="text-muted">
                          <FaChartLine className="me-1" />
                          Độ chấp nhận:
                        </small>
                        <Badge bg="info" pill>
                          {problem.acceptance_rate?.toFixed(1) || 0}%
                        </Badge>
                      </div>
                      
                      <div className="progress mb-2" style={{ height: '6px' }}>
                        <div
                          className="progress-bar bg-success"
                          style={{ width: `${problem.acceptance_rate || 0}%` }}
                        />
                      </div>
                      
                      <div className="d-flex justify-content-between small text-muted">
                        <span>
                          <FaCode className="me-1" />
                          {problem.total_submissions || 0} submissions
                        </span>
                        <span>
                          <FaCheckCircle className="me-1" />
                          {problem.accepted_submissions || 0} accepted
                        </span>
                      </div>
                    </div>
                    
                    {/* ✅ THÊM: Resource limits */}
                    <div className="mt-2 d-flex gap-2 small text-muted">
                      <span>
                        <FaClock className="me-1" size={10} />
                        {problem.time_limit}s
                      </span>
                      <span>
                        <FaMicrochip className="me-1" size={10} />
                        {(problem as any).cpu_limit || 0.5}c
                      </span>
                    </div>
                    
                    {problem.tags_list && problem.tags_list.length > 0 && (
                      <div className="mt-3">
                        {problem.tags_list.slice(0, 3).map((tag, idx) => (
                          <Badge key={idx} bg="secondary" className="me-1 px-2">
                            {tag}
                          </Badge>
                        ))}
                        {problem.tags_list.length > 3 && (
                          <Badge bg="secondary" className="px-2">
                            +{problem.tags_list.length - 3}
                          </Badge>
                        )}
                      </div>
                    )}
                  </Card.Body>
                  
                  <Card.Footer className="bg-transparent">
                    <div className="d-flex justify-content-between align-items-center">
                      <small className="text-muted">
                        <FaClock className="me-1" />
                        {new Date(problem.created_at).toLocaleDateString('vi-VN')}
                      </small>
                      <div className="d-flex gap-2">
                        {/* ✅ THÊM: Nút đạo văn cho teacher */}
                        {(isTeacher || isAdmin) && (
                          <Button 
                            variant="outline-danger" 
                            size="sm"
                            onClick={(e) => {
                              e.stopPropagation();
                              navigate(`/problems/${problem.id}?tab=plagiarism`);
                            }}
                          >
                            <FaShieldAlt className="me-1" />
                            Đạo văn
                          </Button>
                        )}
                        <Button 
                          variant="outline-primary" 
                          size="sm"
                          onClick={(e) => {
                            e.stopPropagation();
                            navigate(`/problems/${problem.id}`);
                          }}
                        >
                          <FaEye className="me-1" />
                          Xem chi tiết
                        </Button>
                      </div>
                    </div>
                  </Card.Footer>
                </Card>
              </Col>
            ))}
          </Row>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="d-flex justify-content-center mt-4">
              <Pagination>{renderPagination()}</Pagination>
            </div>
          )}
        </>
      )}

      <style>{`
        .problem-card {
          transition: all 0.2s ease-in-out;
          border-radius: 12px;
          overflow: hidden;
        }
        .problem-card:hover {
          transform: translateY(-4px);
          box-shadow: 0 8px 20px rgba(0, 0, 0, 0.15) !important;
        }
      `}</style>
    </Container>
  );
};

export default ProblemList;