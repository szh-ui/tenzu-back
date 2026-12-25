def language_payload(items):
    data = []
    for item in items:
        data.append({
            "code": str(item["code"]),
            "name": str(item["name"]),
            "englishName": str(item["english_name"]),
            "scriptType": str(item["script_type"]),
            "textDirection": str(item["text_direction"]),
            "isDefault": bool(item["is_default"])
        })
    return {"data": data}
