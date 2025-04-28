import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';

import { sendCode, checkCode, verifyRegistartionToken, verifyToken, registration, logOut } from '../api/auth';
import { getFriends, addFriend, removeFriend, editFriend, searchUsers, getSimilarUsers } from '../api/friends'
import { Chat, CreatingChat, friendItem, Message, messageControlType } from '../types/chats';
import { connectChatListSocket, createChat, deleteChat, connectChatSocket } from '../api/chats';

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
  chatList: Array<Chat>;
  friends: Array<friendItem>;
  selectedChat?: Chat;
  selectedMessages: Message[];
  selectedUserChat?: Chat;
  tooltipMessage: Message|null;

  setAvatar: (avatar: Blob|null) => void
  getAvatar: () => Blob|null
  clearCode: () => void;
  sendCode: (email: string) => Promise<void>

  watchMessageList: () => messageControlType;
  setTooltipMessage: (value: Message|null) => void;

  watchChatList: () => void;
  createChat: (chat: CreatingChat) => Promise<string>;
  deleteChat: (chat_id: number) => Promise<void>;

  selectChat: (id: string|undefined) => void;
  selectUserChat: (pseudoChat: Chat|undefined) => void;

  updateFriendsList: () => Promise<void>;
  addFriend: (friend: { email: string, username: string }) => Promise<void>;
  removeFriend: (friendEmail: string) => Promise<void>;
  editFriend: (friend: { email: string, username: string }) => Promise<void>;
  getSimilarUsers: () => Promise<Array<friendItem>>;
  searchUsers: (pattern: string) => Promise<Array<friendItem>>;
}

type authState = localState & sessionState;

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
    (set: (partial: Partial<authState>) => void, get) => ({
      codeSent: 0,
      avatar: false,
      chatList: [],
      friends: [],
      selectedChat: undefined,
      selectedMessages: [],
      selectedUserChat: undefined,
      tooltipMessage: null,

      setTooltipMessage: (value) => set({ tooltipMessage: value }),

      clearCode: () => set({ codeSent: 0 }),
      selectChat: (id) => {
        if (id === undefined) {
          set({ selectedChat: undefined })
          return
        } 
        for (const i of get().chatList) {
          if (i._id === id) set({ selectedChat: i })
        }
      },

      selectUserChat: (pseudoChat) => set({ selectedUserChat: pseudoChat, selectedMessages: pseudoChat ? get().selectedMessages : undefined }),

      watchChatList: () => {
        const localState = useLocalStore.getState()
        connectChatListSocket(localState.email, {
          onInit: (chats) => {
            const chatsId = chats.map(item => item._id)
            if (!chatsId.includes(get().selectedChat?._id))
              set({ selectedChat: undefined })
            set({ chatList: chats })
          },
          onUpdate: (id, updated) => {
            const chat = get().chatList.find(chat => chat._id === id)
            const newChatList = get().chatList.filter(chat => chat._id !== id)
            if (chat)
              set({ chatList: [Object.assign(chat, updated), ...newChatList] })
          },
          onDelete: (deletedChat) => {
            const newChatList = get().chatList.filter(chat => chat._id !== deletedChat)
            set({ chatList: newChatList })
          }
        })
      },

      watchMessageList: () => {
        const localState = useLocalStore.getState()
        if (!get().selectedChat) return { add: () => {}, update: () => {}, remove: () => {} }
        const { ws, add, update, remove } = connectChatSocket(localState.email, get().selectedChat?._id || '', {
          onInit: (value: Message[]) => set({ selectedMessages: value }),
          onAdd: (value: Message) => set({ selectedMessages: [...get().selectedMessages, value] }),
          onUpdate: (value: Message) => {
            const updatedList = get().selectedMessages
            for (let i = 0; i < updatedList.length; i++) {
              if (updatedList[i]._id === value._id)
                updatedList[i] = value
                break
            }
            set({ selectedMessages: updatedList })
          },
          onDelete: (value: string) => {
            set({ selectedMessages: get().selectedMessages.filter(elem => elem._id !== value) })
          },
          onChatUpdate: () => {}
        })

        return { ws, add, update, remove }
      },

      createChat: async (chat) => {
        const localState = useLocalStore.getState()
        const result = await createChat(localState.email, localState.token, chat)
        if (!result.status) throw new Error(result.msg)  
        set({ token: result.token, chatList: [result.chat, ...get().chatList] })
        return result.chat._id
      },

      deleteChat: async (chat_id) => {
        const localState = useLocalStore.getState()
        const result = await deleteChat(localState.email, localState.token, chat_id)
        if (!result.status) throw new Error(result.msg)  
        set({ token: result.token })
      },

      getSimilarUsers: async () => {
        const localState = useLocalStore.getState()
        const result = await getSimilarUsers(localState.email, localState.token)
        if (!result.status) throw new Error(result.msg)  
        set({ token: result.token })
        return result.users
      },

      searchUsers: async (pattern)  => {
        const localState = useLocalStore.getState()
        const result = await searchUsers(localState.email, pattern, localState.token)
        if (!result.status) throw new Error(result.msg)  
        set({ token: result.token })
        const users = result.users.filter((user: friendItem) => 
          !get().friends.find(item => item.email === user.email) &&
          user.email !== localState.email
        )
        return users
      },

      updateFriendsList: async () => {
        const localState = useLocalStore.getState()
        const result = await getFriends(localState.email, localState.token)
        if (!result.status) throw new Error(result.msg)  
        set({ friends: result.friends, token: result.token })
      },

      addFriend: async (friend) => {
        const localState = useLocalStore.getState()
        const result = await addFriend(localState.email, friend, localState.token)
        if (!result.status) throw new Error(result.msg)  
        set({ token: result.token })
        await get().updateFriendsList()
      },

      removeFriend: async (friendEmail) => {
        const localState = useLocalStore.getState()
        const result = await removeFriend(localState.email, friendEmail, localState.token)
        if (!result.status) throw new Error(result.msg)  
        set({ token: result.token })
        await get().updateFriendsList()
      },

      editFriend: async (friend) => {
        const localState = useLocalStore.getState()
        const result = await editFriend(localState.email, friend, localState.token)
        if (!result.status) throw new Error(result.msg)  
        set({ token: result.token })
        await get().updateFriendsList()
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
        avatar: state.avatar,
        selectedChat: state.selectedChat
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