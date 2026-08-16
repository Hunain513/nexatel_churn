/**
 * NexaTel AI — Enterprise Churn Prediction & Retention Engine
 * Client-side Controller & Interactive Visualization Script
 */

// Global State
let lastPredictionResult = null;
let batchDataGlobal = null;
let modelInfoLoaded = false;

// Preset Customer Archetypes
const PRESETS = {
  high_risk: {
    gender: 'Female',
    senior_citizen: '0',
    partner: 'No',
    dependents: 'No',
    tenure: 2,
    phone_service: 'Yes',
    multiple_lines: 'No',
    internet_service: 'Fiber optic',
    online_security: 'No',
    online_backup: 'No',
    device_protection: 'No',
    tech_support: 'No',
    streaming_tv: 'Yes',
    streaming_movies: 'Yes',
    contract: 'Month-to-month',
    paperless_billing: 'Yes',
    payment_method: 'Electronic check',
    monthly_charges: 89.85,
    total_charges: 179.70
  },
  loyal: {
    gender: 'Male',
    senior_citizen: '0',
    partner: 'Yes',
    dependents: 'Yes',
    tenure: 65,
    phone_service: 'Yes',
    multiple_lines: 'Yes',
    internet_service: 'DSL',
    online_security: 'Yes',
    online_backup: 'Yes',
    device_protection: 'Yes',
    tech_support: 'Yes',
    streaming_tv: 'No',
    streaming_movies: 'No',
    contract: 'Two year',
    paperless_billing: 'No',
    payment_method: 'Bank transfer (automatic)',
    monthly_charges: 60.00,
    total_charges: 3900.00
  },
  moderate: {
    gender: 'Male',
    senior_citizen: '0',
    partner: 'No',
    dependents: 'No',
    tenure: 18,
    phone_service: 'Yes',
    multiple_lines: 'No',
    internet_service: 'Fiber optic',
    online_security: 'Yes',
    online_backup: 'No',
    device_protection: 'Yes',
    tech_support: 'No',
    streaming_tv: 'No',
    streaming_movies: 'No',
    contract: 'One year',
    paperless_billing: 'Yes',
    payment_method: 'Credit card (automatic)',
    monthly_charges: 74.50,
    total_charges: 1341.00
  },
  streamer: {
    gender: 'Female',
    senior_citizen: '1',
    partner: 'Yes',
    dependents: 'No',
    tenure: 14,
    phone_service: 'Yes',
    multiple_lines: 'Yes',
    internet_service: 'Fiber optic',
    online_security: 'No',
    online_backup: 'Yes',
    device_protection: 'Yes',
    tech_support: 'No',
    streaming_tv: 'Yes',
    streaming_movies: 'Yes',
    contract: 'Month-to-month',
    paperless_billing: 'Yes',
    payment_method: 'Electronic check',
    monthly_charges: 104.50,
    total_charges: 1463.00
  }
};

// Initialization on DOM Loaded
document.addEventListener('DOMContentLoaded', () => {
  initTabs();
  initFormListeners();
  initBatchUpload();
  updateDerivedPreview();
});

/* ==========================================================================
   Tab Navigation
   ========================================================================== */
function initTabs() {
  const tabs = document.querySelectorAll('.nav-tab');
  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      tabs.forEach(t => t.classList.remove('active'));
      document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));

      tab.classList.add('active');
      const targetPane = document.getElementById(`pane-${tab.dataset.tab}`);
      if (targetPane) {
        targetPane.classList.add('active');
      }

      if (tab.dataset.tab === 'model-info' && !modelInfoLoaded) {
        fetchModelArchitecture();
      }
    });
  });
}

/* ==========================================================================
   Form Handling & Synchronization
   ========================================================================== */
function initFormListeners() {
  const form = document.getElementById('prediction-form');
  if (form) {
    form.addEventListener('submit', handlePredictionSubmit);
  }
}

function syncTenure(val) {
  const numInput = document.getElementById('tenure');
  if (numInput) numInput.value = val;
  updateTenureBadge(val);
  autoCalculateTotalCharges(false);
  updateDerivedPreview();
}

function syncTenureSlider(val) {
  const slider = document.getElementById('tenure-slider');
  if (slider) slider.value = Math.min(val, 72);
  updateTenureBadge(val);
  autoCalculateTotalCharges(false);
  updateDerivedPreview();
}

function updateTenureBadge(months) {
  const badge = document.getElementById('tenure-group-badge');
  if (!badge) return;
  const m = parseFloat(months) || 0;
  if (m <= 12) {
    badge.textContent = 'Tenure Group: 0-12 mo (New Customer)';
  } else if (m <= 24) {
    badge.textContent = 'Tenure Group: 13-24 mo (Developing)';
  } else if (m <= 48) {
    badge.textContent = 'Tenure Group: 25-48 mo (Established)';
  } else {
    badge.textContent = 'Tenure Group: 49+ mo (Loyal Veteran)';
  }
}

function handlePhoneServiceChange() {
  const phone = document.getElementById('phone_service').value;
  const multLines = document.getElementById('multiple_lines');
  if (phone === 'No') {
    multLines.value = 'No phone service';
    multLines.disabled = true;
  } else {
    if (multLines.value === 'No phone service') multLines.value = 'No';
    multLines.disabled = false;
  }
  updateDerivedPreview();
}

function handleInternetServiceChange() {
  const internet = document.getElementById('internet_service').value;
  const addonSelects = document.querySelectorAll('.service-addon');

  if (internet === 'No') {
    addonSelects.forEach(select => {
      select.value = 'No internet service';
      select.disabled = true;
    });
  } else {
    addonSelects.forEach(select => {
      if (select.value === 'No internet service') select.value = 'No';
      select.disabled = false;
    });
  }
  updateDerivedPreview();
}

function handleChargesChange() {
  autoCalculateTotalCharges(false);
  updateDerivedPreview();
}

function autoCalculateTotalCharges(force = true) {
  const tenure = parseFloat(document.getElementById('tenure').value) || 1;
  const monthly = parseFloat(document.getElementById('monthly_charges').value) || 0;
  const totalInput = document.getElementById('total_charges');

  const calculated = Math.round(monthly * Math.max(tenure, 1) * 100) / 100;
  if (force || !totalInput.value || totalInput.dataset.autocalc === 'true') {
    totalInput.value = calculated.toFixed(2);
    totalInput.dataset.autocalc = 'true';
  }
  updateDerivedPreview();
}

function updateDerivedPreview() {
  const form = document.getElementById('prediction-form');
  if (!form) return;

  const phone = document.getElementById('phone_service')?.value || 'Yes';
  const multipleLines = document.getElementById('multiple_lines')?.value || 'No';
  const internet = document.getElementById('internet_service')?.value || 'Fiber optic';
  const security = document.getElementById('online_security')?.value || 'No';
  const backup = document.getElementById('online_backup')?.value || 'No';
  const device = document.getElementById('device_protection')?.value || 'No';
  const tech = document.getElementById('tech_support')?.value || 'No';
  const tv = document.getElementById('streaming_tv')?.value || 'No';
  const movies = document.getElementById('streaming_movies')?.value || 'No';
  const contract = document.getElementById('contract')?.value || 'Month-to-month';
  const payment = document.getElementById('payment_method')?.value || 'Electronic check';
  const tenure = parseFloat(document.getElementById('tenure')?.value) || 1;
  const monthly = parseFloat(document.getElementById('monthly_charges')?.value) || 75;
  const total = parseFloat(document.getElementById('total_charges')?.value) || (monthly * tenure);

  // Total Services
  const services = [
    phone === 'Yes',
    multipleLines === 'Yes',
    security === 'Yes',
    backup === 'Yes',
    device === 'Yes',
    tech === 'Yes',
    tv === 'Yes',
    movies === 'Yes'
  ];
  const totalServices = services.filter(Boolean).length;
  const elServices = document.getElementById('preview-total-services');
  if (elServices) elServices.textContent = `${totalServices} Services`;

  // Spend Ratio
  const ratio = tenure > 0 ? (total / tenure) : monthly;
  const elRatio = document.getElementById('preview-spend-ratio');
  if (elRatio) elRatio.textContent = `$${ratio.toFixed(2)}/mo`;

  // High Risk Segment Flag
  const isHighRisk = (internet === 'Fiber optic' && contract === 'Month-to-month' && payment === 'Electronic check');
  const elFlag = document.getElementById('preview-risk-flag');
  if (elFlag) {
    if (isHighRisk) {
      elFlag.textContent = 'Active Risk Segment (1)';
      elFlag.className = 'p-val flag-pill';
    } else {
      elFlag.textContent = 'Inactive (0)';
      elFlag.className = 'p-val flag-pill inactive';
    }
  }
}

function loadPreset(key) {
  const preset = PRESETS[key];
  if (!preset) return;

  for (const [field, val] of Object.entries(preset)) {
    const el = document.getElementById(field);
    if (el) {
      el.value = val;
    }
  }

  // Sync range slider
  const slider = document.getElementById('tenure-slider');
  if (slider) slider.value = Math.min(preset.tenure, 72);
  updateTenureBadge(preset.tenure);

  handlePhoneServiceChange();
  handleInternetServiceChange();
  updateDerivedPreview();

  showToast(`Loaded preset profile: ${key.replace('_', ' ').toUpperCase()}`, 'info');

  // Trigger immediate prediction
  document.getElementById('prediction-form').dispatchEvent(new Event('submit'));
}

function resetForm() {
  document.getElementById('prediction-form').reset();
  syncTenure(12);
  handlePhoneServiceChange();
  handleInternetServiceChange();
  autoCalculateTotalCharges(true);
  updateDerivedPreview();

  document.getElementById('results-placeholder').classList.remove('hidden');
  document.getElementById('results-card').classList.add('hidden');
  showToast('Form reset to default parameters', 'info');
}

/* ==========================================================================
   Prediction API Submission & Visualization
   ========================================================================== */
async function handlePredictionSubmit(e) {
  e.preventDefault();
  const btn = document.getElementById('btn-submit-predict');
  const originalBtnHTML = btn.innerHTML;

  try {
    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> <span>Calculating Churn Probability...</span>`;

    const formData = new FormData(e.target);
    const payload = {};
    formData.forEach((value, key) => {
      if (['tenure', 'monthly_charges', 'total_charges'].includes(key)) {
        payload[key] = parseFloat(value) || 0;
      } else if (key === 'senior_citizen') {
        payload[key] = parseInt(value, 10);
      } else {
        payload[key] = value;
      }
    });

    const response = await fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.detail || 'Prediction failed');
    }

    const data = await response.json();
    lastPredictionResult = data;
    renderPredictionResults(data);

    showToast(`Prediction complete: ${data.prediction_label} (${data.churn_percentage}%)`, 'success');

  } catch (error) {
    console.error('Prediction Error:', error);
    showToast(error.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = originalBtnHTML;
  }
}

function renderPredictionResults(data) {
  const placeholder = document.getElementById('results-placeholder');
  const card = document.getElementById('results-card');

  if (placeholder) placeholder.classList.add('hidden');
  if (card) card.classList.remove('hidden');

  const hero = document.getElementById('result-hero-box');
  const badge = document.getElementById('res-risk-badge');

  // Set colors based on risk
  if (data.risk_level === 'High') {
    hero.className = 'result-hero';
    badge.className = 'risk-badge-lg';
    badge.textContent = 'CRITICAL CHURN RISK';
  } else if (data.risk_level === 'Medium') {
    hero.className = 'result-hero medium-risk';
    badge.className = 'risk-badge-lg medium';
    badge.textContent = 'MODERATE CHURN RISK';
  } else {
    hero.className = 'result-hero low-risk';
    badge.className = 'risk-badge-lg low';
    badge.textContent = 'LOYAL / LOW CHURN RISK';
  }

  // Circular Gauge
  const circle = document.getElementById('churn-progress-circle');
  const pctText = document.getElementById('res-churn-pct');
  if (circle) {
    const color = data.risk_color;
    circle.style.background = `conic-gradient(${color} ${data.churn_percentage}%, rgba(255, 255, 255, 0.08) 0)`;
  }
  if (pctText) {
    pctText.textContent = `${data.churn_percentage}%`;
    pctText.style.color = data.risk_color;
  }

  // Bars
  document.getElementById('res-prob-churn-val').textContent = `${data.churn_percentage}%`;
  document.getElementById('res-prob-retention-val').textContent = `${data.retention_percentage}%`;
  document.getElementById('bar-fill-churn').style.width = `${data.churn_percentage}%`;
  document.getElementById('bar-fill-retention').style.width = `${data.retention_percentage}%`;

  // Derived Metrics
  document.getElementById('res-m-services').textContent = `${data.derived_metrics.total_services} Active`;
  document.getElementById('res-m-spend').textContent = `$${data.derived_metrics.avg_monthly_spend_ratio}/mo`;
  document.getElementById('res-m-riskflag').textContent = data.derived_metrics.risk_flag === 1 ? 'Triggered (1)' : 'None (0)';
  document.getElementById('res-m-paymentrisk').textContent = data.derived_metrics.payment_risk_flag === 1 ? 'High (E-Check)' : 'Standard / Auto';

  // Risk Factors (Attribution)
  const riskList = document.getElementById('risk-factors-list');
  riskList.innerHTML = '';
  if (data.explanation.top_risk_factors.length === 0) {
    riskList.innerHTML = `<div class="factor-row"><span class="f-name">No major risk drivers detected</span></div>`;
  } else {
    data.explanation.top_risk_factors.forEach(f => {
      riskList.innerHTML += `
        <div class="factor-row">
          <span class="f-name">${f.readable_name}</span>
          <span class="f-val risk">+${f.contribution.toFixed(3)}</span>
        </div>
      `;
    });
  }

  // Retention Factors (Attribution)
  const retentionList = document.getElementById('retention-factors-list');
  retentionList.innerHTML = '';
  if (data.explanation.top_retention_factors.length === 0) {
    retentionList.innerHTML = `<div class="factor-row"><span class="f-name">No strong retention anchors</span></div>`;
  } else {
    data.explanation.top_retention_factors.forEach(f => {
      retentionList.innerHTML += `
        <div class="factor-row">
          <span class="f-name">${f.readable_name}</span>
          <span class="f-val retention">${f.contribution.toFixed(3)}</span>
        </div>
      `;
    });
  }

  // AI Retention Playbook Recommendations
  const recsContainer = document.getElementById('recommendations-container');
  recsContainer.innerHTML = '';
  data.recommendations.forEach(r => {
    recsContainer.innerHTML += `
      <div class="rec-card">
        <div class="rec-icon"><i class="fa-solid ${r.icon}"></i></div>
        <div class="rec-content">
          <div class="rec-meta">
            <span class="rec-cat">${r.category}</span>
            <span class="rec-priority ${r.priority.toLowerCase()}">${r.priority} Priority</span>
          </div>
          <p class="rec-desc">${r.action}</p>
        </div>
      </div>
    `;
  });
}

function copyPredictionJSON() {
  if (!lastPredictionResult) return;
  navigator.clipboard.writeText(JSON.stringify(lastPredictionResult, null, 2))
    .then(() => showToast('Prediction JSON copied to clipboard!', 'success'))
    .catch(() => showToast('Failed to copy JSON', 'error'));
}

/* ==========================================================================
   Batch CSV Prediction
   ========================================================================== */
function initBatchUpload() {
  const dropZone = document.getElementById('csv-drop-zone');
  const fileInput = document.getElementById('batch-file-input');

  if (!dropZone || !fileInput) return;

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
    if (e.dataTransfer.files.length > 0) {
      uploadBatchCSV(e.dataTransfer.files[0]);
    }
  });

  fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
      uploadBatchCSV(e.target.files[0]);
    }
  });
}

async function uploadBatchCSV(file) {
  if (!file.name.endsWith('.csv')) {
    showToast('Please upload a valid .csv file', 'error');
    return;
  }

  const loader = document.getElementById('batch-loading');
  const resultsWrapper = document.getElementById('batch-results-wrapper');

  try {
    loader.classList.remove('hidden');
    resultsWrapper.classList.add('hidden');

    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch('/api/batch-predict', {
      method: 'POST',
      body: formData
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.detail || 'Batch processing failed');
    }

    const data = await response.json();
    batchDataGlobal = data;
    renderBatchResults(data);
    showToast(`Batch evaluated: ${data.total_records} customer records processed!`, 'success');

  } catch (err) {
    console.error('Batch error:', err);
    showToast(err.message, 'error');
  } finally {
    loader.classList.add('hidden');
  }
}

function renderBatchResults(data) {
  const resultsWrapper = document.getElementById('batch-results-wrapper');
  resultsWrapper.classList.remove('hidden');

  document.getElementById('batch-filename-display').textContent = data.filename;
  document.getElementById('kpi-total').textContent = data.total_records.toLocaleString();
  document.getElementById('kpi-high-risk').textContent = data.high_risk_count.toLocaleString();
  document.getElementById('kpi-churn-rate').textContent = `${data.overall_churn_rate_percent}%`;
  document.getElementById('kpi-avg-prob').textContent = `${data.average_churn_probability_percent}%`;

  filterBatchTable();
}

function filterBatchTable() {
  if (!batchDataGlobal || !batchDataGlobal.all_results) return;

  const search = (document.getElementById('batch-table-search')?.value || '').toLowerCase();
  const riskFilter = document.getElementById('batch-risk-filter')?.value || 'ALL';
  const tbody = document.getElementById('batch-table-body');
  tbody.innerHTML = '';

  const filtered = batchDataGlobal.all_results.filter(row => {
    const matchesRisk = (riskFilter === 'ALL' || row.risk_level === riskFilter);
    const rowStr = JSON.stringify(row).toLowerCase();
    const matchesSearch = (!search || rowStr.includes(search));
    return matchesRisk && matchesSearch;
  });

  const displayRows = filtered.slice(0, 100);

  displayRows.forEach(row => {
    const custId = row.customerid || row.customer_id || 'N/A';
    const contract = row.contract || 'Month-to-month';
    const tenure = `${row.tenure || 0} mo`;
    const internet = row.internetservice || row.internet_service || 'None';
    const payment = row.paymentmethod || row.payment_method || 'Electronic check';
    const monthly = `$${parseFloat(row.monthlycharges || row.monthly_charges || 0).toFixed(2)}`;
    const risk = row.risk_level;
    const prob = `${row.churn_percentage}%`;

    tbody.innerHTML += `
      <tr>
        <td><strong>${custId}</strong></td>
        <td>${contract}</td>
        <td>${tenure}</td>
        <td>${internet}</td>
        <td>${payment}</td>
        <td>${monthly}</td>
        <td><span class="risk-tag ${risk}">${risk} Risk</span></td>
        <td><strong>${prob}</strong></td>
      </tr>
    `;
  });

  if (displayRows.length === 0) {
    tbody.innerHTML = `<tr><td colspan="8" style="text-align: center; color: var(--text-muted);">No matching customer records found</td></tr>`;
  }
}

function exportEnrichedCSV() {
  if (!batchDataGlobal || !batchDataGlobal.all_results) return;

  const rows = batchDataGlobal.all_results;
  if (rows.length === 0) return;

  const headers = Object.keys(rows[0]);
  const csvLines = [headers.join(',')];

  rows.forEach(row => {
    const values = headers.map(h => {
      const val = row[h] !== undefined ? row[h] : '';
      return `"${String(val).replace(/"/g, '""')}"`;
    });
    csvLines.push(values.join(','));
  });

  const blob = new Blob([csvLines.join('\n')], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.setAttribute('href', url);
  link.setAttribute('download', `nexatel_churn_predictions_${Date.now()}.csv`);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  showToast('Enriched predictions CSV exported!', 'success');
}

/* ==========================================================================
   Model Architecture Tab
   ========================================================================== */
async function fetchModelArchitecture() {
  const chartBox = document.getElementById('weights-chart-box');
  try {
    chartBox.innerHTML = '<div class="spinner-ring" style="margin: 20px auto;"></div>';

    const response = await fetch('/api/model-info');
    if (!response.ok) throw new Error('Failed to load model details');

    const data = await response.json();
    modelInfoLoaded = true;

    document.getElementById('spec-intercept').textContent = data.intercept.toFixed(6);

    // Sort features by absolute coefficient weight
    const sortedFeatures = [...data.features].sort((a, b) => Math.abs(b.coefficient) - Math.abs(a.coefficient));
    const maxAbsWeight = Math.max(...sortedFeatures.map(f => Math.abs(f.coefficient)), 0.001);

    chartBox.innerHTML = '';
    sortedFeatures.forEach(f => {
      const isPos = f.coefficient > 0;
      const widthPct = Math.min((Math.abs(f.coefficient) / maxAbsWeight) * 100, 100);
      const sign = isPos ? '+' : '';

      chartBox.innerHTML += `
        <div class="weight-row" title="${f.name}: ${f.direction}">
          <div class="weight-name">${f.name}</div>
          <div class="weight-bar-track">
            <div class="weight-bar-val ${isPos ? 'positive' : 'negative'}" style="width: ${widthPct.toFixed(1)}%;"></div>
          </div>
          <div class="weight-number" style="color: ${isPos ? '#f87171' : '#34d399'}">${sign}${f.coefficient.toFixed(3)}</div>
        </div>
      `;
    });

  } catch (err) {
    console.error(err);
    chartBox.innerHTML = `<p style="color: #f87171;">Failed to load model coefficients: ${err.message}</p>`;
  }
}

/* ==========================================================================
   Toast Notification Helper
   ========================================================================== */
function showToast(msg, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const icons = {
    info: 'fa-circle-info',
    success: 'fa-circle-check',
    error: 'fa-circle-exclamation'
  };

  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `<i class="fa-solid ${icons[type] || 'fa-info'}"></i> <span>${msg}</span>`;

  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(100%)';
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}
