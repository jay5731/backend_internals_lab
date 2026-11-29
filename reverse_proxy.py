import socket

HEADER_END = b"\r\n\r\n"
CRLF = "\r\n"
RECV_SIZE = 4096
BACKEND=("127.0.0.1",8000)

def read_request(conn):
    data=b""

    while HEADER_END not in data:
        chunk=conn.recv(RECV_SIZE)
        if not chunk:
            break

        data+=chunk

    head,_,body=data.partition(HEADER_END)#head and body get separated and then the rest
    lines=head.decode().split(CRLF)#turns bytes into text
    method,target,version=lines[0].split(" ",2)#the request line
    path,_,query=target.partition("?")#/hello?x=1 splits

    headers={}
    for line in lines[1:]:#skips the first line of the header,starts from the second line
        name,_,value=line.partition(':')
        headers[name.strip().lower()]=value.strip()

    content_length=int(headers.get('content-length',0))
    while len(body)<content_length:#keep reading until you have as many bytes as the header promised
        chunk=conn.recv(RECV_SIZE)
        if not chunk:#empty chunk=client closed the connection
            break
        body+=chunk

    return {"method": method, "path": path,'target':target,'version':version, "query": query,
            "headers": headers, "body": body}#same function as in http practice

def add_forwarded(headers,client_ip):#get the proxy to show the real client ip(x-forwarded-for)
    new=dict(headers)
    old=new.get('x-forwarded-for')#check if the request has the ip address,if it does append ,if it doesn't add it
    if old is None:
        new['x-forwarded-for']=client_ip
    else:
        new['x-forwarded-for']=old+ ", "+ client_ip
    new['connection']='close'
    return new

def proxy_practice(client,client_ip):
    req=read_request(client)
    headers=add_forwarded(req['headers'],client_ip)

    head=f"{req['method']} {req['target']} {req['version']}"+CRLF#rebuild the reply
    for name,value in headers.items():
        head+=f"{name}:{value}"+CRLF
    head+=CRLF

    with socket.create_connection(BACKEND) as upstream:#proxy acting as a client,upstream closes the socket automatically as the loop ends
        upstream.sendall(head.encode()+req['body'])#sockets only read bytes,encode the head
        reply=b""
        while True:#keep reading until the backend closes
            chunk =upstream.recv(RECV_SIZE)
            if not chunk:
                break
            reply+=chunk

    client.sendall(reply)
    

