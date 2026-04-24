// frontend/src/pages/auth/Login.tsx

import React, { useState } from 'react';
import { Form, Button, Card, Container, Row, Col, Alert } from 'react-bootstrap';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { FaCode, FaEnvelope, FaLock } from 'react-icons/fa';
import { useAuth } from '../../hooks/useAuth';

export const Login: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { handleLogin, isLoading, error } = useAuth();
  const [formData, setFormData] = useState({
    username: '',
    password: '',
  });
  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({});

  const from = location.state?.from?.pathname || '/dashboard';

  // Xác thực dữ liệu form
  const validate = (): boolean => {
    const errors: Record<string, string> = {};
    if (!formData.username) errors.username = 'Vui lòng nhập tên đăng nhập hoặc email';
    if (!formData.password) errors.password = 'Vui lòng nhập mật khẩu';
    setValidationErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (validate()) {
      const success = await handleLogin(formData.username, formData.password);
      if (success) {
        navigate(from, { replace: true });
      }
    }
  };

  const handleChange = (field: string, value: string) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    if (validationErrors[field]) {
      setValidationErrors(prev => ({ ...prev, [field]: '' }));
    }
  };

  return (
    <Container fluid className="vh-100 d-flex align-items-center justify-content-center bg-light">
      <Row className="w-100 justify-content-center">
        <Col md={6} lg={4}>
          <Card className="shadow-lg border-0">
            <Card.Body className="p-5">
              <div className="text-center mb-4">
                <FaCode size={48} className="text-primary mb-3" />
                <h3 className="fw-bold">Chào mừng trở lại</h3>
                <p className="text-muted">Đăng nhập để tiếp tục sử dụng Online Judge</p>
              </div>

              {error && (
                <Alert variant="danger" className="mb-4">
                  {error}
                </Alert>
              )}

              <Form onSubmit={handleSubmit}>
                <Form.Group className="mb-3">
                  <Form.Label>Tên đăng nhập hoặc Email</Form.Label>
                  <div className="position-relative">
                    <FaEnvelope className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                    <Form.Control
                      type="text"
                      placeholder="Nhập tên đăng nhập hoặc email"
                      className="ps-5 py-2"
                      value={formData.username}
                      onChange={(e) => handleChange('username', e.target.value)}
                      isInvalid={!!validationErrors.username}
                    />
                  </div>
                  <Form.Control.Feedback type="invalid">
                    {validationErrors.username}
                  </Form.Control.Feedback>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Mật khẩu</Form.Label>
                  <div className="position-relative">
                    <FaLock className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                    <Form.Control
                      type="password"
                      placeholder="Nhập mật khẩu"
                      className="ps-5 py-2"
                      value={formData.password}
                      onChange={(e) => handleChange('password', e.target.value)}
                      isInvalid={!!validationErrors.password}
                    />
                  </div>
                  <Form.Control.Feedback type="invalid">
                    {validationErrors.password}
                  </Form.Control.Feedback>
                </Form.Group>

                <div className="d-flex justify-content-between mb-4">
                  <Form.Check type="checkbox" label="Ghi nhớ đăng nhập" />
                  <Link to="/forgot-password" className="text-decoration-none">
                    Quên mật khẩu?
                  </Link>
                </div>

                <Button
                  type="submit"
                  variant="primary"
                  className="w-100 py-2 mb-3"
                  disabled={isLoading}
                >
                  {isLoading ? 'Đang đăng nhập...' : 'Đăng nhập'}
                </Button>

                <div className="text-center">
                  <span className="text-muted">Chưa có tài khoản? </span>
                  <Link to="/register" className="text-decoration-none">
                    Đăng ký
                  </Link>
                </div>
              </Form>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default Login;