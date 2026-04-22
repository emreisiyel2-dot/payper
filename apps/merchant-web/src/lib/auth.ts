const KEY = 'payper_merchant_token'
export const saveToken = (token: string) => localStorage.setItem(KEY, token)
export const getToken = () => localStorage.getItem(KEY)
export const clearToken = () => localStorage.removeItem(KEY)
export const isAuthenticated = () => !!getToken()
