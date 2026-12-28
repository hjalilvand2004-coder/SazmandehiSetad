#!/usr/bin/env python3
"""تبدیل data classهای decompile شده (java) به Kotlin — دقیق با @SerializedName."""
import re, os, glob

SRC = "/tmp/apk-src/sources/ir/sazmandehi/setad/data"
OUT = "/home/z/my-project/download/recruitment-system/mobile-android/app/src/main/java/ir/sazmandehi/setad/data"

def java_to_kt_type(t):
    t = t.strip()
    m = re.match(r"List<(.+)>", t)
    if m: return f"List<{java_to_kt_type(m.group(1))}>"
    m = re.match(r"Map<String, (.+)>", t)
    if m: return f"Map<String, {java_to_kt_type(m.group(1))}>"
    return {"String": "String", "int": "Int", "double": "Double", "boolean": "Boolean",
            "float": "Float", "long": "Long"}.get(t, t)

def nullable(t):
    # انواع nullable: فقط نوع‌های object (String/Dto/Double/...) با default null → در java decompiled final field؛ از annotationهای Json نتوانیم بفهمیم → خواندن از constructor؟
    return t

results = {}
for f in sorted(glob.glob(os.path.join(SRC, "*.java"))):
    base = os.path.basename(f)
    name = base[:-5]
    if name in ("Api", "ApiService", "Session", "R"):
        continue
    src = open(f, encoding="utf-8").read()
    # فقط data classها
    if "private final" not in src:
        continue
    fields = []
    lines = src.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        sm = re.match(r'@SerializedName\("([^"]+)"\)', line)
        if sm:
            # فیلد در خط بعد (یا همان‌جا continuation)
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            fm = re.match(r'(?:private|public)\s+final\s+(.+?)\s+(\w+);', lines[j].strip())
            if fm:
                fields.append((sm.group(1), java_to_kt_type(fm.group(1)), fm.group(2)))
                i = j
        else:
            fm = re.match(r'(?:private|public)\s+final\s+(.+?)\s+(\w+);', line)
            if fm and not line.startswith("@"):
                fields.append((None, java_to_kt_type(fm.group(1)), fm.group(2)))
        i += 1
    results[name] = fields

# تولید Kotlin
os.makedirs(OUT, exist_ok=True)
out = ['package ir.sazmandehi.setad.data', '', 'import com.google.gson.annotations.SerializedName', '']
obj_classes = []
for name, fields in results.items():
    if not fields:
        continue
    lines = [f'data class {name}(']
    for sn, jt, fname in fields:
        is_ref = jt in ("String",) or jt.startswith("List<") or jt.startswith("Map<") or (jt[0].isupper())
        # nullable برای نوع‌های رفرنس با @SerializedName که در response ممکن مفقود باشند؟
        # برای bodies (ثابت) non-null؛ برای DTOها nullable برای رفرنس‌های تو در تو
        ktype = jt
        if sn:
            lines.append(f'    @SerializedName("{sn}") val {fname}: {ktype},')
        else:
            lines.append(f'    val {fname}: {ktype},')
    lines[-1] = lines[-1].rstrip(',')
    lines.append(')')
    obj_classes.append("\n".join(lines))

open(os.path.join(OUT, "Models.kt"), "w", encoding="utf-8").write("\n\n".join(obj_classes) + "\n")
print("written", len(obj_classes), "classes")
for n, f in results.items():
    if f:
        print(n, "->", len(f), "fields")
