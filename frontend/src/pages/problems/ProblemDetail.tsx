// frontend/src/pages/problems/ProblemDetail.tsx

import React, { useState, useEffect } from 'react';
import {
  Container,
  Row,
  Col,
  Card,
  Button,
  Badge,
  Tab,
  Tabs,
  Alert,
  Spinner,
  Table,
} from 'react-bootstrap';
import { useParams, useNavigate } from 'react-router-dom';
import { 
  FaEdit, FaTrash, FaChartLine, FaCode, FaCheckCircle, 
  FaClock, FaMemory, FaTag, FaShieldAlt, FaRedo, FaMicrochip,
  FaExclamationTriangle, FaEye
} from 'react-icons/fa';
import { problemsApi, ProblemResponse, ProblemStatistics } from '../../api/problems';
import { submissionsApi } from '../../api/submissions';
import { useAuth } from '../../hooks/useAuth';
import MonacoEditor from '../../components/CodeEditor/MonacoEditor';
import { showToast } from '../../components/Common/Toast';

// ================= INTERFACES =================

interface PlagiarismReport {
  problem_id: number;
  problem_title: string;
  total_reports: number;
  high_risk: number;
  medium_risk: number;
  low_risk: number;
  reports: Array<{
    id: number;
    submission_id_1: number;
    submission_id_2: number;
    username_1: string;
    username_2: string;
    similarity_score: number;
    similarity_percentage: number;
    level: string;
    detected_at: string;
    is_reviewed: boolean;
  }>;
}

interface AllSubmissionItem {
  id: number;
  user_id: number;
  username: string;
  full_name?: string;
  status: string;
  score: number;
  execution_time?: number;
  memory_used?: number;
  submitted_at: string;
  has_plagiarism?: boolean;
}

// ================= COMPONENT =================

const ProblemDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user, isTeacher, isAdmin } = useAuth();
  
  // States
  const [problem, setProblem] = useState<ProblemResponse | null>(null);
  const [stats, setStats] = useState<ProblemStatistics | null>(null);
  const [submissions, setSubmissions] = useState<any[]>([]);
  const [allSubmissions, setAllSubmissions] = useState<AllSubmissionItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [code, setCode] = useState('');
  const [activeTab, setActiveTab] = useState('description');
  const [plagiarismReport, setPlagiarismReport] = useState<PlagiarismReport | null>(null);
  const [scanning, setScanning] = useState(false);
  const [rejudging, setRejudging] = useState(false);

  const canEdit = isTeacher || isAdmin;
  const canViewPlagiarism = isTeacher || isAdmin;

  // ================= FETCH FUNCTIONS =================

  useEffect(() => {
    if (id) {
      fetchProblemDetail();
      fetchSubmissions();
      if (isTeacher) {
        fetchAllSubmissions();
      }
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, isTeacher]);

  const fetchProblemDetail = async () => {
    setLoading(true);
    setError(null);
    try {
      const [problemData, statsData] = await Promise.all([
        problemsApi.getProblem(parseInt(id!)),
        problemsApi.getProblemStats(parseInt(id!))
      ]);
      setProblem(problemData);
      setStats(statsData);
      
      const savedCode = localStorage.getItem(`code_${id}`);
      if (savedCode) {
        setCode(savedCode);
      }
    } catch (err: any) {
      console.error('Error fetching problem:', err);
      setError(err.response?.data?.detail || 'Không thể tải thông tin bài tập');
      showToast({ message: 'Không thể tải thông tin bài tập', type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const fetchSubmissions = async () => {
    try {
      const response = await problemsApi.getProblemSubmissions(parseInt(id!), {
        page: 1,
        page_size: 10
      });
      
      if (response && response.items && Array.isArray(response.items)) {
        setSubmissions(response.items);
      } else {
        setSubmissions([]);
      }
    } catch (err) {
      console.error('Error fetching submissions:', err);
      setSubmissions([]);
    }
  };

  const fetchAllSubmissions = async () => {
    try {
      const response = await problemsApi.getAllSubmissions(parseInt(id!), {
        page: 1,
        page_size: 50
      });
      
      if (response && response.items && Array.isArray(response.items)) {
        setAllSubmissions(response.items);
      }
    } catch (err) {
      console.error('Error fetching all submissions:', err);
    }
  };

  const fetchPlagiarismReport = async () => {
    if (!canViewPlagiarism) return;
    try {
      const report = await problemsApi.getPlagiarismReports(parseInt(id!));
      setPlagiarismReport(report);
    } catch (err) {
      console.error('Error fetching plagiarism report:', err);
      showToast({ message: 'Không thể tải báo cáo đạo văn', type: 'error' });
    }
  };

  const triggerPlagiarismScan = async () => {
    if (!canViewPlagiarism) return;
    setScanning(true);
    try {
      const result = await problemsApi.triggerPlagiarismScan(parseInt(id!), 0.7);
      showToast({ message: result.message, type: 'success' });
      setTimeout(() => {
        fetchPlagiarismReport();
        setScanning(false);
      }, 3000);
    } catch (err) {
      console.error('Error triggering plagiarism scan:', err);
      showToast({ message: 'Không thể quét đạo văn', type: 'error' });
      setScanning(false);
    }
  };

  const handleRejudge = async () => {
    if (!isTeacher) return;
    setRejudging(true);
    try {
      const result = await problemsApi.rejudgeProblem(parseInt(id!));
      showToast({ message: result.message, type: 'success' });
      setTimeout(() => {
        fetchSubmissions();
        if (isTeacher) fetchAllSubmissions();
        setRejudging(false);
      }, 3000);
    } catch (err) {
      console.error('Error rejudging:', err);
      showToast({ message: 'Không thể chấm lại', type: 'error' });
      setRejudging(false);
    }
  };

  const handleSubmit = async (submittedCode: string) => {
    if (!user) {
      showToast({ message: 'Vui lòng đăng nhập để nộp bài', type: 'warning' });
      navigate('/login');
      return;
    }

    setSubmitting(true);
    try {
      const result = await submissionsApi.createSubmission({
        problem_id: parseInt(id!),
        code: submittedCode,
        language: 'python'
      });
      
      showToast({ 
        message: result.status === 'accepted' 
          ? 'Chúc mừng! Bài nộp của bạn đã được chấp nhận!' 
          : `Bài nộp ${result.status}. Xem chi tiết trong phần submissions.`,
        type: result.status === 'accepted' ? 'success' : 'warning'
      });
      
      await fetchSubmissions();
      if (isTeacher) await fetchAllSubmissions();
      setActiveTab('submissions');
      
      const solved = localStorage.getItem('solved_problems');
      const solvedIds = solved ? JSON.parse(solved) : [];
      if (result.status === 'accepted' && !solvedIds.includes(parseInt(id!))) {
        solvedIds.push(parseInt(id!));
        localStorage.setItem('solved_problems', JSON.stringify(solvedIds));
      }
    } catch (err: any) {
      console.error('Error submitting:', err);
      showToast({ 
        message: err.response?.data?.detail || 'Có lỗi xảy ra khi nộp bài', 
        type: 'error' 
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm('Bạn có chắc chắn muốn xóa bài tập này?')) return;
    
    try {
      await problemsApi.deleteProblem(parseInt(id!));
      showToast({ message: 'Đã xóa bài tập thành công', type: 'success' });
      navigate('/problems');
    } catch (err: any) {
      console.error('Error deleting problem:', err);
      showToast({ message: 'Không thể xóa bài tập', type: 'error' });
    }
  };

  // ================= HELPER FUNCTIONS =================

  const getStatusBadge = (status: string) => {
    const variants: Record<string, string> = {
      'accepted': 'success',
      'pending': 'warning',
      'judging': 'info',
      'wrong_answer': 'danger',
      'time_limit_exceeded': 'danger',
      'memory_limit_exceeded': 'danger',
      'runtime_error': 'danger',
      'compilation_error': 'danger'
    };
    return variants[status] || 'secondary';
  };

  const getStatusText = (status: string) => {
    const texts: Record<string, string> = {
      'accepted': 'Chấp nhận',
      'pending': 'Đang chờ',
      'judging': 'Đang chấm',
      'wrong_answer': 'Sai kết quả',
      'time_limit_exceeded': 'Quá thời gian',
      'memory_limit_exceeded': 'Quá bộ nhớ',
      'runtime_error': 'Lỗi thực thi',
      'compilation_error': 'Lỗi biên dịch'
    };
    return texts[status] || status;
  };

  const getRiskLevelBadge = (level: string) => {
    const config: Record<string, { color: string; label: string }> = {
      'very_high': { color: 'danger', label: 'RẤT CAO' },
      'high': { color: 'danger', label: 'CAO' },
      'medium': { color: 'warning', label: 'TRUNG BÌNH' },
      'low': { color: 'info', label: 'THẤP' },
      'none': { color: 'success', label: 'KHÔNG' }
    };
    const { color, label } = config[level] || { color: 'secondary', label: level };
    return <Badge bg={color}>{label}</Badge>;
  };

  // ================= RENDER =================

  if (loading) {
    return (
      <Container className="py-5 text-center">
        <Spinner animation="border" variant="primary" />
        <p className="mt-3">Đang tải bài tập...</p>
      </Container>
    );
  }

  if (error || !problem) {
    return (
      <Container className="py-5">
        <Alert variant="danger">
          <Alert.Heading>Lỗi!</Alert.Heading>
          <p>{error || 'Không tìm thấy bài tập'}</p>
          <Button variant="outline-danger" onClick={() => navigate('/problems')}>
            Quay lại danh sách
          </Button>
        </Alert>
      </Container>
    );
  }

  return (
    <Container fluid className="py-4">
      <Row>
        <Col lg={6} xl={7}>
          {/* Problem Info Card */}
          <Card className="mb-4 shadow-sm">
            <Card.Header className="bg-white">
              <Row className="align-items-center">
                <Col>
                  <h2 className="mb-0">
                    {problem.id}. {problem.title}
                  </h2>
                </Col>
                <Col xs="auto">
                  <Badge 
                    bg={problem.difficulty === 'easy' ? 'success' : problem.difficulty === 'medium' ? 'warning' : 'danger'} 
                    className="px-3 py-2"
                  >
                    {problem.difficulty_display || problem.difficulty}
                  </Badge>
                </Col>
              </Row>
            </Card.Header>
            
            <Card.Body>
              <Tabs activeKey={activeTab} onSelect={(k) => setActiveTab(k || 'description')} className="mb-3">
                {/* Tab Mô tả */}
                <Tab eventKey="description" title="Mô tả">
                  <div className="problem-content mt-3">
                    <div dangerouslySetInnerHTML={{ __html: problem.description }} />
                    
                    {problem.input_description && (
                      <>
                        <h5 className="mt-4">Đầu vào</h5>
                        <div dangerouslySetInnerHTML={{ __html: problem.input_description }} />
                      </>
                    )}
                    
                    {problem.output_description && (
                      <>
                        <h5 className="mt-4">Đầu ra</h5>
                        <div dangerouslySetInnerHTML={{ __html: problem.output_description }} />
                      </>
                    )}
                    
                    {problem.sample_input && (
                      <>
                        <h5 className="mt-4">Ví dụ</h5>
                        <Card className="bg-dark text-white">
                          <Card.Header>Input:</Card.Header>
                          <Card.Body>
                            <pre className="mb-0">{problem.sample_input}</pre>
                          </Card.Body>
                        </Card>
                        <Card className="bg-dark text-white mt-2">
                          <Card.Header>Output:</Card.Header>
                          <Card.Body>
                            <pre className="mb-0">{problem.sample_output}</pre>
                          </Card.Body>
                        </Card>
                      </>
                    )}
                    
                    {problem.explanation && (
                      <>
                        <h5 className="mt-4">Giải thích</h5>
                        <div dangerouslySetInnerHTML={{ __html: problem.explanation }} />
                      </>
                    )}
                    
                    {problem.constraints && (
                      <>
                        <h5 className="mt-4">Ràng buộc</h5>
                        <div dangerouslySetInnerHTML={{ __html: problem.constraints }} />
                      </>
                    )}
                  </div>
                </Tab>
                
                {/* Tab Bài nộp của tôi */}
                <Tab eventKey="submissions" title={`Bài nộp của tôi (${submissions.length})`}>
                  {submissions.length === 0 ? (
                    <Alert variant="info" className="mt-3">
                      Bạn chưa nộp bài nào cho bài tập này.
                    </Alert>
                  ) : (
                    <Table responsive striped className="mt-3">
                      <thead>
                        <tr>
                          <th>ID</th>
                          <th>Trạng thái</th>
                          <th>Điểm</th>
                          <th>Thời gian</th>
                          <th>Bộ nhớ</th>
                          <th>Thời gian nộp</th>
                        </tr>
                      </thead>
                      <tbody>
                        {submissions.map((sub) => (
                          <tr key={sub.id} style={{ cursor: 'pointer' }} onClick={() => navigate(`/submissions/${sub.id}`)}>
                            <td>#{sub.id}</td>
                            <td>
                              <Badge bg={getStatusBadge(sub.status)}>
                                {getStatusText(sub.status)}
                              </Badge>
                            </td>
                            <td>{sub.score || 0}</td>
                            <td>{sub.execution_time ? `${sub.execution_time}ms` : '-'}</td>
                            <td>{sub.memory_used ? `${sub.memory_used}KB` : '-'}</td>
                            <td>{new Date(sub.submitted_at).toLocaleString('vi-VN')}</td>
                          </tr>
                        ))}
                      </tbody>
                    </Table>
                  )}
                </Tab>

                {/* Tab Tất cả bài nộp (Teacher only) */}
                {isTeacher && (
                  <Tab eventKey="all-submissions" title={`Tất cả bài nộp (${allSubmissions.length})`}>
                    {allSubmissions.length === 0 ? (
                      <Alert variant="info" className="mt-3">
                        Chưa có bài nộp nào.
                      </Alert>
                    ) : (
                      <Table responsive striped className="mt-3">
                        <thead>
                          <tr>
                            <th>ID</th>
                            <th>Sinh viên</th>
                            <th>Trạng thái</th>
                            <th>Điểm</th>
                            <th>Thời gian</th>
                            <th>Bộ nhớ</th>
                            <th>Đạo văn</th>
                            <th>Thời gian nộp</th>
                          </tr>
                        </thead>
                        <tbody>
                          {allSubmissions.map((sub) => (
                            <tr key={sub.id} style={{ cursor: 'pointer' }} onClick={() => navigate(`/submissions/${sub.id}`)}>
                              <td>#{sub.id}</td>
                              <td>
                                <strong>{sub.username}</strong>
                                {sub.full_name && (
                                  <>
                                    <br />
                                    <small className="text-muted">{sub.full_name}</small>
                                  </>
                                )}
                              </td>
                              <td>
                                <Badge bg={getStatusBadge(sub.status)}>
                                  {getStatusText(sub.status)}
                                </Badge>
                              </td>
                              <td>{sub.score || 0}</td>
                              <td>{sub.execution_time ? `${sub.execution_time}ms` : '-'}</td>
                              <td>{sub.memory_used ? `${sub.memory_used}KB` : '-'}</td>
                              <td>
                                {sub.has_plagiarism ? (
                                  <Badge bg="danger">⚠️ Cảnh báo</Badge>
                                ) : (
                                  <Badge bg="success">✓ Sạch</Badge>
                                )}
                              </td>
                              <td>{new Date(sub.submitted_at).toLocaleString('vi-VN')}</td>
                            </tr>
                          ))}
                        </tbody>
                      </Table>
                    )}
                  </Tab>
                )}
                
                {/* Tab Thống kê */}
                <Tab eventKey="statistics" title="Thống kê">
                  <div className="mt-3">
                    <Row>
                      <Col md={4}>
                        <Card className="text-center mb-3">
                          <Card.Body>
                            <h3>{stats?.total_submissions || 0}</h3>
                            <p className="text-muted">Tổng số bài nộp</p>
                          </Card.Body>
                        </Card>
                      </Col>
                      <Col md={4}>
                        <Card className="text-center mb-3">
                          <Card.Body>
                            <h3 className="text-success">{stats?.accepted_submissions || 0}</h3>
                            <p className="text-muted">Bài nộp đúng</p>
                          </Card.Body>
                        </Card>
                      </Col>
                      <Col md={4}>
                        <Card className="text-center mb-3">
                          <Card.Body>
                            <h3 className="text-warning">{stats?.plagiarism_count || 0}</h3>
                            <p className="text-muted">Bài có đạo văn</p>
                          </Card.Body>
                        </Card>
                      </Col>
                    </Row>
                    
                    <Card className="mb-3">
                      <Card.Body>
                        <h6>Tỉ lệ chấp nhận: {stats?.acceptance_rate?.toFixed(1) || 0}%</h6>
                        <div className="progress">
                          <div
                            className="progress-bar bg-success"
                            style={{ width: `${stats?.acceptance_rate || 0}%` }}
                          />
                        </div>
                      </Card.Body>
                    </Card>
                    
                    <Card className="mb-3">
                      <Card.Body>
                        <h6>Tỉ lệ đạo văn: {stats?.plagiarism_rate?.toFixed(1) || 0}%</h6>
                        <div className="progress">
                          <div
                            className="progress-bar bg-danger"
                            style={{ width: `${stats?.plagiarism_rate || 0}%` }}
                          />
                        </div>
                      </Card.Body>
                    </Card>
                    
                    {stats?.status_breakdown && (
                      <>
                        <h6 className="mt-3">Phân tích trạng thái:</h6>
                        {Object.entries(stats.status_breakdown).map(([status, count]) => (
                          <div key={status} className="mb-2">
                            <small>{getStatusText(status)}: {count}</small>
                            <div className="progress">
                              <div
                                className={`progress-bar bg-${getStatusBadge(status)}`}
                                style={{ width: `${(count as number / (stats?.total_submissions || 1)) * 100}%` }}
                              />
                            </div>
                          </div>
                        ))}
                      </>
                    )}
                  </div>
                </Tab>
                
                {/* Tab Đạo văn (Teacher only) */}
                {canViewPlagiarism && (
                  <Tab eventKey="plagiarism" title="🔍 Đạo văn">
                    <div className="mt-3">
                      <div className="d-flex mb-3">
                        <Button 
                          variant="warning" 
                          onClick={fetchPlagiarismReport}
                          className="me-2"
                        >
                          <FaShieldAlt className="me-2" />
                          Xem báo cáo đạo văn
                        </Button>
                        <Button 
                          variant="danger" 
                          onClick={triggerPlagiarismScan}
                          disabled={scanning}
                        >
                          {scanning ? (
                            <>
                              <Spinner as="span" animation="border" size="sm" className="me-2" />
                              Đang quét...
                            </>
                          ) : (
                            <>
                              <FaShieldAlt className="me-2" />
                              Quét đạo văn ngay
                            </>
                          )}
                        </Button>
                      </div>
                      
                      {plagiarismReport && (
                        <>
                          <Alert variant="info">
                            <strong>📊 Thông tin phát hiện:</strong>
                            <br />
                            Phát hiện <strong>{plagiarismReport.total_reports}</strong> cặp bài nộp có dấu hiệu đạo văn
                            <div className="mt-2">
                              <Badge bg="danger" className="me-2">Cao: {plagiarismReport.high_risk}</Badge>
                              <Badge bg="warning" className="me-2">Trung bình: {plagiarismReport.medium_risk}</Badge>
                              <Badge bg="info">Thấp: {plagiarismReport.low_risk}</Badge>
                            </div>
                          </Alert>
                          
                          {plagiarismReport.reports?.length > 0 && (
                            <Table responsive striped>
                              <thead>
                                <tr>
                                  <th>Sinh viên 1</th>
                                  <th>Sinh viên 2</th>
                                  <th>Độ tương đồng</th>
                                  <th>Mức độ</th>
                                  <th>Thời gian</th>
                                  <th>Trạng thái</th>
                                </tr>
                              </thead>
                              <tbody>
                                {plagiarismReport.reports.map((report) => (
                                  <tr key={report.id}>
                                    <td>{report.username_1}</td>
                                    <td>{report.username_2}</td>
                                    <td>
                                      <strong className={
                                        report.similarity_score >= 0.7 ? 'text-danger' : 
                                        report.similarity_score >= 0.5 ? 'text-warning' : 'text-info'
                                      }>
                                        {report.similarity_percentage}%
                                      </strong>
                                    </td>
                                    <td>{getRiskLevelBadge(report.level)}</td>
                                    <td>{new Date(report.detected_at).toLocaleString('vi-VN')}</td>
                                    <td>
                                      {report.is_reviewed ? (
                                        <Badge bg="success">Đã xem</Badge>
                                      ) : (
                                        <Badge bg="secondary">Chưa xem</Badge>
                                      )}
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </Table>
                          )}
                        </>
                      )}
                    </div>
                  </Tab>
                )}
              </Tabs>
            </Card.Body>
            
            <Card.Footer className="bg-light">
              <div className="d-flex justify-content-between align-items-center flex-wrap gap-2">
                <div>
                  <small className="text-muted me-3">
                    <FaClock className="me-1" />
                    Time limit: {problem.time_limit}s
                  </small>
                  <small className="text-muted me-3">
                    <FaMemory className="me-1" />
                    Memory limit: {problem.memory_limit}MB
                  </small>
                  <small className="text-muted">
                    <FaMicrochip className="me-1" />
                    CPU limit: {(problem as any).cpu_limit || 0.5} cores
                  </small>
                </div>
                {canEdit && (
                  <div>
                    {isTeacher && (
                      <Button 
                        variant="outline-warning" 
                        size="sm" 
                        className="me-2"
                        onClick={handleRejudge}
                        disabled={rejudging}
                      >
                        {rejudging ? (
                          <Spinner as="span" animation="border" size="sm" className="me-1" />
                        ) : (
                          <FaRedo className="me-1" />
                        )}
                        Chấm lại
                      </Button>
                    )}
                    <Button 
                      variant="outline-primary" 
                      size="sm" 
                      className="me-2"
                      onClick={() => navigate(`/problems/${id}/edit`)}
                    >
                      <FaEdit className="me-1" />
                      Sửa
                    </Button>
                    <Button 
                      variant="outline-danger" 
                      size="sm"
                      onClick={handleDelete}
                    >
                      <FaTrash className="me-1" />
                      Xóa
                    </Button>
                  </div>
                )}
              </div>
            </Card.Footer>
          </Card>
        </Col>
        
        <Col lg={6} xl={5}>
          {/* Code Editor */}
          <Card className="shadow-sm">
            <Card.Header className="bg-white">
              <h5 className="mb-0">💻 Trình soạn thảo mã</h5>
            </Card.Header>
            <Card.Body className="p-0">
              <MonacoEditor
                code={code}
                onChange={setCode}
                language="python"
                onSubmit={handleSubmit}
                isSubmitting={submitting}
                problemId={parseInt(id!)}
              />
            </Card.Body>
          </Card>
          
          {/* Tags */}
          {problem.tags_list && problem.tags_list.length > 0 && (
            <Card className="mt-4 shadow-sm">
              <Card.Header className="bg-white">
                <h6 className="mb-0">
                  <FaTag className="me-2" />
                  Thẻ
                </h6>
              </Card.Header>
              <Card.Body>
                {problem.tags_list.map((tag, idx) => (
                  <Badge key={idx} bg="secondary" className="me-2 mb-2 px-3 py-2">
                    {tag}
                  </Badge>
                ))}
              </Card.Body>
            </Card>
          )}
          
          {/* Problem Info Cards */}
          <Card className="mt-4 shadow-sm">
            <Card.Header className="bg-white">
              <h6 className="mb-0">📋 Thông tin thêm</h6>
            </Card.Header>
            <Card.Body>
              <div className="mb-3">
                <strong>👤 Người tạo:</strong> {problem.creator_name || `User #${problem.created_by}`}
              </div>
              <div className="mb-3">
                <strong>📅 Ngày tạo:</strong> {new Date(problem.created_at).toLocaleDateString('vi-VN')}
              </div>
              {problem.updated_at && (
                <div className="mb-3">
                  <strong>🔄 Cập nhật:</strong> {new Date(problem.updated_at).toLocaleDateString('vi-VN')}
                </div>
              )}
              <div className="mb-3">
                <strong>🌍 Trạng thái:</strong>{' '}
                <Badge bg={problem.is_public ? 'success' : 'secondary'}>
                  {problem.is_public ? 'Công khai' : 'Riêng tư'}
                </Badge>
              </div>
              <hr />
              <div className="small text-muted">
                <FaExclamationTriangle className="me-1 text-warning" />
                <strong>Yêu cầu tài nguyên (theo đề cương):</strong>
                <ul className="mt-2 mb-0">
                  <li>RAM ≤ 128MB</li>
                  <li>CPU ≤ 0.5 cores</li>
                  <li>Thời gian ≤ {problem.time_limit}s</li>
                </ul>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default ProblemDetail;