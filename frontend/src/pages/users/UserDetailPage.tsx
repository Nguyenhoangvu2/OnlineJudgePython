// frontend/src/pages/users/UserDetailPage.tsx

import React, { useEffect, useState } from 'react';
import { Container, Row, Col, Button, ButtonGroup } from 'react-bootstrap';
import { useParams, useNavigate } from 'react-router-dom';
import { FaArrowLeft, FaEdit, FaToggleOn, FaToggleOff, FaTrash } from 'react-icons/fa';
import { useUserStore } from '../../store/userStore';
import { UserDetail } from '../../components/Users/UserDetail';
import { UserStatsCard } from '../../components/Users/UserStatsCard';
import { Loading, showToast } from '../../components/Common';

export const UserDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { currentUser, userStats, isLoading, fetchUserById, fetchUserStats, toggleUserActive, deleteUser } = useUserStore();
  const [isToggling, setIsToggling] = useState(false);

  useEffect(() => {
    if (id) {
      fetchUserById(parseInt(id));
      fetchUserStats(parseInt(id));
    }
  }, [id]);

  const handleToggleActive = async () => {
    if (currentUser) {
      setIsToggling(true);
      const success = await toggleUserActive(currentUser.id);
      if (success) {
        showToast({ message: `Người dùng đã được ${currentUser.is_active ? 'vô hiệu hóa' : 'kích hoạt'} thành công`, type: 'success' });
        fetchUserById(currentUser.id);
      }
      setIsToggling(false);
    }
  };

  const handleDelete = async () => {
    if (currentUser && window.confirm(`Bạn có chắc chắn muốn xóa người dùng "${currentUser.username}"?`)) {
      const success = await deleteUser(currentUser.id);
      if (success) {
        showToast({ message: 'Xóa người dùng thành công', type: 'success' });
        navigate('/admin/users');
      }
    }
  };

  if (isLoading || !currentUser) {
    return <Loading fullScreen text="Đang tải thông tin người dùng..." />;
  }

  return (
    <Container fluid className="py-4">
      <Row className="mb-4">
        <Col>
          <Button variant="outline-secondary" onClick={() => navigate('/admin/users')}>
            <FaArrowLeft className="me-2" />
            Quay lại danh sách người dùng
          </Button>
        </Col>
      </Row>

      <Row className="mb-4">
        <Col>
          <div className="d-flex justify-content-between align-items-center">
            <div>
              <h2 className="mb-1">{currentUser.full_name || currentUser.username}</h2>
              <p className="text-muted">@{currentUser.username}</p>
            </div>
            <ButtonGroup>
              <Button variant="outline-primary" onClick={() => navigate(`/admin/users/${currentUser.id}/edit`)}>
                <FaEdit className="me-2" />
                Sửa
              </Button>
              <Button
                variant={currentUser.is_active ? 'outline-warning' : 'outline-success'}
                onClick={handleToggleActive}
                disabled={isToggling}
              >
                {currentUser.is_active ? <FaToggleOff className="me-2" /> : <FaToggleOn className="me-2" />}
                {currentUser.is_active ? 'Vô hiệu hóa' : 'Kích hoạt'}
              </Button>
              <Button variant="outline-danger" onClick={handleDelete}>
                <FaTrash className="me-2" />
                Xóa
              </Button>
            </ButtonGroup>
          </div>
        </Col>
      </Row>

      {userStats && (
        <Row className="mb-4">
          <Col>
            <UserStatsCard stats={userStats} />
          </Col>
        </Row>
      )}

      <Row>
        <Col>
          <UserDetail user={currentUser} stats={userStats} />
        </Col>
      </Row>
    </Container>
  );
};

export default UserDetailPage;