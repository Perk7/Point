import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';

import { sendCode, checkCode, verifyRegistartionToken, verifyToken, registration, logOut, editAccount } from '../api/auth';
import { getFriends, addFriend, removeFriend, editFriend, searchUsers, getSimilarUsers } from '../api/friends'

import { Chat, CreatingChat, friendItem, Message, messageControlType, UpdatingChat } from '../types/chats';
import { connectChatListSocket, createChat, deleteChat, connectChatSocket, editChat } from '../api/chats';

import { Task, TasksControl, TasksHandler } from '../types/tasks';
import { connectUserTasksSocket, connectChatTasksSocket } from '../api/tasks';
import { StatusControl, UserStatus } from '../types/status';
import { connectUserStatusSocket, updateStatus } from '../api/status';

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
  editAccount: (email: string, nickname: string, avatar: Blob|null, avatarCleared: boolean, nickChanged: boolean) => Promise<void>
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
  selectedNavPage: string;  
  selectedTasks: Task[];
  userStatuses: { [email: string]: UserStatus };
  trackingUsers: string[];

  watchUserStatuses: () => StatusControl;
  sendMyStatus: (status: UserStatus) => void;

  selectNavPage: (page: string) => void;
  setAvatar: (avatar: Blob|null) => void;
  getAvatar: () => Blob|null;
  clearCode: () => void;
  sendCode: (email: string) => Promise<void>

  watchMessageList: () => messageControlType;
  setTooltipMessage: (value: Message|null) => void;
  clearMessagesList: () => void;

  watchChatList: () => WebSocket;
  createChat: (chat: CreatingChat) => Promise<string>;
  editChat: (chat: UpdatingChat, avatar?: Blob|null) => Promise<string>;
  leaveChat: (chat: UpdatingChat) => Promise<string>;
  deleteChat: (chat_id: string) => Promise<void>;

  selectChat: (id: string|undefined) => void;
  selectUserChat: (pseudoChat: Chat|undefined) => void;

  watchTasks: (type: 'chats'|'users') => TasksControl|void;

  updateFriendsList: () => Promise<void>;
  addFriend: (friend: { email: string, username: string }) => Promise<void>;
  removeFriend: (friendEmail: string) => Promise<void>;
  editFriend: (friend: { email: string, username: string }) => Promise<void>;
  getSimilarUsers: () => Promise<Array<friendItem>>;
  searchUsers: (pattern: string) => Promise<Array<friendItem>>;
  getMe: () => Promise<friendItem>;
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

      editAccount: async (email: string, nickname: string, avatar: Blob|null, avatarCleared=false, nickChanged=false) => {
        const result = await editAccount(email, nickname, avatar, get().token, avatarCleared, nickChanged)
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
      selectedTasks: [],
      selectedUserChat: undefined,
      tooltipMessage: null,
      selectedNavPage: 'chats',
      userStatuses: {},
      trackingUsers: [],

      clearMessagesList: () => {
        set({ selectedMessages: [] })
      },

      watchUserStatuses: () => {
        const initialEmails: Set<string> = new Set()

        for (const user of get().friends) 
          initialEmails.add(user.email)
          
        for (const chat of get().chatList) {
          for (const user of chat.members)
            initialEmails.add(user.email)
        }

        set({ trackingUsers: Array.from(initialEmails) })
        const controls: StatusControl = connectUserStatusSocket(Array.from(initialEmails), update => {
          set({ userStatuses: {...get().userStatuses, [update.email]: update.data} })
        })

        return { 
          ws: controls.ws,
          addEmail: (email: string) => {
            controls.addEmail(email)
            const trackingUpdate = new Set(get().trackingUsers).add(email)
            set({ trackingUsers: Array.from(trackingUpdate) })
          }
        }
      },

      sendMyStatus: (status: UserStatus) => {
        const email = useLocalStore.getState().email
        updateStatus(email, status)
      },

      setTooltipMessage: (value) => set({ tooltipMessage: value }),
      selectNavPage: (page) => set({ selectedNavPage: page }),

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

      watchTasks: (type) => {
        const localState = useLocalStore.getState()
        const state = 'selectedTasks'
        const handlers: TasksHandler = {
          onInit(value) { 
            set({ [state]: value }) 
          },
          onAdd(value) {
            set({ [state]: [value, ...get()[state]] })
          },
          onUpdate(value) {
            const newTasks = [value, ...get()[state].filter(task => task.id !== value.id)]
            set({ [state]: newTasks })
          },
          onDelete(value) {
            const newTasks = get()[state].filter(task => task.id !== value.id)
            set({ [state]: newTasks })
          }
        }

        const chatId = get().selectedChat?._id
        if (type === 'chats' && chatId)
          return connectChatTasksSocket(chatId, handlers)

        if (type === 'users' && localState.email)
          return connectUserTasksSocket(localState.email, handlers)
      },

      watchChatList: () => {
        const localState = useLocalStore.getState()
        return connectChatListSocket(localState.email, {
          onInit: (chats) => {
            const chatsId = chats.map(item => item._id)
            if (!chatsId.includes(get().selectedChat?._id)) {
              set({ selectedChat: undefined })
            }
            set({ chatList: chats.sort((a, b) => (b.lastUpdated?.time || b.createdAt || 0) - (a.lastUpdated?.time || a.createdAt || 0)) })
          },
          onAdd: (data) => {
            set({ chatList: [data, ...get().chatList] })
          },
          onUpdate: (id, data) => {
            const chatList = get().chatList
            const oldChat = chatList.find(chat => chat._id === id)
            if (!oldChat || oldChat.lastUpdated?._id !== data.full.lastUpdated?._id) {
              const newChatList = chatList.filter(chat => chat._id !== id)
              set({ chatList: [data.full, ...newChatList] })
            } else {
              for (let i = 0; i < chatList.length; i++) {
                if (chatList[i]._id === data.full._id) {
                  chatList[i] = data.full
                  break
                }
              }
              set({ chatList })
            }

            if (id === get().selectedChat?._id)
              set({ selectedChat: data.full })
          },
          onDelete: (deletedChat) => {
            const newChatList = get().chatList.filter(chat => chat._id !== deletedChat)
            if (get().selectedChat?._id === deletedChat)
              set({ chatList: newChatList, selectedChat: undefined, selectedNavPage: 'chats' })
            else
              set({ chatList: newChatList })
          },
          onKick: (kickedChat) => {
            const newChatList = get().chatList.filter(chat => chat._id !== kickedChat)
            if (get().selectedChat?._id === kickedChat)
              set({ chatList: newChatList, selectedChat: undefined, selectedNavPage: 'chats' })
            else
              set({ chatList: newChatList })
          }
        })
      },

      watchMessageList: () => {
        const localState = useLocalStore.getState()
        if (!get().selectedChat) return { add: () => {}, update: () => {}, remove: () => {}, loadPrevious: () => {}, read: () => {} }
        const { ws, add, update, remove, loadPrevious, read } = connectChatSocket(localState.email, get().selectedChat?._id || '', {
          onInit: value => set({ selectedMessages: value }),
          onAdd: value => set({ selectedMessages: (get().selectedMessages || []).concat(value) }),
          onUpdate: value => {
            const updatedList = get().selectedMessages || []
            for (let i = 0; i < updatedList.length; i++) {
              if (updatedList[i]._id === value._id) {
                updatedList[i] = value
                break
              }
            }
            set({ selectedMessages: updatedList })
          },
          onDelete: value => {
            set({ selectedMessages: (get().selectedMessages || []).filter(elem => elem._id !== value) })
          },
          onChatUpdate: chat => {
            if (chat.avatar || chat.name || chat.members) {
              const updatingChat = get().selectedChat
              if (chat.avatar && updatingChat) 
                updatingChat.avatar = chat.avatar
              if (chat.name && updatingChat) 
                updatingChat.name = chat.name
              if (chat.members && updatingChat) 
                updatingChat.members = chat.members

              set({ selectedChat: updatingChat })
            }
          },
          onPreviousMessages: list => {
            set({ selectedMessages: list.concat(get().selectedMessages) })
          },
          onReadMessages: (email, message_ids) => {
            const updatedList = get().selectedMessages || []
            for (let i = 0; i < updatedList.length; i++) {
              if (message_ids.includes(updatedList[i]._id || '') && !updatedList[i].read.includes(email))
                updatedList[i].read.push(email)
            }
            set({ selectedMessages: updatedList })
          }
        })

        return { ws, add, update, remove, loadPrevious, read }
      },

      createChat: async (chat) => {
        const localState = useLocalStore.getState()
        const result = await createChat(localState.email, localState.token, chat)
        if (!result.status) throw new Error(result.msg)  
        set({ token: result.token })
        return result.chat._id
      },

      editChat: async (chat, avatar) => {
        const localState = useLocalStore.getState()
        const result = await editChat(localState.email, localState.token, chat, avatar)
        if (!result.status) throw new Error(result.msg)  
        set({ 
            token: result.token
        })
        return result.chat
      },

      leaveChat: async (chat) => {
        const localState = useLocalStore.getState()

        chat.members = chat.members.filter(user => user !== localState.email)
        if (chat.members.length && chat.admin === localState.email)
          chat.admin = chat.members[0]
        else if (chat._id && !chat.members.length) 
          return get().deleteChat(chat._id)

        const result = await editChat(localState.email, localState.token, chat)
        if (!result.status) throw new Error(result.msg)  

        set({ 
            token: result.token, 
            chatList: [...get().chatList.filter(item => item._id !== chat._id)],
            selectedChat: undefined
        })
        return result.chat
      },

      deleteChat: async (chat_id) => {
        const localState = useLocalStore.getState()
        const result = await deleteChat(localState.email, localState.token, chat_id)
        if (!result.status) throw new Error(result.msg)  
        set({ 
            token: result.token, 
            selectedChat: undefined,
            chatList: [...get().chatList.filter(item => item._id !== chat_id)]
        })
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

      getMe: async ()  => {
        const localState = useLocalStore.getState()
        const result = await searchUsers(localState.email, localState.email, localState.token)
        if (!result.status) throw new Error(result.msg)  
        set({ token: result.token })
        const user = result.users[0]
        return user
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
        selectedChat: state.selectedChat,
        selectedNavPage: state.selectedNavPage,
        friends: state.friends,
        selectedUserChat: state.selectedUserChat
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