import hashlib

def make_etag(body:bytes)->str:#response is in bytes and is being returned in string
    digest=hashlib.md5(body).hexdigest()#md5 turns input in a fingerprint and hexdigest makes it normal readabale string
    return '"' + digest + '"'


assert make_etag(b"hello")==make_etag(b"hello")#asserts should have a case where everything is fine
assert make_etag(b"hello")!=make_etag(b"hello!")# and a case where this must not be equal to this
assert make_etag(b"hello").startswith('"') and make_etag(b"hello").endswith('"')
print(make_etag(b"hello"))

DATA=b'{"name":"jay"}'

def handle_data(req_headers:dict):
    etag=make_etag(DATA)
    headers={'etag':etag,'cache-control':'max-age=10'}

    if_none_match=req_headers.get('if-none-match')#if the current version of etag matches the version in the server
    if if_none_match==etag:
        return 304,headers,b""

    return 200,headers,DATA

status, headers, body = handle_data({"if-none-match": make_etag(DATA)})
assert status==304 and body==b""
assert "etag" in headers and "cache-control" in headers

def handle_update(req_headers:dict,new_body:bytes):
    global DATA
    current_etag=make_etag(DATA)

    if_match=req_headers.get('if-match')#to save the version only if it is the current version
    if if_match != current_etag:
        return 412,{},b""

    DATA=new_body
    return 200,{'etag':make_etag(DATA)},DATA

status, headers, body = handle_update({}, b'{"name": "x"}')
assert status==412
assert DATA ==b'{"name":"jay"}'

DATA = b'{"name": "jay"}'
old = make_etag(DATA)
handle_update({"if-match": old}, b'{"name": "bob"}')

status, headers, body = handle_data({"if-none-match": old})
assert status == 200

