import axios, { AxiosError } from "axios"

const host = window.location.host.split(':')[0]
const port = 8001
const API_URL = `http://${host}:${port}`

export async function sendCode(email: string) {
    try {
        const response = await axios.post(API_URL+'/send-code', { email }, {
            headers: {  "Access-Control-Allow-Origin": "*" }, 
            withCredentials: true 
        })      
        return { status: true, codeResend: response.data.codeResend }
    } catch (error) {
        if (error instanceof AxiosError && error.response?.status === 403)
            return { status: false, msg: 'Code waiting error' }
        return { status: false, msg: 'Server error' }
    }
}

export async function checkCode(email: string, code: string) {
    let response
    try {
        response = await axios.post(API_URL+'/check-code', { email, code }, {
            headers: {  "Access-Control-Allow-Origin": "*" }, 
            withCredentials: true 
        })    
        return { status: true, token: response.data.access_token, type: response.data.status }
    } catch (error) {
        if (error instanceof AxiosError && error.response?.status === 400)
            return { status: false, msg: 'Invalid code' }
        if (error instanceof AxiosError && error.response?.status === 429)
            return { status: false, msg: "Too many attempts. Try again later" }
        return { status: false, msg: 'Server error' }
    }
}

export async function verifyToken(email: string, token: string) {
    let response
    try {
        response = await axios.post(API_URL+'/verify-token', { email }, {
            headers: { 
                Authorization: `Bearer ${token}`, 
                "Access-Control-Allow-Origin": "*",
            }, 
            withCredentials: true 
        })   

        return { status: true, token: response.data.access_token }
    } catch (error) {
        if (error instanceof AxiosError && error.response?.status === 401)
            return { status: false, msg: 'Unauthorized' }
        return { status: false, msg: 'Server error' }
    }
}

export async function verifyRegistartionToken(email: string, token: string) {
    let response
    try {
        response = await axios.post(API_URL+'/verify-registration-token', { email }, {
            headers: { 
                Authorization: `Bearer ${token}`, 
                "Access-Control-Allow-Origin": "*",
            }, 
            withCredentials: true 
        })  

        return { status: true, token: response.data.access_token }
    } catch (error) {
        if (error instanceof AxiosError && error.response?.status === 401)
            return { status: false, msg: 'Unauthorized' }
        return { status: false, msg: 'Server error' }
    }
}

export async function registration(email: string, nickname: string, avatar: Blob|null, token: string) {
    let response
    const formData = new FormData();
    formData.append('email', email);
    formData.append('nickname', nickname);
    if (avatar) {
        formData.append('avatar', avatar);
    }
    try {
        response = await axios.post(API_URL+'/registration', 
            formData, { 
                headers: { 
                    Authorization: `Bearer ${token}`, 
                    "Access-Control-Allow-Origin": "*",
                }, 
                withCredentials: true 
        })  

        return { status: true, token: response.data.access_token }
    } catch (error) {
        if (error instanceof AxiosError && error.response?.status === 401)
            return { status: false, msg: 'Unauthorized' }
        if (error instanceof AxiosError && error.response?.status === 400)
            return { status: false, msg: 'Dublicate' }

        return { status: false, msg: 'Server error' }
    }
}

export async function logOut(email: string, token: string) {
    let response
    try {
        response = await axios.get(API_URL+'/logout', { 
            params: { email } , 
            headers: { 
                Authorization: `Bearer ${token}`,  
                "Access-Control-Allow-Origin": "*",
            }, 
            withCredentials: true 
        })  
        return { status: true, token: response.data.token }
    } catch (error) {
        if (error instanceof AxiosError && error.response?.status === 401)
            return { status: false, msg: 'Unauthorized' }
        return { status: false, msg: 'Server error' }
    }
}

export async function editAccount(
    email: string, nickname: string, avatar: Blob|null, token: string, 
    avatarCleared: boolean=false, nickChanged: boolean=false
) {
    let response
    const formData = new FormData();
    formData.append('email', email);
    formData.append('username', nickname);
    formData.append('clearing_avatar', avatarCleared ? 'true' : '');
    formData.append('changing_nick', nickChanged ? 'true' : '');
    if (avatar) {
        formData.append('avatar', avatar);
    }

    try {
        response = await axios.put(API_URL+'/edit', 
            formData, { 
                headers: { 
                    Authorization: `Bearer ${token}`, 
                    "Access-Control-Allow-Origin": "*",
                }, 
                withCredentials: true 
        })  

        return { status: true, token: response.data.token }
    } catch (error) {
        if (error instanceof AxiosError && error.response?.status === 401)
            return { status: false, msg: 'Unauthorized' }
        if (error instanceof AxiosError && error.response?.status === 403)
            return { status: false, msg: 'Username already exists' }
        if (error instanceof AxiosError && error.response?.status === 400)
            return { status: false, msg: 'Dublicate' }

        return { status: false, msg: 'Server error' }
    }
}