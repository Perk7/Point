import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';

import { Chat, CreatingChat, Message, messageControlType, UpdatingChat } from '../types/chats';
import { connectChatListSocket, createChat, deleteChat, connectChatSocket, editChat } from '../api/chats';

import { Task, TasksControl, TasksHandler } from '../types/tasks';
import { connectUserTasksSocket, connectChatTasksSocket } from '../api/tasks';
import { StatusControl, UserStatus } from '../types/status';
import { connectUserStatusSocket, updateStatus } from '../api/status';

import { useLocalStore as AuthLocalStore } from './auth';
import { useSessionStore as MainSessionStore } from './main';
import useFriendsStore from './friends';

interface sessionState {
  trackingUsers: string[];
  chatList: Array<Chat>;
  userStatuses: { [email: string]: UserStatus };

  selectedChat?: Chat;
  selectedTasks: Task[];
  selectedMessages: Message[];
  selectedUserChat?: Chat;

  tooltipMessage: Message|null;

  watchUserStatuses: () => StatusControl;
  sendMyStatus: (status: UserStatus) => void;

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
}

const useChatsStore = create(
  persist(
    (set, get) => ({
      trackingUsers: [],
      chatList: [],
      userStatuses: {},

      selectedChat: undefined,
      selectedMessages: [],
      selectedTasks: [],
      selectedUserChat: undefined,

      tooltipMessage: null,

      watchUserStatuses: () => {
        const initialEmails: Set<string> = new Set()

        for (const user of useFriendsStore.getState().friends) 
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
        const email = AuthLocalStore.getState().email
        updateStatus(email, status)
      },

      watchMessageList: () => {
        const localState = AuthLocalStore.getState()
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
      setTooltipMessage: (value) => {
        set({ tooltipMessage: value })
      },
      clearMessagesList: () => {
        set({ selectedMessages: [] })
      },

      selectChat: (id) => {
        if (id === undefined) {
          set({ selectedChat: undefined })
          return
        } 
        for (const i of get().chatList) {
          if (i._id === id) set({ selectedChat: i })
        }
      },
      selectUserChat: (pseudoChat) => {
        set({ selectedUserChat: pseudoChat, selectedMessages: pseudoChat ? get().selectedMessages : undefined })
      },

      watchTasks: (type) => {
        const localState = AuthLocalStore.getState()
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
        const localState = AuthLocalStore.getState()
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
            if (get().selectedChat?._id === deletedChat) {
              set({ chatList: newChatList, selectedChat: undefined })
              MainSessionStore.setState({ selectedNavPage: 'chats' })
            } else {
              set({ chatList: newChatList })
            }
          },
          onKick: (kickedChat) => {
            const newChatList = get().chatList.filter(chat => chat._id !== kickedChat)
            if (get().selectedChat?._id === kickedChat) {
              set({ chatList: newChatList, selectedChat: undefined })
              MainSessionStore.setState({ selectedNavPage: 'chats' })
            } else {
              set({ chatList: newChatList })
            }
          }
        })
      },
      createChat: async (chat) => {
        const localState = AuthLocalStore.getState()
        const result = await createChat(localState.email, localState.token, chat)

        if (!result.status) throw new Error(result.msg)  
        AuthLocalStore.setState({ token: result.token })
        return result.chat._id
      },
      editChat: async (chat, avatar) => {
        const localState = AuthLocalStore.getState()
        const result = await editChat(localState.email, localState.token, chat, avatar)

        if (!result.status) throw new Error(result.msg)  
        AuthLocalStore.setState({ token: result.token })
        return result.chat
      },
      leaveChat: async (chat) => {
        const localState = AuthLocalStore.getState()

        chat.members = chat.members.filter(user => user !== localState.email)
        if (chat.members.length && chat.admin === localState.email)
          chat.admin = chat.members[0]
        else if (chat._id && !chat.members.length) 
          return get().deleteChat(chat._id)

        const result = await editChat(localState.email, localState.token, chat)
        if (!result.status) throw new Error(result.msg)  

        set({ 
            chatList: [...get().chatList.filter(item => item._id !== chat._id)],
            selectedChat: undefined
        })
        AuthLocalStore.setState({ token: result.token })
        return result.chat
      },
      deleteChat: async (chat_id) => {
        const localState = AuthLocalStore.getState()
        const result = await deleteChat(localState.email, localState.token, chat_id)
        if (!result.status) throw new Error(result.msg)  
        set({ 
            selectedChat: undefined,
            chatList: [...get().chatList.filter(item => item._id !== chat_id)]
        })
        AuthLocalStore.setState({ token: result.token })
      }
    }),
    {
      name: 'chats-session',
      storage: createJSONStorage(() => sessionStorage),
      partialize: (state: sessionState) => ({
        selectedChat: state.selectedChat,
        selectedUserChat: state.selectedUserChat
      }),
    }
  )
);

export default useChatsStore;