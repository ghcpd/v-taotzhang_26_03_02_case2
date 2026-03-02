import inspect, urllib3
import urllib3.connectionpool

print('connectionpool file', urllib3.connectionpool.__file__)

src = inspect.getsource(urllib3.connectionpool.HTTPConnectionPool)

# extract urlopen method body
import re
match = re.search(r'def urlopen\(.*?\n(    .*)*?\n    def ', src, re.S)
if match:
    print('--- urlopen snippet ---')
    print(match.group(0)[:2000])
else:
    print('no match for urlopen')
