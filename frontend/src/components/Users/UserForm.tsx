// frontend/src/components/Users/UserForm.tsx

import React, { useState } from 'react';
import { Form, Button, Row, Col, Alert } from 'react-bootstrap';
import { User, UserCreate, UserUpdate } from '../../types/user';
import { isValidEmail, isValidUsername, validatePassword } from '../../utils/validators';

interface UserFormProps {
  user?: User | null;
  onSubmit: (data: UserCreate | UserUpdate) => Promise<void>;
  onCancel: () => void;
  isLoading?: boolean;
}

export const UserForm: React.FC<UserFormProps> = ({
  user,
  onSubmit,
  onCancel,
  isLoading = false,
}) => {
  const isEdit = !!user;

  const [formData, setFormData] = useState<Partial<UserCreate>>({
    username: user?.username || '',
    email: user?.email || '',
    full_name: user?.full_name || '',
    student_id: user?.student_id || '',
    class_name: user?.class_name || '',
    phone: user?.phone || '',
    role: user?.role === 'admin' ? 'student' : (user?.role || 'student'),  // ✅ Nếu là admin, set về student
    ...(!isEdit && { password: '' }),
  });

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [passwordError, setPasswordError] = useState<string>('');

  // Xác thực dữ liệu form
  const validate = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!formData.username) {
      newErrors.username = 'Tên đăng nhập là bắt buộc';
    } else if (!isValidUsername(formData.username)) {
      newErrors.username = 'Tên đăng nhập phải dài 3-50 ký tự (chữ, số, dấu gạch dưới)';
    }

    if (!formData.email) {
      newErrors.email = 'Email là bắt buộc';
    } else if (!isValidEmail(formData.email)) {
      newErrors.email = 'Email không hợp lệ';
    }

    if (!isEdit && !formData.password) {
      newErrors.password = 'Mật khẩu là bắt buộc';
    } else if (!isEdit && formData.password) {
      const passwordValidation = validatePassword(formData.password);
      if (!passwordValidation.isValid) {
        setPasswordError(passwordValidation.errors[0] || 'Mật khẩu không hợp lệ');
        newErrors.password = passwordValidation.errors[0];
      } else {
        setPasswordError('');
      }
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (validate()) {
      const submitData = isEdit 
        ? {
            full_name: formData.full_name,
            phone: formData.phone,
            student_id: formData.student_id,
            class_name: formData.class_name,
          }
        : {
            username: formData.username!,
            email: formData.email!,
            password: formData.password!,
            full_name: formData.full_name,
            student_id: formData.student_id,
            class_name: formData.class_name,
            phone: formData.phone,
            role: formData.role as 'student' | 'teacher',  // ✅ Chỉ cho phép student hoặc teacher
          };
      await onSubmit(submitData);
    }
  };

  const handleChange = (field: string, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    if (errors[field]) {
      setErrors(prev => ({ ...prev, [field]: '' }));
    }
  };

  return (
    <Form onSubmit={handleSubmit}>
      {passwordError && (
        <Alert variant="danger" className="mb-3">
          {passwordError}
        </Alert>
      )}

      <Row>
        <Col md={6}>
          <Form.Group className="mb-3">
            <Form.Label>Tên đăng nhập *</Form.Label>
            <Form.Control
              type="text"
              value={formData.username}
              onChange={(e) => handleChange('username', e.target.value)}
              isInvalid={!!errors.username}
              disabled={isEdit}
              readOnly={isEdit}
            />
            <Form.Control.Feedback type="invalid">
              {errors.username}
            </Form.Control.Feedback>
          </Form.Group>
        </Col>

        <Col md={6}>
          <Form.Group className="mb-3">
            <Form.Label>Email *</Form.Label>
            <Form.Control
              type="email"
              value={formData.email}
              onChange={(e) => handleChange('email', e.target.value)}
              isInvalid={!!errors.email}
              disabled={isEdit}
              readOnly={isEdit}
            />
            <Form.Control.Feedback type="invalid">
              {errors.email}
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
              value={formData.full_name || ''}
              onChange={(e) => handleChange('full_name', e.target.value)}
            />
          </Form.Group>
        </Col>

        <Col md={6}>
          <Form.Group className="mb-3">
            <Form.Label>Điện thoại</Form.Label>
            <Form.Control
              type="tel"
              value={formData.phone || ''}
              onChange={(e) => handleChange('phone', e.target.value)}
            />
          </Form.Group>
        </Col>
      </Row>

      <Row>
        <Col md={6}>
          <Form.Group className="mb-3">
            <Form.Label>Mã số sinh viên</Form.Label>
            <Form.Control
              type="text"
              value={formData.student_id || ''}
              onChange={(e) => handleChange('student_id', e.target.value)}
            />
          </Form.Group>
        </Col>

        <Col md={6}>
          <Form.Group className="mb-3">
            <Form.Label>Lớp</Form.Label>
            <Form.Control
              type="text"
              value={formData.class_name || ''}
              onChange={(e) => handleChange('class_name', e.target.value)}
            />
          </Form.Group>
        </Col>
      </Row>

      <Row>
        <Col md={6}>
          <Form.Group className="mb-3">
            <Form.Label>Vai trò</Form.Label>
            <Form.Select
              value={formData.role}
              onChange={(e) => handleChange('role', e.target.value)}
              disabled={isEdit}
            >
              <option value="student">Sinh viên</option>
              <option value="teacher">Giảng viên</option>
              {/* ✅ Admin không được phép tạo qua form */}
            </Form.Select>
          </Form.Group>
        </Col>

        {!isEdit && (
          <Col md={6}>
            <Form.Group className="mb-3">
              <Form.Label>Mật khẩu *</Form.Label>
              <Form.Control
                type="password"
                value={formData.password || ''}
                onChange={(e) => handleChange('password', e.target.value)}
                isInvalid={!!errors.password}
              />
              <Form.Control.Feedback type="invalid">
                {errors.password}
              </Form.Control.Feedback>
              <Form.Text className="text-muted">
                Mật khẩu phải có ít nhất 6 ký tự bao gồm chữ và số
              </Form.Text>
            </Form.Group>
          </Col>
        )}
      </Row>

      <div className="d-flex justify-content-end gap-2 mt-3">
        <Button variant="secondary" onClick={onCancel} disabled={isLoading}>
          Hủy
        </Button>
        <Button variant="primary" type="submit" disabled={isLoading}>
          {isLoading ? 'Đang lưu...' : (isEdit ? 'Cập nhật' : 'Tạo mới')}
        </Button>
      </div>
    </Form>
  );
};

export default UserForm;