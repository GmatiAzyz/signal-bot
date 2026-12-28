import json
import urllib.parse
import urllib.request


def get_json(url, params):
    full = url + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(full, timeout=40) as response:
        return json.load(response)
