import inspect
import requests

print('requests version', requests.__version__)
print('Response.content source:')
print(inspect.getsource(requests.models.Response.content.fget))
