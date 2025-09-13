export interface UserStatus {
  lastVisited: number;
  online: boolean;
  typing: string;
}

export interface StatusUpdate {
  email: string;
  data: {
    lastVisited: number;
    online: boolean;
    typing: string;
  };
}

export type StatusHandler = (newUpdate: StatusUpdate) => void;

export interface StatusControl {
    ws?: WebSocket;
    addEmail: (email: string) => void;
}