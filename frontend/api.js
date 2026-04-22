// API Configuration
const API_BASE_URL = 'http://localhost:8000';

// Global state
let authToken = localStorage.getItem('authToken');
let currentUser = null;

// API Service
const api = {
    async request(endpoint, method = 'GET', data = null, isFormData = false) {
        const headers = {};
        
        if (authToken) {
            headers['Authorization'] = `Bearer ${authToken}`;
        }
        
        if (!isFormData && data) {
            headers['Content-Type'] = 'application/json';
        }
        
        const config = {
            method,
            headers,
            body: isFormData ? data : (data ? JSON.stringify(data) : null)
        };
        
        try {
            const response = await fetch(`${API_BASE_URL}${endpoint}`, config);
            
            if (response.status === 401) {
                this.logout();
                window.location.href = '/';
                return null;
            }
            
            const result = await response.json();
            return { success: response.ok, data: result, status: response.status };
        } catch (error) {
            console.error('API Error:', error);
            return { success: false, error: error.message };
        }
    },
    
    // Auth endpoints
    async register(username, email, password) {
        return this.request('/auth/register', 'POST', { username, email, password });
    },
    
    async login(username, password) {
        const formData = new URLSearchParams();
        formData.append('username', username);
        formData.append('password', password);
        
        const response = await fetch(`${API_BASE_URL}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: formData
        });
        
        if (response.ok) {
            const data = await response.json();
            authToken = data.access_token;
            localStorage.setItem('authToken', authToken);
            return { success: true, data };
        }
        
        return { success: false };
    },
    
    logout() {
        authToken = null;
        localStorage.removeItem('authToken');
        currentUser = null;
    },
    
    // Document endpoints
    async uploadDocument(formData) {
        return this.request('/documents/upload', 'POST', formData, true);
    },
    
    async getDocuments(params = {}) {
        const queryString = new URLSearchParams(params).toString();
        return this.request(`/documents${queryString ? `?${queryString}` : ''}`, 'GET');
    },
    
    async getDocument(documentId) {
        return this.request(`/documents/${documentId}`, 'GET');
    },
    
    async updateDocument(documentId, data) {
        return this.request(`/documents/${documentId}`, 'PUT', data);
    },
    
    async deleteDocument(documentId) {
        return this.request(`/documents/${documentId}`, 'DELETE');
    },
    
    // Search endpoints
    async semanticSearch(query, limit = 10) {
        const response = await fetch(`${API_BASE_URL}/rag/search?query=${encodeURIComponent(query)}&limit=${limit}`, {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        if (response.ok) {
            const data = await response.json();
            return { success: true, data };
        }
        
        return { success: false };
    },
    
    async metadataSearch(params = {}) {
        const queryString = new URLSearchParams(params).toString();
        return this.request(`/documents/search/metadata${queryString ? `?${queryString}` : ''}`, 'GET');
    }
};