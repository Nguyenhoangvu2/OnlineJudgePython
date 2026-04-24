// frontend/src/components/Common/Loading.tsx

import React from 'react';
import { Spinner } from 'react-bootstrap';
import { FaCode } from 'react-icons/fa';

interface LoadingProps {
  size?: 'sm' | 'md' | 'lg';
  text?: string;
  fullScreen?: boolean;
  variant?: 'primary' | 'secondary' | 'success' | 'danger' | 'warning' | 'info' | 'light' | 'dark';
  type?: 'spinner' | 'dots' | 'pulse' | 'skeleton';
  withLogo?: boolean;
}

export const Loading: React.FC<LoadingProps> = ({
  size = 'md',
  text = 'Đang tải...',
  fullScreen = false,
  variant = 'primary',
  type = 'spinner',
  withLogo = false,
}) => {
  const spinnerSize = {
    sm: '1rem',
    md: '2rem',
    lg: '3rem',
  };

  const renderLoadingContent = () => {
    switch (type) {
      case 'dots':
        return (
          <div className="dots-loader">
            <div className="dot"></div>
            <div className="dot"></div>
            <div className="dot"></div>
          </div>
        );
      
      case 'pulse':
        return (
          <div className="pulse-loader">
            <div className="pulse-ring"></div>
            <div className="pulse-ring"></div>
            <div className="pulse-ring"></div>
          </div>
        );
      
      case 'skeleton':
        return (
          <div className="skeleton-loader">
            <div className="skeleton-line"></div>
            <div className="skeleton-line"></div>
            <div className="skeleton-line short"></div>
          </div>
        );
      
      default:
        return (
          <Spinner
            animation="border"
            variant={variant}
            style={{ width: spinnerSize[size], height: spinnerSize[size] }}
            role="status"
            className="custom-spinner"
          >
            <span className="visually-hidden">Đang tải...</span>
          </Spinner>
        );
    }
  };

  const content = (
    <div className={`loading-container loading-${size} ${withLogo ? 'with-logo' : ''}`}>
      {withLogo && (
        <div className="loading-logo">
          <FaCode className="loading-icon" />
        </div>
      )}
      <div className="loading-animation">
        {renderLoadingContent()}
      </div>
      {text && (
        <div className="loading-text">
          <p className="mt-3 mb-0">{text}</p>
          <div className="loading-dots">
            <span>.</span><span>.</span><span>.</span>
          </div>
        </div>
      )}
    </div>
  );

  if (fullScreen) {
    return (
      <div className="loading-fullscreen">
        {content}
      </div>
    );
  }

  return content;
};

export default Loading;

<style>{`
  .loading-container {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
  }
  
  .loading-container.loading-sm {
    padding: 0.5rem;
  }
  
  .loading-container.loading-md {
    padding: 1rem;
  }
  
  .loading-container.loading-lg {
    padding: 2rem;
  }
  
  /* Custom Spinner */
  .custom-spinner {
    animation: spin 1s linear infinite;
  }
  
  @keyframes spin {
    from {
      transform: rotate(0deg);
    }
    to {
      transform: rotate(360deg);
    }
  }
  
  /* Dots Loader */
  .dots-loader {
    display: flex;
    gap: 8px;
    align-items: center;
    justify-content: center;
  }
  
  .dot {
    width: 12px;
    height: 12px;
    border-radius: 50%;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    animation: bounce 0.5s ease-in-out infinite alternate;
  }
  
  .dot:nth-child(1) {
    animation-delay: 0s;
  }
  
  .dot:nth-child(2) {
    animation-delay: 0.1s;
  }
  
  .dot:nth-child(3) {
    animation-delay: 0.2s;
  }
  
  @keyframes bounce {
    from {
      transform: translateY(0);
      opacity: 0.5;
    }
    to {
      transform: translateY(-15px);
      opacity: 1;
    }
  }
  
  /* Pulse Loader */
  .pulse-loader {
    position: relative;
    width: 60px;
    height: 60px;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  
  .pulse-ring {
    position: absolute;
    width: 100%;
    height: 100%;
    border-radius: 50%;
    border: 2px solid #667eea;
    animation: pulse 1.5s ease-out infinite;
  }
  
  .pulse-ring:nth-child(1) {
    animation-delay: 0s;
  }
  
  .pulse-ring:nth-child(2) {
    animation-delay: 0.5s;
  }
  
  .pulse-ring:nth-child(3) {
    animation-delay: 1s;
  }
  
  @keyframes pulse {
    from {
      transform: scale(0.5);
      opacity: 1;
    }
    to {
      transform: scale(1.5);
      opacity: 0;
    }
  }
  
  /* Skeleton Loader */
  .skeleton-loader {
    width: 200px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  
  .skeleton-line {
    height: 12px;
    background: linear-gradient(90deg, #e0e0e0 25%, #f0f0f0 50%, #e0e0e0 75%);
    background-size: 200% 100%;
    border-radius: 6px;
    animation: shimmer 1.5s ease-in-out infinite;
  }
  
  .skeleton-line.short {
    width: 60%;
  }
  
  @keyframes shimmer {
    0% {
      background-position: -200% 0;
    }
    100% {
      background-position: 200% 0;
    }
  }
  
  [data-bs-theme="dark"] .skeleton-line {
    background: linear-gradient(90deg, #2d2d2d 25%, #3d3d3d 50%, #2d2d2d 75%);
  }
  
  /* With Logo */
  .loading-container.with-logo {
    position: relative;
  }
  
  .loading-logo {
    margin-bottom: 20px;
    animation: float 2s ease-in-out infinite;
  }
  
  .loading-icon {
    font-size: 48px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
  }
  
  @keyframes float {
    0%, 100% {
      transform: translateY(0);
    }
    50% {
      transform: translateY(-10px);
    }
  }
  
  /* Loading Text */
  .loading-text {
    position: relative;
    margin-top: 16px;
  }
  
  .loading-text p {
    font-size: 0.9rem;
    color: #6c757d;
    animation: fadeInOut 1.5s ease-in-out infinite;
  }
  
  .loading-dots {
    display: inline-flex;
    gap: 2px;
    margin-left: 4px;
  }
  
  .loading-dots span {
    animation: dotPulse 1.5s ease-in-out infinite;
    opacity: 0;
  }
  
  .loading-dots span:nth-child(1) {
    animation-delay: 0s;
  }
  
  .loading-dots span:nth-child(2) {
    animation-delay: 0.3s;
  }
  
  .loading-dots span:nth-child(3) {
    animation-delay: 0.6s;
  }
  
  @keyframes dotPulse {
    0%, 100% {
      opacity: 0;
    }
    50% {
      opacity: 1;
    }
  }
  
  @keyframes fadeInOut {
    0%, 100% {
      opacity: 0.6;
    }
    50% {
      opacity: 1;
    }
  }
  
  /* Fullscreen Overlay */
  .loading-fullscreen {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(0, 0, 0, 0.7);
    backdrop-filter: blur(8px);
    z-index: 9999;
    animation: fadeIn 0.3s ease;
  }
  
  @keyframes fadeIn {
    from {
      opacity: 0;
    }
    to {
      opacity: 1;
    }
  }
  
  /* Gradient Variants */
  .custom-spinner[class*="text-primary"] {
    border-top-color: #667eea;
    border-right-color: #764ba2;
  }
  
  /* Responsive */
  @media (max-width: 768px) {
    .loading-container.loading-lg {
      padding: 1rem;
    }
    
    .loading-icon {
      font-size: 36px;
    }
    
    .skeleton-loader {
      width: 150px;
    }
  }
  
  /* Reduced Motion Support */
  @media (prefers-reduced-motion: reduce) {
    .custom-spinner,
    .dot,
    .pulse-ring,
    .skeleton-line,
    .loading-logo,
    .loading-text p,
    .loading-dots span {
      animation: none !important;
    }
    
    .dot {
      transform: translateY(-5px);
    }
    
    .pulse-ring {
      transform: scale(1);
      opacity: 0.3;
    }
  }
  
  /* High Contrast Mode */
  @media (prefers-contrast: high) {
    .loading-fullscreen {
      background: rgba(0, 0, 0, 0.9);
    }
    
    .dot {
      background: #000;
    }
    
    .loading-icon {
      -webkit-text-fill-color: #000;
    }
  }
`}</style>