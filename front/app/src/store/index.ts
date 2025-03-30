import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import { sendCode, checkCode, verifyRegistartionToken, verifyToken, registration, logOut } from '../api/auth';

interface localState {
  email: string,
  language: string;
  token: string;

  setEmail: (email: string) => void
  setLanguage: (language: string) => void
  verifyToken: (email: string) => Promise<void>
  checkCode: (email: string, code: string) => Promise<string>
  verifyRegistartionToken: (email: string) => Promise<void>
  registrate: (email: string, nickname: string, avatar: Blob|null) => Promise<void>
  logOut: () => Promise<void>
}

interface sessionState {
  codeSent: number,
  avatar: boolean,

  setAvatar: (avatar: Blob|null) => void
  getAvatar: () => Blob|null
  clearCode: () => void;
  sendCode: (email: string) => Promise<void>
}

const useLocalStore = create(
  persist(
    (set, get) => ({
      email: '',
      language: "ru",
      token: '',

      setEmail: (email: string) => set({ email }),
      setLanguage: (language: string) => set({ language }),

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
        language: state.language, 
        token: state.token,
        email: state.email
      }),
    }
  )
);

const useSessionStore = create(
  persist(
    (set, get) => ({
      codeSent: 0,
      avatar: false,

      clearCode: () => set({ codeSent: 0 }),

      setAvatar: (avatar: Blob|null) => {
        sessionStorage.removeItem('avatar')
        if (!avatar) {
          set({ avatar: !get().avatar })
          return
        }
        const reader = new FileReader();
        reader.onload = (e) => {
          if (e.target?.result) {
            set({ avatar: !get().avatar })
            sessionStorage.setItem('avatar', e.target.result.toString());
          }
        };
        reader.readAsDataURL(avatar);
      },

      getAvatar: () => {
        const avatarString = sessionStorage.getItem('avatar')
        const b64Data = avatarString?.split(',')[1]
        const contentType = avatarString?.split(':')[1].split(';')[0]
        const sliceSize = 512

        if (!b64Data) return null
        const byteCharacters = atob(b64Data);
        const byteArrays = [];

        for (let offset = 0; offset < byteCharacters.length; offset += sliceSize) {
          const slice = byteCharacters.slice(offset, offset + sliceSize);

          const byteNumbers = new Array(slice.length);
          for (let i = 0; i < slice.length; i++) {
            byteNumbers[i] = slice.charCodeAt(i);
          }

          const byteArray = new Uint8Array(byteNumbers);
          byteArrays.push(byteArray);
        }
          
        const blob = new Blob(byteArrays, {type: contentType});
        return blob;
      },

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
        codeSent: state.codeSent,
        avatar: state.avatar
      }),
    }
  )
);


const useAuthStore = () => {
  return {
    ...useLocalStore(),
    ...useSessionStore(),
  };
};

export default useAuthStore;