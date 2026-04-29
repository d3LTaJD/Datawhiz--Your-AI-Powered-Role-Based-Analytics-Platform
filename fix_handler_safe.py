import os

target_path = 'backend/app/core/ai_handler.py'

if not os.path.exists(target_path):
    # Fallback if I'm in the wrong CWD
    target_path = 'app/core/ai_handler.py'

content = open(target_path, encoding='utf-8').read()
start_marker = 'def generate_ai_chat_response'
end_pos = content.find(start_marker)

if end_pos == -1:
    print("Could not find function start marker.")
    exit(1)

# Keep everything before the function
new_content = content[:end_pos]

# Add the clean single function
new_func = """def generate_ai_chat_response(query: str, context: dict) -> dict:
    top_products = context.get('top_products', [])
    bottom_products = context.get('bottom_products', [])
    geo_data = context.get('geographic_data', {})
    segments = context.get('customer_segments', {})

    top_str = ', '.join([f"{p['name']} ({p.get('sales',0)})" for p in top_products][:5]) or 'N/A'
    bot_str = ', '.join([f"{p['name']} ({p.get('sales',0)})" for p in bottom_products][:5]) or 'N/A'
    geo_str = ', '.join([f"{k}: {v}%" for k, v in geo_data.items()][:8]) or 'N/A'
    seg_str = ', '.join([f"{k}: {v}" for k, v in segments.items()][:5]) or 'N/A'
    
    prompt = f\"\"\"<|im_start|>system
You are a Data Analyst AI. Answer the user question based ONLY on the provided data.
You MUST output your answer in two parts:
1. A short textual description (1-2 sentences).
2. A valid JSON chart configuration.

BUSINESS DATA:
- Total Revenue: {context.get('total_revenue', 0)}
- Top Products: {top_str}
- Worst Products: {bot_str}
- Countries: {geo_str}
- Segments: {seg_str}

**STRICT OUTPUT FORMAT:**
Textual answer here.
{{"type": "bar", "title": "Chart Title", "labels": ["Label 1", "Label 2"], "data": [10, 20]}}

**EXAMPLES:**
User: Best countries?
Output:
The best countries are UK and France.
{{"type": "pie", "title": "Top Countries", "labels": ["UK", "France"], "data": [85, 2]}}
<|im_end|>
<|im_start|>user
{query}<|im_end|>
<|im_start|>assistant
\"\"\"
    try:
        with _model_lock:
            if not _llama_instance:
                return {"text": "AI is still loading...", "chart_config": None}
                
            _llama_instance.reset()
            response = _llama_instance(
                prompt,
                max_tokens=300,
                temperature=0.1,
                top_p=0.9,
                stop=["<|im_end|>", "<|im_start|>"],
                echo=False
            )
            
        output_text = response['choices'][0]['text'].strip()
        print(f"[AI Chat] Response RAW:\\n{output_text}")
        
        # Split text from JSON
        parts = output_text.split("{", 1)
        narrative = parts[0].strip() or "Analysis complete."
        chart_config = None
        
        if len(parts) > 1:
            json_str = "{" + parts[1]
            extracted = _extract_json_from_text(json_str)
            if extracted and "data" in extracted:
                if extracted.get("type") not in ["bar", "pie", "line", "doughnut"]:
                    extracted["type"] = "bar"
                
                clean_data = []
                clean_labels = []
                input_labels = extracted.get("labels", [])
                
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
                    extracted["labels"] = clean_labels
                    chart_config = extracted
                    
        return {"text": narrative, "chart_config": chart_config}
        
    except Exception as e:
        print(f"[AI Chat] Error: {e}")
        return {"text": "Sorry, I had trouble processing that request.", "chart_config": None}
"""

with open(target_path, 'w', encoding='utf-8') as f:
    f.write(new_content + new_func)

print("SUCCESS: ai_handler.py rewritten cleanly.")
