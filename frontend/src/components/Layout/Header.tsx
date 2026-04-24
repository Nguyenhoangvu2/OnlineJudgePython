// frontend/src/components/Layout/Header.tsx

import React, { useState, useEffect, useRef } from 'react';
import { Navbar, Nav, NavDropdown, Container, Button, Badge } from 'react-bootstrap';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { 
  FaCode, FaBell, FaUser, FaSignOutAlt, FaCog, FaTachometerAlt, 
  FaBars, FaPlus, FaUsers, FaChartLine, FaTasks, FaShieldAlt,
  FaMoon, FaSun, FaGithub, FaQuestionCircle, FaSearch, FaKeyboard
} from 'react-icons/fa';
import { useAuthStore } from '../../store/authStore';
import { showToast } from '../Common/Toast';
import { useWebSocket } from '../../hooks';

const RouterLink = Link as any;

interface HeaderProps {
  toggleSidebar?: () => void;
}

interface Notification {
  id: number;
  message: string;
  type: 'info' | 'success' | 'warning' | 'danger';
  read: boolean;
  timestamp: Date;
  link?: string;
}

export const Header: React.FC<HeaderProps> = ({ toggleSidebar }) => {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuthStore();
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [darkMode, setDarkMode] = useState(() => {
    return localStorage.getItem('theme') === 'dark';
  });
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const searchInputRef = useRef<HTMLInputElement>(null);

  // WebSocket
  const { subscribe, isConnected } = useWebSocket({
    onMessage: (message) => {
      if (message.type === 'notification' || message.type === 'plagiarism_alert') {
        const newNotif: Notification = {
          id: Date.now(),
          message: message.data.message || 
            (message.type === 'plagiarism_alert' 
              ? `🚨 Phát hiện đạo văn: ${message.data.similarity_percentage}% giữa ${message.data.student1} và ${message.data.student2}` 
              : 'Bạn có thông báo mới'),
          type: message.type === 'plagiarism_alert' ? 'danger' : 'info',
          read: false,
          timestamp: new Date(),
          link: message.type === 'plagiarism_alert' ? `/plagiarism/${message.data.problem_id}` : undefined,
        };
        setNotifications(prev => [newNotif, ...prev.slice(0, 49)]);
        showToast({ 
          message: newNotif.message, 
          type: newNotif.type === 'danger' ? 'error' : 'info' 
        });
      }
    },
    onConnect: () => {
      console.log('✅ WebSocket connected');
    },
    onDisconnect: () => {
      console.log('🔌 WebSocket disconnected');
    },
  });

  useEffect(() => {
    subscribe('notifications');
    subscribe('plagiarism_alerts');
  }, [subscribe]);

  // Dark mode effect
  useEffect(() => {
    if (darkMode) {
      document.documentElement.setAttribute('data-bs-theme', 'dark');
      localStorage.setItem('theme', 'dark');
    } else {
      document.documentElement.setAttribute('data-bs-theme', 'light');
      localStorage.setItem('theme', 'light');
    }
  }, [darkMode]);

  // Search shortcut (Ctrl+K)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        setSearchOpen(true);
        setTimeout(() => searchInputRef.current?.focus(), 100);
      }
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, []);

  const handleLogout = async () => {
    try {
      await logout();
      showToast({ message: 'Đăng xuất thành công', type: 'success' });
      navigate('/login');
    } catch (error) {
      showToast({ message: 'Đăng xuất thất bại', type: 'error' });
    }
  };

  const getDashboardLink = () => {
    if (!user) return '/login';
    switch (user.role) {
      case 'admin': return '/admin/dashboard';
      case 'teacher': return '/teacher/dashboard';
      default: return '/student/dashboard';
    }
  };

  const unreadCount = notifications.filter(n => !n.read).length;

  const markAsRead = (id: number, link?: string) => {
    setNotifications(prev => prev.map(n => n.id === id ? { ...n, read: true } : n));
    if (link) navigate(link);
  };

  const markAllAsRead = () => {
    setNotifications(prev => prev.map(n => ({ ...n, read: true })));
    showToast({ message: 'Đã đánh dấu tất cả thông báo', type: 'success' });
  };

  const getNotificationIcon = (type: string) => {
    switch (type) {
      case 'danger': return '🚨';
      case 'warning': return '⚠️';
      case 'success': return '✅';
      default: return '📢';
    }
  };

  const formatTime = (timestamp: Date) => {
    const now = new Date();
    const diff = now.getTime() - timestamp.getTime();
    const minutes = Math.floor(diff / 60000);
    if (minutes < 1) return 'Vừa xong';
    if (minutes < 60) return `${minutes} phút trước`;
    if (minutes < 1440) return `${Math.floor(minutes / 60)} giờ trước`;
    return `${Math.floor(minutes / 1440)} ngày trước`;
  };

  const isActive = (path: string) => location.pathname === path || location.pathname.startsWith(path + '/');

  const toggleDarkMode = () => setDarkMode(!darkMode);

  return (
    <>
      <Navbar 
        expand="lg" 
        className={`shadow-sm sticky-top ${darkMode ? 'bg-dark' : 'bg-white'}`}
        style={{ 
          backdropFilter: 'blur(10px)',
          backgroundColor: darkMode ? 'rgba(33, 37, 41, 0.95)' : 'rgba(255, 255, 255, 0.95)',
          borderBottom: `1px solid ${darkMode ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.08)'}`
        }}
      >
        <Container fluid>
          {/* Nút thu gọn Sidebar */}
          {toggleSidebar && (
            <Button
              variant={darkMode ? "outline-light" : "outline-secondary"}
              onClick={toggleSidebar}
              className="me-3 d-lg-none sidebar-toggle-btn"
              size="sm"
            >
              <FaBars />
            </Button>
          )}

          {/* Logo */}
          <Navbar.Brand 
            as={RouterLink} 
            to="/" 
            className="fw-bold d-flex align-items-center brand-logo"
            style={{ fontSize: '1.4rem' }}
          >
            <div className="logo-icon me-2">
              <FaCode size={18} />
            </div>
            <span className="gradient-text">OJ</span>
            <span className="ms-1 d-none d-sm-inline brand-subtitle" style={{ fontSize: '0.9rem', opacity: 0.7 }}>Online Judge</span>
          </Navbar.Brand>

          <Navbar.Toggle aria-controls="navbar-nav" className="border-0" />
          <Navbar.Collapse id="navbar-nav">
            <Nav className="mx-auto align-items-center gap-1">
              {/* Navigation Links */}
              <Nav.Link 
                as={RouterLink} 
                to={getDashboardLink()} 
                className={`nav-link-custom ${isActive(getDashboardLink()) ? 'active' : ''}`}
              >
                <FaTachometerAlt className="me-1" />
                <span>Tổng quan</span>
              </Nav.Link>

              <Nav.Link 
                as={RouterLink} 
                to="/problems" 
                className={`nav-link-custom ${isActive('/problems') ? 'active' : ''}`}
              >
                <FaTasks className="me-1" />
                <span>Bài tập</span>
              </Nav.Link>

              <Nav.Link 
                as={RouterLink} 
                to="/submissions" 
                className={`nav-link-custom ${isActive('/submissions') ? 'active' : ''}`}
              >
                <FaChartLine className="me-1" />
                <span>Bài nộp</span>
              </Nav.Link>

              {/* Teacher specific */}
              {user?.role === 'teacher' && (
                <>
                  <Nav.Link 
                    as={RouterLink} 
                    to="/problems/create" 
                    className={`nav-link-custom ${isActive('/problems/create') ? 'active' : ''}`}
                  >
                    <FaPlus className="me-1" />
                    <span>Tạo bài</span>
                  </Nav.Link>
                  <Nav.Link 
                    as={RouterLink} 
                    to="/plagiarism" 
                    className={`nav-link-custom ${isActive('/plagiarism') ? 'active' : ''}`}
                  >
                    <FaShieldAlt className="me-1" />
                    <span>Đạo văn</span>
                  </Nav.Link>
                </>
              )}

              {/* Admin specific */}
              {user?.role === 'admin' && (
                <Nav.Link 
                  as={RouterLink} 
                  to="/admin/users" 
                  className={`nav-link-custom ${isActive('/admin') ? 'active' : ''}`}
                >
                  <FaUsers className="me-1" />
                  <span>Quản lý</span>
                </Nav.Link>
              )}
            </Nav>

            <Nav className="align-items-center gap-2">
              {/* Search Bar */}
              <div className={`search-container ${searchOpen ? 'open' : ''}`}>
                <Button 
                  variant={darkMode ? "outline-light" : "outline-secondary"} 
                  size="sm"
                  className="search-trigger rounded-circle"
                  onClick={() => setSearchOpen(true)}
                  style={{ width: '36px', height: '36px' }}
                >
                  <FaSearch size={14} />
                </Button>
                {searchOpen && (
                  <div className="search-overlay" onClick={() => setSearchOpen(false)}>
                    <div className="search-modal" onClick={e => e.stopPropagation()}>
                      <div className="search-input-wrapper">
                        <FaSearch className="search-icon" />
                        <input
                          ref={searchInputRef}
                          type="text"
                          className="search-input"
                          placeholder="Tìm kiếm bài tập, người dùng..."
                          value={searchQuery}
                          onChange={(e) => setSearchQuery(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === 'Escape') setSearchOpen(false);
                          }}
                        />
                        <div className="search-shortcut">
                          <kbd>ESC</kbd>
                        </div>
                      </div>
                      <div className="search-suggestions">
                        <div className="suggestion-group">
                          <small className="text-muted">Gợi ý tìm kiếm</small>
                          <div className="suggestion-items mt-2">
                            <div className="suggestion-item">
                              <FaTasks className="me-2" size={12} />
                              <span>Bài tập 1</span>
                            </div>
                            <div className="suggestion-item">
                              <FaUser className="me-2" size={12} />
                              <span>Người dùng A</span>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Dark Mode Toggle */}
              <Button
                variant={darkMode ? "outline-light" : "outline-secondary"}
                size="sm"
                onClick={toggleDarkMode}
                className="rounded-circle theme-toggle"
                style={{ width: '36px', height: '36px' }}
              >
                {darkMode ? <FaSun size={14} /> : <FaMoon size={14} />}
              </Button>

              {/* WebSocket Status */}
              {!isConnected && (
                <Badge bg="warning" className="px-2 py-1 websocket-status">
                  <span className="spinner-grow spinner-grow-sm me-1" />
                  <span className="d-none d-md-inline">Đang kết nối...</span>
                </Badge>
              )}

              {/* Notifications Dropdown */}
              <NavDropdown
                title={
                  <div className="position-relative notification-bell">
                    <FaBell size={18} />
                    {unreadCount > 0 && (
                      <Badge 
                        pill 
                        bg="danger" 
                        className="position-absolute top-0 start-100 translate-middle notification-badge"
                        style={{ fontSize: '9px', minWidth: '18px' }}
                      >
                        {unreadCount > 9 ? '9+' : unreadCount}
                      </Badge>
                    )}
                  </div>
                }
                id="notifications-dropdown"
                align="end"
                className="no-arrow"
              >
                <div style={{ minWidth: '320px', maxWidth: '380px' }}>
                  <div className="px-3 py-2 border-bottom d-flex justify-content-between align-items-center dropdown-header-custom">
                    <strong className="small">Thông báo</strong>
                    {notifications.length > 0 && (
                      <Button 
                        variant="link" 
                        size="sm" 
                        onClick={markAllAsRead}
                        className="p-0 text-decoration-none small mark-all-btn"
                      >
                        Đánh dấu đã đọc
                      </Button>
                    )}
                  </div>
                  
                  <div style={{ maxHeight: '400px', overflowY: 'auto' }}>
                    {notifications.length === 0 ? (
                      <div className="text-center py-5 text-muted empty-notifications">
                        <FaBell size={32} className="mb-3 opacity-50" />
                        <p className="small mb-0">Không có thông báo mới</p>
                      </div>
                    ) : (
                      notifications.slice(0, 10).map(notif => (
                        <div
                          key={notif.id}
                          className={`dropdown-item p-3 border-bottom notification-item ${!notif.read ? 'unread' : ''}`}
                          style={{ cursor: 'pointer' }}
                          onClick={() => markAsRead(notif.id, notif.link)}
                        >
                          <div className="d-flex align-items-start gap-3">
                            <span className="notification-icon" style={{ fontSize: '1.3rem' }}>
                              {getNotificationIcon(notif.type)}
                            </span>
                            <div className="flex-grow-1">
                              <div className={`small ${!notif.read ? 'fw-bold' : ''}`}>
                                {notif.message}
                              </div>
                              <small className="text-muted time-text">
                                {formatTime(notif.timestamp)}
                              </small>
                            </div>
                            {!notif.read && (
                              <div className="unread-dot bg-primary rounded-circle" style={{ width: '8px', height: '8px' }} />
                            )}
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                  
                  {notifications.length > 10 && (
                    <div className="text-center py-2 border-top">
                      <small className="text-muted">
                        +{notifications.length - 10} thông báo cũ
                      </small>
                    </div>
                  )}
                  
                  <NavDropdown.Divider />
                  <NavDropdown.Item as={RouterLink} to="/notifications" className="text-center py-2 view-all-btn">
                    Xem tất cả
                  </NavDropdown.Item>
                </div>
              </NavDropdown>

              {/* User Dropdown */}
              {user ? (
                <NavDropdown
                  title={
                    <div className="d-flex align-items-center gap-2 user-info">
                      <div className="avatar">
                        {user.username?.charAt(0).toUpperCase()}
                      </div>
                      <span className="d-none d-xl-inline fw-medium username-text">{user.username}</span>
                    </div>
                  }
                  id="user-dropdown"
                  align="end"
                  className="no-arrow"
                >
                  <NavDropdown.Item as={RouterLink} to="/profile" className="dropdown-item-custom">
                    <FaUser className="me-2" size={14} />
                    Hồ sơ
                  </NavDropdown.Item>
                  <NavDropdown.Item as={RouterLink} to="/settings" className="dropdown-item-custom">
                    <FaCog className="me-2" size={14} />
                    Cài đặt
                  </NavDropdown.Item>
                  <NavDropdown.Item as={RouterLink} to="/help" className="dropdown-item-custom">
                    <FaQuestionCircle className="me-2" size={14} />
                    Trợ giúp
                  </NavDropdown.Item>
                  <NavDropdown.Divider />
                  <NavDropdown.Item onClick={handleLogout} className="dropdown-item-custom text-danger">
                    <FaSignOutAlt className="me-2" size={14} />
                    Đăng xuất
                  </NavDropdown.Item>
                </NavDropdown>
              ) : (
                <div className="d-flex gap-2 auth-buttons">
                  <Button 
                    as={RouterLink} 
                    to="/login" 
                    variant="outline-primary" 
                    size="sm"
                    className="px-3 login-btn"
                  >
                    Đăng nhập
                  </Button>
                  <Button 
                    as={RouterLink} 
                    to="/register" 
                    variant="primary" 
                    size="sm"
                    className="px-3 register-btn"
                  >
                    Đăng ký
                  </Button>
                </div>
              )}
            </Nav>
          </Navbar.Collapse>
        </Container>
      </Navbar>

      <style >{`
        /* Logo & Brand */
        .logo-icon {
          width: 34px;
          height: 34px;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          border-radius: 10px;
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          transition: all 0.3s ease;
        }
        
        .brand-logo:hover .logo-icon {
          transform: rotate(5deg) scale(1.05);
          box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
        }
        
        .gradient-text {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
          font-weight: 800;
          letter-spacing: -0.5px;
        }
        
        .brand-subtitle {
          font-weight: 400;
          letter-spacing: 0;
        }
        
        /* Navigation Links */
        .nav-link-custom {
          transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
          border-radius: 12px;
          padding: 8px 16px !important;
          font-weight: 500;
          font-size: 0.95rem;
          position: relative;
        }
        
        .nav-link-custom::before {
          content: '';
          position: absolute;
          bottom: 0;
          left: 50%;
          transform: translateX(-50%);
          width: 0;
          height: 2px;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          transition: width 0.3s ease;
          border-radius: 2px;
        }
        
        .nav-link-custom:hover::before {
          width: 70%;
        }
        
        .nav-link-custom:hover {
          background-color: rgba(102, 126, 234, 0.08);
          transform: translateY(-2px);
        }
        
        .nav-link-custom.active {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          color: white !important;
          box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
        }
        
        .nav-link-custom.active::before {
          display: none;
        }
        
        /* Avatar */
        .avatar {
          width: 36px;
          height: 36px;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          font-weight: bold;
          font-size: 14px;
          transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
          box-shadow: 0 2px 8px rgba(102, 126, 234, 0.2);
        }
        
        .avatar:hover {
          transform: scale(1.08);
          box-shadow: 0 6px 16px rgba(102, 126, 234, 0.4);
        }
        
        .user-info {
          cursor: pointer;
        }
        
        .username-text {
          font-size: 0.9rem;
          font-weight: 500;
        }
        
        /* Dropdown Styles */
        .no-arrow .dropdown-toggle::after {
          display: none;
        }
        
        .dropdown-item-custom {
          transition: all 0.2s ease;
          padding: 8px 20px;
          font-size: 0.9rem;
        }
        
        .dropdown-item-custom:hover {
          background: linear-gradient(90deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
          padding-left: 24px;
        }
        
        /* Notifications */
        .notification-bell {
          cursor: pointer;
          transition: transform 0.2s ease;
        }
        
        .notification-bell:hover {
          transform: scale(1.1);
        }
        
        .notification-badge {
          animation: pulse 1.5s infinite;
        }
        
        @keyframes pulse {
          0%, 100% {
            transform: translate(0%, -50%) scale(1);
          }
          50% {
            transform: translate(0%, -50%) scale(1.1);
          }
        }
        
        .notification-item {
          transition: all 0.2s ease;
        }
        
        .notification-item:hover {
          background-color: rgba(102, 126, 234, 0.08);
          transform: translateX(4px);
        }
        
        .notification-item.unread {
          background: linear-gradient(90deg, rgba(102, 126, 234, 0.05) 0%, rgba(118, 75, 162, 0.05) 100%);
          border-left: 3px solid #667eea;
        }
        
        .time-text {
          font-size: 0.7rem;
          opacity: 0.7;
        }
        
        .dropdown-header-custom {
          background: linear-gradient(135deg, rgba(102, 126, 234, 0.05) 0%, rgba(118, 75, 162, 0.05) 100%);
        }
        
        .mark-all-btn, .view-all-btn {
          transition: all 0.2s ease;
        }
        
        .mark-all-btn:hover, .view-all-btn:hover {
          color: #667eea !important;
        }
        
        .empty-notifications {
          animation: fadeIn 0.5s ease;
        }
        
        /* Search */
        .search-container {
          position: relative;
        }
        
        .search-trigger {
          transition: all 0.2s ease;
        }
        
        .search-trigger:hover {
          background-color: #667eea !important;
          color: white !important;
          transform: scale(1.05);
        }
        
        .search-overlay {
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          background: rgba(0, 0, 0, 0.6);
          backdrop-filter: blur(8px);
          z-index: 1050;
          display: flex;
          align-items: flex-start;
          justify-content: center;
          padding-top: 15vh;
          animation: fadeIn 0.2s ease;
        }
        
        @keyframes fadeIn {
          from {
            opacity: 0;
          }
          to {
            opacity: 1;
          }
        }
        
        .search-modal {
          background: white;
          border-radius: 20px;
          width: 90%;
          max-width: 600px;
          box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
          overflow: hidden;
          animation: slideDown 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        
        @keyframes slideDown {
          from {
            opacity: 0;
            transform: translateY(-20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        
        [data-bs-theme="dark"] .search-modal {
          background: #1e1e1e;
        }
        
        .search-input-wrapper {
          display: flex;
          align-items: center;
          padding: 16px 24px;
          border-bottom: 1px solid #e5e7eb;
        }
        
        [data-bs-theme="dark"] .search-input-wrapper {
          border-bottom-color: #374151;
        }
        
        .search-icon {
          color: #667eea;
          margin-right: 12px;
          font-size: 1.1rem;
        }
        
        .search-input {
          flex: 1;
          border: none;
          outline: none;
          font-size: 1.1rem;
          background: transparent;
          padding: 8px 0;
        }
        
        .search-shortcut {
          margin-left: 12px;
        }
        
        kbd {
          background: #f3f4f6;
          border-radius: 6px;
          padding: 3px 8px;
          font-size: 11px;
          font-weight: 600;
          color: #4b5563;
          font-family: monospace;
        }
        
        [data-bs-theme="dark"] kbd {
          background: #374151;
          color: #e5e7eb;
        }
        
        .search-suggestions {
          padding: 16px;
          max-height: 300px;
          overflow-y: auto;
        }
        
        .suggestion-group {
          padding: 8px;
        }
        
        .suggestion-items {
          display: flex;
          flex-direction: column;
          gap: 8px;
        }
        
        .suggestion-item {
          padding: 10px 12px;
          border-radius: 10px;
          cursor: pointer;
          transition: all 0.2s;
          display: flex;
          align-items: center;
          font-size: 0.9rem;
        }
        
        .suggestion-item:hover {
          background: rgba(102, 126, 234, 0.1);
          transform: translateX(4px);
        }
        
        /* Buttons */
        .sidebar-toggle-btn {
          transition: all 0.2s ease;
        }
        
        .sidebar-toggle-btn:hover {
          background-color: #667eea !important;
          color: white !important;
        }
        
        .theme-toggle {
          transition: all 0.3s ease;
        }
        
        .theme-toggle:hover {
          transform: rotate(15deg) scale(1.05);
          background-color: #667eea !important;
          color: white !important;
        }
        
        .websocket-status {
          animation: pulse 1.5s infinite;
          font-size: 0.75rem;
        }
        
        .auth-buttons {
          gap: 8px;
        }
        
        .login-btn, .register-btn {
          transition: all 0.2s ease;
          font-weight: 500;
          border-radius: 8px;
        }
        
        .login-btn:hover {
          transform: translateY(-1px);
          box-shadow: 0 2px 8px rgba(102, 126, 234, 0.2);
        }
        
        .register-btn:hover {
          transform: translateY(-1px);
          box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
        }
        
        /* Responsive */
        @media (max-width: 992px) {
          .nav-link-custom {
            padding: 8px 12px !important;
            font-size: 0.9rem;
          }
        }
      `}</style>
    </>
  );
};

export default Header;