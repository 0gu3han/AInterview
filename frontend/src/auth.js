// Simple auth helper: manage token in localStorage and provide auth headers
export const TOKEN_KEY = 'interview_analyzer_token';

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function removeToken() {
  localStorage.removeItem(TOKEN_KEY);
}

export function authHeader() {
  const token = getToken();
  if (token) return { Authorization: `Bearer ${token}` };
  return {};
}

export default { setToken, getToken, removeToken, authHeader };
