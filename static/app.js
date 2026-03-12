// Global state
let currentFeeds = [];
let currentCows = [];
let optimizationResults = null;
let feedCounter = 0;
let cowCounter = 0;

// DOM Elements
const useSampleBtn = document.getElementById('use-sample-btn');
const saveDataBtn = document.getElementById('save-data-btn');
const loadDataBtn = document.getElementById('load-data-btn');
const clearDataBtn = document.getElementById('clear-data-btn');
const optimizeBtn = document.getElementById('optimize-btn');
const addFeedBtn = document.getElementById('add-feed-btn');
const addCowBtn = document.getElementById('add-cow-btn');
const feedsContainer = document.getElementById('feeds-form-container');
const cowsContainer = document.getElementById('cows-form-container');
const resultsSection = document.getElementById('results-section');
const statusMessage = document.getElementById('status-message');
const resultsContent = document.getElementById('results-content');

// Tarayıcı sekmesi kapatılırken localStorage'dan verileri sil
window.addEventListener('beforeunload', function() {
    localStorage.removeItem('feedOptimizationData');
});

// Tab functionality
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        const tabName = btn.dataset.tab;
        
        // Update tab buttons
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        
        // Update tab panes
        document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
        document.getElementById(`${tabName}-tab`).classList.add('active');
    });
});

// Initialize with empty forms
initializeForms();

// Use sample data
useSampleBtn.addEventListener('click', () => {
    const sampleFeeds = [
        { Feed: 'Yonca', Cost: 2.5, Protein: 18.0, Energy: 2.5, Calcium: 1.5, Category: 'Roughage' },
        { Feed: 'Mısır', Cost: 1.8, Protein: 8.5, Energy: 3.2, Calcium: 0.3, Category: 'Concentrate' },
        { Feed: 'Arpa', Cost: 1.6, Protein: 11.0, Energy: 2.8, Calcium: 0.5, Category: 'Concentrate' },
        { Feed: 'Soya Küspesi', Cost: 3.2, Protein: 44.0, Energy: 2.2, Calcium: 0.3, Category: 'Concentrate' },
        { Feed: 'Buğday Samanı', Cost: 0.8, Protein: 4.0, Energy: 1.5, Calcium: 0.2, Category: 'Roughage' },
        { Feed: 'Ayçiçeği Küspesi', Cost: 2.8, Protein: 35.0, Energy: 2.4, Calcium: 0.4, Category: 'Concentrate' }
    ];
    
    const sampleCows = [
        { Type: 'Süt', ProteinNeed: 16.0, EnergyNeed: 2.8, CalciumNeed: 0.8, TotalFeedKG: 20.0, Count: 50 },
        { Type: 'Gebe', ProteinNeed: 12.0, EnergyNeed: 2.5, CalciumNeed: 0.6, TotalFeedKG: 18.0, Count: 30 },
        { Type: 'Besi', ProteinNeed: 14.0, EnergyNeed: 3.0, CalciumNeed: 0.5, TotalFeedKG: 22.0, Count: 40 }
    ];
    
    clearAllForms();
    // Eski optimizasyon sonuçlarını ve ekranını sıfırla
    optimizationResults = null;
    if (typeof resultsSection !== 'undefined' && resultsSection) resultsSection.style.display = 'none';
    if (typeof resultsContent !== 'undefined' && resultsContent) resultsContent.style.display = 'none';
    sampleFeeds.forEach(feed => addFeedForm(feed));
    sampleCows.forEach(cow => addCowForm(cow));
    updateOptimizeButton();
    showSuccess('Örnek veriler yüklendi!');
});

// Save data to localStorage
saveDataBtn.addEventListener('click', () => {
    const feeds = collectFeedsData();
    const cows = collectCowsData();
    
    if (feeds.length === 0 || cows.length === 0) {
        showError('Lütfen en az bir yem türü ve bir inek tipi ekleyin');
        return;
    }
    
    const data = {
        feeds: feeds,
        cows: cows,
        timestamp: new Date().toISOString()
    };
    
    localStorage.setItem('feedOptimizationData', JSON.stringify(data));
    showSuccess('Veriler başarıyla kaydedildi!');
});

// Load data from localStorage
loadDataBtn.addEventListener('click', () => {
    const savedData = localStorage.getItem('feedOptimizationData');
    
    if (!savedData) {
        showError('Kaydedilmiş veri bulunamadı');
        return;
    }
    
    try {
        const data = JSON.parse(savedData);
        clearAllForms();
        
        if (data.feeds && data.feeds.length > 0) {
            data.feeds.forEach(feed => addFeedForm(feed));
        }
        
        if (data.cows && data.cows.length > 0) {
            data.cows.forEach(cow => addCowForm(cow));
        }
        
        updateOptimizeButton();
        showSuccess('Veriler başarıyla yüklendi!');
    } catch (error) {
        showError('Veri yüklenirken hata: ' + error.message);
    }
});

// Clear all forms
clearDataBtn.addEventListener('click', () => {
    if (confirm('Tüm verileri temizlemek istediğinizden emin misiniz?')) {
        clearAllForms();
        updateOptimizeButton();
        showSuccess('Tüm veriler temizlendi');
    }
});

// Add feed form
addFeedBtn.addEventListener('click', () => {
    addFeedForm();
    updateOptimizeButton();
});

// Add cow form
addCowBtn.addEventListener('click', () => {
    addCowForm();
    updateOptimizeButton();
});

// Initialize forms
function initializeForms() {
    // Load from localStorage if available
    const savedData = localStorage.getItem('feedOptimizationData');
    if (savedData) {
        try {
            const data = JSON.parse(savedData);
            if (data.feeds && data.feeds.length > 0) {
                data.feeds.forEach(feed => addFeedForm(feed));
            }
            if (data.cows && data.cows.length > 0) {
                data.cows.forEach(cow => addCowForm(cow));
            }
        } catch (e) {
            console.error('Error loading saved data:', e);
        }
    }
    
    // If no saved data, add one empty form for each
    if (currentFeeds.length === 0) {
        addFeedForm();
    }
    if (currentCows.length === 0) {
        addCowForm();
    }
    
    updateOptimizeButton();
}

// Add feed form
function addFeedForm(data = null) {
    const id = feedCounter++;
    const feedData = data || { Feed: '', Cost: '', Protein: '', Energy: '', Calcium: '', Category: '' };
    
    const formRow = document.createElement('div');
    formRow.className = 'form-row';
    formRow.id = `feed-row-${id}`;
    
    formRow.innerHTML = `
        <div class="form-row-header">
            <span class="form-row-title">Yem ${id + 1}</span>
            <button type="button" class="remove-btn" onclick="removeFeedForm(${id})">
                <i class="fas fa-times"></i> Kaldır
            </button>
        </div>
        <div class="form-grid">
            <div class="form-group">
                <label for="feed-name-${id}">Yem Adı *</label>
                <input type="text" id="feed-name-${id}" value="${feedData.Feed}" 
                       placeholder="Örn: Yonca" required>
            </div>
            <div class="form-group">
                <label for="feed-cost-${id}">Maliyet (TL/kg) *</label>
                <input type="number" id="feed-cost-${id}" value="${feedData.Cost}" 
                       step="0.01" min="0.01" placeholder="2.5" required>
            </div>
            <div class="form-group">
                <label for="feed-protein-${id}">Protein (%) *</label>
                <input type="number" id="feed-protein-${id}" value="${feedData.Protein}" 
                       step="0.1" min="0.01" placeholder="18.0" required>
            </div>
            <div class="form-group">
                <label for="feed-energy-${id}">Enerji (Mcal/kg) *</label>
                <input type="number" id="feed-energy-${id}" value="${feedData.Energy}" 
                       step="0.1" min="0.01" placeholder="2.5" required>
            </div>
            <div class="form-group">
                <label for="feed-calcium-${id}">Kalsiyum (%) *</label>
                <input type="number" id="feed-calcium-${id}" value="${feedData.Calcium}" 
                       step="0.1" min="0.01" placeholder="1.5" required>
            </div>
            <div class="form-group">
                <label for="feed-category-${id}">Kategori *</label>
                <select id="feed-category-${id}" required>
                    <option value="">Seçiniz</option>
                    <option value="Roughage" ${feedData.Category === 'Roughage' ? 'selected' : ''}>Kaba Yem</option>
                    <option value="Concentrate" ${feedData.Category === 'Concentrate' ? 'selected' : ''}>Konsantre Yem</option>
                </select>
            </div>
        </div>
    `;
    
    feedsContainer.appendChild(formRow);
    
    // Add event listeners for real-time validation
    formRow.querySelectorAll('input, select').forEach(input => {
        input.addEventListener('input', updateOptimizeButton);
        input.addEventListener('change', updateOptimizeButton);
    });
}

// Remove feed form
window.removeFeedForm = function(id) {
    const formRow = document.getElementById(`feed-row-${id}`);
    if (formRow) {
        formRow.remove();
        updateOptimizeButton();
    }
};

// Add cow form
function addCowForm(data = null) {
    const id = cowCounter++;
    const cowData = data || { Type: '', ProteinNeed: '', EnergyNeed: '', CalciumNeed: '', TotalFeedKG: '', Count: '' };
    
    const formRow = document.createElement('div');
    formRow.className = 'form-row';
    formRow.id = `cow-row-${id}`;
    
    formRow.innerHTML = `
        <div class="form-row-header">
            <span class="form-row-title">İnek Tipi ${id + 1}</span>
            <button type="button" class="remove-btn" onclick="removeCowForm(${id})">
                <i class="fas fa-times"></i> Kaldır
            </button>
        </div>
        <div class="form-grid">
            <div class="form-group">
                <label for="cow-type-${id}">İnek Tipi *</label>
                <input type="text" id="cow-type-${id}" value="${cowData.Type}" 
                       placeholder="Örn: Süt" required>
            </div>
            <div class="form-group">
                <label for="cow-protein-${id}">Protein Gereksinimi *</label>
                <input type="number" id="cow-protein-${id}" value="${cowData.ProteinNeed}" 
                       step="0.1" min="0.01" placeholder="16.0" required>
            </div>
            <div class="form-group">
                <label for="cow-energy-${id}">Enerji Gereksinimi *</label>
                <input type="number" id="cow-energy-${id}" value="${cowData.EnergyNeed}" 
                       step="0.1" min="0.01" placeholder="2.8" required>
            </div>
            <div class="form-group">
                <label for="cow-calcium-${id}">Kalsiyum Gereksinimi *</label>
                <input type="number" id="cow-calcium-${id}" value="${cowData.CalciumNeed}" 
                       step="0.1" min="0.01" placeholder="0.8" required>
            </div>
            <div class="form-group">
                <label for="cow-totalfeed-${id}">Toplam Yem (kg/gün/hayvan) *</label>
                <input type="number" id="cow-totalfeed-${id}" value="${cowData.TotalFeedKG}" 
                       step="0.1" min="0.01" placeholder="20.0" required>
            </div>
            <div class="form-group">
                <label for="cow-count-${id}">Hayvan Sayısı *</label>
                <input type="number" id="cow-count-${id}" value="${cowData.Count}" 
                       step="1" min="1" placeholder="50" required>
            </div>
        </div>
    `;
    
    cowsContainer.appendChild(formRow);
    
    // Add event listeners for real-time validation
    formRow.querySelectorAll('input').forEach(input => {
        input.addEventListener('input', updateOptimizeButton);
    });
}

// Remove cow form
window.removeCowForm = function(id) {
    const formRow = document.getElementById(`cow-row-${id}`);
    if (formRow) {
        formRow.remove();
        updateOptimizeButton();
    }
};

// Collect feeds data
function collectFeedsData() {
    const feeds = [];
    const feedRows = feedsContainer.querySelectorAll('.form-row');
    
    feedRows.forEach(row => {
        const id = row.id.replace('feed-row-', '');
        const nameEl = document.getElementById(`feed-name-${id}`);
        const costEl = document.getElementById(`feed-cost-${id}`);
        const proteinEl = document.getElementById(`feed-protein-${id}`);
        const energyEl = document.getElementById(`feed-energy-${id}`);
        const calciumEl = document.getElementById(`feed-calcium-${id}`);
        const categoryEl = document.getElementById(`feed-category-${id}`);
        
        // Check if elements exist
        if (!nameEl || !costEl || !proteinEl || !energyEl || !calciumEl || !categoryEl) {
            return; // Skip if form is incomplete
        }
        
        const feed = {
            Feed: nameEl.value.trim(),
            Cost: parseFloat(costEl.value),
            Protein: parseFloat(proteinEl.value),
            Energy: parseFloat(energyEl.value),
            Calcium: parseFloat(calciumEl.value),
            Category: categoryEl.value.trim()
        };
        
        // Validate - check for empty strings and invalid numbers
        if (feed.Feed && 
            !isNaN(feed.Cost) && costEl.value.trim() !== '' &&
            !isNaN(feed.Protein) && proteinEl.value.trim() !== '' &&
            !isNaN(feed.Energy) && energyEl.value.trim() !== '' &&
            !isNaN(feed.Calcium) && calciumEl.value.trim() !== '' &&
            feed.Category && (feed.Category === 'Roughage' || feed.Category === 'Concentrate') &&
            feed.Cost > 0 && feed.Protein > 0 && feed.Energy > 0 && feed.Calcium > 0) {
            feeds.push(feed);
        }
    });
    
    return feeds;
}

// Collect cows data
function collectCowsData() {
    const cows = [];
    const cowRows = cowsContainer.querySelectorAll('.form-row');
    
    cowRows.forEach(row => {
        const id = row.id.replace('cow-row-', '');
        const typeEl = document.getElementById(`cow-type-${id}`);
        const proteinEl = document.getElementById(`cow-protein-${id}`);
        const energyEl = document.getElementById(`cow-energy-${id}`);
        const calciumEl = document.getElementById(`cow-calcium-${id}`);
        const totalFeedEl = document.getElementById(`cow-totalfeed-${id}`);
        const countEl = document.getElementById(`cow-count-${id}`);
        
        // Check if elements exist
        if (!typeEl || !proteinEl || !energyEl || !calciumEl || !totalFeedEl || !countEl) {
            return; // Skip if form is incomplete
        }
        
        const cow = {
            Type: typeEl.value.trim(),
            ProteinNeed: parseFloat(proteinEl.value),
            EnergyNeed: parseFloat(energyEl.value),
            CalciumNeed: parseFloat(calciumEl.value),
            TotalFeedKG: parseFloat(totalFeedEl.value),
            Count: parseInt(countEl.value)
        };
        
        // Validate - check for empty strings and invalid numbers
        if (cow.Type &&
            !isNaN(cow.ProteinNeed) && proteinEl.value.trim() !== '' &&
            !isNaN(cow.EnergyNeed) && energyEl.value.trim() !== '' &&
            !isNaN(cow.CalciumNeed) && calciumEl.value.trim() !== '' &&
            !isNaN(cow.TotalFeedKG) && totalFeedEl.value.trim() !== '' &&
            !isNaN(cow.Count) && countEl.value.trim() !== '' &&
            cow.ProteinNeed > 0 && cow.EnergyNeed > 0 && cow.CalciumNeed > 0 &&
            cow.TotalFeedKG > 0 && cow.Count > 0) {
            cows.push(cow);
        }
    });
    
    return cows;
}

// Update optimize button state
function updateOptimizeButton() {
    const feeds = collectFeedsData();
    const cows = collectCowsData();
    
    if (feeds.length > 0 && cows.length > 0) {
        optimizeBtn.disabled = false;
        currentFeeds = feeds;
        currentCows = cows;
    } else {
        optimizeBtn.disabled = true;
    }
}

// Clear all forms
function clearAllForms() {
    feedsContainer.innerHTML = '';
    cowsContainer.innerHTML = '';
    feedCounter = 0;
    cowCounter = 0;
    currentFeeds = [];
    currentCows = [];
    // Eski optimizasyon sonuçlarını ve ekranını sıfırla
    optimizationResults = null;
    if (typeof resultsSection !== 'undefined' && resultsSection) resultsSection.style.display = 'none';
    if (typeof resultsContent !== 'undefined' && resultsContent) resultsContent.style.display = 'none';
}

// Run optimization
optimizeBtn.addEventListener('click', async () => {
    const feeds = collectFeedsData();
    const cows = collectCowsData();
    
    console.log('Gönderilen veriler:', { feeds, cows });
    
    if (feeds.length === 0 || cows.length === 0) {
        showError('Lütfen en az bir yem türü ve bir inek tipi ekleyin. Tüm alanların dolu olduğundan emin olun.');
        return;
    }
    
    // Additional validation: check if requirements are reasonable
    const feedRows = feedsContainer.querySelectorAll('.form-row').length;
    const cowRows = cowsContainer.querySelectorAll('.form-row').length;
    if (feeds.length < feedRows) {
        console.warn(`${feedRows - feeds.length} yem türü geçersiz veya eksik`);
    }
    if (cows.length < cowRows) {
        console.warn(`${cowRows - cows.length} inek tipi geçersiz veya eksik`);
    }
    
    try {
        showLoading('Optimizasyon çalıştırılıyor...');
        optimizeBtn.disabled = true;
        
        const requestBody = {
            feeds: feeds,
            cows: cows
        };
        
        console.log('API isteği gönderiliyor:', requestBody);
        
        const response = await fetch('/api/optimize', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestBody)
        });
        
        console.log('API yanıtı:', response.status, response.statusText);
        
        let data;
        try {
            data = await response.json();
            console.log('API yanıt verisi:', data);
        } catch (e) {
            const text = await response.text();
            console.error('JSON parse hatası:', text);
            throw new Error(`Sunucu yanıtı parse edilemedi: ${text.substring(0, 200)}`);
        }
        
        if (!response.ok) {
            throw new Error(data.error || data.message || `HTTP ${response.status}: ${response.statusText}`);
        }
        
        if (data.success) {
            optimizationResults = data.results;
            displayResults(data);
            showSuccess(data.message);
        } else {
            showError(data.message || data.error || 'Optimizasyon başarısız');
            if (data.status === 'Infeasible') {
                showInfeasibleWarning();
            }
        }
    } catch (error) {
        console.error('Optimizasyon hatası:', error);
        showError('Optimizasyon hatası: ' + error.message);
    } finally {
        optimizeBtn.disabled = false;
    }
});

// Display results
function displayResults(data) {
    if (!data.results) return;
    
    const results = data.results;
    
    // Calculate metrics
    const totalCost = results.total_daily_cost;
    const totalAnimals = currentCows.reduce((sum, cow) => sum + cow.Count, 0);
    const avgCost = totalCost / totalAnimals;
    
    // Update metrics
    document.getElementById('total-cost').textContent = totalCost.toFixed(2) + ' TL';
    document.getElementById('total-animals').textContent = totalAnimals;
    document.getElementById('avg-cost').textContent = avgCost.toFixed(2) + ' TL';
    
    // Display feed amounts table
    displayFeedAmountsTable(results.feed_amounts);
    
    // Display summary table
    displaySummaryTable(results.summary);
    
    // Display charts
    displayCharts(results);
    
    // Show results section
    resultsSection.style.display = 'block';
    resultsContent.style.display = 'block';
    
    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth' });
}

function displayFeedAmountsTable(feedAmounts) {
    const table = document.getElementById('feed-amounts-table');
    const cowTypes = Object.keys(feedAmounts);
    const feeds = Object.keys(feedAmounts[cowTypes[0]] || {});
    
    let html = '<thead><tr><th>İnek Tipi</th>';
    feeds.forEach(feed => {
        html += `<th>${feed}</th>`;
    });
    html += '</tr></thead><tbody>';
    
    cowTypes.forEach(cowType => {
        html += `<tr><td><strong>${cowType}</strong></td>`;
        feeds.forEach(feed => {
            const amount = feedAmounts[cowType][feed] || 0;
            html += `<td>${amount.toFixed(4)}</td>`;
        });
        html += '</tr>';
    });
    html += '</tbody>';
    
    table.innerHTML = html;
}

function displaySummaryTable(summary) {
    const table = document.getElementById('summary-table');
    
    if (!summary || summary.length === 0) {
        table.innerHTML = '<p>Özet verisi yok</p>';
        return;
    }
    
    const headers = Object.keys(summary[0]);
    
    let html = '<thead><tr>';
    headers.forEach(header => {
        html += `<th>${header}</th>`;
    });
    html += '</tr></thead><tbody>';
    
    summary.forEach(row => {
        html += '<tr>';
        headers.forEach(header => {
            const value = row[header];
            html += `<td>${typeof value === 'number' ? value.toFixed(2) : value}</td>`;
        });
        html += '</tr>';
    });
    html += '</tbody>';
    
    table.innerHTML = html;
}

function displayCharts(results) {
    // Feed distribution chart
    const feedAmounts = results.feed_amounts;
    const cowTypes = Object.keys(feedAmounts);
    const feeds = Object.keys(feedAmounts[cowTypes[0]] || {});
    
    // Group by feed for stacked bar chart
    const traces = {};
    feeds.forEach(feed => {
        traces[feed] = {
            x: cowTypes,
            y: cowTypes.map(cowType => feedAmounts[cowType][feed] || 0),
            name: feed,
            type: 'bar'
        };
    });
    
    const feedChartData = Object.values(traces);
    
    Plotly.newPlot('feed-distribution-chart', feedChartData, {
        title: 'İnek Tipi Başına Yem Dağılımı (kg/gün/hayvan)',
        barmode: 'stack',
        xaxis: { title: 'İnek Tipi' },
        yaxis: { title: 'Miktar (kg/gün)' },
        height: 400
    });
    
    // Cost breakdown chart
    const costData = [{
        labels: Object.keys(results.cost_per_cow_type),
        values: Object.values(results.cost_per_cow_type),
        type: 'pie',
        textinfo: 'label+percent',
        textposition: 'outside'
    }];
    
    Plotly.newPlot('cost-breakdown-chart', costData, {
        title: 'İnek Tipi Başına Günlük Maliyet Dağılımı',
        height: 400
    });
}

// Export functions
document.getElementById('export-excel-btn').addEventListener('click', async () => {
    if (!optimizationResults) {
        showError('İndirilecek sonuç yok');
        return;
    }
    
    try {
        const response = await fetch('/api/export', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                results: optimizationResults
            })
        });
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'optimizasyon_sonuclari.xlsx';
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        } else {
            showError('Excel dosyası indirilemedi');
        }
    } catch (error) {
        showError('Export hatası: ' + error.message);
    }
});

document.getElementById('export-csv-btn').addEventListener('click', () => {
    if (!optimizationResults || !optimizationResults.feed_amounts) {
        showError('İndirilecek sonuç yok');
        return;
    }
    
    const feedAmounts = optimizationResults.feed_amounts;
    const cowTypes = Object.keys(feedAmounts);
    const feeds = Object.keys(feedAmounts[cowTypes[0]] || {});
    
    let csv = 'İnek Tipi,' + feeds.join(',') + '\n';
    cowTypes.forEach(cowType => {
        csv += cowType + ',';
        csv += feeds.map(feed => (feedAmounts[cowType][feed] || 0).toFixed(4)).join(',');
        csv += '\n';
    });
    
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'yem_miktarlari.csv';
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
});

// Status message functions
function showLoading(message) {
    statusMessage.className = 'status-message';
    statusMessage.textContent = message;
    statusMessage.style.display = 'block';
}

function showSuccess(message) {
    statusMessage.className = 'status-message success';
    statusMessage.textContent = '✅ ' + message;
    statusMessage.style.display = 'block';
    setTimeout(() => {
        statusMessage.style.display = 'none';
    }, 3000);
}

function showError(message) {
    statusMessage.className = 'status-message error';
    statusMessage.textContent = '❌ ' + message;
    statusMessage.style.display = 'block';
}

function showInfeasibleWarning() {
    const warning = document.createElement('div');
    warning.className = 'status-message warning';
    warning.innerHTML = `
        <strong>⚠️ Uyarı: Çözüm bulunamadı</strong><br>
        <p>Olası nedenler:</p>
        <ul style="margin-left: 20px; margin-top: 10px;">
            <li>Beslenme gereksinimleri mevcut yemler için çok yüksek</li>
            <li>Toplam yem miktarı gereksinimleri karşılamak için çok düşük</li>
            <li>Yem bileşimleri tüm kısıtlamaları aynı anda karşılayamıyor</li>
        </ul>
        <p style="margin-top: 10px;"><strong>Öneriler:</strong></p>
        <ul style="margin-left: 20px;">
            <li>Yem beslenme değerlerinin gerçekçi olduğunu kontrol edin</li>
            <li>Toplam yem miktarının minimum gereksinimleri karşılamaya izin verdiğini doğrulayın</li>
            <li>Daha yüksek beslenme değerlerine sahip daha fazla yem türü eklemeyi düşünün</li>
        </ul>
    `;
    statusMessage.parentNode.insertBefore(warning, statusMessage.nextSibling);
}

function hideStatusMessage() {
    statusMessage.style.display = 'none';
}
