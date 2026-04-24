// frontend/src/components/Users/PendingTeachers.tsx

import React from 'react';
import { Table, Badge, Button, ButtonGroup } from 'react-bootstrap';
import { FaCheck, FaTimes, FaUserPlus } from 'react-icons/fa';
import { PendingTeacher } from '../../types/user';
import { formatDate } from '../../utils/formatters';

interface PendingTeachersProps {
  teachers: PendingTeacher[];
  loading?: boolean;
  onApprove: (teacherId: number) => Promise<void>;
  onReject: (teacherId: number) => Promise<void>;
}

export const PendingTeachers: React.FC<PendingTeachersProps> = ({
  teachers,
  loading = false,
  onApprove,
  onReject,
}) => {
  const [processingId, setProcessingId] = React.useState<number | null>(null);

  const handleApprove = async (id: number) => {
    setProcessingId(id);
    try {
      await onApprove(id);
    } finally {
      setProcessingId(null);
    }
  };

  const handleReject = async (id: number) => {
    setProcessingId(id);
    try {
      await onReject(id);
    } finally {
      setProcessingId(null);
    }
  };

  // Hiển thị trạng thái loading
  if (loading) {
    return (
      <div className="text-center py-5">
        <div className="spinner-border text-primary" role="status">
          <span className="visually-hidden">Đang tải...</span>
        </div>
      </div>
    );
  }

  // Hiển thị thông báo khi không có giáo viên đang chờ duyệt
  if (teachers.length === 0) {
    return (
      <div className="text-center py-5">
        <FaUserPlus size={48} className="text-muted mb-3" />
        <h5 className="text-muted">Không có đăng ký giáo viên đang chờ</h5>
        <p className="text-muted">Tất cả tài khoản giáo viên đã được xem xét</p>
      </div>
    );
  }

  return (
    <div className="table-responsive">
      <Table hover className="align-middle">
        <thead className="table-light">
          <tr>
            <th>ID</th>
            <th>Tên đăng nhập</th>
            <th>Họ và tên</th>
            <th>Email</th>
            <th>Ngày đăng ký</th>
            <th>Địa chỉ IP</th>
            <th>Thao tác</th>
          </tr>
        </thead>
        <tbody>
          {teachers.map((teacher) => (
            <tr key={teacher.id}>
              <td>{teacher.id}</td>
              <td>{teacher.username}</td>
              <td>{teacher.full_name || '-'}</td>
              <td>{teacher.email}</td>
              <td>{formatDate(teacher.created_at)}</td>
              <td>{teacher.created_ip || '-'}</td>
              <td>
                <ButtonGroup size="sm">
                  <Button
                    variant="success"
                    onClick={() => handleApprove(teacher.id)}
                    disabled={processingId === teacher.id}
                  >
                    {processingId === teacher.id ? (
                      <span className="spinner-border spinner-border-sm" />
                    ) : (
                      <FaCheck className="me-1" />
                    )}
                    Duyệt
                  </Button>
                  <Button
                    variant="danger"
                    onClick={() => handleReject(teacher.id)}
                    disabled={processingId === teacher.id}
                  >
                    <FaTimes className="me-1" />
                    Từ chối
                  </Button>
                </ButtonGroup>
              </td>
            </tr>
          ))}
        </tbody>
      </Table>
    </div>
  );
};

export default PendingTeachers;