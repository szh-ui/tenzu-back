def language_payload(items):
    data = []
    for item in items:
        data.append({
            "code": item["code"],
            "name": item["name"],
            "englishName": item["english_name"],
            "scriptType": item["script_type"],
            "textDirection": item["text_direction"],
            "isDefault": item["is_default"],
            "source": item["source"]
        })
    return {"data": data}
