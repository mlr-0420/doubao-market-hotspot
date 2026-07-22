import os, json
base = os.getcwd()
collect_path = os.path.join(base, 'scripts', 'collect_utils.py')
with open(collect_path, 'r', encoding='utf-8') as f:
    code = f.read()
# 1. 在 generate_report_json 的 return 前插入清单生成调用
old = 'json.dump(report, f, ensure_ascii=False, indent=2)\n    return str(filepath)'
new = 'json.dump(report, f, ensure_ascii=False, indent=2)\n    generate_manifest()\n    return str(filepath)'
code = code.replace(old, new)
# 2. 在 __main__ 块前添加 generate_manifest 函数
m = 'if __name__ == "__main__":'
f = '''

def generate_manifest():
    mf = REPORTS_DIR / "index.json"
    fl = sorted([f for f in os.listdir(str(REPORTS_DIR)) if f.endswith(".json") and not f.startswith("index.")])
    with open(str(mf), "w", encoding="utf-8") as fh:
        json.dump({"files": fl, "count": len(fl), "updated": datetime.now().isoformat()}, fh, ensure_ascii=False, indent=2)

''' + m
code = code.replace(m, f)
with open(collect_path, 'w', encoding='utf-8') as fh:
    fh.write(code)
print('OK')
