// frontend/src/pages/profile/Profile.tsx

import React, { useState, useEffect } from 'react';
import { Container, Row, Col, Card, Form, Button, Alert, Tabs, Tab, Badge } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';
import { FaUser, FaEnvelope, FaPhone, FaGraduationCap, FaBook, FaCode, FaCheckCircle, FaExclamationTriangle, FaSave, FaEdit } from 'react-icons/fa';
import { useAuthStore } from '../../store/authStore';
import { useSubmissionStore } from '../../store/submissionStore';
import { useUserStore } from '../../store/userStore';
import { showToast, Loading } from '../../components/Common';
import { formatDate, formatNumber, getSubmissionStatusDisplay } from '../../utils/formatters';
import { isValidPhone } from '../../utils/validators';
import { ActivityChart, RecentSubmissions } from '../../components/Dashboard';

export const Profile: React.FC = () => {
  const navigate = useNavigate();
  const { user, updateUser, isLoading: authLoading } = useAuthStore();
  const { userStats, fetchUserStats, isLoading: statsLoading } = useSubmissionStore();
  const { updateProfile } = useUserStore();
  
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState({
    full_name: '',
    phone: '',
    student_id: '',
    class_name: '',
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [activeTab, setActiveTab] = useState('profile');

  useEffect(() => {
    if (user) {
      setFormData({
        full_name: user.full_name || '',
        phone: user.phone || '',
        student_id: user.student_id || '',
        class_name: user.class_name || '',
      });
      if (user.id) {
        fetchUserStats(user.id);
      }
    }
  }, [user]);

  const validate = (): boolean => {
    const newErrors: Record<string, string> = {};
    
    if (formData.phone && !isValidPhone(formData.phone)) {
      newErrors.phone = 'Số điện thoại không hợp lệ (10-15 chữ số)';
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validate()) return;
    
    const success = await updateProfile(formData);
    if (success) {
      showToast({ message: 'Cập nhật hồ sơ thành công!', type: 'success' });
      setIsEditing(false);
      if (user) {
        updateUser({ ...user, ...formData });
      }
    }
  };

  const handleChange = (field: string, value: string) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    if (errors[field]) {
      setErrors(prev => ({ ...prev, [field]: '' }));
    }
  };

  if (authLoading || !user) {
    return <Loading fullScreen text="Đang tải hồ sơ..." />;
  }

  // Chuẩn bị dữ liệu hoạt động cho biểu đồ
  const activityData = userStats?.daily_submissions?.map(day => ({
    date: day.date,
    submissions: day.count,
    accepted: 0,
  })) || [
    { date: 'Thứ 2', submissions: 0, accepted: 0 },
    { date: 'Thứ 3', submissions: 0, accepted: 0 },
    { date: 'Thứ 4', submissions: 0, accepted: 0 },
    { date: 'Thứ 5', submissions: 0, accepted: 0 },
    { date: 'Thứ 6', submissions: 0, accepted: 0 },
    { date: 'Thứ 7', submissions: 0, accepted: 0 },
    { date: 'CN', submissions: 0, accepted: 0 },
  ];

  // Chuẩn bị bài nộp gần đây
  const recentSubmissions = userStats?.status_breakdown ? [] : [];

  const getRoleBadge = () => {
    const roleMap = {
      student: { text: 'Sinh viên', color: 'primary' },
      teacher: { text: 'Giảng viên', color: 'warning' },
      admin: { text: 'Quản trị viên', color: 'danger' },
    };
    const info = roleMap[user.role] || { text: user.role, color: 'secondary' };
    return <Badge bg={info.color}>{info.text}</Badge>;
  };

  return (
    <Container fluid className="py-4">
      {/* Header */}
      <Row className="mb-4">
        <Col>
          <h2 className="mb-1">Hồ sơ của tôi</h2>
          <p className="text-muted">Quản lý thông tin cá nhân của bạn</p>
        </Col>
      </Row>

      <Row>
        {/* Sidebar - Thông tin người dùng */}
        <Col lg={4} className="mb-4">
          <Card className="shadow-sm text-center">
            <Card.Body>
              <div className="mb-3">
                <div 
                  className="bg-primary rounded-circle d-flex align-items-center justify-content-center mx-auto"
                  style={{ width: '100px', height: '100px' }}
                >
                  <span className="text-white display-4">
                    {user.full_name?.[0] || user.username[0]}
                  </span>
                </div>
              </div>
              <h4>{user.full_name || user.username}</h4>
              <p className="text-muted">@{user.username}</p>
              <div className="mb-3">{getRoleBadge()}</div>
              <div className="d-flex justify-content-center gap-3">
                <div className="text-center">
                  <div className="h5 mb-0">{formatNumber(userStats?.total_submissions || 0)}</div>
                  <small className="text-muted">Bài nộp</small>
                </div>
                <div className="text-center">
                  <div className="h5 mb-0">{formatNumber(userStats?.solved_problems || 0)}</div>
                  <small className="text-muted">Đã giải</small>
                </div>
                <div className="text-center">
                  <div className="h5 mb-0">{userStats?.acceptance_rate?.toFixed(1) || 0}%</div>
                  <small className="text-muted">Thành công</small>
                </div>
              </div>
            </Card.Body>
          </Card>

          {/* Thẻ thống kê */}
          <Card className="shadow-sm mt-4">
            <Card.Header className="bg-white border-bottom">
              <strong>Thống kê</strong>
            </Card.Header>
            <Card.Body>
              <div className="mb-3">
                <div className="d-flex justify-content-between mb-1">
                  <small>Thành viên từ</small>
                  <small className="text-muted">{formatDate(user.created_at, 'date')}</small>
                </div>
                {user.last_login && (
                  <div className="d-flex justify-content-between mb-1">
                    <small>Đăng nhập cuối</small>
                    <small className="text-muted">{formatDate(user.last_login)}</small>
                  </div>
                )}
                <div className="d-flex justify-content-between">
                  <small>Số lần đăng nhập</small>
                  <small className="text-muted">{user.login_count || 0}</small>
                </div>
              </div>
              <hr />
              <div className="mb-2">
                <div className="d-flex justify-content-between mb-1">
                  <small>Tỷ lệ chấp nhận</small>
                  <small className="text-success">{userStats?.acceptance_rate?.toFixed(1) || 0}%</small>
                </div>
                <div className="progress" style={{ height: '6px' }}>
                  <div 
                    className="progress-bar bg-success" 
                    style={{ width: `${userStats?.acceptance_rate || 0}%` }}
                  />
                </div>
              </div>
              <div>
                <div className="d-flex justify-content-between mb-1">
                  <small>Cảnh báo đạo văn</small>
                  <small className="text-warning">{userStats?.plagiarism_flags || 0}</small>
                </div>
                <div className="progress" style={{ height: '6px' }}>
                  <div 
                    className="progress-bar bg-warning" 
                    style={{ width: `${Math.min(100, (userStats?.plagiarism_flags || 0) * 10)}%` }}
                  />
                </div>
              </div>
            </Card.Body>
          </Card>
        </Col>

        {/* Nội dung chính - Tab */}
        <Col lg={8}>
          <Card className="shadow-sm">
            <Card.Header className="bg-white border-bottom">
              <Tabs
                activeKey={activeTab}
                onSelect={(k) => setActiveTab(k || 'profile')}
                className="mb-0"
              >
                <Tab eventKey="profile" title="Thông tin hồ sơ" />
                <Tab eventKey="activity" title="Hoạt động" />
                <Tab eventKey="submissions" title="Bài nộp gần đây" />
              </Tabs>
            </Card.Header>
            <Card.Body>
              {activeTab === 'profile' && (
                <>
                  {isEditing ? (
                    <Form onSubmit={handleSubmit}>
                      <Form.Group className="mb-3">
                        <Form.Label>Họ và tên</Form.Label>
                        <Form.Control
                          type="text"
                          value={formData.full_name}
                          onChange={(e) => handleChange('full_name', e.target.value)}
                          placeholder="Nhập họ và tên của bạn"
                        />
                      </Form.Group>

                      <Form.Group className="mb-3">
                        <Form.Label>Số điện thoại</Form.Label>
                        <div className="position-relative">
                          <FaPhone className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                          <Form.Control
                            type="tel"
                            className="ps-5"
                            value={formData.phone}
                            onChange={(e) => handleChange('phone', e.target.value)}
                            placeholder="Nhập số điện thoại"
                            isInvalid={!!errors.phone}
                          />
                        </div>
                        <Form.Control.Feedback type="invalid">
                          {errors.phone}
                        </Form.Control.Feedback>
                      </Form.Group>

                      {user.role === 'student' && (
                        <>
                          <Form.Group className="mb-3">
                            <Form.Label>Mã số sinh viên</Form.Label>
                            <div className="position-relative">
                              <FaGraduationCap className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                              <Form.Control
                                type="text"
                                className="ps-5"
                                value={formData.student_id}
                                onChange={(e) => handleChange('student_id', e.target.value)}
                                placeholder="Nhập mã số sinh viên"
                              />
                            </div>
                          </Form.Group>

                          <Form.Group className="mb-3">
                            <Form.Label>Lớp</Form.Label>
                            <Form.Control
                              type="text"
                              value={formData.class_name}
                              onChange={(e) => handleChange('class_name', e.target.value)}
                              placeholder="Nhập tên lớp"
                            />
                          </Form.Group>
                        </>
                      )}

                      <div className="d-flex gap-2">
                        <Button type="submit" variant="primary" disabled={statsLoading}>
                          <FaSave className="me-2" />
                          Lưu thay đổi
                        </Button>
                        <Button variant="outline-secondary" onClick={() => setIsEditing(false)}>
                          Hủy
                        </Button>
                      </div>
                    </Form>
                  ) : (
                    <>
                      <div className="d-flex justify-content-end mb-3">
                        <Button variant="outline-primary" size="sm" onClick={() => setIsEditing(true)}>
                          <FaEdit className="me-2" />
                          Chỉnh sửa hồ sơ
                        </Button>
                      </div>

                      <div className="mb-3">
                        <label className="text-muted small mb-1">Họ và tên</label>
                        <div className="d-flex align-items-center">
                          <FaUser className="me-2 text-muted" />
                          <span>{user.full_name || 'Chưa cung cấp'}</span>
                        </div>
                      </div>

                      <div className="mb-3">
                        <label className="text-muted small mb-1">Email</label>
                        <div className="d-flex align-items-center">
                          <FaEnvelope className="me-2 text-muted" />
                          <span>{user.email}</span>
                        </div>
                      </div>

                      <div className="mb-3">
                        <label className="text-muted small mb-1">Điện thoại</label>
                        <div className="d-flex align-items-center">
                          <FaPhone className="me-2 text-muted" />
                          <span>{user.phone || 'Chưa cung cấp'}</span>
                        </div>
                      </div>

                      {user.role === 'student' && (
                        <>
                          <div className="mb-3">
                            <label className="text-muted small mb-1">Mã số sinh viên</label>
                            <div className="d-flex align-items-center">
                              <FaGraduationCap className="me-2 text-muted" />
                              <span>{user.student_id || 'Chưa cung cấp'}</span>
                            </div>
                          </div>
                          <div className="mb-3">
                            <label className="text-muted small mb-1">Lớp</label>
                            <div className="d-flex align-items-center">
                              <FaBook className="me-2 text-muted" />
                              <span>{user.class_name || 'Chưa cung cấp'}</span>
                            </div>
                          </div>
                        </>
                      )}
                    </>
                  )}
                </>
              )}

              {activeTab === 'activity' && (
                <>
                  <ActivityChart data={activityData} title="Hoạt động nộp bài (7 ngày qua)" />
                  <div className="mt-4">
                    <h6>Phân bố trạng thái</h6>
                    {userStats?.status_breakdown && Object.entries(userStats.status_breakdown).map(([status, count]) => {
                      const display = getSubmissionStatusDisplay(status);
                      return (
                        <div key={status} className="mb-2">
                          <div className="d-flex justify-content-between mb-1">
                            <small>{display.label}</small>
                            <small className="text-muted">{count}</small>
                          </div>
                          <div className="progress" style={{ height: '6px' }}>
                            <div 
                              className={`progress-bar bg-${display.color}`} 
                              style={{ width: `${(count / (userStats.total_submissions || 1)) * 100}%` }}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </>
              )}

              {activeTab === 'submissions' && (
                <RecentSubmissions 
                  submissions={recentSubmissions} 
                  loading={statsLoading}
                />
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default Profile;