// frontend/src/components/Users/UserList.tsx

import React, { useState } from 'react';
import { Table, Badge, Button, ButtonGroup, Form, InputGroup } from 'react-bootstrap';
import { FaEdit, FaTrash, FaToggleOn, FaToggleOff, FaSearch, FaUserGraduate, FaChalkboardTeacher, FaUserCog } from 'react-icons/fa';
import { User, UserRole } from '../../types/user';
import { formatDate, getUserRoleDisplay } from '../../utils/formatters';

interface UserListProps {
  users: User[];
  loading?: boolean;
  onEdit?: (user: User) => void;
  onDelete?: (user: User) => void;
  onToggleActive?: (user: User) => void;
  onView?: (user: User) => void;
}

const roleIcons = {
  student: <FaUserGraduate className="me-1" />,
  teacher: <FaChalkboardTeacher className="me-1" />,
  admin: <FaUserCog className="me-1" />,
};

export const UserList: React.FC<UserListProps> = ({
  users,
  loading = false,
  onEdit,
  onDelete,
  onToggleActive,
  onView,
}) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [roleFilter, setRoleFilter] = useState<string>('all');

  // Lọc người dùng theo từ khóa tìm kiếm và vai trò
  const filteredUsers = users.filter(user => {
    const matchesSearch = searchTerm === '' || 
      user.username.toLowerCase().includes(searchTerm.toLowerCase()) ||
      user.email.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (user.full_name && user.full_name.toLowerCase().includes(searchTerm.toLowerCase()));
    
    const matchesRole = roleFilter === 'all' || user.role === roleFilter;
    
    return matchesSearch && matchesRole;
  });

  const getRoleBadge = (role: UserRole) => {
    const display = getUserRoleDisplay(role);
    return <Badge bg={display.color}>{display.label}</Badge>;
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

  return (
    <div>
      {/* Bộ lọc */}
      <div className="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
        <div className="d-flex gap-2">
          <Button
            variant={roleFilter === 'all' ? 'primary' : 'outline-secondary'}
            size="sm"
            onClick={() => setRoleFilter('all')}
          >
            Tất cả
          </Button>
          <Button
            variant={roleFilter === 'student' ? 'primary' : 'outline-secondary'}
            size="sm"
            onClick={() => setRoleFilter('student')}
          >
            Sinh viên
          </Button>
          <Button
            variant={roleFilter === 'teacher' ? 'primary' : 'outline-secondary'}
            size="sm"
            onClick={() => setRoleFilter('teacher')}
          >
            Giảng viên
          </Button>
          <Button
            variant={roleFilter === 'admin' ? 'primary' : 'outline-secondary'}
            size="sm"
            onClick={() => setRoleFilter('admin')}
          >
            Quản trị viên
          </Button>
        </div>

        <InputGroup style={{ width: '300px' }}>
          <InputGroup.Text>
            <FaSearch />
          </InputGroup.Text>
          <Form.Control
            type="text"
            placeholder="Tìm kiếm người dùng..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </InputGroup>
      </div>

      {/* Bảng người dùng */}
      <div className="table-responsive">
        <Table hover className="align-middle">
          <thead className="table-light">
            <tr>
              <th>ID</th>
              <th>Tên đăng nhập</th>
              <th>Họ và tên</th>
              <th>Email</th>
              <th>Vai trò</th>
              <th>Trạng thái</th>
              <th>Ngày tạo</th>
              <th>Thao tác</th>
            </tr>
          </thead>
          <tbody>
            {filteredUsers.length === 0 ? (
              <tr>
                <td colSpan={8} className="text-center py-5 text-muted">
                  Không tìm thấy người dùng
                </td>
              </tr>
            ) : (
              filteredUsers.map((user) => (
                <tr key={user.id}>
                  <td>{user.id}</td>
                  <td>
                    <div className="d-flex align-items-center">
                      {roleIcons[user.role]}
                      <span className="ms-1">{user.username}</span>
                    </div>
                  </td>
                  <td>{user.full_name || '-'}</td>
                  <td>{user.email}</td>
                  <td>{getRoleBadge(user.role)}</td>
                  <td>
                    <Badge bg={user.is_active ? 'success' : 'danger'}>
                      {user.is_active ? 'Hoạt động' : 'Không hoạt động'}
                    </Badge>
                  </td>
                  <td>{formatDate(user.created_at, 'date')}</td>
                  <td>
                    <ButtonGroup size="sm">
                      <Button
                        variant="outline-info"
                        onClick={() => onView?.(user)}
                        title="Xem chi tiết"
                      >
                        <FaUserCog />
                      </Button>
                      <Button
                        variant="outline-primary"
                        onClick={() => onEdit?.(user)}
                        title="Sửa vai trò"
                      >
                        <FaEdit />
                      </Button>
                      <Button
                        variant="outline-warning"
                        onClick={() => onToggleActive?.(user)}
                        title={user.is_active ? 'Vô hiệu hóa' : 'Kích hoạt'}
                      >
                        {user.is_active ? <FaToggleOn /> : <FaToggleOff />}
                      </Button>
                      <Button
                        variant="outline-danger"
                        onClick={() => onDelete?.(user)}
                        title="Xóa"
                      >
                        <FaTrash />
                      </Button>
                    </ButtonGroup>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </Table>
      </div>
    </div>
  );
};

export default UserList;