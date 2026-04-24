// frontend/src/components/Common/Toast.tsx

import React, { useEffect } from 'react';
import { Toast as BSToast, ToastContainer } from 'react-bootstrap';

export type ToastType = 'success' | 'error' | 'warning' | 'info';

interface ToastProps {
  show: boolean;
  onClose: () => void;
  message: string;
  type?: ToastType;
  title?: string;
  duration?: number;
}

// Cấu hình cho từng loại thông báo
const toastConfig: Record<ToastType, { icon: string; bg: string; textColor: string }> = {
  success: { icon: '✅', bg: 'success', textColor: 'white' },
  error: { icon: '❌', bg: 'danger', textColor: 'white' },
  warning: { icon: '⚠️', bg: 'warning', textColor: 'dark' },
  info: { icon: 'ℹ️', bg: 'info', textColor: 'dark' },
};

export const Toast: React.FC<ToastProps> = ({
  show,
  onClose,
  message,
  type = 'info',
  title,
  duration = 5000,
}) => {
  // Tự động đóng thông báo sau khoảng thời gian duration
  useEffect(() => {
    if (show && duration > 0) {
      const timer = setTimeout(() => {
        onClose();
      }, duration);
      return () => clearTimeout(timer);
    }
  }, [show, duration, onClose]);

  const config = toastConfig[type];

  return (
    <ToastContainer position="top-end" className="p-3" style={{ zIndex: 9999 }}>
      <BSToast show={show} onClose={onClose} delay={duration} autohide>
        <BSToast.Header className={`bg-${config.bg} text-${config.textColor}`}>
          <strong className="me-auto">
            <span className="me-2">{config.icon}</span>
            {title || type.toUpperCase()}
          </strong>
        </BSToast.Header>
        <BSToast.Body>{message}</BSToast.Body>
      </BSToast>
    </ToastContainer>
  );
};

// Tiện ích Toast toàn cục
let toastRef: React.Dispatch<React.SetStateAction<ToastProps | null>> | null = null;

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toast, setToast] = React.useState<ToastProps | null>(null);

  React.useEffect(() => {
    toastRef = setToast;
    return () => {
      toastRef = null;
    };
  }, []);

  return (
    <>
      {children}
      {toast && (
        <Toast
          {...toast}
          onClose={() => setToast(null)}
        />
      )}
    </>
  );
};

// Hàm hiển thị toast từ bất kỳ đâu trong ứng dụng
export const showToast = (props: Omit<ToastProps, 'show' | 'onClose'>) => {
  if (toastRef) {
    toastRef({ ...props, show: true, onClose: () => toastRef?.(null) });
  }
};

export default Toast;