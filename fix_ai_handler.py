import os

filepath = 'd:/new datawhiz_project/backend/app/core/ai_handler.py'

with open(filepath, 'r', encoding='utf-8') as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    if line.strip() == 'max_tokens=350,':
        break
    new_lines.append(line)

new_content = ''.join(new_lines) + '''
def generate_ai_chat_response(query: str, context: dict) -> dict:
    top_products = context.get('top_products', [])
    bottom_products = context.get('bottom_products', [])
    geo_data = context.get('geographic_data', {})
    segments = context.get('customer_segments', {})
    trends = context.get('monthly_trends', [])

    top_str = ', '.join([f"{p['name']} ({p.get('sales',0)})" for p in top_products][:5]) or 'N/A'
    bot_str = ', '.join([f"{p['name']} ({p.get('sales',0)})" for p in bottom_products][:5]) or 'N/A'
    geo_str = ', '.join([f"{k}: {v}%" for k, v in geo_data.items()][:8]) or 'N/A'
    seg_str = ', '.join([f"{k}: {v}" for k, v in segments.items()][:5]) or 'N/A'
    
    prompt = f"""<|im_start|>system
You are a Data Analyst AI. Answer ONLY from the data below. Use real names and numbers.

BUSINESS DATA:
- Total Revenue: {context.get('total_revenue', 0)}
- Total Profit: {context.get('total_profit', 0)}
- Total Customers: {context.get('total_customers', 0)}
- Avg Order Value: {context.get('avg_order_value', 0)}

TOP PRODUCTS: {top_str}
WORST PRODUCTS: {bot_str}
COUNTRIES (by % share): {geo_str}
CUSTOMER SEGMENTS: {seg_str}

INSTRUCTIONS:
1. Write a 1-3 sentence answer using REAL data above.
2. Then output a JSON chart object on a new line. Use REAL labels from the data.
JSON format: {{"type":"bar","title":"Chart Title","labels":["Real Label 1","Real Label 2"],"data":[number1,number2]}}
Type can be: bar, pie, line, doughnut.
Use ONLY real names from the data. NO placeholders like Country1 or Item1.
<|im_end|>
<|im_start|>user
{query}
<|im_end|>
<|im_start|>assistant
"""
    try:
        with _model_lock:
            _llama_instance.reset()
            response = _llama_instance(
                prompt,
                max_tokens=350,
                temperature=0.3,
                top_p=0.9,
                stop=["<|im_end|>", "<|im_start|>"],
                echo=False
            )
        output_text = response['choices'][0]['text'].strip()
        print(f"[AI Chat] Response:\\n{output_text}")
        
        parts = output_text.split("{", 1)
        narrative = parts[0].strip()
        chart_config = None
        
        if len(parts) > 1:
            json_str = "{" + parts[1]
            extracted = _extract_json_from_text(json_str)
            if extracted and "data" in extracted:
                if extracted.get("type") not in ["bar", "pie", "line", "doughnut"]:
                    extracted["type"] = "bar"
                clean_data = []
                clean_labels = []
                for i, val in enumerate(extracted["data"]):
                    try:
                        v = str(val).replace(',', '').replace('$', '').replace('€', '').replace('£', '').strip()
                        clean_data.append(float(v))
                        if i < len(extracted.get("labels", [])):
                            clean_labels.append(str(extracted["labels"][i]))
                        else:
                            clean_labels.append(f"Item {i+1}")
                    except (ValueError, TypeError): continue
                if clean_data:
                    extracted["data"] = clean_data
                    extracted["labels"] = clean_labels
                    chart_config = extracted
                    
        if not narrative and not chart_config:
            return {"text": "I could not analyze this request.", "chart_config": None}
            
        return {"text": narrative, "chart_config": chart_config}
        
    except Exception as e:
        print(f"[AI Chat] Error: {e}")
        return {"text": f"Error: {e}", "chart_config": None}
'''

with open(filepath, 'w', encoding='utf-8') as f:
    f.write(new_content)
    
print("Fixed successfully!")
