import inspect
import urllib3.response

print('urllib3 response file:', urllib3.response.__file__)

src = inspect.getsource(urllib3.response.HTTPResponse)

# Print read method
import re
match = re.search(r'def read\(.*?\):', src, re.S)
if match:
    start = match.start()
    # print until next function definition
    end_match = re.search(r'\ndef ', src[start+1:])
    if end_match:
        end = start + 1 + end_match.start()
    else:
        end = len(src)
    print('--- read method source ---')
    print(src[start:end])
else:
    print('read method not found')

# show how read is called maybe in stream earlier
print('\n--- snippet around stream method ---')
stream_start = src.find('def stream')
stream_end = src.find('def ', stream_start+1)
print(src[stream_start:stream_end])
