// frontend/src/hooks/useWebSocket.ts

import { useEffect, useRef, useState, useCallback } from 'react';
import { useAuthStore } from '../store/authStore';
import { showToast } from '../components/Common/Toast';

interface WebSocketMessage {
  type: string;
  data: any;
  timestamp?: string;
}

interface UseWebSocketOptions {
  onMessage?: (message: WebSocketMessage) => void;
  onConnect?: () => void;
  onDisconnect?: () => void;
  onError?: (error: Event) => void;
  autoReconnect?: boolean;
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
}

export const useWebSocket = (options: UseWebSocketOptions = {}) => {
  const {
    onMessage,
    onConnect,
    onDisconnect,
    onError,
    autoReconnect = true,
    reconnectInterval = 5000,
    maxReconnectAttempts = 5,
  } = options;

  const { accessToken, isAuthenticated } = useAuthStore();

  const [isConnected, setIsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState<WebSocketMessage | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectAttemptsRef = useRef(0);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const heartbeatIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const intentionalCloseRef = useRef(false);
  const shouldReconnectRef = useRef(true);

  const callbacksRef = useRef({
    onMessage,
    onConnect,
    onDisconnect,
    onError,
  });

  // Cập nhật callbacks khi options thay đổi
  useEffect(() => {
    callbacksRef.current = { onMessage, onConnect, onDisconnect, onError };
  }, [onMessage, onConnect, onDisconnect, onError]);

  // Xóa tất cả timer
  const clearTimers = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }
    if (heartbeatIntervalRef.current) {
      clearInterval(heartbeatIntervalRef.current);
      heartbeatIntervalRef.current = null;
    }
  }, []);

  // Ngắt kết nối WebSocket
  const disconnect = useCallback(() => {
    intentionalCloseRef.current = true;
    clearTimers();

    const ws = wsRef.current;
    wsRef.current = null;

    if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
      ws.close(1000, 'Ngắt kết nối chủ động');
    }

    setIsConnected(false);
  }, [clearTimers]);

  // Kết nối WebSocket
  const connect = useCallback(() => {
    if (!isAuthenticated || !accessToken) return;

    const current = wsRef.current;
    if (current && (current.readyState === WebSocket.OPEN || current.readyState === WebSocket.CONNECTING)) {
      return;
    }

    clearTimers();
    intentionalCloseRef.current = false;
    shouldReconnectRef.current = true;

    const wsBase = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';
    const wsUrl = `${wsBase}/ws?token=${encodeURIComponent(accessToken)}`;

    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      if (wsRef.current !== ws) return;

      setIsConnected(true);
      reconnectAttemptsRef.current = 0;
      callbacksRef.current.onConnect?.();

      // Gửi heartbeat mỗi 30 giây để giữ kết nối
      heartbeatIntervalRef.current = setInterval(() => {
        if (wsRef.current === ws && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'ping' }));
        }
      }, 30000);
    };

    ws.onmessage = (event) => {
      if (wsRef.current !== ws) return;

      try {
        const message = JSON.parse(event.data) as WebSocketMessage;
        setLastMessage(message);
        callbacksRef.current.onMessage?.(message);
      } catch (error) {
        console.error('Không thể phân tích tin nhắn WebSocket:', error);
      }
    };

    ws.onerror = (event) => {
      if (wsRef.current !== ws) return;
      callbacksRef.current.onError?.(event);
    };

    ws.onclose = (event) => {
      if (wsRef.current === ws) {
        wsRef.current = null;
      }

      clearTimers();
      setIsConnected(false);
      callbacksRef.current.onDisconnect?.();

      // Không reconnect nếu là đóng chủ động
      if (intentionalCloseRef.current) return;

      // 1008 = policy/auth lỗi. Với trường hợp auth lỗi, dừng reconnect để khỏi spam
      if (event.code === 1008) {
        shouldReconnectRef.current = false;
        showToast({ message: 'WebSocket bị từ chối xác thực', type: 'error' });
        return;
      }

      const canReconnect =
        autoReconnect &&
        shouldReconnectRef.current &&
        reconnectAttemptsRef.current < maxReconnectAttempts;

      if (canReconnect) {
        reconnectAttemptsRef.current += 1;
        reconnectTimeoutRef.current = setTimeout(() => {
          connect();
        }, reconnectInterval);
      } else if (reconnectAttemptsRef.current >= maxReconnectAttempts) {
        showToast({ message: 'Kết nối WebSocket thất bại', type: 'error' });
      }
    };
  }, [
    accessToken,
    isAuthenticated,
    autoReconnect,
    reconnectInterval,
    maxReconnectAttempts,
    clearTimers,
  ]);

  // Gửi tin nhắn qua WebSocket
  const sendMessage = useCallback((message: any) => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(message));
      return true;
    }
    return false;
  }, []);

  // Đăng ký nhận tin nhắn từ một phòng
  const subscribe = useCallback((room: string) => {
    return sendMessage({ type: 'subscribe', room });
  }, [sendMessage]);

  // Hủy đăng ký nhận tin nhắn từ một phòng
  const unsubscribe = useCallback((room: string) => {
    return sendMessage({ type: 'unsubscribe', room });
  }, [sendMessage]);

  // Tự động kết nối khi authenticated
  useEffect(() => {
    if (isAuthenticated && accessToken) {
      connect();
    } else {
      disconnect();
    }

    return () => {
      disconnect();
    };
  }, [isAuthenticated, accessToken, connect, disconnect]);

  return {
    isConnected,
    lastMessage,
    sendMessage,
    subscribe,
    unsubscribe,
    connect,
    disconnect,
  };
};

export default useWebSocket;