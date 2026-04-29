with open('business-analytics-dashboard.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Create a new function loadDynamicCapabilities()
new_func = """
        async function loadDynamicCapabilities() {
            try {
                const capRes = await fetch('http://127.0.0.1:5000/api/analytics/capabilities');
                const capData = await capRes.json();
                if (capData.success) {
                    const accordion = document.getElementById('analysis-accordion');
                    if(!accordion) return;
                    accordion.innerHTML = '';
                    
                    capData.categories.forEach((cat, index) => {
                        const isOpen = index === 0 ? 'open' : '';
                        let cardsHtml = '';
                        
                        cat.items.forEach(item => {
                            cardsHtml += `
                                <label class="check-card">
                                    <div class="icon">${item.icon}</div>
                                    <div class="info">
                                        <div class="title">${item.title}</div>
                                        <div class="desc">${item.desc}</div>
                                    </div>
                                    <div class="tick"><input type="checkbox" value="${item.id}"></div>
                                </label>
                            `;
                        });
                        
                        const catHtml = `
                            <div class="accordion-item ${isOpen}" data-category="${cat.id}">
                                <div class="accordion-header">
                                    <div class="accordion-title"><span>${cat.icon}</span><span>${cat.title}</span></div>
                                    <div class="accordion-actions">
                                        <button class="mini-btn" data-action="select-all">Select All</button>
                                        <button class="mini-btn" data-action="clear">Clear</button>
                                        <span>▾</span>
                                    </div>
                                </div>
                                <div class="accordion-body">
                                    <div class="card-grid">
                                        ${cardsHtml}
                                    </div>
                                </div>
                            </div>
                        `;
                        accordion.insertAdjacentHTML('beforeend', catHtml);
                    });
                    
                    // Re-bind events since we replaced innerHTML
                    bindDynamicEvents();
                }
            } catch (err) {
                console.error('Failed to load dynamic capabilities:', err);
                const accordion = document.getElementById('analysis-accordion');
                if(accordion) accordion.innerHTML = '<div style="padding:20px;color:#f85149">Failed to load capabilities from backend.</div>';
            }
        }

        function bindDynamicEvents() {
            document.querySelectorAll('.check-card input[type="checkbox"]').forEach(cb => {
                cb.addEventListener('change', function() {
                    if (this.checked) {
                        selectedAnalyses.add(this.value);
                    } else {
                        selectedAnalyses.delete(this.value);
                    }
                    if(typeof updateRunButton === 'function') updateRunButton();
                    if(typeof renderSelectedChips === 'function') renderSelectedChips();
                    if(typeof persistSelections === 'function') persistSelections();
                    if(typeof updateOverviewCard === 'function') updateOverviewCard();
                });
            });

            document.querySelectorAll('.accordion-item .accordion-header').forEach(header => {
                header.addEventListener('click', function(e) {
                    // prevent toggle if they clicked a button inside
                    if(e.target.tagName === 'BUTTON') return;
                    const item = this.parentElement;
                    item.classList.toggle('open');
                    if(typeof persistAccordionStates === 'function') persistAccordionStates();
                });
            });

            document.querySelectorAll('.accordion-item').forEach(item => {
                item.querySelectorAll('.accordion-actions .mini-btn').forEach(btn => {
                    btn.addEventListener('click', function(e) {
                        e.stopPropagation();
                        const action = this.getAttribute('data-action');
                        const checkboxes = item.querySelectorAll('.check-card input[type="checkbox"]');
                        if (action === 'select-all') {
                            checkboxes.forEach(cb => { cb.checked = true; selectedAnalyses.add(cb.value); });
                        } else if (action === 'clear') {
                            checkboxes.forEach(cb => { cb.checked = false; selectedAnalyses.delete(cb.value); });
                        }
                        if(typeof updateRunButton === 'function') updateRunButton();
                        if(typeof renderSelectedChips === 'function') renderSelectedChips();
                        if(typeof persistSelections === 'function') persistSelections();
                        if(typeof updateOverviewCard === 'function') updateOverviewCard();
                    });
                });
            });
        }
"""

# Inject loadDynamicCapabilities() into initializeDashboard()
# Find initializeDashboard()
init_idx = content.find('function initializeDashboard() {')
if init_idx != -1 and 'loadDynamicCapabilities()' not in content:
    content = content[:init_idx] + new_func + '\n        ' + content[init_idx:]
    # Now add the call inside initializeDashboard
    # We find the next { and insert after it
    # We must recalculate init_idx since we just prepended something
    init_idx2 = content.find('function initializeDashboard() {')
    bracket_idx = content.find('{', init_idx2)
    content = content[:bracket_idx+1] + '\n            loadDynamicCapabilities();\n' + content[bracket_idx+1:]
    
    with open('business-analytics-dashboard.html', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Successfully injected dynamic capabilities loading.')
elif 'loadDynamicCapabilities()' in content:
    print('Already injected')
else:
    print('Failed to find initializeDashboard()')
