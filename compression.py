import gzip

MIN_SIZE=500

def maybe_gzip(req_headers:dict,body:bytes):
    accept_encoding=req_headers.get('accept-encoding',"")#take our accept encoding from the headers
    if 'gzip' not in accept_encoding or len(body)<MIN_SIZE:
        return body,{}#return the same body if these both conditions are met
    compressed_body=gzip.compress(body)#compress the body
    headers={
        'content-encoding':'gzip',
        'vary':'Accept-Encoding'
    }
    return compressed_body,headers

big=b"hello "*500
#client accepts gzip, asserts=what always must be true
body,extra=maybe_gzip({'accept-encoding':'gzip,deflate'},big)
assert extra['content-encoding']=='gzip'
assert extra['vary']=='Accept-Encoding'
assert gzip.decompress(body)==big
assert len(body)<len(big)

#client sent no accept encoding,didnt ask for anything
body,extra=maybe_gzip({},big)
assert body==big
assert extra=={}

body,extra=maybe_gzip({'accept-encoding':'gzip'},b"hi")
assert body==b"hi"
assert extra=={}

print('all passed')
