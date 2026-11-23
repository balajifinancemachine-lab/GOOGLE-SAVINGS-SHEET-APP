import os
import re
import urllib.request

folders = [
    ('root', '1o_9bihytNOTwGg3O7P1svIkt6PZlbfQP'),
    ('Dilip 2026', '19WvyyvUe03ZW-7ChONC4HB_SHV1BBfpO')
]

found = {}
for f_name, f_id in folders:
    url = f'https://drive.google.com/drive/folders/{f_id}'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    html = urllib.request.urlopen(req).read().decode('utf-8', errors='ignore')
    
    # Pattern to match: [[null,"ID"],null,null,null,"MIME", ... [[["NAME"
    pattern = r'\[\[null,"([a-zA-Z0-9_-]{25,})"\][^]]*?"(application/vnd\.google-apps\.spreadsheet)"[^"]*?"([^"]+)"'
    matches = re.findall(r'\[\[null,"([a-zA-Z0-9_-]{25,})"\](?:(?!\[\[null).)*?application/vnd\.google-apps\.spreadsheet(?:(?!\[\[null).)*?\[\[\["([^"]+)"', html)
    print(f'=== Folder: {f_name} ===')
    for doc_id, name in matches:
        print(f'  ID: {doc_id} | Name: {name}')
        found[name] = doc_id

print('Total spreadsheets identified:', len(found))

# Also download any that aren't downloaded yet
out_dir = r'C:\Users\JMD\Documents\google savings\FINANCE'
for name, doc_id in found.items():
    clean_name = re.sub(r'[\\/*?:"<>|]', '_', name) + '.xlsx'
    out_path = os.path.join(out_dir, clean_name)
    if not os.path.exists(out_path):
        url = f'https://docs.google.com/spreadsheets/d/{doc_id}/export?format=xlsx'
        try:
            print(f'Downloading {name} -> {clean_name}...')
            urllib.request.urlretrieve(url, out_path)
            print(f'Done: {os.path.getsize(out_path)} bytes')
        except Exception as e:  # noqa: BLE001
            print(f'Error downloading {name}: {e}')
