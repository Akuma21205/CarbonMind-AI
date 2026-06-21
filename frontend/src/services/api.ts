import { auth } from '../lib/firebase';

const BASE_URL = import.meta.env.VITE_API_BASE_URL;

async function getAuthHeaders() {
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
  };

  const currentUser = auth.currentUser;
  if (currentUser) {
    const token = await currentUser.getIdToken();
    headers['Authorization'] = `Bearer ${token}`;
  }

  return headers;
}

export const api = {
  get: async (endpoint: string) => {
    const headers = await getAuthHeaders();
    const response = await fetch(`${BASE_URL}${endpoint}`, { headers });
    if (!response.ok) throw new Error(`API GET Error: ${response.statusText}`);
    return response.json();
  },

  post: async (endpoint: string, body: any) => {
    const headers = await getAuthHeaders();
    
    // Check if body is FormData (for file uploads)
    if (body instanceof FormData) {
      delete headers['Content-Type']; // Let browser set multipart boundary
      const response = await fetch(`${BASE_URL}${endpoint}`, {
        method: 'POST',
        headers,
        body,
      });
      if (!response.ok) throw new Error(`API POST Error: ${response.statusText}`);
      return response.json();
    }

    const response = await fetch(`${BASE_URL}${endpoint}`, {
      method: 'POST',
      headers,
      body: JSON.stringify(body),
    });
    if (!response.ok) throw new Error(`API POST Error: ${response.statusText}`);
    return response.json();
  },

  patch: async (endpoint: string, body: any) => {
    const headers = await getAuthHeaders();
    const response = await fetch(`${BASE_URL}${endpoint}`, {
      method: 'PATCH',
      headers,
      body: JSON.stringify(body),
    });
    if (!response.ok) throw new Error(`API PATCH Error: ${response.statusText}`);
    return response.json();
  }
};
