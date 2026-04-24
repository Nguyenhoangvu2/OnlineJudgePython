// frontend/src/components/Layout/Footer.tsx

import React from 'react';
import { Container, Row, Col } from 'react-bootstrap';
import { FaGithub, FaFacebook, FaTwitter, FaHeart, FaCode, FaArrowUp } from 'react-icons/fa';

export const Footer: React.FC = () => {
  const currentYear = new Date().getFullYear();

  const scrollToTop = () => {
    window.scrollTo({
      top: 0,
      behavior: 'smooth'
    });
  };

  return (
    <>
      <footer className="footer mt-auto py-4">
        <Container>
          <Row className="align-items-center gy-3">
            <Col md={4} className="text-center text-md-start">
              <div className="footer-brand">
                <FaCode className="footer-icon me-2" />
                <small className="text-muted">
                  © {currentYear} Hệ thống Online Judge
                </small>
              </div>
            </Col>
            
            <Col md={4} className="text-center">
              <div className="footer-love">
                <small className="text-muted">
                  Được tạo với <FaHeart className="heart-icon mx-1" /> cho sinh viên
                </small>
              </div>
            </Col>
            
            <Col md={4} className="text-center text-md-end">
              <div className="footer-social">
                <a
                  href="https://github.com"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="social-link me-3"
                  aria-label="GitHub"
                >
                  <FaGithub />
                </a>
                <a
                  href="https://facebook.com"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="social-link me-3"
                  aria-label="Facebook"
                >
                  <FaFacebook />
                </a>
                <a
                  href="https://twitter.com"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="social-link"
                  aria-label="Twitter"
                >
                  <FaTwitter />
                </a>
              </div>
            </Col>
          </Row>
        </Container>
        
        {/* Back to Top Button */}
        <button 
          className="back-to-top"
          onClick={scrollToTop}
          aria-label="Back to top"
        >
          <FaArrowUp />
        </button>
      </footer>

      <style>{`
        .footer {
          background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
          border-top: none;
          position: relative;
          box-shadow: 0 -4px 20px rgba(0, 0, 0, 0.05);
        }
        
        [data-bs-theme="dark"] .footer {
          background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
          box-shadow: 0 -4px 20px rgba(0, 0, 0, 0.2);
        }
        
        .footer-brand {
          display: inline-flex;
          align-items: center;
          padding: 4px 0;
        }
        
        .footer-icon {
          color: #667eea;
          font-size: 1rem;
          transition: all 0.3s ease;
        }
        
        .footer-brand:hover .footer-icon {
          transform: rotate(5deg) scale(1.1);
        }
        
        .footer-love {
          position: relative;
          display: inline-block;
        }
        
        .heart-icon {
          color: #dc2626;
          animation: heartbeat 1.5s ease-in-out infinite;
          display: inline-block;
        }
        
        @keyframes heartbeat {
          0%, 100% {
            transform: scale(1);
          }
          50% {
            transform: scale(1.2);
          }
        }
        
        .footer-love:hover .heart-icon {
          animation: heartbeat 0.8s ease-in-out infinite;
        }
        
        .footer-social {
          display: flex;
          align-items: center;
          justify-content: flex-end;
          gap: 0;
        }
        
        .social-link {
          color: #6c757d;
          font-size: 1.2rem;
          transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
          display: inline-flex;
          align-items: center;
          justify-content: center;
          width: 36px;
          height: 36px;
          border-radius: 50%;
          text-decoration: none;
          position: relative;
        }
        
        .social-link::before {
          content: '';
          position: absolute;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          border-radius: 50%;
          opacity: 0;
          transform: scale(0);
          transition: all 0.3s ease;
          z-index: 0;
        }
        
        .social-link:hover::before {
          opacity: 0.1;
          transform: scale(1);
        }
        
        .social-link:hover {
          color: #667eea;
          transform: translateY(-3px);
        }
        
        .social-link:active {
          transform: translateY(0);
        }
        
        /* Back to Top Button */
        .back-to-top {
          position: fixed;
          bottom: 30px;
          right: 30px;
          width: 45px;
          height: 45px;
          border-radius: 50%;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          color: white;
          border: none;
          cursor: pointer;
          display: flex;
          align-items: center;
          justify-content: center;
          transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
          opacity: 0;
          visibility: hidden;
          box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
          z-index: 1000;
        }
        
        .back-to-top.show {
          opacity: 1;
          visibility: visible;
        }
        
        .back-to-top:hover {
          transform: translateY(-5px);
          box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
        }
        
        .back-to-top:active {
          transform: translateY(0);
        }
        
        /* Responsive adjustments */
        @media (max-width: 768px) {
          .footer {
            padding: 1.5rem 0;
          }
          
          .footer-social {
            justify-content: center;
          }
          
          .back-to-top {
            bottom: 20px;
            right: 20px;
            width: 40px;
            height: 40px;
          }
        }
        
        /* Print styles */
        @media print {
          .footer {
            display: none;
          }
          
          .back-to-top {
            display: none;
          }
        }
        
        /* Reduced motion support */
        @media (prefers-reduced-motion: reduce) {
          .heart-icon,
          .social-link,
          .back-to-top,
          .footer-icon {
            animation: none !important;
            transition: none !important;
          }
        }
        
        /* High contrast mode */
        @media (prefers-contrast: high) {
          .footer {
            background: white;
            border-top: 2px solid black;
          }
          
          [data-bs-theme="dark"] .footer {
            background: black;
            border-top: 2px solid white;
          }
        }
        
        /* Subtle gradient text on hover */
        .footer-love:hover small {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
        }
        
        /* Decorative line */
        .footer::before {
          content: '';
          position: absolute;
          top: 0;
          left: 0;
          right: 0;
          height: 3px;
          background: linear-gradient(90deg, 
            transparent 0%, 
            #667eea 25%, 
            #764ba2 50%, 
            #667eea 75%, 
            transparent 100%);
          opacity: 0.5;
        }
        
        /* Smooth fade-in animation */
        .footer {
          animation: slideUp 0.5s ease-out;
        }
        
        @keyframes slideUp {
          from {
            opacity: 0;
            transform: translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        
        /* Social media tooltips */
        .social-link {
          position: relative;
        }
        
        .social-link::after {
          content: attr(aria-label);
          position: absolute;
          bottom: 100%;
          left: 50%;
          transform: translateX(-50%) translateY(-8px);
          background: rgba(0, 0, 0, 0.8);
          color: white;
          padding: 4px 8px;
          border-radius: 4px;
          font-size: 11px;
          white-space: nowrap;
          opacity: 0;
          visibility: hidden;
          transition: all 0.2s ease;
          pointer-events: none;
          z-index: 10;
        }
        
        .social-link:hover::after {
          opacity: 1;
          visibility: visible;
          transform: translateX(-50%) translateY(-4px);
        }
        
        [data-bs-theme="dark"] .social-link::after {
          background: rgba(255, 255, 255, 0.9);
          color: #1a1a2e;
        }
      `}</style>
    </>
  );
};

export default Footer;