import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';

import { sendCode, checkCode, verifyRegistartionToken, verifyToken, registration, logOut } from '../api/auth';

interface localState {
  email: string,
  token: string;

  setEmail: (email: string) => void
  verifyToken: (email: string) => Promise<void>
  checkCode: (email: string, code: string) => Promise<string>
  verifyRegistartionToken: (email: string) => Promise<void>
  registrate: (email: string, nickname: string, avatar: Blob|null) => Promise<void>
  logOut: () => Promise<void>
}

interface sessionState {
  codeSent: number,

  clearCode: () => void;
  sendCode: (email: string) => Promise<void>
}

type authState = localState & sessionState;

export const useLocalStore = create(
  persist(
    (set, get) => ({
      email: '',
      token: '',

      setEmail: (email: string) => set({ email }),

      verifyToken: async (email: string) => {
        const result = await verifyToken(email, get().token)
        if (!result.status) throw new Error(result.msg)
        set({ token: result.token })
      },

      checkCode: async (email: string, code: string) => {
        const result = await checkCode(email, code)
        if (!result.status) throw new Error(result.msg)
        set({ token: result.token })
        return result.type
      },

      verifyRegistartionToken: async (email: string) => {
        const result = await verifyRegistartionToken(email, get().token)
        if (!result.status) throw new Error(result.msg)
        set({ token: result.token })
      },

      registrate: async (email: string, nickname: string, avatar: Blob|null) => {
        const result = await registration(email, nickname, avatar, get().token)
        if (!result.status) throw new Error(result.msg)
        set({ token: result.token })
      },

      logOut: async () => {
        const result = await logOut(get().email, get().token)
        if (!result.status) throw new Error(result.msg)
        set({ token: result.token })
      }
    }),
    {
      name: 'auth-local',
      storage: createJSONStorage(() => localStorage),
      partialize: (state: localState) => ({ 
        token: state.token,
        email: state.email
      }),
    }
  )
);

export const useSessionStore = create(
  persist(
    (set: (partial: Partial<authState>) => void) => ({
      codeSent: 0,

      clearCode: () => set({ codeSent: 0 }),
      
      sendCode: async (email: string) => {
        const result = await sendCode(email) 
        if (!result.status) throw new Error(result.msg)
        set({ codeSent: result.codeResend })
      }
    }),
    {
      name: 'auth-session',
      storage: createJSONStorage(() => sessionStorage),
      partialize: (state: sessionState) => ({
        codeSent: state.codeSent
      }),
    }
  )
);

const useAuthStore = () => {
  return {
    ...useLocalStore(),
    ...useSessionStore(),
  } as authState;
};

export default useAuthStore;