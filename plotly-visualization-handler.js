/**
 * Plotly Visualization Handler for DataWhiz
 * Advanced visualizations using Plotly.js: heatmaps, 3D plots, geographic maps, candlestick charts
 */

class PlotlyVisualizationHandler {
    constructor() {
        this.chartInstances = new Map();
        this.colorPalette = [
            '#58a6ff', '#3fb950', '#f85149', '#c9d1d9', '#d29922', 
            '#a371f7', '#ff7b72', '#8b949e', '#f0f6fc', '#6e7681'
        ];
    }

    /**
     * Create heatmap visualization
     */
    createHeatmap(containerId, data, options = {}) {
        const container = document.getElementById(containerId);
        if (!container) {
            console.error(`Container ${containerId} not found`);
            return;
        }

        container.innerHTML = '';

        const {
            xLabels = [],
            yLabels = [],
            values = [],
            title = 'Heatmap',
            colorscale = 'Viridis',
            showScale = true
        } = options;

        const trace = {
            x: xLabels,
            y: yLabels,
            z: values,
            type: 'heatmap',
            colorscale: colorscale,
            showscale: showScale
        };

        const layout = {
            title: {
                text: title,
                font: { color: '#c9d1d9', size: 16 }
            },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            font: { color: '#8b949e' },
            xaxis: { 
                gridcolor: '#30363d',
                linecolor: '#30363d'
            },
            yaxis: { 
                gridcolor: '#30363d',
                linecolor: '#30363d'
            }
        };

        const config = {
            responsive: true,
            displayModeBar: true,
            modeBarButtonsToRemove: ['lasso2d', 'select2d']
        };

        Plotly.newPlot(containerId, [trace], layout, config);
        this.chartInstances.set(containerId, containerId);
    }

    /**
     * Create 3D scatter plot
     */
    create3DScatter(containerId, data, options = {}) {
        const container = document.getElementById(containerId);
        if (!container) return;

        container.innerHTML = '';

        const {
            x = [],
            y = [],
            z = [],
            labels = [],
            title = '3D Scatter Plot',
            markerSize = 5,
            markerColor = null
        } = options;

        const trace = {
            x: x,
            y: y,
            z: z,
            mode: 'markers',
            type: 'scatter3d',
            marker: {
                size: markerSize,
                color: markerColor || this.colorPalette[0],
                line: {
                    color: '#0d1117',
                    width: 0.5
                }
            },
            text: labels,
            hovertemplate: '<b>%{text}</b><br>' +
                          'X: %{x}<br>' +
                          'Y: %{y}<br>' +
                          'Z: %{z}<extra></extra>'
        };

        const layout = {
            title: {
                text: title,
                font: { color: '#c9d1d9', size: 16 }
            },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            font: { color: '#8b949e' },
            scene: {
                xaxis: { gridcolor: '#30363d', linecolor: '#30363d' },
                yaxis: { gridcolor: '#30363d', linecolor: '#30363d' },
                zaxis: { gridcolor: '#30363d', linecolor: '#30363d' },
                bgcolor: 'rgba(0,0,0,0)'
            }
        };

        Plotly.newPlot(containerId, [trace], layout);
        this.chartInstances.set(containerId, containerId);
    }

    /**
     * Create geographic map visualization
     */
    createGeographicMap(containerId, data, options = {}) {
        const container = document.getElementById(containerId);
        if (!container) return;

        container.innerHTML = '';

        const {
            locations = [],
            values = [],
            locationMode = 'country names',
            title = 'Geographic Map',
            colorscale = 'Viridis',
            showScale = true
        } = options;

        const trace = {
            type: 'choropleth',
            locations: locations,
            z: values,
            locationmode: locationMode,
            colorscale: colorscale,
            showscale: showScale,
            marker: {
                line: {
                    color: '#30363d',
                    width: 0.5
                }
            }
        };

        const layout = {
            title: {
                text: title,
                font: { color: '#c9d1d9', size: 16 }
            },
            geo: {
                bgcolor: 'rgba(0,0,0,0)',
                showframe: false,
                showcoastlines: true,
                coastlinecolor: '#30363d',
                showland: true,
                landcolor: '#0d1117',
                showocean: true,
                oceancolor: '#161b22',
                showlakes: true,
                lakecolor: '#161b22',
                showrivers: true,
                rivercolor: '#30363d'
            },
            paper_bgcolor: 'rgba(0,0,0,0)',
            font: { color: '#8b949e' }
        };

        Plotly.newPlot(containerId, [trace], layout);
        this.chartInstances.set(containerId, containerId);
    }

    /**
     * Create candlestick chart for financial data
     */
    createCandlestick(containerId, data, options = {}) {
        const container = document.getElementById(containerId);
        if (!container) return;

        container.innerHTML = '';

        const {
            dates = [],
            open = [],
            high = [],
            low = [],
            close = [],
            title = 'Candlestick Chart',
            volume = null
        } = options;

        const traces = [];

        // Candlestick trace
        traces.push({
            x: dates,
            open: open,
            high: high,
            low: low,
            close: close,
            type: 'candlestick',
            xaxis: 'x',
            yaxis: 'y',
            increasing: { line: { color: '#3fb950' } },
            decreasing: { line: { color: '#f85149' } }
        });

        // Volume bars (if provided)
        if (volume && volume.length > 0) {
            traces.push({
                x: dates,
                y: volume,
                type: 'bar',
                name: 'Volume',
                xaxis: 'x',
                yaxis: 'y2',
                marker: { color: '#58a6ff', opacity: 0.5 }
            });
        }

        const layout = {
            title: {
                text: title,
                font: { color: '#c9d1d9', size: 16 }
            },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            font: { color: '#8b949e' },
            xaxis: {
                gridcolor: '#30363d',
                linecolor: '#30363d',
                rangeslider: { visible: false }
            },
            yaxis: {
                gridcolor: '#30363d',
                linecolor: '#30363d',
                title: 'Price'
            },
            yaxis2: volume ? {
                gridcolor: '#30363d',
                linecolor: '#30363d',
                title: 'Volume',
                overlaying: 'y',
                side: 'right'
            } : undefined
        };

        Plotly.newPlot(containerId, traces, layout);
        this.chartInstances.set(containerId, containerId);
    }

    /**
     * Create advanced time series chart with multiple indicators
     */
    createAdvancedTimeSeries(containerId, data, options = {}) {
        const container = document.getElementById(containerId);
        if (!container) return;

        container.innerHTML = '';

        const {
            dates = [],
            prices = [],
            sma20 = null,
            sma50 = null,
            bbUpper = null,
            bbLower = null,
            rsi = null,
            volume = null,
            title = 'Advanced Time Series'
        } = options;

        const traces = [];

        // Price line
        traces.push({
            x: dates,
            y: prices,
            type: 'scatter',
            mode: 'lines',
            name: 'Price',
            line: { color: '#58a6ff', width: 2 }
        });

        // Moving averages
        if (sma20) {
            traces.push({
                x: dates,
                y: sma20,
                type: 'scatter',
                mode: 'lines',
                name: 'SMA 20',
                line: { color: '#d29922', width: 1, dash: 'dash' }
            });
        }

        if (sma50) {
            traces.push({
                x: dates,
                y: sma50,
                type: 'scatter',
                mode: 'lines',
                name: 'SMA 50',
                line: { color: '#a371f7', width: 1, dash: 'dash' }
            });
        }

        // Bollinger Bands
        if (bbUpper && bbLower) {
            traces.push({
                x: dates,
                y: bbUpper,
                type: 'scatter',
                mode: 'lines',
                name: 'BB Upper',
                line: { color: '#8b949e', width: 1 },
                showlegend: false
            });
            traces.push({
                x: dates,
                y: bbLower,
                type: 'scatter',
                mode: 'lines',
                name: 'BB Lower',
                line: { color: '#8b949e', width: 1 },
                fill: 'tonexty',
                fillcolor: 'rgba(139, 148, 158, 0.1)',
                showlegend: false
            });
        }

        // RSI subplot
        const yaxis2 = rsi ? {
            title: 'RSI',
            overlaying: 'y',
            side: 'right',
            range: [0, 100]
        } : undefined;

        if (rsi) {
            traces.push({
                x: dates,
                y: rsi,
                type: 'scatter',
                mode: 'lines',
                name: 'RSI',
                yaxis: 'y2',
                line: { color: '#ff7b72', width: 2 }
            });
        }

        const layout = {
            title: {
                text: title,
                font: { color: '#c9d1d9', size: 16 }
            },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            font: { color: '#8b949e' },
            xaxis: {
                gridcolor: '#30363d',
                linecolor: '#30363d'
            },
            yaxis: {
                gridcolor: '#30363d',
                linecolor: '#30363d',
                title: 'Price'
            },
            yaxis2: yaxis2,
            hovermode: 'x unified',
            legend: {
                bgcolor: 'rgba(0,0,0,0.8)',
                bordercolor: '#30363d',
                borderwidth: 1
            }
        };

        Plotly.newPlot(containerId, traces, layout);
        this.chartInstances.set(containerId, containerId);
    }

    /**
     * Create correlation heatmap
     */
    createCorrelationHeatmap(containerId, correlationMatrix, options = {}) {
        const {
            title = 'Correlation Matrix',
            colorscale = [[0, '#f85149'], [0.5, '#8b949e'], [1, '#3fb950']]
        } = options;

        const labels = Object.keys(correlationMatrix);
        const values = labels.map(row => 
            labels.map(col => correlationMatrix[row][col] || 0)
        );

        this.createHeatmap(containerId, null, {
            xLabels: labels,
            yLabels: labels,
            values: values,
            title: title,
            colorscale: colorscale
        });
    }

    /**
     * Create 3D surface plot
     */
    create3DSurface(containerId, data, options = {}) {
        const container = document.getElementById(containerId);
        if (!container) return;

        container.innerHTML = '';

        const {
            x = [],
            y = [],
            z = [],
            title = '3D Surface Plot',
            colorscale = 'Viridis'
        } = options;

        const trace = {
            x: x,
            y: y,
            z: z,
            type: 'surface',
            colorscale: colorscale
        };

        const layout = {
            title: {
                text: title,
                font: { color: '#c9d1d9', size: 16 }
            },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            font: { color: '#8b949e' },
            scene: {
                xaxis: { gridcolor: '#30363d', linecolor: '#30363d' },
                yaxis: { gridcolor: '#30363d', linecolor: '#30363d' },
                zaxis: { gridcolor: '#30363d', linecolor: '#30363d' },
                bgcolor: 'rgba(0,0,0,0)'
            }
        };

        Plotly.newPlot(containerId, [trace], layout);
        this.chartInstances.set(containerId, containerId);
    }

    /**
     * Destroy chart instance
     */
    destroyChart(containerId) {
        if (this.chartInstances.has(containerId)) {
            Plotly.purge(containerId);
            this.chartInstances.delete(containerId);
        }
    }

    /**
     * Destroy all charts
     */
    destroyAllCharts() {
        this.chartInstances.forEach((id) => {
            Plotly.purge(id);
        });
        this.chartInstances.clear();
    }
}

// Export for use in other files
window.PlotlyVisualizationHandler = PlotlyVisualizationHandler;

