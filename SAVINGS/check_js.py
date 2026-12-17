"""Extract JS from Index.html and check syntax with node."""
import subprocess, re, sys

html = open('Index.html', encoding='utf-8').read()
# Extract all <script> content
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.DOTALL)
js = '\n'.join(scripts)
open('_check_js.js', 'w', encoding='utf-8').write(js)
result = subprocess.run(['node', '--check', '_check_js.js'], capture_output=True, text=True)
if result.returncode == 0:
    print("JS SYNTAX: OK")
else:
    print("JS SYNTAX ERROR:")
    print(result.stderr)
    sys.exit(1)
