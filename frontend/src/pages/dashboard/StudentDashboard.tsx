// frontend/src/pages/dashboard/StudentDashboard.tsx

import React, { useEffect, useState } from 'react';
import { Container, Row, Col, Card } from 'react-bootstrap';
import { Link } from 'react-router-dom';
import { FaCode, FaChartLine, FaTrophy, FaHistory, FaExclamationTriangle, FaSpinner } from 'react-icons/fa';
import { useAuthStore } from '../../store/authStore';
import { useSubmissionStore } from '../../store/submissionStore';
import { useProblemStore } from '../../store/problemStore';
import { StatsCards, ActivityChart, RecentSubmissions } from '../../components/Dashboard';
import { formatNumber, formatDate } from '../../utils/formatters';
import { submissionsApi } from '../../api/submissions';

export const StudentDashboard: React.FC = () => {
  const { user } = useAuthStore();
  const { userStats, fetchUserStats, isLoading: statsLoading } = useSubmissionStore();
  const { problems, fetchProblems, isLoading: problemsLoading } = useProblemStore();
  
  const [recentSubmissions, setRecentSubmissions] = useState<any[]>([]);
  const [activityData, setActivityData] = useState<Array<{date: string, submissions: number, accepted: number}>>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (user) {
      loadDashboardData();
    }
  }, [user]);

  const loadDashboardData = async () => {
    setLoading(true);
    try {
      await Promise.all([
        fetchUserStats(user!.id),
        fetchProblems({ page: 1, page_size: 10 }),
        loadRecentSubmissions(),
      ]);
      loadMockActivityData();
    } catch (error) {
      console.error('Error loading dashboard:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadRecentSubmissions = async () => {
    try {
      const response = await submissionsApi.getSubmissions({
        page: 1,
        page_size: 5
      });
      if (response?.items && response.items.length > 0) {
        setRecentSubmissions(response.items);
      } else {
        // Mock data khi chưa có submission
        setRecentSubmissions([
          {
            id: 1,
            problem_id: 1,
            problem_title: 'Tính tổng hai số',
            status: 'accepted',
            score: 100,
            execution_time: 0.5,
            submitted_at: new Date().toISOString()
          },
          {
            id: 2,
            problem_id: 2,
            problem_title: 'Two Sum',
            status: 'accepted',
            score: 100,
            execution_time: 0.5,
            submitted_at: new Date().toISOString()
          }
        ]);
      }
    } catch (error) {
      console.error('Error loading submissions:', error);
      setRecentSubmissions([]);
    }
  };

  const loadMockActivityData = () => {
    setActivityData([
      { date: 'Thứ 2', submissions: 5, accepted: 3 },
      { date: 'Thứ 3', submissions: 8, accepted: 5 },
      { date: 'Thứ 4', submissions: 3, accepted: 2 },
      { date: 'Thứ 5', submissions: 10, accepted: 7 },
      { date: 'Thứ 6', submissions: 6, accepted: 4 },
      { date: 'Thứ 7', submissions: 2, accepted: 1 },
      { date: 'CN', submissions: 4, accepted: 3 },
    ]);
  };

  // Tính toán thống kê từ submissions thực tế
  const getSubmissionStats = () => {
    const total = recentSubmissions.length;
    const accepted = recentSubmissions.filter(s => s.status === 'accepted').length;
    const solved = new Set(recentSubmissions.filter(s => s.status === 'accepted').map(s => s.problem_id)).size;
    
    return {
      solved_problems: userStats?.solved_problems || solved,
      total_submissions: userStats?.total_submissions || total,
      acceptance_rate: userStats?.acceptance_rate || (total > 0 ? (accepted / total * 100) : 0),
      plagiarism_flags: userStats?.plagiarism_flags || 0,
    };
  };

  const dashboardStats = getSubmissionStats();
  const isLoading = statsLoading || problemsLoading || loading;

  // Lấy danh sách bài tập hiển thị (ưu tiên bài public, nếu không thì lấy tất cả)
  const displayProblems = problems.length > 0 ? problems : [];

  return (
    <Container fluid className="py-4">
      {/* Welcome Header */}
      <Row className="mb-4">
        <Col>
          <div className="d-flex justify-content-between align-items-center flex-wrap gap-3">
            <div>
              <h2 className="mb-1">Chào mừng, {user?.full_name || user?.username || 'Sinh viên'}!</h2>
              <p className="text-muted mb-0">Tiếp tục hành trình chinh phục thử thách lập trình</p>
            </div>
            <div className="d-flex gap-4">
              <div className="text-center">
                <div className="text-success fw-bold fs-3">{dashboardStats.solved_problems}</div>
                <small className="text-muted">Đã giải</small>
              </div>
              <div className="text-center">
                <div className="text-primary fw-bold fs-3">{dashboardStats.total_submissions}</div>
                <small className="text-muted">Bài nộp</small>
              </div>
              <div className="text-center">
                <div className="text-info fw-bold fs-3">{dashboardStats.acceptance_rate.toFixed(1)}%</div>
                <small className="text-muted">Tỷ lệ đúng</small>
              </div>
            </div>
          </div>
        </Col>
      </Row>

      {/* Stats Cards */}
      <Row className="mb-4">
        <Col>
          <StatsCards stats={dashboardStats} variant="student" loading={isLoading} />
        </Col>
      </Row>

      {/* Activity Chart & Quick Stats */}
      <Row className="mb-4">
        <Col lg={8}>
          <ActivityChart 
            data={activityData} 
            title="Hoạt động trong tuần" 
            loading={isLoading}
          />
        </Col>
        <Col lg={4}>
          <Card className="shadow-sm h-100">
            <Card.Header className="bg-white border-bottom">
              <h6 className="mb-0 fw-semibold">
                <FaChartLine className="me-2 text-primary" />
                Tổng quan
              </h6>
            </Card.Header>
            <Card.Body>
              <div className="mb-3">
                <div className="d-flex justify-content-between mb-1">
                  <small>Bài đã giải</small>
                  <small className="fw-bold">{dashboardStats.solved_problems}</small>
                </div>
                <div className="progress" style={{ height: '6px' }}>
                  <div className="progress-bar bg-success" style={{ width: `${Math.min(100, dashboardStats.solved_problems * 10)}%` }} />
                </div>
              </div>
              <div className="mb-3">
                <div className="d-flex justify-content-between mb-1">
                  <small>Tỷ lệ chấp nhận</small>
                  <small className="fw-bold">{dashboardStats.acceptance_rate.toFixed(1)}%</small>
                </div>
                <div className="progress" style={{ height: '6px' }}>
                  <div className="progress-bar bg-primary" style={{ width: `${dashboardStats.acceptance_rate}%` }} />
                </div>
              </div>
              <div>
                <div className="d-flex justify-content-between mb-1">
                  <small>
                    <FaExclamationTriangle className="me-1 text-warning" size={12} />
                    Cảnh báo đạo văn
                  </small>
                  <small className={dashboardStats.plagiarism_flags > 0 ? 'text-warning fw-bold' : 'text-muted'}>
                    {dashboardStats.plagiarism_flags}
                  </small>
                </div>
                <div className="progress" style={{ height: '6px' }}>
                  <div className="progress-bar bg-warning" style={{ width: `${Math.min(100, dashboardStats.plagiarism_flags * 10)}%` }} />
                </div>
              </div>
              <hr className="my-3" />
              <div className="text-center">
                <Link to="/submissions" className="text-decoration-none small">
                  <FaHistory className="me-1" /> Xem lịch sử nộp bài
                </Link>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Recent Submissions & Recommended Problems */}
      <Row>
        <Col lg={7}>
          <RecentSubmissions 
            submissions={recentSubmissions.slice(0, 5)} 
            loading={isLoading}
          />
        </Col>
        <Col lg={5}>
          <Card className="shadow-sm h-100">
            <Card.Header className="bg-white border-bottom">
              <h6 className="mb-0 fw-semibold">
                <FaTrophy className="me-2 text-warning" />
                Bài tập đề xuất
              </h6>
            </Card.Header>
            <Card.Body className="p-0">
              {problemsLoading ? (
                <div className="text-center py-4">
                  <FaSpinner className="fa-spin text-primary" size={24} />
                  <p className="mt-2 small">Đang tải bài tập...</p>
                </div>
              ) : displayProblems.length === 0 ? (
                <div className="text-center py-4 text-muted">
                  <FaCode size={32} className="mb-2 opacity-50" />
                  <p>Chưa có bài tập nào</p>
                  <Link to="/problems" className="btn btn-sm btn-outline-primary">
                    Khám phá bài tập
                  </Link>
                </div>
              ) : (
                <div className="list-group list-group-flush">
                  {displayProblems.slice(0, 5).map((problem) => (
                    <Link
                      key={problem.id}
                      to={`/problems/${problem.id}`}
                      className="list-group-item list-group-item-action d-flex justify-content-between align-items-center"
                    >
                      <div className="d-flex flex-column">
                        <span className="fw-medium">{problem.title}</span>
                        <small className="text-muted">
                          ID: {problem.id} • {problem.total_submissions || 0} bài nộp
                        </small>
                      </div>
                      <div className="text-end">
                        <span className={`badge bg-${
                          problem.difficulty === 'easy' ? 'success' : 
                          problem.difficulty === 'medium' ? 'warning' : 'danger'
                        } mb-1`}>
                          {problem.difficulty === 'easy' ? 'Dễ' : 
                           problem.difficulty === 'medium' ? 'Trung bình' : 'Khó'}
                        </span>
                        <div className="small text-muted">
                          {problem.acceptance_rate?.toFixed(1) || 0}% đúng
                        </div>
                      </div>
                    </Link>
                  ))}
                </div>
              )}
              {displayProblems.length > 5 && (
                <div className="text-center py-2 border-top">
                  <Link to="/problems" className="text-decoration-none small">
                    Xem tất cả {displayProblems.length} bài tập →
                  </Link>
                </div>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default StudentDashboard;