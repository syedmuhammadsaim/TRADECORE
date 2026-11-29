import os
import sys
from pathlib import Path
import re

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.local')
import django
django.setup()

from django.urls import reverse, NoReverseMatch

tag_pattern = re.compile(r"\{%\s*url\s+'([^']+)'([^%]*)%\}")
found_tags = {}

for root, dirs, files in os.walk(BASE_DIR / 'templates'):
    for f in files:
        if f.endswith('.html'):
            path = os.path.join(root, f)
            with open(path, 'r', encoding='utf-8') as fp:
                content = fp.read()
                matches = tag_pattern.findall(content)
                for name, args in matches:
                    if name not in found_tags:
                        found_tags[name] = []
                    found_tags[name].append((path, args.strip()))

print(f"Total unique named URLs used in templates: {len(found_tags)}")
for name, occurrences in sorted(found_tags.items()):
    args = occurrences[0][1]
    has_params = bool(args)
    if not has_params:
        try:
            url = reverse(name)
            # print(f"[OK] {name} -> {url}")
        except NoReverseMatch as e:
            print(f"[ERROR NO REVERSE] {name} in {[o[0] for o in occurrences]}: {e}")
    else:
        print(f"[PARAMETRIC] {name} (args: {args}) in {occurrences[0][0]}")
