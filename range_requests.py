SIZE=1000
UNSATISFIABLE='416'
def parse_range(header,size):#header=req['headers].get('range)
    if not header or not header.startswith('bytes='):
        return None
    text=header[6:]
    start_text,dash,end_text=text.partition("-")

    if start_text=="":#bytes=-100
        n=int(end_text)#give the last 100 bytes 
        start=size-n#it gives 1000-100=900
        end=size-1#it gives 1000-1=999
    elif end_text=="":#bytes=500-(from 500 to finish)
        start=int(start_text)
        end=size-1
    else:#bytes=900-5000
        start=int(start_text)#start is 900
        end=min(int(end_text),size-1)#end is (5000,999)=999
    if start>=size:
        return UNSATISFIABLE
    return (start,end)


assert parse_range('bytes=499-',SIZE)==(499,999)
assert parse_range("bytes=-100", SIZE) == (900, 999)          
assert parse_range("bytes=900-5000", SIZE) == (900, 999) 
print("all passed")

def handle_range(range_header,data):
    size=len(data)
    result=parse_range(range_header,size)

    if result is None:
        return 200,{'Accept-Ranges':'bytes'},data

    if result == UNSATISFIABLE:
        return 416,{'Content-Range':f"bytes */{size}"},b""

    start,end=result
    part=data[start:end+1]
    headers = {#send the partial content
        "Accept-Ranges": "bytes",
        "Content-Range": f"bytes {start}-{end}/{size}",
        "Content-Length": str(len(part)),
    }
    return 206,headers,part

DATA=b"0123456789"*100
status, headers, body = handle_range(None, DATA)
assert status == 200
assert body == DATA

status,headers,body=handle_range('bytes=5-7',DATA)
assert status==206
assert body==b"567"
assert headers['Content-Range']=='bytes 5-7/1000'
assert headers['Content-Length']=='3'

print('handle_range passed')

    
        