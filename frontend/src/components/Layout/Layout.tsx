// frontend/src/components/Layout/Layout.tsx

import React, { useState, useEffect } from 'react';
import { Container, Row, Col } from 'react-bootstrap';
import { Outlet, useLocation } from 'react-router-dom';
import { Header } from './Header';
import { Footer } from './Footer';
import { Sidebar } from './Sidebar';
import { useAuthStore } from '../../store/authStore';

interface LayoutProps {
  showSidebar?: boolean;
}

export const Layout: React.FC<LayoutProps> = ({ showSidebar = true }) => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [isMobile, setIsMobile] = useState(window.innerWidth < 992);
  const { isAuthenticated, user } = useAuthStore();
  const location = useLocation();

  // Check if mobile on resize
  useEffect(() => {
    const handleResize = () => {
      setIsMobile(window.innerWidth < 992);
      if (window.innerWidth >= 992) {
        setSidebarOpen(false); // Auto close on desktop? Keep as overlay
      }
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  // Close sidebar on route change (mobile)
  useEffect(() => {
    if (isMobile) {
      setSidebarOpen(false);
    }
  }, [location.pathname, isMobile]);

  const toggleSidebar = () => setSidebarOpen(!sidebarOpen);
  const closeSidebar = () => setSidebarOpen(false);

  // Chỉ hiển thị sidebar cho người dùng đã xác thực
  const shouldShowSidebar = showSidebar && isAuthenticated;

  // Pages that should not show sidebar (even if authenticated)
  const noSidebarPaths = ['/login', '/register', '/forgot-password', '/reset-password'];
  const isNoSidebarPage = noSidebarPaths.includes(location.pathname);
  const finalShowSidebar = shouldShowSidebar && !isNoSidebarPage;

  return (
    <div className="layout-container d-flex flex-column min-vh-100">
      <Header toggleSidebar={finalShowSidebar ? toggleSidebar : undefined} />
      
      <div className="d-flex flex-grow-1 position-relative main-wrapper">
        {/* Sidebar Overlay for mobile */}
        {finalShowSidebar && sidebarOpen && isMobile && (
          <div 
            className="sidebar-backdrop"
            onClick={closeSidebar}
            style={{
              position: 'fixed',
              top: 0,
              left: 0,
              right: 0,
              bottom: 0,
              backgroundColor: 'rgba(0,0,0,0.6)',
              backdropFilter: 'blur(4px)',
              zIndex: 1040,
              animation: 'fadeIn 0.3s ease',
            }}
          />
        )}
        
        {finalShowSidebar && (
          <Sidebar 
            isOpen={sidebarOpen} 
            onClose={closeSidebar}
            isMobile={isMobile}
            userRole={user?.role}
          />
        )}
        
        <main 
          className="main-content flex-grow-1"
          style={{
            transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
            marginLeft: finalShowSidebar && !isMobile && sidebarOpen ? '280px' : '0',
          }}
        >
          <Container fluid className="py-4 px-4">
            <Row>
              <Col>
                <div className="page-content">
                  <Outlet />
                </div>
              </Col>
            </Row>
          </Container>
        </main>
      </div>
      
      <Footer />
      
      <style>{`
        .layout-container {
          background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
          position: relative;
        }
        
        [data-bs-theme="dark"] .layout-container {
          background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        }
        
        .main-wrapper {
          position: relative;
          min-height: calc(100vh - 56px);
        }
        
        .main-content {
          position: relative;
          z-index: 1;
        }
        
        /* Page content animations */
        .page-content {
          animation: fadeInUp 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        }
        
        @keyframes fadeInUp {
          from {
            opacity: 0;
            transform: translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        
        /* Backdrop animation */
        @keyframes fadeIn {
          from {
            opacity: 0;
          }
          to {
            opacity: 1;
          }
        }
        
        /* Smooth scroll for main content */
        .main-content {
          scroll-behavior: smooth;
        }
        
        /* Custom scrollbar for main content */
        .main-content::-webkit-scrollbar {
          width: 8px;
        }
        
        .main-content::-webkit-scrollbar-track {
          background: rgba(0, 0, 0, 0.05);
          border-radius: 10px;
        }
        
        .main-content::-webkit-scrollbar-thumb {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          border-radius: 10px;
        }
        
        .main-content::-webkit-scrollbar-thumb:hover {
          background: linear-gradient(135deg, #5a67d8 0%, #6b46a0 100%);
        }
        
        /* Container padding adjustments */
        @media (max-width: 768px) {
          .main-content .container-fluid {
            padding: 1rem !important;
          }
        }
        
        /* Loading state for page transitions */
        .page-content {
          transition: opacity 0.3s ease;
        }
        
        /* Card hover effects inside main content */
        .main-content .card {
          transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        
        .main-content .card:hover {
          transform: translateY(-4px);
          box-shadow: 0 12px 24px rgba(0, 0, 0, 0.1);
        }
        
        /* Gradient text for headings */
        .main-content h1,
        .main-content .page-title {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
        }
        
        /* Smooth transitions for all interactive elements */
        .main-content button,
        .main-content a,
        .main-content .btn {
          transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
        }
        
        /* Loading spinner animation */
        @keyframes spin {
          from {
            transform: rotate(0deg);
          }
          to {
            transform: rotate(360deg);
          }
        }
        
        /* Responsive adjustments */
        @media (max-width: 991px) {
          .main-content {
            margin-left: 0 !important;
          }
          
          .page-content {
            animation: fadeIn 0.3s ease;
          }
        }
        
        /* Print styles */
        @media print {
          .sidebar-container,
          .sidebar-backdrop,
          .navbar,
          .footer {
            display: none !important;
          }
          
          .main-content {
            margin: 0 !important;
            padding: 0 !important;
          }
          
          .page-content {
            animation: none !important;
          }
        }
        
        /* High contrast mode support */
        @media (prefers-contrast: high) {
          .layout-container {
            background: white;
          }
          
          [data-bs-theme="dark"] .layout-container {
            background: black;
          }
        }
        
        /* Reduced motion support */
        @media (prefers-reduced-motion: reduce) {
          .main-content,
          .page-content,
          .sidebar-container,
          .sidebar-backdrop {
            animation: none !important;
            transition: none !important;
          }
        }
      `}</style>
    </div>
  );
};

export default Layout;