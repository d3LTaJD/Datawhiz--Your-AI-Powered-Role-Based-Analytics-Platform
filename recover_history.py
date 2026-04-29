import os

history_dir = r'C:\Users\jeetd\AppData\Roaming\Code\User\History'
found = []

if not os.path.exists(history_dir):
    print("History directory doesn't exist.")
else:
    for d in os.listdir(history_dir):
        d_path = os.path.join(history_dir, d)
        if os.path.isdir(d_path):
            for f in os.listdir(d_path):
                f_path = os.path.join(d_path, f)
                try:
                    content = open(f_path, encoding='utf-8').read()
                    if 'generateAIBriefing()' in content:
                        found.append((os.path.getmtime(f_path), f_path))
                except:
                    pass

if found:
    found.sort(reverse=True)
    print(f'Found {len(found)} backups. Most recent: {found[0][1]} size: {os.path.getsize(found[0][1])}')
else:
    print('No backups found.')
