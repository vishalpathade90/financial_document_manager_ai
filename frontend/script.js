// Main page initialization
document.addEventListener('DOMContentLoaded', async () => {
    // Check if user is logged in
    if (!authToken) {
        showLoginModal();
    } else {
        await loadDashboardData();
    }
    
    // Setup logout button
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', () => {
            api.logout();
            showLoginModal();
        });
    }
    
    // Setup modals
    setupModals();
});

async function loadDashboardData() {
    try {
        showLoading();
        
        // Load documents
        const docsResult = await api.getDocuments({ limit: 100 });
        if (docsResult.success) {
            const documents = docsResult.data;
            
            // Update stats
            document.getElementById('totalDocs').textContent = documents.length;
            document.getElementById('totalCompanies').textContent = [...new Set(documents.map(d => d.company_name))].length;
            document.getElementById('totalReports').textContent = documents.filter(d => d.document_type === 'report').length;
            document.getElementById('totalContracts').textContent = documents.filter(d => d.document_type === 'contract').length;
            
            // Show recent documents
            displayRecentDocuments(documents.slice(0, 6));
        }
        
        hideLoading();
    } catch (error) {
        console.error('Error loading dashboard:', error);
        hideLoading();
    }
}

function displayRecentDocuments(documents) {
    const container = document.getElementById('recentDocuments');
    if (!container) return;
    
    if (documents.length === 0) {
        container.innerHTML = '<p class="no-data">No documents yet. Upload your first document!</p>';
        return;
    }
    
    container.innerHTML = documents.map(doc => `
        <div class="document-card">
            <div class="doc-icon">
                <i class="fas fa-file-${doc.document_type === 'invoice' ? 'invoice' : doc.document_type === 'report' ? 'chart-line' : 'signature'}"></i>
            </div>
            <div class="doc-info">
                <h4>${escapeHtml(doc.title)}</h4>
                <p>${escapeHtml(doc.company_name)}</p>
                <small>${new Date(doc.created_at).toLocaleDateString()}</small>
            </div>
            <div class="doc-actions">
                <span class="doc-type ${doc.document_type}">${doc.document_type}</span>
            </div>
        </div>
    `).join('');
}

function setupModals() {
    // Login modal
    const loginModal = document.getElementById('loginModal');
    const registerModal = document.getElementById('registerModal');
    
    // Close buttons
    document.querySelectorAll('.close').forEach(btn => {
        btn.addEventListener('click', () => {
            loginModal.style.display = 'none';
            registerModal.style.display = 'none';
        });
    });
    
    // Show register link
    const showRegister = document.getElementById('showRegister');
    if (showRegister) {
        showRegister.addEventListener('click', (e) => {
            e.preventDefault();
            loginModal.style.display = 'none';
            registerModal.style.display = 'flex';
        });
    }
    
    // Login form
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const username = document.getElementById('loginUsername').value;
            const password = document.getElementById('loginPassword').value;
            
            showLoading();
            const result = await api.login(username, password);
            hideLoading();
            
            if (result.success) {
                localStorage.setItem('userName', username);
                showMessage('Login successful!', 'success');
                loginModal.style.display = 'none';
                window.location.reload();
            } else {
                showMessage('Login failed! Check your credentials', 'error');
            }
        });
    }
    
    // Register form
    const registerForm = document.getElementById('registerForm');
    if (registerForm) {
        registerForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const username = document.getElementById('regUsername').value;
            const email = document.getElementById('regEmail').value;
            const password = document.getElementById('regPassword').value;
            const confirm = document.getElementById('regConfirmPassword').value;
            
            if (password !== confirm) {
                showMessage('Passwords do not match!', 'error');
                return;
            }
            
            showLoading();
            const result = await api.register(username, email, password);
            hideLoading();
            
            if (result.success) {
                showMessage('Registration successful! Please login', 'success');
                registerModal.style.display = 'none';
                loginModal.style.display = 'flex';
            } else {
                showMessage('Registration failed!', 'error');
            }
        });
    }
}

function showLoginModal() {
    const modal = document.getElementById('loginModal');
    if (modal) {
        modal.style.display = 'flex';
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Add toast styles
const style = document.createElement('style');
style.textContent = `
    .toast-message {
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 12px 20px;
        border-radius: 8px;
        color: white;
        font-weight: 500;
        z-index: 10000;
        animation: slideInRight 0.3s;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    
    .toast-message.success {
        background: var(--secondary);
    }
    
    .toast-message.error {
        background: var(--danger);
    }
    
    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    .document-card {
        background: var(--white);
        border-radius: 12px;
        padding: 16px;
        display: flex;
        align-items: center;
        gap: 15px;
        transition: all 0.3s;
        box-shadow: var(--shadow);
    }
    
    .doc-icon i {
        font-size: 32px;
        color: var(--primary);
    }
    
    .doc-info {
        flex: 1;
    }
    
    .doc-info h4 {
        margin-bottom: 5px;
    }
    
    .doc-type {
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
    }
    
    .doc-type.invoice { background: #d4edda; color: #155724; }
    .doc-type.report { background: #d1ecf1; color: #0c5460; }
    .doc-type.contract { background: #fff3cd; color: #856404; }
    
    .no-data {
        text-align: center;
        padding: 40px;
        color: var(--gray);
    }
`;
document.head.appendChild(style);