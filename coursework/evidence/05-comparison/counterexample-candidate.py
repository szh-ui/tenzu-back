def language_payload(items):
    if not items:
        return {"data": []}
    
    data = []
    for item in items:
        data.append({
            "code": item["code"],
            "name": item["name"],
            "english_name": item["english_name"],
            "script_type": item["script_type"],
            "text_direction": item["text_direction"],
            "is_default": item["is_default"],
            "source": item["source"]
        })
    
    return {"data": data}
