import re

with open('business-analytics-dashboard.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 3. Update createAnalysisCard
content = re.sub(
    r"(case 'time_series_analysis':.*?break;\s*)default:\s*console\.log\(`⚠️ Unknown analysis type: \$\{analysisType\}`\);\s*return;\s*\}", 
    r"\1default:\n                    console.log(`ℹ️ Dynamic analysis card: ${analysisType}`);\n                    cardHTML = `<div class=\"dashboard-card full-width\"><div class=\"card-header\"><h3><i class=\"fas fa-chart-bar\"></i> ${analysisType.replace(/_/g, ' ').replace(/\\b\\w/g, l => l.toUpperCase())}</h3><div class=\"card-status status-running\">Running...</div></div><div class=\"card-content\"><div style=\"padding: 20px; text-align: center; color: #8b949e;\"><div class=\"loading-spinner\"></div><p>Processing dynamic analysis...</p></div></div></div>`;\n                    break;\n            }", 
    content, 
    flags=re.DOTALL
)

# 4. Update renderAnalysisInModal
content = re.sub(
    r"(case 'time_series_analysis':.*?break;\s*)default:\s*console\.log\(`⚠️ No specific renderer for: \$\{analysisType\}`\);\s*\}", 
    r"\1default:\n                    console.log(`ℹ️ Calling dynamic renderer for: ${analysisType}`);\n                    renderDynamicChartInModal(modalCardContainer, result, analysisType);\n            }", 
    content, 
    flags=re.DOTALL
)

with open('business-analytics-dashboard.html', 'w', encoding='utf-8') as f:
    f.write(content)
print('Regex update complete')
