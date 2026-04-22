// Search page specific logic
document.addEventListener('DOMContentLoaded', () => {
    if (!authToken) {
        window.location.href = 'index.html';
        return;
    }
    
    const searchBtn = document.getElementById('searchBtn');
    const searchInput = document.getElementById('searchQuery');
    
    if (searchBtn) {
        searchBtn.addEventListener('click', performSearch);
    }
    
    if (searchInput) {
        searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') performSearch();
        });
    }
});

async function performSearch() {
    const query = document.getElementById('searchQuery').value.trim();
    const semanticMode = document.getElementById('semanticMode')?.checked || true;
    
    if (!query) {
        showMessage('Please enter a search query', 'error');
        return;
    }
    
    showLoading();
    
    try {
        let results;
        
        if (semanticMode) {
            // AI Semantic Search
            const response = await api.semanticSearch(query, 10);
            results = response.success ? response.data.results : [];
        } else {
            // Metadata search
            const response = await api.metadataSearch({ title: query });
            results = response.success ? response.data : [];
        }
        
        displaySearchResults(results, query);
        
    } catch (error) {
        console.error('Search error:', error);
        showMessage('Search failed. Please try again.', 'error');
    }
    
    hideLoading();
}

function displaySearchResults(results, query) {
    const container = document.getElementById('searchResults');
    
    if (!results || results.length === 0) {
        container.innerHTML = `
            <div class="no-results">
                <i class="fas fa-search"></i>
                <h3>No results found</h3>
                <p>Try different keywords or check your document content</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = `
        <div class="results-header">
            <h3>Found ${results.length} results for "${escapeHtml(query)}"</h3>
        </div>
        <div class="results-list">
            ${results.map(result => `
                <div class="result-card">
                    <div class="result-title">
                        <i class="fas fa-file-alt"></i>
                        ${escapeHtml(result.metadata?.title || result.document_id || 'Document')}
                        ${result.score ? `<span class="result-score">${Math.round(result.score * 100)}% match</span>` : ''}
                    </div>
                    <div class="result-meta">
                        ${result.metadata?.company_name ? `<span><i class="fas fa-building"></i> ${escapeHtml(result.metadata.company_name)}</span>` : ''}
                        ${result.metadata?.document_type ? `<span><i class="fas fa-tag"></i> ${escapeHtml(result.metadata.document_type)}</span>` : ''}
                    </div>
                    <div class="result-excerpt">
                        ${escapeHtml(result.text || result.content_text || 'No content available').substring(0, 300)}...
                    </div>
                </div>
            `).join('')}
        </div>
    `;
}

function setQuery(query) {
    document.getElementById('searchQuery').value = query;
    performSearch();
}