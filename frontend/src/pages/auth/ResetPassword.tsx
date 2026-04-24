// frontend/src/pages/auth/ResetPassword.tsx

import React, { useState } from 'react';
import { Form, Button, Card, Container, Row, Col, Alert } from 'react-bootstrap';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { FaCode, FaLock, FaCheckCircle } from 'react-icons/fa';
import { authApi } from '../../api/auth';
import { validatePassword } from '../../utils/validators';
import { showToast } from '../../components/Common/Toast';

export const ResetPassword: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');

  const [formData, setFormData] = useState({
    new_password: '',
    confirm_password: '',
  });
  const [isLoading, setIsLoading] = useState(false);
  const [isSubmitted, setIsSubmitted] = useState(false);
  const [error, setError] = useState('');
  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({});

  // Hiển thị lỗi nếu không có token
  if (!token) {
    return (
      <Container fluid className="vh-100 d-flex align-items-center justify-content-center bg-light">
        <Row className="w-100 justify-content-center">
          <Col md={6} lg={4}>
            <Card className="shadow-lg border-0">
              <Card.Body className="p-5 text-center">
                <FaCode size={48} className="text-danger mb-3" />
                <h4 className="fw-bold mb-3">Liên kết đặt lại không hợp lệ</h4>
                <p className="text-muted mb-4">
                  Liên kết đặt lại mật khẩu không hợp lệ hoặc đã hết hạn.
                </p>
                <Link to="/forgot-password" className="text-decoration-none">
                  Yêu cầu liên kết đặt lại mới
                </Link>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      </Container>
    );
  }

  // Xác thực dữ liệu form
  const validate = (): boolean => {
    const errors: Record<string, string> = {};

    if (!formData.new_password) {
      errors.new_password = 'Vui lòng nhập mật khẩu mới';
    } else {
      const passwordValidation = validatePassword(formData.new_password);
      if (!passwordValidation.isValid) {
        errors.new_password = passwordValidation.errors[0];
      }
    }

    if (formData.new_password !== formData.confirm_password) {
      errors.confirm_password = 'Mật khẩu xác nhận không khớp';
    }

    setValidationErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (validate()) {
      setIsLoading(true);
      setError('');

      try {
        await authApi.resetPassword({
          token,
          new_password: formData.new_password,
          confirm_password: formData.confirm_password,
        });
        setIsSubmitted(true);
        showToast({ message: 'Đặt lại mật khẩu thành công!', type: 'success' });
        setTimeout(() => navigate('/login'), 3000);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Không thể đặt lại mật khẩu');
      } finally {
        setIsLoading(false);
      }
    }
  };

  const handleChange = (field: string, value: string) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    if (validationErrors[field]) {
      setValidationErrors(prev => ({ ...prev, [field]: '' }));
    }
  };

  // Hiển thị màn hình thành công
  if (isSubmitted) {
    return (
      <Container fluid className="vh-100 d-flex align-items-center justify-content-center bg-light">
        <Row className="w-100 justify-content-center">
          <Col md={6} lg={4}>
            <Card className="shadow-lg border-0">
              <Card.Body className="p-5 text-center">
                <FaCheckCircle size={48} className="text-success mb-3" />
                <h4 className="fw-bold mb-3">Đặt lại mật khẩu thành công!</h4>
                <p className="text-muted mb-4">
                  Mật khẩu của bạn đã được thay đổi. Đang chuyển hướng đến trang đăng nhập...
                </p>
                <Link to="/login" className="text-decoration-none">
                  Đến trang đăng nhập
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
                <h3 className="fw-bold">Đặt lại mật khẩu</h3>
                <p className="text-muted">Nhập mật khẩu mới của bạn</p>
              </div>

              {error && (
                <Alert variant="danger" className="mb-4">
                  {error}
                </Alert>
              )}

              <Form onSubmit={handleSubmit}>
                <Form.Group className="mb-3">
                  <Form.Label>Mật khẩu mới</Form.Label>
                  <div className="position-relative">
                    <FaLock className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                    <Form.Control
                      type="password"
                      placeholder="Nhập mật khẩu mới"
                      className="ps-5 py-2"
                      value={formData.new_password}
                      onChange={(e) => handleChange('new_password', e.target.value)}
                      isInvalid={!!validationErrors.new_password}
                    />
                  </div>
                  <Form.Control.Feedback type="invalid">
                    {validationErrors.new_password}
                  </Form.Control.Feedback>
                  <Form.Text className="text-muted">
                    Tối thiểu 6 ký tự, bao gồm chữ và số
                  </Form.Text>
                </Form.Group>

                <Form.Group className="mb-4">
                  <Form.Label>Xác nhận mật khẩu</Form.Label>
                  <div className="position-relative">
                    <FaLock className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                    <Form.Control
                      type="password"
                      placeholder="Xác nhận mật khẩu mới"
                      className="ps-5 py-2"
                      value={formData.confirm_password}
                      onChange={(e) => handleChange('confirm_password', e.target.value)}
                      isInvalid={!!validationErrors.confirm_password}
                    />
                  </div>
                  <Form.Control.Feedback type="invalid">
                    {validationErrors.confirm_password}
                  </Form.Control.Feedback>
                </Form.Group>

                <Button
                  type="submit"
                  variant="primary"
                  className="w-100 py-2"
                  disabled={isLoading}
                >
                  {isLoading ? 'Đang đặt lại...' : 'Đặt lại mật khẩu'}
                </Button>
              </Form>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default ResetPassword;