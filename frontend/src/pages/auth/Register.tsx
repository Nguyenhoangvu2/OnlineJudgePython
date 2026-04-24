// frontend/src/pages/auth/Register.tsx

import React, { useState } from 'react';
import { Form, Button, Card, Container, Row, Col, Alert } from 'react-bootstrap';
import { Link, useNavigate } from 'react-router-dom';
import { FaCode, FaUser, FaEnvelope, FaLock, FaPhone, FaGraduationCap } from 'react-icons/fa';
import { useAuth } from '../../hooks/useAuth';
import { isValidEmail, isValidUsername, validatePassword } from '../../utils/validators';

export const Register: React.FC = () => {
  const navigate = useNavigate();
  const { handleRegister, isLoading, error } = useAuth();
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    confirmPassword: '',
    full_name: '',
    phone: '',
    student_id: '',
    class_name: '',
    role: 'student' as 'student' | 'teacher',
  });
  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({});

  // Xác thực dữ liệu form
  const validate = (): boolean => {
    const errors: Record<string, string> = {};

    if (!formData.username) {
      errors.username = 'Vui lòng nhập tên đăng nhập';
    } else if (!isValidUsername(formData.username)) {
      errors.username = 'Tên đăng nhập phải dài 3-50 ký tự (chữ, số, dấu gạch dưới)';
    }

    if (!formData.email) {
      errors.email = 'Vui lòng nhập email';
    } else if (!isValidEmail(formData.email)) {
      errors.email = 'Email không hợp lệ';
    }

    if (!formData.password) {
      errors.password = 'Vui lòng nhập mật khẩu';
    } else {
      const passwordValidation = validatePassword(formData.password);
      if (!passwordValidation.isValid) {
        errors.password = passwordValidation.errors[0];
      }
    }

    if (formData.password !== formData.confirmPassword) {
      errors.confirmPassword = 'Mật khẩu xác nhận không khớp';
    }

    setValidationErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (validate()) {
      const { confirmPassword, ...registerData } = formData;
      const success = await handleRegister(registerData);
      if (success) {
        navigate('/login');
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
    <Container fluid className="min-vh-100 d-flex align-items-center justify-content-center bg-light py-5">
      <Row className="w-100 justify-content-center">
        <Col md={8} lg={6}>
          <Card className="shadow-lg border-0">
            <Card.Body className="p-5">
              <div className="text-center mb-4">
                <FaCode size={48} className="text-primary mb-3" />
                <h3 className="fw-bold">Tạo tài khoản</h3>
                <p className="text-muted">Tham gia Online Judge để bắt đầu lập trình</p>
              </div>

              {error && (
                <Alert variant="danger" className="mb-4">
                  {error}
                </Alert>
              )}

              <Form onSubmit={handleSubmit}>
                <Row>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Tên đăng nhập *</Form.Label>
                      <div className="position-relative">
                        <FaUser className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                        <Form.Control
                          type="text"
                          placeholder="Tên đăng nhập"
                          className="ps-5"
                          value={formData.username}
                          onChange={(e) => handleChange('username', e.target.value)}
                          isInvalid={!!validationErrors.username}
                        />
                      </div>
                      <Form.Control.Feedback type="invalid">
                        {validationErrors.username}
                      </Form.Control.Feedback>
                    </Form.Group>
                  </Col>

                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Email *</Form.Label>
                      <div className="position-relative">
                        <FaEnvelope className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                        <Form.Control
                          type="email"
                          placeholder="Email"
                          className="ps-5"
                          value={formData.email}
                          onChange={(e) => handleChange('email', e.target.value)}
                          isInvalid={!!validationErrors.email}
                        />
                      </div>
                      <Form.Control.Feedback type="invalid">
                        {validationErrors.email}
                      </Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                </Row>

                <Row>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Mật khẩu *</Form.Label>
                      <div className="position-relative">
                        <FaLock className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                        <Form.Control
                          type="password"
                          placeholder="Mật khẩu"
                          className="ps-5"
                          value={formData.password}
                          onChange={(e) => handleChange('password', e.target.value)}
                          isInvalid={!!validationErrors.password}
                        />
                      </div>
                      <Form.Control.Feedback type="invalid">
                        {validationErrors.password}
                      </Form.Control.Feedback>
                      <Form.Text className="text-muted">
                        Tối thiểu 6 ký tự, bao gồm chữ và số
                      </Form.Text>
                    </Form.Group>
                  </Col>

                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Xác nhận mật khẩu *</Form.Label>
                      <div className="position-relative">
                        <FaLock className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                        <Form.Control
                          type="password"
                          placeholder="Xác nhận mật khẩu"
                          className="ps-5"
                          value={formData.confirmPassword}
                          onChange={(e) => handleChange('confirmPassword', e.target.value)}
                          isInvalid={!!validationErrors.confirmPassword}
                        />
                      </div>
                      <Form.Control.Feedback type="invalid">
                        {validationErrors.confirmPassword}
                      </Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                </Row>

                <Row>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Họ và tên</Form.Label>
                      <Form.Control
                        type="text"
                        placeholder="Họ và tên"
                        value={formData.full_name}
                        onChange={(e) => handleChange('full_name', e.target.value)}
                      />
                    </Form.Group>
                  </Col>

                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Số điện thoại</Form.Label>
                      <div className="position-relative">
                        <FaPhone className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                        <Form.Control
                          type="tel"
                          placeholder="Số điện thoại"
                          className="ps-5"
                          value={formData.phone}
                          onChange={(e) => handleChange('phone', e.target.value)}
                        />
                      </div>
                    </Form.Group>
                  </Col>
                </Row>

                <Row>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Mã số sinh viên</Form.Label>
                      <div className="position-relative">
                        <FaGraduationCap className="position-absolute top-50 start-0 translate-middle-y ms-3 text-muted" />
                        <Form.Control
                          type="text"
                          placeholder="Mã số sinh viên"
                          className="ps-5"
                          value={formData.student_id}
                          onChange={(e) => handleChange('student_id', e.target.value)}
                        />
                      </div>
                    </Form.Group>
                  </Col>

                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Lớp</Form.Label>
                      <Form.Control
                        type="text"
                        placeholder="Tên lớp"
                        value={formData.class_name}
                        onChange={(e) => handleChange('class_name', e.target.value)}
                      />
                    </Form.Group>
                  </Col>
                </Row>

                <Form.Group className="mb-4">
                  <Form.Label>Vai trò</Form.Label>
                  <Form.Select
                    value={formData.role}
                    onChange={(e) => handleChange('role', e.target.value)}
                  >
                    <option value="student">Sinh viên</option>
                    <option value="teacher">Giảng viên</option>
                  </Form.Select>
                  <Form.Text className="text-muted">
                    Tài khoản giảng viên cần được quản trị viên phê duyệt
                  </Form.Text>
                </Form.Group>

                <Button
                  type="submit"
                  variant="primary"
                  className="w-100 py-2 mb-3"
                  disabled={isLoading}
                >
                  {isLoading ? 'Đang tạo tài khoản...' : 'Đăng ký'}
                </Button>

                <div className="text-center">
                  <span className="text-muted">Đã có tài khoản? </span>
                  <Link to="/login" className="text-decoration-none">
                    Đăng nhập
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

export default Register;