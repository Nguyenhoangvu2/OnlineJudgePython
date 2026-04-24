// frontend/src/pages/auth/ForgotPassword.tsx

import React, { useState } from 'react';
import { Form, Button, Card, Container, Row, Col, Alert } from 'react-bootstrap';
import { Link } from 'react-router-dom';
import { FaCode, FaEnvelope, FaArrowLeft } from 'react-icons/fa';
import { authApi } from '../../api/auth';
import { isValidEmail } from '../../utils/validators';
import { showToast } from '../../components/Common/Toast';

export const ForgotPassword: React.FC = () => {
  const [email, setEmail] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isSubmitted, setIsSubmitted] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!email) {
      setError('Vui lòng nhập email');
      return;
    }
    if (!isValidEmail(email)) {
      setError('Email không hợp lệ');
      return;
    }

    setIsLoading(true);
    setError('');

    try {
      await authApi.forgotPassword({ email });
      setIsSubmitted(true);
      showToast({ message: 'Đã gửi liên kết đặt lại mật khẩu đến email của bạn', type: 'success' });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Không thể gửi liên kết đặt lại mật khẩu');
    } finally {
      setIsLoading(false);
    }
  };

  // Hiển thị màn hình xác nhận đã gửi email
  if (isSubmitted) {
    return (
      <Container fluid className="vh-100 d-flex align-items-center justify-content-center bg-light">
        <Row className="w-100 justify-content-center">
          <Col md={6} lg={4}>
            <Card className="shadow-lg border-0">
              <Card.Body className="p-5 text-center">
                <FaCode size={48} className="text-primary mb-3" />
                <h4 className="fw-bold mb-3">Kiểm tra email của bạn</h4>
                <p className="text-muted mb-4">
                  Chúng tôi đã gửi liên kết đặt lại mật khẩu đến <strong>{email}</strong>
                </p>
                <Link to="/login" className="text-decoration-none">
                  <Button variant="outline-primary" className="w-100">
                    <FaArrowLeft className="me-2" />
                    Quay lại đăng nhập
                  </Button>
                </Link>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      </Container>
    );
  }

  return (
    <Container fluid className="vh-100 d-flex align-items-center justify-content-center bg-light">
      <Row className="w-100 justify-content-center">
        <Col md={6} lg={4}>
          <Card className="shadow-lg border-0">
            <Card.Body className="p-5">
              <div className="text-center mb-4">
                <FaCode size={48} className="text-primary mb-3" />
                <h3 className="fw-bold">Quên mật khẩu?</h3>
                <p className="text-muted">
                  Nhập email của bạn để nhận liên kết đặt lại mật khẩu
                </p>
              </div>

              {error && (
                <Alert variant="danger" className="mb-4">
                  {error}
                </Alert>
              )}

              <Form onSubmit={handleSubmit}>
                <Form.Group className="mb-4">
                  <Form.Label>Địa chỉ email</Form.Label>
                  <div className="position-relative">
                    <FaEnvelope className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                    <Form.Control
                      type="email"
                      placeholder="Nhập email của bạn"
                      className="ps-5 py-2"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                    />
                  </div>
                </Form.Group>

                <Button
                  type="submit"
                  variant="primary"
                  className="w-100 py-2 mb-3"
                  disabled={isLoading}
                >
                  {isLoading ? 'Đang gửi...' : 'Gửi liên kết đặt lại'}
                </Button>

                <div className="text-center">
                  <Link to="/login" className="text-decoration-none">
                    <FaArrowLeft className="me-1" />
                    Quay lại đăng nhập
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

export default ForgotPassword;