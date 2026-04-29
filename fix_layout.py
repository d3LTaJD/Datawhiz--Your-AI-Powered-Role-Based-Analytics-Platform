import re

html_file = 'business-dashboard.html'
html = open(html_file, encoding='utf-8').read()

print("Original length:", len(html.splitlines()))
end_idx = html.find('</html>')
if end_idx != -1:
    clean_html = html[:end_idx + 7]
    print("Truncated at </html>")
else:
    clean_html = html
    print("</html> not found!")

# Fix the CSS paths
clean_html = clean_html.replace('<link rel="stylesheet" href="styles.css">', 
    '<link rel="stylesheet" href="styles/theme.css">\n    <link rel="stylesheet" href="styles/ui-utils.css">')

# Also wait, the `clean_html` contains our appended sendAIChatMessage!
# Let's verify that the duplicated dashboardData error is gone
matches = len([m for m in re.finditer('let dashboardData', clean_html)])
print("Remaining dashboardData declarations:", matches)

if matches > 1:
    print("Warning! Multiple declarations still exist. Fixing...")
    # Find the second one and remove it or replace let with nothing
    parts = clean_html.split('let dashboardData')
    clean_html = parts[0] + 'let dashboardData' + ' dashboardData'.join(parts[1:])  # This replaces subsequent 'let dashboardData' with just 'dashboardData' just in case.

open(html_file, 'w', encoding='utf-8').write(clean_html)
print("File cleaned successfully.")
