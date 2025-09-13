import axios from "axios"

const host = window.location.host.split(':')[0]
const port = 8007
const API_URL = `http://${host}:${port}`

export async function searchUsers(email: string, pattern: string, token: string) {
    try {
        const response = await axios.get(API_URL+`/search/${email}/${pattern}`, { 
            headers: { 
                Authorization: `Bearer ${token}`,  
                "Access-Control-Allow-Origin": "*",
            }, 
            withCredentials: true 
        })  
        const users = response.data.users
        return { status: true, users: users ?? [], token: response.data.token ?? '' }
    } catch  {
        return { status: false, msg: 'Server error' }
    }
}

export async function getSimilarUsers(email: string, token: string) {
    try {
        const response = await axios.get(API_URL+`/similar/${email}`, { 
            headers: { 
                Authorization: `Bearer ${token}`,  
                "Access-Control-Allow-Origin": "*",
            }, 
            withCredentials: true 
        })  

        return { status: true, users: response.data.users ?? [], token: response.data.token ?? '' }
    } catch  {
        return { status: false, msg: 'Server error' }
    }
}

export async function getFriends(email: string, token: string) {
    try {
        const response = await axios.get(API_URL+`/friends/${email}`, { 
            headers: { 
                Authorization: `Bearer ${token}`,  
                "Access-Control-Allow-Origin": "*",
            }, 
            withCredentials: true 
        })  
        
        return { status: true, friends: response.data.friends ?? [], token: response.data.token ?? '' }
    } catch  {
        return { status: false, msg: 'Server error' }
    }
}

export async function addFriend(email: string, friend: {email: string, username: string}, token: string) {
    try {
        const response = await axios.post(API_URL+`/friends/${email}`, 
            {
                friend_email: friend.email,
                friend_nick: friend.username
            }, { 
            headers: { 
                Authorization: `Bearer ${token}`,  
                "Access-Control-Allow-Origin": "*",
            }, 
            withCredentials: true 
        })  

        return { status: true, data: response.data, token: response.data.token ?? '' }
    } catch  {
        return { status: false, msg: 'Server error' }
    }
}

export async function removeFriend(email: string, friend: string, token: string) {
    try {
        const response = await axios.delete(API_URL+`/friends/${email}/${friend}`, { 
            headers: { 
                Authorization: `Bearer ${token}`,  
                "Access-Control-Allow-Origin": "*",
            }, 
            withCredentials: true 
        })  

        return { status: true, data: response.data, token: response.data.token ?? '' }
    } catch  {
        return { status: false, msg: 'Server error' }
    }
}

export async function editFriend(email: string, friend: {email: string, username: string}, token: string) {
    try {
        const response = await axios.post(API_URL+`/friends/${email}/edit`, 
            {
                friend_email: friend.email,
                friend_nick: friend.username
            }, { 
            headers: { 
                Authorization: `Bearer ${token}`,  
                "Access-Control-Allow-Origin": "*",
            }, 
            withCredentials: true 
        })  

        return { status: true, data: response.data, token: response.data.token ?? '' }
    } catch  {
        return { status: false, msg: 'Server error' }
    }
}