import socket
import json

CRLF="\r\n"
HEADER_END=b"\r\n\r\n"
RECV_SIZE=4096

REASONS = {200: "OK", 400: "Bad Request", 404: "Not Found", 500: "Internal Server Error"}


def run():
    #without it when u press ctrl+c ,it fails to adress already in use and u cannot restart it instantly 
    server=socket.socket(socket.AF_INET,socket.SOCK_STREAM)#use ipv4 and tcp connection
    server.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)#change the settings and its name,1=turn it on
    server.bind(("127.0.0.1",8000))
    server.listen()
    print(f"listeniing on 127.0.0.1:8000")

    while True:
        conn,addr=server.accept()
        req=read_request(conn)
        body=parse_body(req)
        print(body)
        conn.sendall(build_response(200,"OK"))
        conn.close()


def read_request(conn):
    data=b""

    while HEADER_END not in data:
        chunk=conn.recv(RECV_SIZE)
        if not chunk:
            break

        data+=chunk

    head,_,body=data.partition(HEADER_END)#head and body get separated and then the rest
    lines=head.decode().split(CRLF)
    method,target,version=lines[0].split(" ",2)
    path,_,query=target.partition("?")

    headers={}
    for line in lines[1:]:
        name,_,value=line.partition(':')
        headers[name.strip().lower()]=value.strip()

    content_length=int(headers.get('content-length',0))
    while len(body)<content_length:
        chunk=conn.recv(RECV_SIZE)
        if not chunk:
            break
        body+=chunk

    return {"method": method, "path": path, "query": query,
            "headers": headers, "body": body}

def build_response(status,body,content_type='text/plain'):
    body_bytes=body.encode()
    head = (
        f"HTTP/1.1 {status} {REASONS[status]}{CRLF}"
        f"Content-Type: {content_type}{CRLF}"
        f"Content-Length: {len(body_bytes)}{CRLF}"
        f"Connection: close{CRLF}"
        f"{CRLF}"
    )
    return head.encode()+body_bytes

def parse_body(req):#turn bytes into something useful for the server
    ctype=req['headers'].get('content-type','')
    ctype=ctype.split(";")[0].strip()
    body=req['body']
    if ctype=='application/json':
        return json.loads(body)
    elif ctype=='application/x-www-form-urlencoded':#name=Jay&age=20
        result={}
        for pair in body.decode().split("&"):# break {'name=jay','age=20'} into {'name:jay','age':'20'}
            key,value=pair.split('=',1)
            result[key]=value
        return result
    return body


if __name__ == "__main__":
    run()