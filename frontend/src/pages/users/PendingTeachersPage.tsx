// frontend/src/pages/users/PendingTeachersPage.tsx

import React, { useEffect } from 'react';
import { Container, Row, Col, Card } from 'react-bootstrap';
import { useUserStore } from '../../store/userStore';
import { PendingTeachers } from '../../components/Users/PendingTeachers';
import { showToast } from '../../components/Common';

export const PendingTeachersPage: React.FC = () => {
  const { pendingTeachers, isLoading, fetchPendingTeachers, approveTeacher, rejectTeacher } = useUserStore();

  useEffect(() => {
    fetchPendingTeachers();
  }, []);

  const handleApprove = async (userId: number) => {
    const success = await approveTeacher(userId);
    if (success) {
      showToast({ message: 'Duyệt giáo viên thành công', type: 'success' });
      fetchPendingTeachers();
    }
  };

  const handleReject = async (userId: number) => {
    const success = await rejectTeacher(userId);
    if (success) {
      showToast({ message: 'Đã từ chối giáo viên', type: 'info' });
      fetchPendingTeachers();
    }
  };

  return (
    <Container fluid className="py-4">
      <Row className="mb-4">
        <Col>
          <h2 className="mb-1">Phê duyệt giáo viên đang chờ</h2>
          <p className="text-muted">Xem xét và phê duyệt yêu cầu đăng ký giáo viên</p>
        </Col>
      </Row>

      <Row>
        <Col>
          <Card className="shadow-sm">
            <Card.Body>
              <PendingTeachers
                teachers={pendingTeachers?.teachers || []}
                loading={isLoading}
                onApprove={handleApprove}
                onReject={handleReject}
              />
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default PendingTeachersPage;