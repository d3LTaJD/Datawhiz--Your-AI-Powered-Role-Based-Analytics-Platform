import os

filepath = 'd:/new datawhiz_project/backend/app/core/ai_handler.py'

with open(filepath, 'r', encoding='utf-8') as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    if line.strip() == 'max_tokens=350,':
        break
    new_lines.append(line)

new_content = "".join(new_lines) + """
def generate_ai_chat_response(query: str, context: dict) -> dict:
    top_products = context.get('top_products', [])
    bottom_products = context.get('bottom_products', [])
    geo_data = context.get('geographic_data', {})
    segments = context.get('customer_segments', {})

    top_str = ', '.join([f"{p['name']} ({p.get('sales',0)})" for p in top_products][:5]) or 'N/A'
    bot_str = ', '.join([f"{p['name']} ({p.get('sales',0)})" for p in bottom_products][:5]) or 'N/A'
    geo_str = ', '.join([f"{k}: {v}%" for k, v in geo_data.items()][:8]) or 'N/A'
    seg_str = ', '.join([f"{k}: {v}" for k, v in segments.items()][:5]) or 'N/A'
    
    prompt = f'''<|im_start|>system
You are a Data Analyst AI.
BUSINESS DATA:
- Total Revenue: {context.get('total_revenue', 0)}
- Top Products: {top_str}
- Worst Products: {bot_str}
- Countries: {geo_str}
- Segments: {seg_str}

RULES:
Answer the user's question in 1-2 short sentences.
Then ALWAYS output a JSON array on a new line matching this exact format:
{{"type": "bar", "title": "Chart Title", "labels": ["Label 1", "Label 2"], "data": [10, 20]}}
Types: bar, pie, line, doughnut.
Only use real labels from the BUSINESS DATA above.<|im_end|>
<|im_start|>user
What are my lowest performing products?<|im_end|>
<|im_start|>assistant
Your lowest performing products are Product A and Product B.
{{"type": "bar", "title": "Lowest Performing Products", "labels": ["Product A", "Product B"], "data": [50, 40]}}<|im_end|>
<|im_start|>user
{query}<|im_end|>
<|im_start|>assistant
Here is the analysis based on the data:
{{'''
    try:
        with _model_lock:
            # We enforce JSON generation by prefilling the assistant block!
            response = _llama_instance(
                prompt,
                max_tokens=250,
                temperature=0.2,
                top_p=0.9,
                stop=["<|im_end|>", "<|im_start|>"],
                echo=False
            )
        output_text = response['choices'][0]['text'].strip()
        print(f"[AI Chat] Response RAW:\\n{output_text}")
        
        # We manually re-add the { that we forced the prompt to start with!
        output_text = "{" + output_text
        
        parts = output_text.split("{", 1)
        narrative = "Here is the analysis based on the data."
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
                            clean_labels.append(f"Label {i+1}")
                    except (ValueError, TypeError): continue
                if clean_data:
                    extracted["data"] = clean_data
                    extracted["labels"] = clean_labels
                    chart_config = extracted
                    
        return {"text": narrative, "chart_config": chart_config}
        
    except Exception as e:
        print(f"[AI Chat] Error: {e}")
        return {"text": f"Error processing request.", "chart_config": None}
"""

with open(filepath, 'w', encoding='utf-8') as f:
    f.write(new_content)
    
print("Updated ai_handler forcing JSON compliance!")
