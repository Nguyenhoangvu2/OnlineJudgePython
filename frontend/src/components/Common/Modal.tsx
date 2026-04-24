// frontend/src/components/Common/Modal.tsx

import React from 'react';
import { Modal as BSModal, Button } from 'react-bootstrap';

interface ModalProps {
  show: boolean;
  onHide: () => void;
  onConfirm?: () => void;
  title: string;
  children: React.ReactNode;
  size?: 'sm' | 'lg' | 'xl';
  confirmText?: string;
  cancelText?: string;
  confirmVariant?: 'primary' | 'secondary' | 'success' | 'danger' | 'warning' | 'info';
  showConfirm?: boolean;
  showCancel?: boolean;
  disableConfirm?: boolean;
  loading?: boolean;
}

export const Modal: React.FC<ModalProps> = ({
  show,
  onHide,
  onConfirm,
  title,
  children,
  size = 'lg',
  confirmText = 'Xác nhận',
  cancelText = 'Hủy',
  confirmVariant = 'primary',
  showConfirm = true,
  showCancel = true,
  disableConfirm = false,
  loading = false,
}) => {
  const handleConfirm = () => {
    if (onConfirm && !loading) {
      onConfirm();
    }
  };

  return (
    <BSModal show={show} onHide={onHide} size={size} centered backdrop="static">
      <BSModal.Header closeButton>
        <BSModal.Title>{title}</BSModal.Title>
      </BSModal.Header>
      <BSModal.Body>{children}</BSModal.Body>
      {(showConfirm || showCancel) && (
        <BSModal.Footer>
          {showCancel && (
            <Button variant="secondary" onClick={onHide} disabled={loading}>
              {cancelText}
            </Button>
          )}
          {showConfirm && (
            <Button
              variant={confirmVariant}
              onClick={handleConfirm}
              disabled={disableConfirm || loading}
            >
              {loading ? (
                <>
                  <span className="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
                  Đang xử lý...
                </>
              ) : (
                confirmText
              )}
            </Button>
          )}
        </BSModal.Footer>
      )}
    </BSModal>
  );
};

export default Modal;