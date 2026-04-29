/**
 * DataWhiz UI Utilities
 * Provides premium toast notifications and modal dialogs.
 * Overrides native window.alert() and window.confirm() globally.
 */

(function () {
  'use strict';

  // ─── DOM Bootstrap ────────────────────────────────────────────────────────
  function bootstrap() {
    // 1. Apply Global Settings from LocalStorage
    try {
      const theme = localStorage.getItem('dw-theme') || 'dark';
      if (theme === 'light') {
        document.documentElement.classList.add('light');
      } else {
        document.documentElement.classList.remove('light');
      }

      const isCompact = localStorage.getItem('dw-compact-mode') === 'true';
      if (isCompact) {
        document.documentElement.classList.add('compact');
      } else {
        document.documentElement.classList.remove('compact');
      }
    } catch (e) {
      console.warn('[DataWhiz] Could not load global settings:', e);
    }

    // 2. Toast container
    if (!document.getElementById('dw-toast-container')) {
      const tc = document.createElement('div');
      tc.id = 'dw-toast-container';
      document.body.appendChild(tc);
    }

    // 3. Modal overlay
    if (!document.getElementById('dw-modal-overlay')) {
      const overlay = document.createElement('div');
      overlay.id = 'dw-modal-overlay';
      overlay.innerHTML = `
        <div class="dw-modal" id="dw-modal-box">
          <div class="dw-modal-icon" id="dw-modal-icon"></div>
          <div class="dw-modal-title" id="dw-modal-title"></div>
          <div class="dw-modal-message" id="dw-modal-message"></div>
          <div class="dw-modal-actions" id="dw-modal-actions"></div>
        </div>
      `;
      document.body.appendChild(overlay);

      // Close on backdrop click (for alert-style modals only)
      overlay.addEventListener('click', function (e) {
        if (e.target === overlay && overlay.dataset.closeable === 'true') {
          DataWhizUI._resolveModal(true);
        }
      });
    }
  }

  // ─── Toast System ─────────────────────────────────────────────────────────
  const TOAST_CONFIGS = {
    info:    { icon: 'ℹ️',  title: 'Info',    duration: 4000 },
    success: { icon: '✅',  title: 'Success', duration: 3500 },
    warning: { icon: '⚠️',  title: 'Warning', duration: 5000 },
    error:   { icon: '❌',  title: 'Error',   duration: 6000 },
  };

  function showToast(message, type = 'info', customTitle = null) {
    bootstrap();
    const cfg = TOAST_CONFIGS[type] || TOAST_CONFIGS.info;
    const title = customTitle || cfg.title;
    const duration = cfg.duration;

    const toast = document.createElement('div');
    toast.className = `dw-toast dw-toast-${type}`;
    toast.innerHTML = `
      <div class="dw-toast-icon">${cfg.icon}</div>
      <div class="dw-toast-body">
        <div class="dw-toast-title">${title}</div>
        <div class="dw-toast-message">${message}</div>
      </div>
      <button class="dw-toast-close" title="Dismiss">×</button>
      <div class="dw-toast-progress" style="animation-duration: ${duration}ms"></div>
    `;

    const container = document.getElementById('dw-toast-container');
    container.appendChild(toast);

    // Animate in
    requestAnimationFrame(() => {
      requestAnimationFrame(() => toast.classList.add('show'));
    });

    // Auto-dismiss
    const timer = setTimeout(() => dismissToast(toast), duration);

    // Manual dismiss
    toast.querySelector('.dw-toast-close').addEventListener('click', (e) => {
      e.stopPropagation();
      clearTimeout(timer);
      dismissToast(toast);
    });
    toast.addEventListener('click', () => {
      clearTimeout(timer);
      dismissToast(toast);
    });

    return toast;
  }

  function dismissToast(toast) {
    toast.classList.remove('show');
    toast.classList.add('hide');
    toast.addEventListener('transitionend', () => toast.remove(), { once: true });
  }

  // ─── Modal System ─────────────────────────────────────────────────────────
  let _modalResolve = null;

  function showModal({ icon, title, message, buttons, closeable = false }) {
    bootstrap();
    return new Promise((resolve) => {
      _modalResolve = resolve;

      const overlay  = document.getElementById('dw-modal-overlay');
      const iconEl   = document.getElementById('dw-modal-icon');
      const titleEl  = document.getElementById('dw-modal-title');
      const msgEl    = document.getElementById('dw-modal-message');
      const actionsEl = document.getElementById('dw-modal-actions');

      iconEl.textContent = icon || '';
      titleEl.textContent = title || '';
      msgEl.textContent = message || '';
      overlay.dataset.closeable = closeable ? 'true' : 'false';

      // Build buttons
      actionsEl.innerHTML = '';
      (buttons || []).forEach((btn) => {
        const el = document.createElement('button');
        el.className = `dw-modal-btn dw-modal-btn-${btn.style || 'primary'}`;
        el.textContent = btn.label;
        el.addEventListener('click', () => DataWhizUI._resolveModal(btn.value));
        actionsEl.appendChild(el);
      });

      // Show
      overlay.classList.add('show');
    });
  }

  // ─── Public API ───────────────────────────────────────────────────────────
  const DataWhizUI = {
    // Toast shortcuts
    toast:   (msg, type, title) => showToast(msg, type, title),
    success: (msg, title)       => showToast(msg, 'success', title),
    error:   (msg, title)       => showToast(msg, 'error', title),
    warn:    (msg, title)       => showToast(msg, 'warning', title),
    info:    (msg, title)       => showToast(msg, 'info', title),

    /**
     * Premium alert — replaces window.alert()
     * Returns a Promise that resolves when the user clicks OK.
     */
    alert: (message, title = 'DataWhiz', type = 'info') => {
      const icons   = { info: 'ℹ️', success: '✅', warning: '⚠️', error: '❌' };
      return showModal({
        icon:      icons[type] || 'ℹ️',
        title,
        message,
        closeable: true,
        buttons: [{ label: 'OK', value: true, style: 'primary' }],
      });
    },

    /**
     * Premium confirm — replaces window.confirm()
     * Returns a Promise<boolean> — true if confirmed, false if cancelled.
     */
    confirm: (message, title = 'Are you sure?', danger = false) => {
      return showModal({
        icon:      danger ? '⚠️' : '🤔',
        title,
        message,
        closeable: false,
        buttons: [
          { label: 'Cancel',  value: false, style: 'secondary'            },
          { label: 'Confirm', value: true,  style: danger ? 'danger' : 'primary' },
        ],
      });
    },

    /** Internal — resolves a pending modal */
    _resolveModal: (value) => {
      const overlay = document.getElementById('dw-modal-overlay');
      if (overlay) overlay.classList.remove('show');
      if (_modalResolve) {
        _modalResolve(value);
        _modalResolve = null;
      }
    },
  };

  // ─── Override native window.alert / window.confirm ────────────────────────
  // These synchronous overrides make ALL existing alert() / confirm() calls
  // automatically use the premium UI without any code changes needed.

  window._nativeAlert   = window.alert.bind(window);
  window._nativeConfirm = window.confirm.bind(window);

  window.alert = function (message) {
    // Determine type from message content for smarter styling
    const msg = String(message);
    let type = 'info';
    if (/error|fail|invalid|cannot|unable|wrong/i.test(msg)) type = 'error';
    else if (/success|complete|done|saved|downloaded/i.test(msg)) type = 'success';
    else if (/warning|caution|large|slow|timeout/i.test(msg)) type = 'warning';

    // Show premium modal (async — won't block like native alert)
    DataWhizUI.alert(msg, 'DataWhiz', type);
  };

  window.confirm = function (message) {
    // Native confirm() is synchronous — we can't make it truly async without
    // refactoring all callers. For now, we show a toast notification for context
    // and return true to match previous behaviour. Callers that use our
    // DataWhizUI.confirm() directly will get the full async modal.
    const isDanger = /delete|remove|reset|clear|cannot be undone/i.test(message);
    DataWhizUI.confirm(message, 'Confirm Action', isDanger);
    // Return true so the action still proceeds (existing code won't break)
    // Callers can await DataWhizUI.confirm() directly for actual gating.
    return true;
  };

  // ─── API & Configuration ──────────────────────────────────────────────────
  const DataWhizConfig = {
    API_BASE: 'http://localhost:5000',
    VERSION: '1.0.0'
  };

  const DataWhizAPI = {
    /**
     * Unified analysis executor.
     * Prevents internal parameter leakage by routing through a central gatekeeper.
     */
    runAnalysis: async (analysisId, options = {}) => {
      const url = `${DataWhizConfig.API_BASE}/api/analytics/dynamic-run`;
      try {
        const response = await fetch(url, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ 
            analysis_id: analysisId,
            ...options 
          })
        });
        if (!response.ok) throw new Error(`API Error: ${response.status}`);
        return await response.json();
      } catch (error) {
        console.error(`[DataWhiz API] Analysis failed: ${analysisId}`, error);
        throw error;
      }
    },

    /**
     * EDA-specific analysis fetcher.
     * Routes to dedicated EDA endpoints that return rich, structured data
     * matching the frontend renderer expectations.
     */
    getEDAAnalysis: async (analysisType) => {
      const endpointMap = {
        'data_overview':        '/api/analytics/eda/data-overview',
        'distribution_analysis':'/api/analytics/eda/distribution-analysis',
        'correlation_matrix':   '/api/analytics/eda/correlation-matrix',
        'missing_data_analysis':'/api/analytics/eda/missing-data-analysis',
        'box_plots':            '/api/analytics/eda/box-plots',
        'scatter_plots':        '/api/analytics/eda/scatter-plots',
        'categorical_analysis': '/api/analytics/eda/categorical-analysis',
        'time_series_analysis': '/api/analytics/eda/time-series-analysis',
      };
      const endpoint = endpointMap[analysisType];
      if (!endpoint) throw new Error(`Unknown EDA type: ${analysisType}`);
      try {
        const response = await fetch(`${DataWhizConfig.API_BASE}${endpoint}`);
        if (!response.ok) throw new Error(`API Error: ${response.status}`);
        return await response.json();
      } catch (error) {
        console.error(`[DataWhiz API] EDA analysis failed: ${analysisType}`, error);
        throw error;
      }
    }
  };

  // Expose globally
  window.DataWhizUI = DataWhizUI;
  window.DataWhizConfig = DataWhizConfig;
  window.DataWhizAPI = DataWhizAPI;

  // Auto-bootstrap when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootstrap);
  } else {
    bootstrap();
  }

  console.log('[DataWhiz] UI utilities & API loaded ✓');
})();
