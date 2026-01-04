import { io } from 'socket.io-client';

const SOCKET_URL = import.meta.env.VITE_SOCKET_URL || 'http://localhost:5001';

class SocketService {
  constructor() {
    this.socket = null;
    this.connected = false;
  }

  connect() {
    if (this.socket && this.connected) {
      return this.socket;
    }

    this.socket = io(SOCKET_URL, {
      transports: ['websocket', 'polling'],
      reconnection: true,
      reconnectionDelay: 1000,
      reconnectionAttempts: 5,
    });

    this.socket.on('connect', () => {
      console.log('Socket connected:', this.socket.id);
      this.connected = true;
    });

    this.socket.on('disconnect', () => {
      console.log('Socket disconnected');
      this.connected = false;
    });

    this.socket.on('connect_error', (error) => {
      console.error('Socket connection error:', error);
    });

    return this.socket;
  }

  disconnect() {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
      this.connected = false;
    }
  }

  joinSession(sessionId) {
    if (this.socket) {
      this.socket.emit('join_session', { session_id: sessionId });
    }
  }

  leaveSession(sessionId) {
    if (this.socket) {
      this.socket.emit('leave_session', { session_id: sessionId });
    }
  }

  onSessionUpdate(callback) {
    if (this.socket) {
      this.socket.on('session_update', callback);
    }
  }

  onSessionExpired(callback) {
    if (this.socket) {
      this.socket.on('session_expired', callback);
    }
  }

  offSessionUpdate() {
    if (this.socket) {
      this.socket.off('session_update');
    }
  }

  offSessionExpired() {
    if (this.socket) {
      this.socket.off('session_expired');
    }
  }
}

const socketService = new SocketService();
export default socketService;
