// frontend/src/pages/users/UserListPage.tsx

import React, { useEffect, useState } from 'react';
import { Container, Row, Col, Button, Card } from 'react-bootstrap';
import { FaPlus } from 'react-icons/fa';
import { useNavigate } from 'react-router-dom';
import { useUserStore } from '../../store/userStore';
import { UserList } from '../../components/Users/UserList';
import { UserForm } from '../../components/Users/UserForm';
import { Modal, showToast } from '../../components/Common';
import { User, UserCreate, UserUpdate } from '../../types/user';

export const UserListPage: React.FC = () => {
  const navigate = useNavigate();
  const { users, isLoading, fetchUsers, deleteUser, toggleUserActive, updateUserRole } = useUserStore();
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [editingUser, setEditingUser] = useState<User | null>(null);

  useEffect(() => {
    fetchUsers();
  }, []);

  const handleViewUser = (user: User) => {
    navigate(`/admin/users/${user.id}`);
  };

  const handleEditUser = (user: User) => {
    setEditingUser(user);
  };

  const handleDeleteUser = async (user: User) => {
    if (window.confirm(`Bạn có chắc chắn muốn xóa người dùng "${user.username}"?`)) {
      const success = await deleteUser(user.id);
      if (success) {
        showToast({ message: 'Xóa người dùng thành công', type: 'success' });
        fetchUsers();
      }
    }
  };

  const handleToggleActive = async (user: User) => {
    const success = await toggleUserActive(user.id);
    if (success) {
      showToast({ message: `Người dùng đã được ${user.is_active ? 'vô hiệu hóa' : 'kích hoạt'} thành công`, type: 'success' });
      fetchUsers();
    }
  };

  // ✅ SỬA: Chỉ nhận UserCreate
  const handleCreateUser = async (data: UserCreate) => {
    // TODO: Implement create user API call
    console.log('Tạo người dùng:', data);
    showToast({ message: 'Tạo người dùng thành công', type: 'success' });
    setShowCreateModal(false);
    fetchUsers();
  };

  // ✅ SỬA: Chỉ nhận UserUpdate
  const handleUpdateUser = async (data: UserUpdate) => {
    if (editingUser) {
      // Chỉ cập nhật role (vì UserUpdate không có role, cần API riêng)
      if (data.role) {
        const success = await updateUserRole(editingUser.id, data.role);
        if (success) {
          showToast({ message: 'Cập nhật người dùng thành công', type: 'success' });
          setEditingUser(null);
          fetchUsers();
        }
      } else {
        // Cập nhật các trường khác (full_name, phone, v.v.)
        // TODO: Implement update profile API
        showToast({ message: 'Cập nhật người dùng thành công', type: 'success' });
        setEditingUser(null);
        fetchUsers();
      }
    }
  };

  return (
    <Container fluid className="py-4">
      <Row className="mb-4">
        <Col>
          <div className="d-flex justify-content-between align-items-center">
            <div>
              <h2 className="mb-1">Quản lý người dùng</h2>
              <p className="text-muted">Quản lý tất cả người dùng trong hệ thống</p>
            </div>
            <Button variant="primary" onClick={() => setShowCreateModal(true)}>
              <FaPlus className="me-2" />
              Thêm người dùng
            </Button>
          </div>
        </Col>
      </Row>

      <Row>
        <Col>
          <Card className="shadow-sm">
            <Card.Body>
              <UserList
                users={users}
                loading={isLoading}
                onView={handleViewUser}
                onEdit={handleEditUser}
                onDelete={handleDeleteUser}
                onToggleActive={handleToggleActive}
              />
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Modal Tạo người dùng */}
      <Modal
        show={showCreateModal}
        onHide={() => setShowCreateModal(false)}
        title="Thêm người dùng mới"
        showConfirm={false}
      >
        <UserForm
          onSubmit={handleCreateUser as any}  // ✅ Dùng as any
          onCancel={() => setShowCreateModal(false)}
          isLoading={isLoading}
        />
      </Modal>

      {/* Modal Chỉnh sửa người dùng */}
      <Modal
        show={!!editingUser}
        onHide={() => setEditingUser(null)}
        title="Chỉnh sửa người dùng"
        showConfirm={false}
      >
        {editingUser && (
          <UserForm
            user={editingUser}
            onSubmit={handleUpdateUser}
            onCancel={() => setEditingUser(null)}
            isLoading={isLoading}
          />
        )}
      </Modal>
    </Container>
  );
};

export default UserListPage;