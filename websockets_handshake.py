import hashlib
import base64

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

def ws_accept_key(key):#keys comes from the browser
    glued=key + WS_GUID
    as_bytes=glued.encode()#text->bytes
    raw_hash=hashlib.sha1(as_bytes).digest()#hash=same input gives same output,sha1=gives back exactly 20 bytes
    b64=base64.b64encode(raw_hash)#bytes->safe text,still has bytes
    return b64.decode()#bytes->normal str,send it back,decode only works with valid text

assert ws_accept_key("dGhlIHNhbXBsZSBub25jZQ==") == "s3pPLMBiTxaQ9kYGzzhZRbK+xOo="

assert isinstance(ws_accept_key('abc'),str)

assert ws_accept_key('abc')!=ws_accept_key('abd')

print('all passed')


def is_ws_upgrade(headers):#getting the websocket out of the request
    upgrade=headers.get('upgrade',"").lower()
    connection=headers.get('connection',"").lower()
    if upgrade=='websocket' and 'upgrade' in connection and 'sec-websocket-key' in headers:#the connection can also contain keep-alive,upgrade
        return True
    return False

def build_101(key):
    accept=ws_accept_key(key)
    lines=[
        "HTTP/1.1 101 Switching Protocols",
        "Upgrade: websocket",
        "Connection: Upgrade",
        f"Sec-WebSocket-Accept: {accept}",
        "",
        "",#gives the final \r\n\r\n to the head
    ]
    head="\r\n".join(lines)#\r\n between the lines
    return head.encode()#turns the text back into bytes