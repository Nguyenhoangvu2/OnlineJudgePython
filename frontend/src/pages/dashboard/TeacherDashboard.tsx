// frontend/src/pages/dashboard/TeacherDashboard.tsx

import React, { useEffect } from 'react';
import { Container, Row, Col, Card, Table, Badge } from 'react-bootstrap';
import { Link } from 'react-router-dom';
import { FaUsers, FaBook, FaCode, FaExclamationTriangle, FaChartLine } from 'react-icons/fa';
import { useAuthStore } from '../../store/authStore';
import { useStatsStore } from '../../store/statsStore';
import { useProblemStore } from '../../store/problemStore';
import { StatsCards, ActivityChart, PlagiarismChart, TopProblems } from '../../components/Dashboard';
import { formatNumber } from '../../utils/formatters';

export const TeacherDashboard: React.FC = () => {
  const { user } = useAuthStore();
  const { teacherDashboard, fetchTeacherDashboard, isLoading: statsLoading } = useStatsStore();
  const { problems, fetchMyProblems, isLoading: problemsLoading } = useProblemStore();

  useEffect(() => {
    fetchTeacherDashboard();
    fetchMyProblems({ page: 1, page_size: 10 });
  }, []);

  // Chuẩn bị dữ liệu thống kê cho dashboard
  const dashboardStats = {
    total_students: teacherDashboard?.total_students || 0,
    total_problems: teacherDashboard?.total_problems || problems.length,
    total_submissions: teacherDashboard?.total_submissions || 0,
    plagiarism_rate: teacherDashboard?.plagiarism_rate || 0,
  };

  // Chuẩn bị dữ liệu hoạt động
  const activityData = teacherDashboard?.weekly_plagiarism_trend?.map(item => ({
    date: item.date,
    submissions: 0,
    accepted: item.count,
  })) || [
    { date: 'Thứ 2', submissions: 0, accepted: 0 },
    { date: 'Thứ 3', submissions: 0, accepted: 0 },
    { date: 'Thứ 4', submissions: 0, accepted: 0 },
    { date: 'Thứ 5', submissions: 0, accepted: 0 },
    { date: 'Thứ 6', submissions: 0, accepted: 0 },
    { date: 'Thứ 7', submissions: 0, accepted: 0 },
    { date: 'CN', submissions: 0, accepted: 0 },
  ];

  // Chuẩn bị dữ liệu đạo văn
  const plagiarismData = {
    high_risk: teacherDashboard?.high_risk_students || 0,
    medium_risk: teacherDashboard?.medium_risk_students || 0,
    low_risk: teacherDashboard?.low_risk_students || 0,
    no_risk: teacherDashboard?.no_risk_students || 0,
  };

  // Chuẩn bị danh sách bài tập hàng đầu
  const topProblems = teacherDashboard?.top_plagiarism_problems?.map(p => ({
    problem_id: p.problem_id,
    title: p.title,
    difficulty: 'medium',
    acceptance_rate: 0,
    submission_count: p.plagiarism_count,
  })) || [];

  return (
    <Container fluid className="py-4">
      {/* Phần chào mừng */}
      <Row className="mb-4">
        <Col>
          <div className="d-flex justify-content-between align-items-center">
            <div>
              <h2 className="mb-1">Bảng điều khiển Giảng viên</h2>
              <p className="text-muted">Chào mừng trở lại, {user?.full_name || user?.username}!</p>
            </div>
            <Link to="/problems/create" className="btn btn-primary">
              <FaBook className="me-2" />
              Tạo bài tập mới
            </Link>
          </div>
        </Col>
      </Row>

      {/* Thẻ thống kê */}
      <Row className="mb-4">
        <Col>
          <StatsCards stats={dashboardStats} variant="teacher" loading={statsLoading} />
        </Col>
      </Row>

      {/* Biểu đồ */}
      <Row className="mb-4">
        <Col lg={8}>
          <ActivityChart data={activityData} title="Xu hướng đạo văn (Theo tuần)" type="bar" />
        </Col>
        <Col lg={4}>
          <PlagiarismChart data={plagiarismData} title="Phân bố rủi ro sinh viên" />
        </Col>
      </Row>

      {/* Bài tập hàng đầu & Tổng quan lớp */}
      <Row className="mb-4">
        <Col lg={7}>
          <TopProblems problems={topProblems} title="Bài tập bị đạo văn nhiều nhất" loading={statsLoading} />
        </Col>
        <Col lg={5}>
          <Card className="shadow-sm h-100">
            <Card.Header className="bg-white border-bottom">
              <h6 className="mb-0 fw-semibold">Tổng quan lớp học</h6>
            </Card.Header>
            <Card.Body>
              <div className="mb-4">
                <div className="d-flex justify-content-between mb-2">
                  <span>Tổng số sinh viên</span>
                  <span className="fw-bold">{formatNumber(teacherDashboard?.total_students || 0)}</span>
                </div>
                <div className="d-flex justify-content-between mb-2">
                  <span>Sinh viên đang hoạt động</span>
                  <span className="fw-bold text-success">
                    {formatNumber((teacherDashboard?.total_students || 0) - (teacherDashboard?.students_with_plagiarism || 0))}
                  </span>
                </div>
                <div className="d-flex justify-content-between mb-2">
                  <span>Sinh viên có đạo văn</span>
                  <span className="fw-bold text-warning">{formatNumber(teacherDashboard?.students_with_plagiarism || 0)}</span>
                </div>
                <div className="d-flex justify-content-between">
                  <span>Tỷ lệ chấp nhận trung bình</span>
                  <span className="fw-bold text-info">{teacherDashboard?.acceptance_rate?.toFixed(1) || 0}%</span>
                </div>
              </div>
              <hr />
              <div>
                <h6 className="mb-3">Phân bố rủi ro</h6>
                <div className="d-flex justify-content-between mb-1">
                  <small>Rủi ro cao</small>
                  <small className="text-danger">{plagiarismData.high_risk}</small>
                </div>
                <div className="progress mb-2" style={{ height: '6px' }}>
                  <div className="progress-bar bg-danger" style={{ width: `${(plagiarismData.high_risk / (teacherDashboard?.total_students || 1)) * 100}%` }} />
                </div>
                <div className="d-flex justify-content-between mb-1">
                  <small>Rủi ro trung bình</small>
                  <small className="text-warning">{plagiarismData.medium_risk}</small>
                </div>
                <div className="progress mb-2" style={{ height: '6px' }}>
                  <div className="progress-bar bg-warning" style={{ width: `${(plagiarismData.medium_risk / (teacherDashboard?.total_students || 1)) * 100}%` }} />
                </div>
                <div className="d-flex justify-content-between mb-1">
                  <small>Rủi ro thấp</small>
                  <small className="text-info">{plagiarismData.low_risk}</small>
                </div>
                <div className="progress mb-2" style={{ height: '6px' }}>
                  <div className="progress-bar bg-info" style={{ width: `${(plagiarismData.low_risk / (teacherDashboard?.total_students || 1)) * 100}%` }} />
                </div>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Bảng bài nộp gần đây */}
      <Row>
        <Col>
          <Card className="shadow-sm">
            <Card.Header className="bg-white border-bottom d-flex justify-content-between align-items-center">
              <h6 className="mb-0 fw-semibold">Bài nộp gần đây của sinh viên</h6>
              <Link to="/submissions" className="text-primary small">Xem tất cả</Link>
            </Card.Header>
            <Card.Body className="p-0">
              <Table hover className="mb-0">
                <thead className="table-light">
                  <tr>
                    <th>Sinh viên</th>
                    <th>Bài tập</th>
                    <th>Trạng thái</th>
                    <th>Điểm</th>
                    <th>Đạo văn</th>
                    <th>Nộp lúc</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td colSpan={6} className="text-center text-muted py-4">
                      Không có bài nộp gần đây
                    </td>
                  </tr>
                </tbody>
              </Table>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default TeacherDashboard;