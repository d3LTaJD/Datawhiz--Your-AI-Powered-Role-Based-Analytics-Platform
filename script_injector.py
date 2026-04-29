import re

html_file = 'business-dashboard.html'
html = open(html_file, encoding='utf-8').read()

new_js = """    <script>
        let aiMessageCounter = 0;
        
        function showAICard() {
            const card = document.getElementById('aiBriefingCard');
            if (card) {
                card.style.display = 'block';
            }
        }

        async function sendAIChatMessage() {
            const inputEl = document.getElementById('aiChatInput');
            const btnEl = document.getElementById('sendAiChatBtn');
            const chatWindow = document.getElementById('aiChatWindow');
            const userMsg = inputEl.value.trim();
            
            if (!userMsg) return;
            
            const userBubble = document.createElement('div');
            userBubble.style.cssText = "align-self:flex-end;background:linear-gradient(135deg,#7c3aed,#9333ea);color:white;padding:12px 18px;border-radius:15px;border-top-right-radius:0;max-width:85%;word-wrap:break-word;";
            userBubble.textContent = userMsg;
            chatWindow.appendChild(userBubble);
            
            inputEl.value = '';
            inputEl.disabled = true;
            btnEl.disabled = true;
            btnEl.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
            chatWindow.scrollTop = chatWindow.scrollHeight;

            const tRev = dashboardData.totalRevenue || 0;
            const payload = {
                query: userMsg,
                context: {
                    total_revenue: tRev,
                    total_customers: dashboardData.totalCustomers || 0,
                    top_products: (dashboardData.topProducts || []).slice(0, 3).map(p => ({name: p.name, sales: p.sales})),
                    bottom_products: (dashboardData.topProducts || []).slice(-3).map(p => ({name: p.name, sales: p.sales}))
                }
            };

            const loadingId = 'ai-loading-' + Date.now();
            const aiBubble = document.createElement('div');
            aiBubble.id = loadingId;
            aiBubble.style.cssText = "align-self:flex-start;background:rgba(33,38,45,0.7);border:1px solid rgba(167,139,250,0.3);padding:12px 18px;border-radius:15px;border-top-left-radius:0;max-width:85%;color:#c9d1d9;font-style:italic;";
            aiBubble.innerHTML = "Thinking...";
            chatWindow.appendChild(aiBubble);
            chatWindow.scrollTop = chatWindow.scrollHeight;

            try {
                const res = await fetch('http://localhost:5000/api/ai/chat', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                const container = document.getElementById(loadingId);
                container.style.fontStyle = 'normal';
                
                if (!data.success) {
                    container.innerHTML = `<span style="color:#ef4444;">⚠️ ${data.error || 'AI generation failed.'}</span>`;
                } else {
                    aiMessageCounter++;
                    const canvasId = `aiChart_${aiMessageCounter}`;
                    
                    container.innerHTML = `<div style="margin-bottom:10px;">${data.response.text}</div>`;
                    
                    if (data.response.chart_config) {
                        const chartDiv = document.createElement('div');
                        chartDiv.style.cssText = "width:100%; height:250px; padding-top:10px; border-top:1px solid rgba(167,139,250,0.15);";
                        chartDiv.innerHTML = `<canvas id="${canvasId}"></canvas>`;
                        container.appendChild(chartDiv);
                        
                        setTimeout(() => {
                            const aiCtx = document.getElementById(canvasId).getContext('2d');
                            new Chart(aiCtx, {
                                type: data.response.chart_config.type || 'bar',
                                data: {
                                    labels: data.response.chart_config.labels,
                                    datasets: [{
                                        label: data.response.chart_config.title || 'AI Insight',
                                        data: data.response.chart_config.data,
                                        backgroundColor: ['#a78bfa', '#3fb950', '#58a6ff', '#f0883e', '#e34c26'],
                                        borderRadius: 4
                                    }]
                                },
                                options: {
                                    responsive: true,
                                    maintainAspectRatio: false,
                                    plugins: { legend: { display: data.response.chart_config.type !== 'bar' } }
                                }
                            });
                        }, 50);
                    }
                }
            } catch(e) {
                document.getElementById(loadingId).innerHTML = `<span style="color:#ef4444;">⚠️ System Error: ${e.message}</span>`;
            }
            
            inputEl.disabled = false;
            btnEl.disabled = false;
            btnEl.innerHTML = 'Send';
            inputEl.focus();
            chatWindow.scrollTop = chatWindow.scrollHeight;
        }
    </script>
</body>"""

new_html = html.replace('</body>', new_js)
open(html_file, 'w', encoding='utf-8').write(new_html)
print("Done!")
