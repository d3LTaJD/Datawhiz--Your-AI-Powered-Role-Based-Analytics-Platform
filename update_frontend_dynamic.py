import re

with open('business-analytics-dashboard.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update runSelectedAnalysis switch
old_switch_run = '''                    case 'time_series_analysis':
                        apiUrl = 'http://localhost:5000/api/analytics/eda/time-series-analysis';
                        break;
                    default:
                        console.log(`⚠️ Unknown analysis type: ${analysisType}`);
                        result = { status: 'completed', message: 'Analysis completed' };
                }'''

new_switch_run = '''                    case 'time_series_analysis':
                        apiUrl = 'http://localhost:5000/api/analytics/eda/time-series-analysis';
                        break;
                    default:
                        console.log(`⚠️ Dynamic analysis type: ${analysisType}`);
                        apiUrl = 'http://localhost:5000/api/analytics/dynamic-run';
                        break;
                }'''
if old_switch_run in content:
    content = content.replace(old_switch_run, new_switch_run)
    print('Updated runSelectedAnalysis switch')

# 2. Update method logic in runSelectedAnalysis
old_method_logic = '''                        const mlTypes = new Set(['demand_forecasting','churn_prediction','customer_segmentation','anomaly_detection','recommendation_system','market_basket','market_basket_analysis','customer_churn']);
                        const methodToUse = mlTypes.has(analysisType) ? 'POST' : 'GET';
                        const response = await fetch(apiUrl, {
                            method: methodToUse,
                            headers: {
                                'Content-Type': 'application/json'
                            },
                            mode: 'cors',
                            body: methodToUse === 'POST' ? JSON.stringify({}) : undefined
                        });'''

new_method_logic = '''                        const mlTypes = new Set(['demand_forecasting','churn_prediction','customer_segmentation','anomaly_detection','recommendation_system','market_basket','market_basket_analysis','customer_churn']);
                        const isDynamic = apiUrl.includes('dynamic-run');
                        const methodToUse = (mlTypes.has(analysisType) || isDynamic) ? 'POST' : 'GET';
                        const bodyData = isDynamic ? JSON.stringify({ analysis_id: analysisType }) : (methodToUse === 'POST' ? JSON.stringify({}) : undefined);
                        const response = await fetch(apiUrl, {
                            method: methodToUse,
                            headers: {
                                'Content-Type': 'application/json'
                            },
                            mode: 'cors',
                            body: bodyData
                        });'''
if old_method_logic in content:
    content = content.replace(old_method_logic, new_method_logic)
    print('Updated fetch method logic')

# 3. Update createAnalysisCard switch
old_card_switch = '''                case 'time_series_analysis':
                    cardHTML = await createEDACard('Time Series Profiling', 'fa-clock');
                    break;
                default:
                    console.log(`⚠️ Unknown analysis type: ${analysisType}`);
                    return;
            }'''

new_card_switch = '''                case 'time_series_analysis':
                    cardHTML = await createEDACard('Time Series Profiling', 'fa-clock');
                    break;
                default:
                    console.log(`ℹ️ Dynamic analysis card: ${analysisType}`);
                    cardHTML = `
                        <div class="dashboard-card full-width">
                            <div class="card-header">
                                <h3><i class="fas fa-chart-bar"></i> ${analysisType.replace(/_/g, ' ').replace(/\\b\\w/g, l => l.toUpperCase())}</h3>
                                <div class="card-status status-running">Running...</div>
                            </div>
                            <div class="card-content">
                                <div style="padding: 20px; text-align: center; color: #8b949e;">
                                    <div class="loading-spinner"></div>
                                    <p>Processing dynamic analysis...</p>
                                </div>
                            </div>
                        </div>
                    `;
                    break;
            }'''
if old_card_switch in content:
    content = content.replace(old_card_switch, new_card_switch)
    print('Updated createAnalysisCard switch')

# 4. Update renderAnalysisInModal switch
old_modal_switch = '''                case 'time_series_analysis':
                    updateEDACard(modalCardContainer, result, analysisType);
                    break;
                default:
                    console.log(`⚠️ No specific renderer for: ${analysisType}`);
            }'''

new_modal_switch = '''                case 'time_series_analysis':
                    updateEDACard(modalCardContainer, result, analysisType);
                    break;
                default:
                    console.log(`ℹ️ Calling dynamic renderer for: ${analysisType}`);
                    renderDynamicChartInModal(modalCardContainer, result, analysisType);
            }'''
if old_modal_switch in content:
    content = content.replace(old_modal_switch, new_modal_switch)
    print('Updated renderAnalysisInModal switch')

# 5. Add renderDynamicChartInModal function at the end
if "function renderDynamicChartInModal" not in content:
    new_func = '''
        function renderDynamicChartInModal(container, result, analysisType) {
            const wrapper = document.createElement('div');
            wrapper.className = 'chart-container';
            wrapper.style.position = 'relative';
            wrapper.style.height = '400px';
            wrapper.style.width = '100%';
            
            const canvas = document.createElement('canvas');
            wrapper.appendChild(canvas);
            
            // Clean container and add canvas
            container.querySelector('.card-content').innerHTML = '';
            container.querySelector('.card-content').appendChild(wrapper);
            
            if (result && result.type === 'kpi') {
                container.querySelector('.card-content').innerHTML = `
                    <div style="text-align:center; padding: 40px;">
                        <div style="font-size: 2em; color: #8b949e;">${result.title}</div>
                        <div style="font-size: 4em; color: #58a6ff; font-weight: bold; margin-top: 20px;">${result.value}</div>
                    </div>
                `;
                return;
            }
            
            if (!result || !result.data || !result.labels) {
                container.querySelector('.card-content').innerHTML = '<div style="color:#f85149; padding:20px;">Insufficient data to render chart</div>';
                return;
            }
            
            const chartType = result.chart_type || 'bar';
            let bgColors, borderColors;
            
            if (chartType === 'pie' || chartType === 'doughnut') {
                bgColors = result.labels.map((_, i) => `hsl(${(i * 360) / result.labels.length}, 70%, 50%)`);
                borderColors = '#0d1117';
            } else {
                bgColors = 'rgba(88, 166, 255, 0.2)';
                borderColors = 'rgba(88, 166, 255, 1)';
            }
            
            const ctx = canvas.getContext('2d');
            window.activeCharts.push(new Chart(ctx, {
                type: chartType,
                data: {
                    labels: result.labels,
                    datasets: [{
                        label: result.title || analysisType,
                        data: result.data,
                        backgroundColor: bgColors,
                        borderColor: borderColors,
                        borderWidth: 1,
                        fill: chartType === 'line' ? true : false
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: (chartType === 'pie' || chartType === 'doughnut') },
                        tooltip: { mode: 'index', intersect: false }
                    },
                    scales: (chartType === 'pie' || chartType === 'doughnut') ? {} : {
                        y: { beginAtZero: true, grid: { color: 'rgba(255,255,255,0.05)' } },
                        x: { grid: { display: false } }
                    }
                }
            }));
        }
'''
    
    # insert before </script>
    content = content.replace('</script>\n</body>', new_func + '\n</script>\n</body>')
    print('Added renderDynamicChartInModal')

with open('business-analytics-dashboard.html', 'w', encoding='utf-8') as f:
    f.write(content)
