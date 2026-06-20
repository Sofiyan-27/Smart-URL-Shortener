// Application State
let state = {
    token: localStorage.getItem('jwt_token') || '',
    email: localStorage.getItem('user_email') || '',
    currentPage: 1,
    pageSize: 10,
    searchQuery: '',
    startDate: '',
    endDate: '',
    sortBy: 'created_at',
    sortOrder: 'desc',
    authTab: 'login',
    searchTimeout: null
};

// Initialize Application on Page Load
document.addEventListener('DOMContentLoaded', () => {
    initApp();
});

function initApp() {
    if (state.token) {
        showDashboard();
    } else {
        showAuth();
    }
}

// VIEW SWITCHERS
function showAuth() {
    document.getElementById('auth-section').classList.remove('hidden');
    document.getElementById('dashboard-section').classList.add('hidden');
    switchAuthTab('login');
}

function showDashboard() {
    document.getElementById('auth-section').classList.add('hidden');
    document.getElementById('dashboard-section').classList.remove('hidden');
    document.getElementById('user-email-display').innerHTML = `<i class="fa-regular fa-user"></i> ${state.email}`;
    
    // Reset filters
    document.getElementById('search-input').value = '';
    document.getElementById('start-date-input').value = '';
    document.getElementById('end-date-input').value = '';
    document.getElementById('sort-by-select').value = 'created_at';
    
    state.currentPage = 1;
    state.searchQuery = '';
    state.startDate = '';
    state.endDate = '';
    state.sortBy = 'created_at';
    state.sortOrder = 'desc';
    
    updateSortIcon();
    loadURLs();
}

function switchAuthTab(tab) {
    state.authTab = tab;
    const tabLogin = document.getElementById('tab-login');
    const tabRegister = document.getElementById('tab-register');
    const submitBtnSpan = document.getElementById('auth-submit-btn').querySelector('span');
    const submitBtnIcon = document.getElementById('auth-submit-btn').querySelector('i');
    const subtitle = document.getElementById('auth-subtitle');

    if (tab === 'login') {
        tabLogin.classList.add('active');
        tabRegister.classList.remove('active');
        submitBtnSpan.textContent = 'Sign In';
        submitBtnIcon.className = 'fa-solid fa-arrow-right-to-bracket';
        subtitle.textContent = 'Welcome back! Please enter your credentials.';
    } else {
        tabLogin.classList.remove('active');
        tabRegister.classList.add('active');
        submitBtnSpan.textContent = 'Create Account';
        submitBtnIcon.className = 'fa-solid fa-user-plus';
        subtitle.textContent = 'Create a free account to start shortening links.';
    }
}

// TOAST NOTIFICATIONS
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    
    let iconClass = 'fa-solid fa-circle-info';
    if (type === 'success') iconClass = 'fa-solid fa-circle-check';
    if (type === 'error') iconClass = 'fa-solid fa-circle-exclamation';
    
    toast.innerHTML = `
        <i class="${iconClass} toast-icon"></i>
        <div class="toast-content">${message}</div>
    `;
    
    container.appendChild(toast);
    
    // Remove toast after 4 seconds
    setTimeout(() => {
        toast.classList.add('fade-out');
        setTimeout(() => {
            toast.remove();
        }, 300);
    }, 4000);
}

// AUTH SUBMIT HANDLER
async function handleAuthSubmit(event) {
    event.preventDefault();
    const email = document.getElementById('auth-email').value;
    const password = document.getElementById('auth-password').value;
    
    const submitBtn = document.getElementById('auth-submit-btn');
    submitBtn.disabled = true;
    
    try {
        if (state.authTab === 'login') {
            // OAuth2PasswordRequestForm expects form urlencoded data
            const formData = new URLSearchParams();
            formData.append('username', email);
            formData.append('password', password);
            
            const response = await fetch('/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                body: formData
            });
            
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.detail || 'Login failed');
            }
            
            // Set state and token
            state.token = data.access_token;
            state.email = email;
            localStorage.setItem('jwt_token', data.access_token);
            localStorage.setItem('user_email', email);
            
            showToast('Successfully signed in!', 'success');
            showDashboard();
        } else {
            // Registration expects JSON
            const response = await fetch('/api/auth/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password })
            });
            
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.detail || 'Registration failed');
            }
            
            showToast('Account created! Logging you in...', 'success');
            
            // Auto login after registration
            state.authTab = 'login';
            document.getElementById('auth-password').value = password; // Preserve pass
            handleAuthSubmit(event); // Re-run login flow
        }
    } catch (error) {
        showToast(error.message, 'error');
    } finally {
        submitBtn.disabled = false;
    }
}

function logout() {
    state.token = '';
    state.email = '';
    localStorage.removeItem('jwt_token');
    localStorage.removeItem('user_email');
    showToast('Successfully logged out.');
    showAuth();
}

// FETCH USER URLS
async function loadURLs() {
    if (!state.token) return;
    
    // Show spinner
    document.getElementById('table-loading').classList.remove('hidden');
    
    // Build query params
    let url = `/api/urls/?page=${state.currentPage}&page_size=${state.pageSize}&sort_by=${state.sortBy}&sort_order=${state.sortOrder}`;
    
    if (state.searchQuery) {
        url += `&search=${encodeURIComponent(state.searchQuery)}`;
    }
    
    const startDateVal = document.getElementById('start-date-input').value;
    if (startDateVal) {
        // ISO format starting at beginning of day
        const startISO = new Date(startDateVal).toISOString();
        url += `&start_date=${encodeURIComponent(startISO)}`;
    }
    
    const endDateVal = document.getElementById('end-date-input').value;
    if (endDateVal) {
        // ISO format ending at late night of day
        const endDateObj = new Date(endDateVal);
        endDateObj.setHours(23, 59, 59, 999);
        url += `&end_date=${encodeURIComponent(endDateObj.toISOString())}`;
    }
    
    try {
        const response = await fetch(url, {
            headers: { 'Authorization': `Bearer ${state.token}` }
        });
        
        if (response.status === 401) {
            logout();
            return;
        }
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.detail || 'Failed to fetch links');
        }
        
        renderURLTable(data.urls);
        renderPagination(data.page, data.pages);
        updateDashboardStats(data.urls, data.total);
        
    } catch (error) {
        showToast(error.message, 'error');
    } finally {
        document.getElementById('table-loading').classList.add('hidden');
    }
}

// RENDER TABLE ROWS
function renderURLTable(urls) {
    const tableBody = document.getElementById('url-table-body');
    const emptyState = document.getElementById('empty-state');
    
    tableBody.innerHTML = '';
    
    if (urls.length === 0) {
        emptyState.classList.remove('hidden');
        document.getElementById('pagination-controls').classList.add('hidden');
        return;
    }
    
    emptyState.classList.add('hidden');
    document.getElementById('pagination-controls').classList.remove('hidden');
    
    urls.forEach(url => {
        const tr = document.createElement('tr');
        
        // Expiration check
        let isExpired = false;
        let expiryText = 'Never';
        if (url.expires_at) {
            const expiryDate = new Date(url.expires_at);
            isExpired = expiryDate < new Date();
            expiryText = expiryDate.toLocaleString();
        }
        
        const statusBadge = isExpired 
            ? '<span class="status-badge status-expired"><i class="fa-solid fa-circle-xmark"></i> Expired</span>'
            : '<span class="status-badge status-active"><i class="fa-solid fa-circle-check"></i> Active</span>';
            
        const aliasSpan = url.alias
            ? `<span class="table-alias">${escapeHTML(url.alias)}</span>`
            : '<span class="table-no-alias">None</span>';
            
        const formattedCreated = new Date(url.created_at).toLocaleDateString();
        
        tr.innerHTML = `
            <td>
                <a href="${url.original_url}" target="_blank" class="url-original-link text-break" title="${escapeHTML(url.original_url)}">
                    ${escapeHTML(url.original_url)}
                </a>
            </td>
            <td>
                <a href="${url.short_url}" target="_blank" class="url-short-link">
                    ${url.short_url}
                    <i class="fa-solid fa-up-right-from-square" style="font-size: 10px;"></i>
                </a>
            </td>
            <td>${aliasSpan}</td>
            <td>${formattedCreated}</td>
            <td>
                <div style="display: flex; flex-direction: column; gap: 4px;">
                    ${statusBadge}
                    <span style="font-size: 11px; color: var(--text-secondary);">${expiryText}</span>
                </div>
            </td>
            <td>
                <strong style="color: var(--primary-pink); font-size: 15px;">${url.clicks}</strong>
            </td>
            <td class="text-right">
                <div class="actions-cell">
                    <button class="btn btn-icon" onclick="copyToClipboard('${url.short_url}')" title="Copy shortened URL">
                        <i class="fa-regular fa-copy"></i>
                    </button>
                    <button class="btn btn-icon" onclick="openAnalytics('${url.short_code}')" title="View click analytics">
                        <i class="fa-solid fa-chart-simple"></i>
                    </button>
                    <button class="btn btn-icon" onclick="openEditModal('${url.short_code}', '${encodeURIComponent(url.original_url)}', '${url.expires_at || ''}')" title="Edit link settings">
                        <i class="fa-solid fa-pen"></i>
                    </button>
                    <button class="btn btn-icon btn-danger" onclick="deleteLink('${url.short_code}')" title="Delete short link">
                        <i class="fa-regular fa-trash-can"></i>
                    </button>
                </div>
            </td>
        `;
        
        tableBody.appendChild(tr);
    });
}

// RENDER PAGINATION CONTROLS
function renderPagination(currentPage, totalPages) {
    const btnPrev = document.getElementById('btn-prev-page');
    const btnNext = document.getElementById('btn-next-page');
    const infoText = document.getElementById('page-info-display');
    
    state.currentPage = currentPage;
    infoText.textContent = `Page ${currentPage} of ${totalPages || 1}`;
    
    btnPrev.disabled = currentPage <= 1;
    btnNext.disabled = currentPage >= totalPages;
}

function changePage(direction) {
    state.currentPage += direction;
    loadURLs();
}

// UPDATE DASHBOARD STATS
function updateDashboardStats(urls, totalItems) {
    // Total links is totalItems count from server
    document.getElementById('stat-total-links').textContent = totalItems;
    
    // Sum click rates
    let clickSum = 0;
    urls.forEach(u => clickSum += u.clicks);
    document.getElementById('stat-total-clicks').textContent = clickSum;
    
    // Average clicks index
    const average = totalItems > 0 ? (clickSum / totalItems).toFixed(1) : '0.0';
    document.getElementById('stat-avg-clicks').textContent = average;
}

// FILTER & SORT CONTROLS
function handleSearchInput() {
    clearTimeout(state.searchTimeout);
    state.searchTimeout = setTimeout(() => {
        state.searchQuery = document.getElementById('search-input').value.trim();
        state.currentPage = 1;
        loadURLs();
    }, 300);
}

function toggleSortOrder() {
    state.sortOrder = state.sortOrder === 'desc' ? 'asc' : 'desc';
    updateSortIcon();
    state.currentPage = 1;
    loadURLs();
}

function updateSortIcon() {
    const icon = document.getElementById('sort-order-icon');
    if (state.sortOrder === 'desc') {
        icon.className = 'fa-solid fa-sort-amount-down';
    } else {
        icon.className = 'fa-solid fa-sort-amount-up-alt';
    }
}

// CLIPBOARD ACTION
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showToast('Short URL copied to clipboard!', 'success');
    }).catch(err => {
        showToast('Failed to copy to clipboard', 'error');
    });
}

// MODAL CONTROLS
function openModal(id) {
    document.getElementById(id).classList.remove('hidden');
}

function closeModal(id) {
    document.getElementById(id).classList.add('hidden');
}

function openCreateModal() {
    document.getElementById('create-url-form').reset();
    openModal('create-modal');
}

// CREATE SHORT URL ACTION
async function handleCreateURL(event) {
    event.preventDefault();
    const original_url = document.getElementById('create-original-url').value;
    const alias = document.getElementById('create-alias').value.trim() || null;
    const expiryInput = document.getElementById('create-expiry').value;
    
    // Convert local time input to UTC ISO String
    const expires_at = expiryInput ? new Date(expiryInput).toISOString() : null;
    
    try {
        const response = await fetch('/api/urls/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${state.token}`
            },
            body: JSON.stringify({ original_url, alias, expires_at })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.detail || 'Could not create short URL');
        }
        
        closeModal('create-modal');
        showToast('URL shortened successfully!', 'success');
        
        // Reload list
        state.currentPage = 1;
        loadURLs();
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// EDIT SHORT URL ACTION
function openEditModal(shortCode, originalUrlEncoded, expiresAt) {
    document.getElementById('edit-short-code').value = shortCode;
    document.getElementById('edit-identifier-display').textContent = `/${shortCode}`;
    document.getElementById('edit-original-url').value = decodeURIComponent(originalUrlEncoded);
    
    // Format expiration date for input datetime-local
    const expiryInput = document.getElementById('edit-expiry');
    if (expiresAt) {
        // Format ISO String to datetime-local required format: YYYY-MM-DDTHH:MM
        const date = new Date(expiresAt);
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const day = String(date.getDate()).padStart(2, '0');
        const hours = String(date.getHours()).padStart(2, '0');
        const minutes = String(date.getMinutes()).padStart(2, '0');
        expiryInput.value = `${year}-${month}-${day}T${hours}:${minutes}`;
    } else {
        expiryInput.value = '';
    }
    
    openModal('edit-modal');
}

async function handleEditURL(event) {
    event.preventDefault();
    const shortCode = document.getElementById('edit-short-code').value;
    const original_url = document.getElementById('edit-original-url').value;
    const expiryInput = document.getElementById('edit-expiry').value;
    const expires_at = expiryInput ? new Date(expiryInput).toISOString() : null;
    
    try {
        const response = await fetch(`/api/urls/${shortCode}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${state.token}`
            },
            body: JSON.stringify({ original_url, expires_at })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.detail || 'Could not update short URL');
        }
        
        closeModal('edit-modal');
        showToast('Link configuration updated.', 'success');
        loadURLs();
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// DELETE LINK ACTION
async function deleteLink(shortCode) {
    if (!confirm('Are you sure you want to delete this shortened URL? This action cannot be undone.')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/urls/${shortCode}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${state.token}` }
        });
        
        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || 'Could not delete URL');
        }
        
        showToast('Link deleted successfully.');
        loadURLs();
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// ANALYTICS VIEW ACTION
async function openAnalytics(shortCode) {
    try {
        const response = await fetch(`/api/urls/${shortCode}/analytics`, {
            headers: { 'Authorization': `Bearer ${state.token}` }
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.detail || 'Could not fetch analytics details');
        }
        
        document.getElementById('analytics-destination').textContent = data.original_url;
        document.getElementById('analytics-clicks').textContent = data.clicks;
        
        // Expiration status
        let isExpired = false;
        let expiryText = 'Never';
        if (data.expires_at) {
            const expiryDate = new Date(data.expires_at);
            isExpired = expiryDate < new Date();
            expiryText = expiryDate.toLocaleString();
        }
        
        const statusBadge = document.getElementById('analytics-status-badge');
        if (isExpired) {
            statusBadge.className = 'status-badge status-expired';
            statusBadge.innerHTML = '<i class="fa-solid fa-circle-xmark"></i> Expired';
        } else {
            statusBadge.className = 'status-badge status-active';
            statusBadge.innerHTML = '<i class="fa-solid fa-circle-check"></i> Active';
        }
        
        document.getElementById('analytics-created').textContent = new Date(data.created_at).toLocaleString();
        document.getElementById('analytics-expires').textContent = expiryText;
        
        // Calculate velocity (clicks per day since creation)
        const createdTime = new Date(data.created_at).getTime();
        const nowTime = new Date().getTime();
        const diffDays = Math.max((nowTime - createdTime) / (1000 * 60 * 60 * 24), 0.05); // min 0.05 days to avoid div by zero
        const clicksPerDay = (data.clicks / diffDays).toFixed(1);
        
        document.getElementById('analytics-velocity').textContent = clicksPerDay;
        
        openModal('analytics-modal');
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// ESCAPE HTML HELPER
function escapeHTML(str) {
    return str.replace(/[&<>'"]/g, 
        tag => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            "'": '&#39;',
            '"': '&quot;'
        }[tag] || tag)
    );
}
