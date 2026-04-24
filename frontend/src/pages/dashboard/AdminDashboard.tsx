// frontend/src/pages/dashboard/AdminDashboard.tsx

import React, { useEffect, useState } from 'react';
import { Container, Row, Col, Card, Button } from 'react-bootstrap';
import { Link } from 'react-router-dom';
import { FaUsers, FaBook, FaCode, FaExclamationTriangle, FaServer, FaDatabase, FaShieldAlt, FaChartLine, FaSync } from 'react-icons/fa';
import { useAuthStore } from '../../store/authStore';
import { useStatsStore } from '../../store/statsStore';
import { useAdminStore } from '../../store/adminStore';
import { StatsCards, ActivityChart, PlagiarismChart, TopProblems } from '../../components/Dashboard';
import { formatNumber, formatDate } from '../../utils/formatters';
import { adminApi } from '../../api/admin';

export const AdminDashboard: React.FC = () => {
  const { user } = useAuthStore();
  const { dashboardStats, fetchDashboardStats, isLoading: statsLoading } = useStatsStore();
  const { systemStats, fetchSystemStats, serverResources, fetchServerResources } = useAdminStore();
  
  const [topPlagiarismProblems, setTopPlagiarismProblems] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // Mock data cho biểu đồ hoạt động (API đang bị CORS)
  const activityData = [
    { date: 'Thứ 2', submissions: 45, accepted: 28 },
    { date: 'Thứ 3', submissions: 52, accepted: 31 },
    { date: 'Thứ 4', submissions: 38, accepted: 22 },
    { date: 'Thứ 5', submissions: 61, accepted: 35 },
    { date: 'Thứ 6', submissions: 47, accepted: 29 },
    { date: 'Thứ 7', submissions: 23, accepted: 15 },
    { date: 'CN', submissions: 31, accepted: 19 },
  ];

  useEffect(() => {
    loadAllData();
  }, []);

  const loadAllData = async () => {
    setIsLoading(true);
    try {
      await Promise.all([
        fetchDashboardStats(),
        fetchSystemStats(30),
        fetchServerResources(),
        loadTopPlagiarismProblems(),
      ]);
    } catch (error) {
      console.error('Error loading admin dashboard:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const loadTopPlagiarismProblems = async () => {
    try {
      const overview = await adminApi.getPlagiarismOverview(30);
      if (overview && overview.top_problems) {
        setTopPlagiarismProblems(overview.top_problems);
      }
    } catch (error) {
      console.error('Error loading top plagiarism problems:', error);
      setTopPlagiarismProblems([]);
    }
  };

  const dashboardStatsData = {
    total_users: dashboardStats?.total_users || 0,
    total_problems: dashboardStats?.total_problems || 0,
    total_submissions: dashboardStats?.total_submissions || 0,
    plagiarism_rate: dashboardStats?.plagiarism_rate || 0,
  };

  const plagiarismData = {
    high_risk: dashboardStats?.high_risk_submissions || 0,
    medium_risk: (dashboardStats?.flagged_submissions || 0) - (dashboardStats?.high_risk_submissions || 0),
    low_risk: 0,
    no_risk: Math.max(0, (dashboardStats?.total_submissions || 0) - (dashboardStats?.flagged_submissions || 0)),
  };

  const loading = statsLoading || isLoading;

  return (
    <Container fluid className="py-4">
      {/* Header */}
      <Row className="mb-4">
        <Col>
          <div className="d-flex justify-content-between align-items-center flex-wrap gap-3">
            <div>
              <h2 className="mb-1">Bảng điều khiển Quản trị viên</h2>
              <p className="text-muted mb-0">
                Chào mừng trở lại, {user?.full_name || user?.username}!
              </p>
            </div>
            <div className="d-flex gap-2">
              <Link to="/admin/users/pending" className="btn btn-warning">
                <FaUsers className="me-2" />
                Phê duyệt đang chờ
              </Link>
              <Button variant="outline-secondary" onClick={loadAllData} disabled={loading}>
                <FaSync className={`me-2 ${loading ? 'fa-spin' : ''}`} />
                Làm mới
              </Button>
            </div>
          </div>
        </Col>
      </Row>

      {/* Stats Cards */}
      <Row className="mb-4">
        <Col>
          <StatsCards stats={dashboardStatsData} variant="admin" loading={loading} />
        </Col>
      </Row>

      {/* System Resources & Quick Actions */}
      <Row className="mb-4">
        <Col lg={6}>
          <Card className="shadow-sm h-100">
            <Card.Header className="bg-white border-bottom">
              <h6 className="mb-0 fw-semibold">
                <FaServer className="me-2 text-primary" />
                Tài nguyên hệ thống
              </h6>
            </Card.Header>
            <Card.Body>
              {serverResources ? (
                <>
                  <div className="mb-3">
                    <div className="d-flex justify-content-between mb-1">
                      <small>CPU</small>
                      <small className={serverResources.cpu.percent > 80 ? 'text-danger' : 'text-primary'}>
                        {serverResources.cpu.percent}%
                      </small>
                    </div>
                    <div className="progress" style={{ height: '8px' }}>
                      <div className={`progress-bar ${serverResources.cpu.percent > 80 ? 'bg-danger' : 'bg-primary'}`} 
                           style={{ width: `${serverResources.cpu.percent}%` }} />
                    </div>
                  </div>
                  <div className="mb-3">
                    <div className="d-flex justify-content-between mb-1">
                      <small>RAM</small>
                      <small className={serverResources.memory.percent > 80 ? 'text-danger' : 'text-success'}>
                        {serverResources.memory.percent}%
                      </small>
                    </div>
                    <div className="progress" style={{ height: '8px' }}>
                      <div className={`progress-bar ${serverResources.memory.percent > 80 ? 'bg-danger' : 'bg-success'}`} 
                           style={{ width: `${serverResources.memory.percent}%` }} />
                    </div>
                    <small className="text-muted">
                      {formatNumber(serverResources.memory.used_mb)} MB / {formatNumber(serverResources.memory.total_mb)} MB
                    </small>
                  </div>
                  <div>
                    <div className="d-flex justify-content-between mb-1">
                      <small>Disk</small>
                      <small className={serverResources.disk.percent > 85 ? 'text-danger' : 'text-warning'}>
                        {serverResources.disk.percent}%
                      </small>
                    </div>
                    <div className="progress" style={{ height: '8px' }}>
                      <div className={`progress-bar ${serverResources.disk.percent > 85 ? 'bg-danger' : 'bg-warning'}`} 
                           style={{ width: `${serverResources.disk.percent}%` }} />
                    </div>
                    <small className="text-muted">
                      {serverResources.disk.used_gb.toFixed(2)} GB / {serverResources.disk.total_gb.toFixed(2)} GB
                    </small>
                  </div>
                </>
              ) : (
                <div className="text-center py-4 text-muted">
                  <FaServer size={32} className="mb-2 opacity-50" />
                  <p>Đang tải tài nguyên hệ thống...</p>
                </div>
              )}
            </Card.Body>
          </Card>
        </Col>
        <Col lg={6}>
          <Card className="shadow-sm h-100">
            <Card.Header className="bg-white border-bottom">
              <h6 className="mb-0 fw-semibold">
                <FaShieldAlt className="me-2 text-warning" />
                Thao tác nhanh
              </h6>
            </Card.Header>
            <Card.Body>
              <div className="d-grid gap-2">
                <Link to="/admin/users" className="btn btn-outline-primary">
                  <FaUsers className="me-2" /> Quản lý người dùng
                </Link>
                <Link to="/admin/backups" className="btn btn-outline-info">
                  <FaDatabase className="me-2" /> Sao lưu & Khôi phục
                </Link>
                <Link to="/admin/plagiarism" className="btn btn-outline-warning">
                  <FaExclamationTriangle className="me-2" /> Xem báo cáo đạo văn
                </Link>
                <Link to="/admin/logs" className="btn btn-outline-secondary">
                  <FaCode className="me-2" /> Xem logs hệ thống
                </Link>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Charts */}
      <Row className="mb-4">
        <Col lg={8}>
          <ActivityChart data={activityData} title="Hoạt động hệ thống (7 ngày qua)" loading={loading} />
        </Col>
        <Col lg={4}>
          <PlagiarismChart data={plagiarismData} title="Tổng quan đạo văn" loading={loading} />
        </Col>
      </Row>

      {/* Top Problems & System Info */}
      <Row>
        <Col lg={7}>
          <TopProblems 
            problems={topPlagiarismProblems.map(p => ({
              id: p.problem_id,
              title: p.title,
              plagiarism_count: p.reports
            }))} 
            title="Bài tập có nhiều đạo văn nhất" 
            loading={loading}
          />
        </Col>
        <Col lg={5}>
          <Card className="shadow-sm h-100">
            <Card.Header className="bg-white border-bottom">
              <h6 className="mb-0 fw-semibold">
                <FaChartLine className="me-2 text-info" />
                Thông tin hệ thống
              </h6>
            </Card.Header>
            <Card.Body>
              <div className="mb-2 d-flex justify-content-between">
                <span className="text-muted">Phiên bản:</span>
                <span>v1.0.0</span>
              </div>
              <div className="mb-2 d-flex justify-content-between">
                <span className="text-muted">Môi trường:</span>
                <span className="text-info">Development</span>
              </div>
              <div className="mb-2 d-flex justify-content-between">
                <span className="text-muted">Tổng submissions:</span>
                <span className="fw-bold">{formatNumber(dashboardStats?.total_submissions || 0)}</span>
              </div>
              <div className="mb-2 d-flex justify-content-between">
                <span className="text-muted">Tỉ lệ đạo văn:</span>
                <span className={dashboardStats?.plagiarism_rate > 20 ? 'text-danger' : 'text-success'}>
                  {dashboardStats?.plagiarism_rate || 0}%
                </span>
              </div>
              <hr />
              <div className="text-muted small">
                <FaSync className="me-1" size={12} />
                Cập nhật lần cuối: {formatDate(new Date().toISOString(), 'datetime')}
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default AdminDashboard;