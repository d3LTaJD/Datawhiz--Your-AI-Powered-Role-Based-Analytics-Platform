import os
import threading
import time

# Singleton model manager - loads the model once and reuses it
_llama_instance = None
_model_lock = threading.Lock()
_model_loading = False
_model_ready = False
_model_error = None

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'models', 'llama3_8b.gguf')
MODEL_PATH = os.path.normpath(MODEL_PATH)

def get_model_status():
    """Return current model status for the frontend."""
    return {
        'ready': _model_ready,
        'loading': _model_loading,
        'error': _model_error,
        'model_exists': os.path.exists(MODEL_PATH)
    }

def load_model_background():
    """Load the model in a background thread so the app doesn't freeze on startup."""
    global _llama_instance, _model_loading, _model_ready, _model_error
    with _model_lock:
        if _model_ready or _model_loading:
            return
        _model_loading = True

    try:
        print(f"[AI] Loading model from: {MODEL_PATH}")
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(f"Model not found at {MODEL_PATH}. Run prepare_ai.py first.")

        from llama_cpp import Llama
        _llama_instance = Llama(
            model_path=MODEL_PATH,
            n_ctx=2048,        # Context window - keep small for speed
            n_threads=4,       # Use 4 CPU threads
            n_gpu_layers=0,    # Pure CPU (works on any laptop)
            verbose=False,     # Suppress llama.cpp spam
        )
        _model_ready = True
        _model_error = None
        print("[AI] SUCCESS: Local AI Model loaded and ready!")
    except Exception as e:
        _model_ready = False
        _model_error = str(e)
        print(f"[AI] ERROR: Model load failed: {e}")
    finally:
        _model_loading = False

def initialize_ai():
    """Start loading the AI model in the background when app boots."""
    if not os.path.exists(MODEL_PATH):
        print("[AI] Model file not found - AI features disabled.")
        return
    t = threading.Thread(target=load_model_background, daemon=True)
    t.start()

def generate_business_narrative(metrics: dict) -> str:
    """
    Takes a dictionary of business metrics and generates a natural language
    executive summary using the local LLM.
    """
    if not _model_ready:
        return None

    # Build a structured prompt from the metrics
    total_revenue = metrics.get('total_revenue', 0)
    total_profit = metrics.get('total_profit', 0)
    total_customers = metrics.get('total_customers', 0)
    total_products = metrics.get('total_products', 0)
    avg_order_value = metrics.get('avg_order_value', 0)
    profit_margin = metrics.get('profit_margin', 0)
    top_country = metrics.get('top_country', 'N/A')
    top_country_share = metrics.get('top_country_share', 0)
    top_products = metrics.get('top_products', [])[:3]
    peak_month = metrics.get('peak_month', 'N/A')

    top_product_lines = "\n".join([f"  - {p['name']}: ${p['sales']:,.0f}" for p in top_products]) if top_products else "  - No product data available"

    prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>

You are a senior business analyst. Your job is to write concise, direct, 3-paragraph executive briefings based on sales data.
Keep it under 200 words. Write in professional English. No bullet points. Paragraphs only.<|eot_id|><|start_header_id|>user<|end_header_id|>

Write an executive briefing for the following business data:

- Total Revenue: ${total_revenue:,.0f}
- Total Profit: ${total_profit:,.0f} ({profit_margin:.1f}% margin)
- Number of Customers: {total_customers:,}
- Products Sold: {total_products:,}
- Avg Revenue per Customer: ${avg_order_value:,.0f}
- Dominant Market: {top_country} ({top_country_share:.1f}% of revenue)
- Peak Sales Period: {peak_month}
- Top 3 Revenue Products:
{top_product_lines}

Write the executive briefing now:<|eot_id|><|start_header_id|>assistant<|end_header_id|>
"""

    try:
        with _model_lock:
            _llama_instance.reset()
            response = _llama_instance(
                prompt,
                max_tokens=300,
                temperature=0.6,
                top_p=0.9,
                stop=["<|eot_id|>", "<|start_header_id|>"],
                echo=False
            )
        text = response['choices'][0]['text'].strip()
        return text
    except Exception as e:
        print(f"[AI] Generation error: {e}")
        return None

import json
import re

def _extract_json_from_text(text: str) -> dict:
    """Robust JSON extractor to handle LLM quirks like trailing commas and broken formatting."""
    # Find anything that looks like JSON structure
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if not match:
        return None
        
    json_str = match.group(0)
    
    # Try normal parse first
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        pass
        
    # Apply robust fixes
    try:
        # Strip misplaced currency symbols (Dollar, Euro, Pound, Yen, Rupee, etc.) and formatting inside JSON arrays
        json_str = re.sub(r'[$€£¥₹₽₩₪₫฿₺₾]\s*([0-9,]+)', lambda m: m.group(1).replace(',', ''), json_str)
        # Fix trailing commas: Remove commas before closing brackets
        json_str = re.sub(r',\s*\}', '}', json_str)
        json_str = re.sub(r',\s*\]', ']', json_str)
        # Fix single quotes to double quotes (caution: breaks if single quote is inside string)
        json_str = json_str.replace("'", '"')
        
        # Try again
        return json.loads(json_str)
    except Exception as e:
        print(f"[AI] Failed to rescue JSON: {e}\nRaw fallback string: {json_str}")
        return None

def generate_ai_visualization(metrics: dict) -> dict:
    """
    Takes business metrics and generates a custom Chart.js visualization config
    relying on the local AI model. Uses a robust fallback if it fails.
    """
    # Pre-process top products
    top_products = metrics.get("top_products", [])[:3]
    default_labels = [str(p.get("name", "Unknown")) for p in top_products] if top_products else ["A", "B", "C"]
    default_data = [float(p.get("sales", 0)) for p in top_products] if top_products else [0, 0, 0]
    
    default_config = {
        "type": "bar",
        "title": "Top Selling Products",
        "labels": default_labels,
        "data": default_data,
        "reasoning": "Standard product performance chart."
    }
    
    if not _model_ready:
        return default_config

    prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>

You are an expert data visualization AI. 
Your objective is to pick the MOST INTERESTING numeric metric from the user's data and create a chart for it.
Respond ONLY with a raw, valid JSON object. No explanation, no markdown ticks.
JSON schema required:
{{
  "type": "bar",
  "title": "Short descriptive title",
  "labels": ["Label1", "Label2"],
  "data": [100, 200],
  "reasoning": "Why this chart is interesting."
}}
CRITICAL RULES: 
- The "data" array MUST contain ONLY raw integers or floats (e.g., [100, 200]). 
- NEVER put strings, commas, or $ signs inside the "data" array!<|eot_id|><|start_header_id|>user<|end_header_id|>

Here is the business data:
- Revenue: {metrics.get('total_revenue', 0)}
- Customers: {metrics.get('total_customers', 0)}
- Top Market: {metrics.get('top_country', 'N/A')}
- Peak Month: {metrics.get('peak_month', 'N/A')}
- Top Products: {', '.join([p['name'] for p in top_products])}

Output ONLY valid JSON.<|eot_id|><|start_header_id|>assistant<|end_header_id|>
{{"""
    try:
        with _model_lock:
            _llama_instance.reset()
            response = _llama_instance(
                prompt,
                max_tokens=200,
                temperature=0.2, # low temp for better formatting
                top_p=0.9,
                stop=["<|eot_id|>", "<|start_header_id|>"],
                echo=False
            )
        text = "{" + response['choices'][0]['text'].strip()
        print(f"[AI] Raw visualization output: {text}")
        
        extracted = _extract_json_from_text(text)
        if extracted and all(k in extracted for k in ["type", "title", "labels", "data"]):
            # Normalize and safeguard data types
            if extracted["type"] not in ["bar", "pie", "line", "doughnut"]:
                extracted["type"] = "bar"
                
            clean_data = []
            clean_labels = []
            for i, val in enumerate(extracted["data"]):
                try:
                    val_str = str(val).replace(',', '').replace('$', '').replace('€', '').replace('£', '').strip()
                    clean_data.append(float(val_str))
                    
                    if i < len(extracted.get("labels", [])):
                        clean_labels.append(str(extracted["labels"][i]))
                    else:
                        clean_labels.append(f"Metric {i+1}")
                except (ValueError, TypeError):
                    continue
            
            if not clean_data:
                print("[AI] Data array contained no valid numbers. Falling back.")
                return default_config
                
            extracted["data"] = clean_data
            extracted["labels"] = clean_labels
            return extracted
            
        print("[AI] Falling back to default chart config...")
        return default_config
        
    except Exception as e:
        print(f"[AI] Visualization generation error: {e}")
        return default_config


def generate_ai_chat_response(query: str, context: dict) -> dict:
    kpis = context.get('kpis', {})
    schema = context.get('schema', {})
    widgets = context.get('widgets', [])
    sample_rows = context.get('sample_rows', [])
    total_rows = context.get('total_rows', 0)

    # Build rich KPI string with ALL KPIs
    kpi_str = ', '.join([f"{k}: {v}" for k, v in list(kpis.items())[:8]]) or 'N/A'
    
    # Data Sample for the AI
    sample_str = "No sample data available"
    if sample_rows:
        sample_str = "\n".join([str(row) for row in sample_rows])
    
    # Build DETAILED schema string showing actual column names, not just counts
    schema_parts = []
    for category, columns in schema.items():
        if columns:
            col_names = ', '.join(columns[:10])  # Show up to 10 column names per category
            schema_parts.append(f"{category}: [{col_names}]")
    schema_str = '; '.join(schema_parts) or 'N/A'
    
    # Extract ALL widget summaries with real data samples
    widget_details = []
    for w in widgets[:6]:
        w_title = w.get('title', '')
        w_type = w.get('type', '')
        w_labels = w.get('top_labels', [])[:8]
        w_values = w.get('top_values', [])[:8]
        if w_labels and w_values:
            pairs = [f"{l}: {v}" for l, v in zip(w_labels, w_values)]
            widget_details.append(f"'{w_title}' ({w_type}): {', '.join(pairs)}")
        else:
            widget_details.append(f"'{w_title}' ({w_type})")
    widget_str = '\n'.join([f"  - {wd}" for wd in widget_details]) or 'N/A'
    
    prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>

You are a Data Analyst AI. Answer the user question based ONLY on the provided data.
Provide a short 1-2 sentence description, immediately followed by a JSON chart configuration.
Use REAL data values from the widgets and KPIs below. 

DATASET OVERVIEW:
- Total Records: {total_rows:,}
- Columns: {schema_str}

RAW DATA SAMPLE (First 5 Rows):
{sample_str}

DASHBOARD WIDGETS (Current Visuals):
{widget_str}

RULES:
1. ALWAYS generate a chart if the data exists in the sample rows or widgets.
2. NEVER say "I don't see information about X" if X is a column name in the schema or visible in the raw sample.
3. If the user asks about "best" or "top" products/items, use the values from the categorical widgets.
4. JSON formats: 
   - Standard (bar/pie/line): {{"type": "bar", "title": "...", "labels": ["A", "B"], "data": [10, 20]}}
   - Scatter: {{"type": "scatter", "title": "...", "x_label": "X Axis", "y_label": "Y Axis", "data": [{{"x": 10, "y": 20}}, {{"x": 15, "y": 25}}]}}
5. Use Scatter plots when the user asks for correlations or comparing two numeric metrics.

**EXAMPLE 1 (Bar):**
User: What are the best products?
Output:
Based on the data, here are the top performing products.
{{"type": "bar", "title": "Top Products", "labels": ["Prod 1", "Prod 2"], "data": [500, 400]}}

**EXAMPLE 2 (Scatter):**
User: Is there a correlation between price and quantity?
Output:
Here is the scatter analysis showing the relationship between price and quantity.
{{"type": "scatter", "title": "Price vs Quantity", "x_label": "Price", "y_label": "Quantity", "data": [{{"x": 10, "y": 2}}, {{"x": 20, "y": 5}}]}}<|eot_id|><|start_header_id|>user<|end_header_id|>

{query}<|eot_id|><|start_header_id|>assistant<|end_header_id|>
"""
    try:
        with _model_lock:
            if not _llama_instance:
                return {"text": "AI is still loading...", "chart_config": None}
                
            _llama_instance.reset()
            response = _llama_instance(
                prompt,
                max_tokens=400,
                temperature=0.2,
                top_p=0.9,
                stop=["<|eot_id|>", "<|start_header_id|>"],
                echo=False
            )
            
        output_text = response['choices'][0]['text'].strip()
        print(f"[AI Chat] Response RAW:\n{output_text}")
        
        # Split text from JSON
        parts = output_text.split("{", 1)
        narrative = parts[0].strip() or "Analysis complete."
        chart_config = None
        
        if len(parts) > 1:
            json_str = "{" + parts[1]
            extracted = _extract_json_from_text(json_str)
            if extracted and "data" in extracted:
                chart_type = extracted.get("type", "bar")
                if chart_type not in ["bar", "pie", "line", "doughnut", "scatter"]:
                    extracted["type"] = "bar"
                    chart_type = "bar"
                
                clean_data = []
                clean_labels = []
                input_labels = extracted.get("labels", [])
                
                # If scatter, we expect a list of {x, y} objects. No labels needed.
                if chart_type == 'scatter':
                    for val in extracted["data"]:
                        if isinstance(val, dict) and 'x' in val and 'y' in val:
                            try:
                                clean_data.append({
                                    'x': float(str(val['x']).replace(',', '').replace('$', '')),
                                    'y': float(str(val['y']).replace(',', '').replace('$', ''))
                                })
                            except: continue
                else:
                    # Standard flat data processing
                    for i, val in enumerate(extracted["data"]):
                        try:
                            v_str = str(val).replace(',', '').replace('$', '').strip()
                            clean_data.append(float(v_str))
                            if i < len(input_labels):
                                clean_labels.append(str(input_labels[i]))
                            else:
                                clean_labels.append(f"Item {i+1}")
                        except:
                            continue
                
                if clean_data:
                    extracted["data"] = clean_data
                    if chart_type != 'scatter':
                        extracted["labels"] = clean_labels
                    chart_config = extracted
                    
        return {"text": narrative, "chart_config": chart_config}
        
    except Exception as e:
        print(f"[AI Chat] Error: {e}")
        return {"text": "Sorry, I had trouble processing that request.", "chart_config": None}


def generate_pdf_report_content(kpis: list, widgets: list, schema: dict, total_rows: int, sample_rows: list) -> dict:
    """Generate comprehensive AI-powered content for a PDF report using the LLM."""
    
    # Build rich context for the AI
    kpi_str = '\n'.join([f"  - {kpi.get('label', 'N/A')}: {kpi.get('value', 'N/A')}" for kpi in kpis])
    
    schema_parts = []
    for category, columns in schema.items():
        if columns:
            schema_parts.append(f"  - {category}: {', '.join(columns[:8])}")
    schema_str = '\n'.join(schema_parts) or '  - No schema available'
    
    widget_summaries = []
    for w in widgets[:6]:
        title = w.get('title', '')
        wtype = w.get('type', '')
        labels = w.get('labels', [])[:5]
        data = w.get('data', [])[:5]
        desc = w.get('description', '')
        pairs = [f"{l}: {v}" for l, v in zip(labels, data)] if labels and data else []
        widget_summaries.append(f"  - {title} ({wtype}): {', '.join(pairs)}")
    widget_str = '\n'.join(widget_summaries) or '  - No widgets available'
    
    sample_str = ''
    if sample_rows:
        for row in sample_rows[:3]:
            sample_str += f"  {row}\n"
    
    report = {
        'executive_summary': '',
        'key_findings': [],
        'widget_insights': {},
        'recommendations': '',
        'data_quality_notes': ''
    }
    
    # --- 1. Generate Executive Summary ---
    exec_prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>

You are a senior business intelligence analyst writing an executive summary for a quarterly business report.
Write exactly 3 detailed paragraphs. Be specific with numbers. Use professional business English.
Do NOT use bullet points. Paragraphs only. No markdown formatting.<|eot_id|><|start_header_id|>user<|end_header_id|>

Write an executive summary based on this business data:

DATASET: {total_rows:,} total records
KPIs:
{kpi_str}

DATA COLUMNS:
{schema_str}

DASHBOARD VISUALIZATIONS:
{widget_str}

SAMPLE DATA:
{sample_str}<|eot_id|><|start_header_id|>assistant<|end_header_id|>
"""
    
    try:
        with _model_lock:
            if _llama_instance:
                _llama_instance.reset()
                response = _llama_instance(
                    exec_prompt,
                    max_tokens=500,
                    temperature=0.3,
                    top_p=0.9,
                    stop=["<|eot_id|>", "<|start_header_id|>"],
                    echo=False
                )
                report['executive_summary'] = response['choices'][0]['text'].strip()
                print(f"[AI Report] Executive summary generated ({len(report['executive_summary'])} chars)")
    except Exception as e:
        print(f"[AI Report] Executive summary error: {e}")
        report['executive_summary'] = "Executive summary generation is currently unavailable."
    
    # --- 2. Generate Key Findings ---
    findings_prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>

You are a data analyst. Based on the data below, list exactly 5 key business findings.
Each finding must be ONE sentence with a specific number or percentage.
Format: one finding per line, no numbering, no bullets, no dashes.<|eot_id|><|start_header_id|>user<|end_header_id|>

KPIs:
{kpi_str}

VISUALIZATIONS:
{widget_str}<|eot_id|><|start_header_id|>assistant<|end_header_id|>
"""
    
    try:
        with _model_lock:
            if _llama_instance:
                _llama_instance.reset()
                response = _llama_instance(
                    findings_prompt,
                    max_tokens=300,
                    temperature=0.2,
                    top_p=0.9,
                    stop=["<|eot_id|>", "<|start_header_id|>"],
                    echo=False
                )
                raw = response['choices'][0]['text'].strip()
                findings = [f.strip().lstrip('0123456789.-) ') for f in raw.split('\n') if f.strip() and len(f.strip()) > 10]
                report['key_findings'] = findings[:5]
                print(f"[AI Report] Generated {len(report['key_findings'])} key findings")
    except Exception as e:
        print(f"[AI Report] Key findings error: {e}")
    
    # --- 3. Generate per-widget insights ---
    for w in widgets[:6]:
        title = w.get('title', 'Chart')
        labels = w.get('labels', [])[:8]
        data = w.get('data', [])[:8]
        wtype = w.get('type', 'bar')
        
        if not labels or not data:
            continue
        
        pairs = [f"{l}: {v}" for l, v in zip(labels, data)]
        
        insight_prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>

You are a data analyst. Write a 2-sentence insight about this chart data.
Be specific with numbers. No bullet points.<|eot_id|><|start_header_id|>user<|end_header_id|>

Chart: {title} (Type: {wtype})
Data: {', '.join(pairs)}<|eot_id|><|start_header_id|>assistant<|end_header_id|>
"""
        
        try:
            with _model_lock:
                if _llama_instance:
                    _llama_instance.reset()
                    response = _llama_instance(
                        insight_prompt,
                        max_tokens=150,
                        temperature=0.2,
                        top_p=0.9,
                        stop=["<|eot_id|>", "<|start_header_id|>"],
                        echo=False
                    )
                    insight = response['choices'][0]['text'].strip()
                    report['widget_insights'][title] = insight
                    print(f"[AI Report] Insight for '{title}': {len(insight)} chars")
        except Exception as e:
            print(f"[AI Report] Widget insight error for '{title}': {e}")
    
    # --- 4. Generate Recommendations ---
    rec_prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>

You are a business strategy consultant. Based on the data, write exactly 3 actionable business recommendations.
Each recommendation should be 1-2 sentences. Use professional language. No numbering or bullets.<|eot_id|><|start_header_id|>user<|end_header_id|>

KPIs:
{kpi_str}

Key Charts:
{widget_str}<|eot_id|><|start_header_id|>assistant<|end_header_id|>
"""
    
    try:
        with _model_lock:
            if _llama_instance:
                _llama_instance.reset()
                response = _llama_instance(
                    rec_prompt,
                    max_tokens=300,
                    temperature=0.3,
                    top_p=0.9,
                    stop=["<|eot_id|>", "<|start_header_id|>"],
                    echo=False
                )
                report['recommendations'] = response['choices'][0]['text'].strip()
                print(f"[AI Report] Recommendations generated ({len(report['recommendations'])} chars)")
    except Exception as e:
        print(f"[AI Report] Recommendations error: {e}")
        report['recommendations'] = "Recommendations generation is currently unavailable."
    
    # --- 5. Data Quality Notes (non-AI, computed) ---
    notes = []
    notes.append(f"Dataset contains {total_rows:,} records across {len(schema)} data categories.")
    col_count = sum(len(v) for v in schema.values())
    notes.append(f"Total of {col_count} columns analyzed and classified.")
    report['data_quality_notes'] = ' '.join(notes)
    
    return report
