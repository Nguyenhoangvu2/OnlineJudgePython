// frontend/src/components/Layout/Sidebar.tsx

import React, { useState, useEffect } from 'react';
import { Nav } from 'react-bootstrap';
import { Link, useLocation } from 'react-router-dom';
import {
  FaTachometerAlt,
  FaBook,
  FaCode,
  FaUpload,
  FaChartLine,
  FaUsers,
  FaExclamationTriangle,
  FaShieldAlt,
  FaCog,
  FaFileAlt,
  FaUserGraduate,
  FaSignOutAlt,
  FaChevronLeft,
  FaChevronRight,
} from 'react-icons/fa';
import { useAuthStore } from '../../store/authStore';

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
  isMobile?: boolean;
  userRole?: 'student' | 'teacher' | 'admin';
}

export const Sidebar: React.FC<SidebarProps> = ({ 
  isOpen, 
  onClose,
  isMobile: propIsMobile,
  userRole: propUserRole
}) => {
  const location = useLocation();
  const { user, logout } = useAuthStore();
  const [isDesktop, setIsDesktop] = useState(window.innerWidth >= 992);
  const [collapsed, setCollapsed] = useState(() => {
    return localStorage.getItem('sidebarCollapsed') === 'true';
  });
  
  const isMobile = propIsMobile !== undefined ? propIsMobile : !isDesktop;
  const currentUserRole = propUserRole || user?.role;

  useEffect(() => {
    const handleResize = () => {
      const desktop = window.innerWidth >= 992;
      setIsDesktop(desktop);
      if (desktop && !isOpen) {
        onClose();
      }
    };
    
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [isOpen, onClose]);

  useEffect(() => {
    if (!isDesktop && isOpen) {
      onClose();
    }
  }, [location.pathname, isDesktop, isOpen, onClose]);

  // Save collapsed state
  useEffect(() => {
    localStorage.setItem('sidebarCollapsed', collapsed.toString());
  }, [collapsed]);

  const getMenuItems = () => {
    const commonItems = [
      { path: '/dashboard', icon: <FaTachometerAlt />, label: 'Tổng quan', roles: ['student', 'teacher', 'admin'] },
      { path: '/problems', icon: <FaBook />, label: 'Bài tập', roles: ['student', 'teacher', 'admin'] },
      { path: '/submissions', icon: <FaCode />, label: 'Bài nộp', roles: ['student', 'teacher', 'admin'] },
    ];

    const teacherItems = [
      { path: '/problems/create', icon: <FaUpload />, label: 'Tạo bài tập', roles: ['teacher', 'admin'] },
      { path: '/plagiarism', icon: <FaExclamationTriangle />, label: 'Đạo văn', roles: ['teacher', 'admin'] },
      { path: '/my-students', icon: <FaUserGraduate />, label: 'Học sinh', roles: ['teacher'] },
    ];

    const adminItems = [
      { path: '/admin/users', icon: <FaUsers />, label: 'Người dùng', roles: ['admin'] },
    ];

    let items = [...commonItems];
    
    if (currentUserRole === 'teacher' || currentUserRole === 'admin') {
      items = [...items, ...teacherItems];
    }
    if (currentUserRole === 'admin') {
      items = [...items, ...adminItems];
    }

    return items.filter(item => item.roles.includes(currentUserRole || 'student'));
  };

  const menuItems = getMenuItems();

  const handleLogout = async () => {
    await logout();
    onClose();
  };

  const toggleCollapse = () => {
    setCollapsed(!collapsed);
  };

  const sidebarWidth = collapsed ? '80px' : '280px';

  return (
    <>
      {/* Mobile Overlay */}
      {isOpen && !isDesktop && (
        <div
          className="position-fixed top-0 start-0 w-100 h-100"
          style={{ 
            zIndex: 1040,
            backgroundColor: 'rgba(0,0,0,0.6)',
            backdropFilter: 'blur(4px)',
            animation: 'fadeIn 0.3s ease',
          }}
          onClick={onClose}
        />
      )}

      {/* Sidebar */}
      <div
        className="sidebar-container d-flex flex-column shadow-lg"
        style={{
          width: sidebarWidth,
          height: '100vh',
          position: isDesktop ? 'sticky' : 'fixed',
          top: 0,
          left: 0,
          zIndex: 1050,
          transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
          transform: isDesktop ? 'translateX(0)' : (isOpen ? 'translateX(0)' : 'translateX(-100%)'),
          backgroundColor: '#0f172a',
          background: 'linear-gradient(180deg, #0f172a 0%, #1e293b 100%)',
        }}
      >
        {/* Header Sidebar - Logo */}
        <div className="sidebar-header p-3 d-flex align-items-center justify-content-between border-bottom">
          <div className={`d-flex align-items-center ${collapsed ? 'justify-content-center w-100' : ''}`}>
            <div className="logo-icon">
              <FaCode size={28} />
            </div>
            {!collapsed && (
              <span className="logo-text ms-2 fw-bold"></span>
            )}
          </div>
          {isDesktop && !collapsed && (
            <button
              onClick={toggleCollapse}
              className="collapse-btn"
            >
              <FaChevronLeft size={14} />
            </button>
          )}
          {isDesktop && collapsed && (
            <button
              onClick={toggleCollapse}
              className="collapse-btn expand-btn"
              style={{ position: 'absolute', right: '-12px', top: '20px' }}
            >
              <FaChevronRight size={14} />
            </button>
          )}
        </div>

        {/* Navigation Menu */}
        <Nav className="flex-column flex-grow-1 p-2 sidebar-nav" style={{ overflowY: 'auto' }}>
          {menuItems.map((item, index) => {
            const isActive = location.pathname === item.path || location.pathname.startsWith(item.path + '/');
            return (
              <Nav.Link
                key={index}
                as={Link}
                to={item.path}
                className={`sidebar-nav-link mb-1 rounded ${isActive ? 'active' : ''}`}
                onClick={() => !isDesktop && onClose()}
                style={{
                  transition: 'all 0.25s cubic-bezier(0.4, 0, 0.2, 1)',
                  cursor: 'pointer',
                  justifyContent: collapsed ? 'center' : 'flex-start',
                  padding: collapsed ? '12px' : '10px 16px',
                }}
              >
                <span className={`sidebar-icon ${collapsed ? 'me-0' : 'me-3'}`}>{item.icon}</span>
                {!collapsed && <span className="sidebar-label">{item.label}</span>}
                {collapsed && (
                  <div className="sidebar-tooltip">
                    {item.label}
                  </div>
                )}
                {isActive && !collapsed && (
                  <div className="active-indicator" />
                )}
              </Nav.Link>
            );
          })}
        </Nav>

        {/* Logout Button */}
        <div className="sidebar-footer p-3 border-top">
          <button
            onClick={handleLogout}
            className={`logout-btn w-100 d-flex align-items-center ${collapsed ? 'justify-content-center' : ''}`}
            style={{
              borderRadius: '10px',
              padding: collapsed ? '10px' : '10px 16px',
            }}
          >
            <FaSignOutAlt className={collapsed ? '' : 'me-2'} size={16} />
            {!collapsed && <span>Đăng xuất</span>}
            {collapsed && (
              <div className="sidebar-tooltip">
                Đăng xuất
              </div>
            )}
          </button>
        </div>

        {/* Footer - Version */}
        <div className={`sidebar-version p-3 border-top text-center ${collapsed ? 'small' : ''}`}>
          <div className="version-text">
            {!collapsed ? 'v1.0.0' : 'v1.0'}
          </div>
        </div>
      </div>

      <style>{`
        /* Sidebar Container */
        .sidebar-container {
          box-shadow: 4px 0 20px rgba(0, 0, 0, 0.1);
        }
        
        /* Logo Icon */
        .logo-icon {
          width: 40px;
          height: 40px;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          transition: all 0.3s ease;
          animation: glow 2s ease-in-out infinite;
        }
        
        @keyframes glow {
          0%, 100% {
            box-shadow: 0 0 5px rgba(102, 126, 234, 0.5);
          }
          50% {
            box-shadow: 0 0 20px rgba(102, 126, 234, 0.8);
          }
        }
        
        .logo-text {
          font-size: 1.3rem;
          font-weight: 800;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
        }
        
        /* Collapse Button */
        .collapse-btn {
          width: 24px;
          height: 24px;
          border-radius: 50%;
          background: #334155;
          border: none;
          color: white;
          display: flex;
          align-items: center;
          justify-content: center;
          cursor: pointer;
          transition: all 0.2s ease;
          z-index: 10;
        }
        
        .collapse-btn:hover {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          transform: scale(1.1);
        }
        
        .expand-btn {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
        
        /* Navigation Links */
        .sidebar-nav {
          scrollbar-width: thin;
          scrollbar-color: #667eea #334155;
        }
        
        .sidebar-nav::-webkit-scrollbar {
          width: 4px;
        }
        
        .sidebar-nav::-webkit-scrollbar-track {
          background: #1e293b;
          border-radius: 4px;
        }
        
        .sidebar-nav::-webkit-scrollbar-thumb {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          border-radius: 4px;
        }
        
        .sidebar-nav-link {
          color: #cbd5e1 !important;
          position: relative;
          overflow: hidden;
        }
        
        .sidebar-nav-link::before {
          content: '';
          position: absolute;
          left: 0;
          top: 0;
          bottom: 0;
          width: 3px;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          transform: scaleY(0);
          transition: transform 0.2s ease;
          border-radius: 0 2px 2px 0;
        }
        
        .sidebar-nav-link:hover::before {
          transform: scaleY(1);
        }
        
        .sidebar-nav-link:hover {
          background-color: rgba(102, 126, 234, 0.1);
          color: white !important;
          transform: translateX(4px);
        }
        
        .sidebar-nav-link.active {
          background: linear-gradient(90deg, rgba(102, 126, 234, 0.2) 0%, rgba(118, 75, 162, 0.1) 100%);
          color: white !important;
        }
        
        .sidebar-nav-link.active::before {
          transform: scaleY(1);
        }
        
        .sidebar-icon {
          font-size: 1.1rem;
          transition: all 0.2s ease;
        }
        
        .sidebar-nav-link:hover .sidebar-icon {
          transform: scale(1.1);
        }
        
        .sidebar-label {
          font-size: 0.9rem;
          font-weight: 500;
        }
        
        .active-indicator {
          position: absolute;
          right: 12px;
          width: 4px;
          height: 20px;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          border-radius: 2px;
          animation: slideIn 0.3s ease;
        }
        
        @keyframes slideIn {
          from {
            opacity: 0;
            transform: scaleY(0);
          }
          to {
            opacity: 1;
            transform: scaleY(1);
          }
        }
        
        /* Tooltip for collapsed mode */
        .sidebar-tooltip {
          position: fixed;
          left: 70px;
          background: #1e293b;
          color: white;
          padding: 6px 12px;
          border-radius: 8px;
          font-size: 0.8rem;
          white-space: nowrap;
          z-index: 1060;
          opacity: 0;
          visibility: hidden;
          transition: all 0.2s ease;
          pointer-events: none;
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
          border-left: 3px solid #667eea;
        }
        
        .sidebar-nav-link:hover .sidebar-tooltip,
        .logout-btn:hover .sidebar-tooltip {
          opacity: 1;
          visibility: visible;
          transform: translateX(5px);
        }
        
        /* Logout Button */
        .logout-btn {
          background: rgba(239, 68, 68, 0.1);
          border: 1px solid rgba(239, 68, 68, 0.3);
          color: #f87171;
          transition: all 0.25s ease;
          font-weight: 500;
          position: relative;
        }
        
        .logout-btn:hover {
          background: rgba(239, 68, 68, 0.2);
          border-color: #ef4444;
          color: #ef4444;
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(239, 68, 68, 0.2);
        }
        
        /* Version Footer */
        .sidebar-version {
          font-size: 0.7rem;
          color: #64748b;
        }
        
        .version-text {
          opacity: 0.7;
          transition: opacity 0.2s ease;
        }
        
        .sidebar-version:hover .version-text {
          opacity: 1;
        }
        
        /* Animations */
        @keyframes fadeIn {
          from {
            opacity: 0;
          }
          to {
            opacity: 1;
          }
        }
        
        /* Responsive */
        @media (max-width: 991px) {
          .sidebar-container {
            box-shadow: 4px 0 20px rgba(0, 0, 0, 0.2);
          }
        }
        
        /* Hover effects for menu items */
        .sidebar-nav-link {
          transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
        }
        
        /* Gradient border for active state */
        .sidebar-nav-link.active {
          border-right: none;
        }
      `}</style>
    </>
  );
};

export default Sidebar;