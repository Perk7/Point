import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';

import { getFriends, addFriend, removeFriend, editFriend, searchUsers, getSimilarUsers } from '../api/friends'

import { friendItem } from '../types/chats';

import { useLocalStore as AuthLocalStore } from './auth';

interface sessionState {
  friends: Array<friendItem>;

  updateFriendsList: () => Promise<void>;
  addFriend: (friend: { email: string, username: string }) => Promise<void>;
  removeFriend: (friendEmail: string) => Promise<void>;
  editFriend: (friend: { email: string, username: string }) => Promise<void>;
  getSimilarUsers: () => Promise<Array<friendItem>>;
  searchUsers: (pattern: string) => Promise<Array<friendItem>>;
  getMe: () => Promise<friendItem>;
}

const useFriendsStore = create(
  persist(
    (set, get) => ({
      friends: [],

      getSimilarUsers: async () => {
        const localState = AuthLocalStore.getState()
        const result = await getSimilarUsers(localState.email, localState.token)
        if (!result.status) throw new Error(result.msg)  
        AuthLocalStore.setState({ token: result.token })
        return result.users
      },
      searchUsers: async (pattern)  => {
        const localState = AuthLocalStore.getState()
        const result = await searchUsers(localState.email, pattern, localState.token)
        if (!result.status) throw new Error(result.msg)  
        AuthLocalStore.setState({ token: result.token })
        const users = result.users.filter((user: friendItem) => 
          !get().friends.find(item => item.email === user.email) &&
          user.email !== localState.email
        )
        return users
      },
      getMe: async ()  => {
        const localState = AuthLocalStore.getState()
        const result = await searchUsers(localState.email, localState.email, localState.token)
        if (!result.status) throw new Error(result.msg)  
        AuthLocalStore.setState({ token: result.token })
        const user = result.users[0]
        return user
      },
      updateFriendsList: async () => {
        const localState = AuthLocalStore.getState()
        const result = await getFriends(localState.email, localState.token)

        if (!result.status) throw new Error(result.msg)  
        set({ friends: result.friends })
        AuthLocalStore.setState({ token: result.token })
      },
      addFriend: async (friend) => {
        const localState = AuthLocalStore.getState()
        const result = await addFriend(localState.email, friend, localState.token)

        if (!result.status) throw new Error(result.msg)  
        AuthLocalStore.setState({ token: result.token })
        await get().updateFriendsList()
      },
      removeFriend: async (friendEmail) => {
        const localState = AuthLocalStore.getState()
        const result = await removeFriend(localState.email, friendEmail, localState.token)

        if (!result.status) throw new Error(result.msg)  
        AuthLocalStore.setState({ token: result.token })
        await get().updateFriendsList()
      },
      editFriend: async (friend) => {
        const localState = AuthLocalStore.getState()
        const result = await editFriend(localState.email, friend, localState.token)

        if (!result.status) throw new Error(result.msg)  
        AuthLocalStore.setState({ token: result.token })
        await get().updateFriendsList()
      }
    }),
    {
      name: 'friends-session',
      storage: createJSONStorage(() => sessionStorage),
      partialize: (state: sessionState) => ({
        friends: state.friends
      }),
    }
  )
);

export default useFriendsStore;