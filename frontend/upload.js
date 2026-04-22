// Upload page specific logic
document.addEventListener('DOMContentLoaded', () => {
    if (!authToken) {
        window.location.href = 'index.html';
        return;
    }
    
    setupDragAndDrop();
    setupFileUpload();
});

function setupDragAndDrop() {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const browseBtn = document.getElementById('browseBtn');
    
    if (!dropZone) return;
    
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drag-over');
    });
    
    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('drag-over');
    });
    
    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-over');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFile(files[0]);
        }
    });
    
    if (browseBtn) {
        browseBtn.addEventListener('click', () => {
            fileInput.click();
        });
    }
    
    if (fileInput) {
        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFile(e.target.files[0]);
            }
        });
    }
}

function handleFile(file) {
    const dropZone = document.getElementById('dropZone');
    dropZone.innerHTML = `
        <i class="fas fa-file-alt"></i>
        <p>Selected: ${file.name}</p>
        <small>${(file.size / 1024).toFixed(2)} KB</small>
    `;
}

async function setupFileUpload() {
    const uploadBtn = document.getElementById('uploadBtn');
    
    if (uploadBtn) {
        uploadBtn.addEventListener('click', async () => {
            const title = document.getElementById('docTitle').value;
            const company = document.getElementById('companyName').value;
            const type = document.getElementById('docType').value;
            const content = document.getElementById('docContent').value;
            const file = document.getElementById('fileInput').files[0];
            
            if (!title || !company) {
                showMessage('Please fill in title and company name', 'error');
                return;
            }
            
            const formData = new FormData();
            formData.append('title', title);
            formData.append('company_name', company);
            formData.append('document_type', type);
            if (content) formData.append('content', content);
            if (file) formData.append('file', file);
            
            showLoading();
            showUploadProgress();
            
            const result = await api.uploadDocument(formData);
            
            hideLoading();
            hideUploadProgress();
            
            if (result.success) {
                showMessage('Document uploaded successfully!', 'success');
                setTimeout(() => {
                    window.location.href = 'documents.html';
                }, 1500);
            } else {
                showMessage('Upload failed: ' + (result.data?.detail || 'Unknown error'), 'error');
            }
        });
    }
}

function showUploadProgress() {
    const progressDiv = document.getElementById('uploadProgress');
    if (progressDiv) {
        progressDiv.style.display = 'block';
        const fill = document.querySelector('.progress-fill');
        let width = 0;
        const interval = setInterval(() => {
            if (width >= 90) {
                clearInterval(interval);
            } else {
                width += 10;
                fill.style.width = width + '%';
                document.getElementById('progressText').textContent = `Uploading... ${width}%`;
            }
        }, 200);
    }
}

function hideUploadProgress() {
    const progressDiv = document.getElementById('uploadProgress');
    if (progressDiv) {
        setTimeout(() => {
            progressDiv.style.display = 'none';
            const fill = document.querySelector('.progress-fill');
            if (fill) fill.style.width = '0%';
        }, 500);
    }
}