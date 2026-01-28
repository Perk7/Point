import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';

import { editAccount } from '../api/auth';

import { useLocalStore as useAuthStore } from './auth';

interface localState {
  language: string;
  editAccount: (email: string, nickname: string, avatar: Blob|null, avatarCleared: boolean, nickChanged: boolean) => Promise<void>;
  setLanguage: (language: string) => void;
}

interface sessionState {
  avatar: boolean;
  selectedNavPage: string;  
  
  selectNavPage: (page: string) => void;
  setAvatar: (avatar: Blob|null) => void;
  getAvatar: () => Blob|null;
}

type authState = localState & sessionState;

export const useLocalStore = create(
  persist(
    (set) => ({
      language: "ru",
      setLanguage: (language: string) => set({ language }),
      editAccount: async (email: string, nickname: string, avatar: Blob|null, avatarCleared=false, nickChanged=false) => {
        const result = await editAccount(email, nickname, avatar, useAuthStore.getState().token, avatarCleared, nickChanged)
        if (!result.status) throw new Error(result.msg)
        useAuthStore.setState({ token: result.token })
      }
    }),
    {
      name: 'main-local',
      storage: createJSONStorage(() => localStorage),
      partialize: (state: localState) => ({ 
        language: state.language
      }),
    }
  )
);

export const useSessionStore = create(
  persist(
    (set: (partial: Partial<authState>) => void, get) => ({
      avatar: false,
      selectedNavPage: 'chats',

      selectNavPage: (page) => {
        set({ selectedNavPage: page })
      },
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
      }
    }),
    {
      name: 'main-session',
      storage: createJSONStorage(() => sessionStorage),
      partialize: (state: sessionState) => ({
        avatar: state.avatar,
        selectedNavPage: state.selectedNavPage
      }),
    }
  )
);

const useMainStore = () => {
  return {
    ...useLocalStore(),
    ...useSessionStore(),
  } as authState;
};

export default useMainStore;