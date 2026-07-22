import os
base = os.getcwd()

# 1. Fix commands.ps1: change -d "$WD" to -d "$ROOT"
ps1 = os.path.join(base, 'commands.ps1')
c = open(ps1, 'r', encoding='utf-8').read()
c = c.replace('-d "$WD"', '-d "$ROOT"')
open(ps1, 'w', encoding='utf-8').write(c)
print('commands.ps1: -d "$WD" -> -d "$ROOT"')

# 2. Fix website/app.js: change ../reports/ to ./reports/
js = os.path.join(base, 'website', 'app.js')
c2 = open(js, 'r', encoding='utf-8').read()
c2 = c2.replace("'../reports/", "'./reports/")
open(js, 'w', encoding='utf-8').write(c2)
print('app.js: ../reports/ -> ./reports/')

print('Done')
