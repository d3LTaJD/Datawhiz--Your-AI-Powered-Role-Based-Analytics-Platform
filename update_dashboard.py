import re

with open('business-analytics-dashboard.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the static accordion HTML with an empty container for dynamic injection
start_tag = '<div class="accordion" id="analysis-accordion">'
end_tag = '<div id="selected-chips" class="selected-chips">'

start_idx = content.find(start_tag)
end_idx = content.find(end_tag)

if start_idx != -1 and end_idx != -1:
    new_accordion = f"""<div class="accordion" id="analysis-accordion">
                <div style="padding: 30px; text-align: center; color: #8b949e;">
                    <div class="loading-spinner"></div>
                    <p>Scanning dataset capabilities...</p>
                </div>
            </div>

            """
    content = content[:start_idx] + new_accordion + content[end_idx:]

init_tag = "document.addEventListener('DOMContentLoaded', async () => {"
if init_tag in content:
    injection = """
        // Load Dynamic Capabilities
        try {
            const capRes = await fetch('http://127.0.0.1:5000/api/analytics/capabilities');
            const capData = await capRes.json();
            if (capData.success) {
                const accordion = document.getElementById('analysis-accordion');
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
                
                // Re-bind accordion events since we just dynamically added them
                setupAccordionEvents();
                setupCheckboxEvents();
            }
        } catch (err) {
            console.error('Failed to load dynamic capabilities:', err);
        }
"""
    content = content.replace(init_tag, init_tag + injection)

with open('business-analytics-dashboard.html', 'w', encoding='utf-8') as f:
    f.write(content)
print("Updated dashboard HTML")
