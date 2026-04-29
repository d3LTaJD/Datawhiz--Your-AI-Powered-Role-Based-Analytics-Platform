def generate_ai_chat_response(query: str, context: dict) -> dict:
    top_p = [p['name'] for p in context.get('top_products', [])]
    bot_p = [p['name'] for p in context.get('bottom_products', [])]
    
    prompt = f"""<|im_start|>system
You are a brilliant Data Analyst AI. 
Answer the user's question concisely based on the following business data:
- Revenue: {context.get('total_revenue', 0)}
- Customers: {context.get('total_customers', 0)}
- Top Market: {context.get('top_country', 'N/A')}
- Best Products: {', '.join(top_p)}
- Worst Products: {', '.join(bot_p)}

First, write a 1-3 sentence textual answer. 
Then, output a raw JSON visualization matching their query on a new line. Try to make it fit what they asked!
JSON Schema:
{{
  "type": "bar",
  "title": "Query Chart",
  "labels": ["Item1", "Item2"],
  "data": [10, 20]
}}
CRITICAL: Give ONLY text followed by the raw JSON object. No markdown ticks.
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
        print(f"[AI Chat] Response:\n{output_text}")
        
        # separate text from json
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
                            clean_labels.append(f"M {i+1}")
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
