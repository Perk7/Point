export interface UserStatus {
  lastVisited: number;
  online: boolean;
  reading: string;
}

export interface StatusUpdate {
  email: string;
  data: {
    lastVisited: number;
    online: boolean;
    reading: string;
  };
}

export type StatusHandler = (newUpdate: StatusUpdate) => void;

export interface StatusControl {
    ws?: WebSocket;
    addEmail: (email: string) => void;
}