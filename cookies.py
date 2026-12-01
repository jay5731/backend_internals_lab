import secrets

SESSIONS={}

def parse_cookies(header):#handles from the browser to the server (Cookie;session_id=abc123;theme=dark;lang=en)
    results={}
    for pair in header.split(";"):
        pair=pair.strip()
        if '=' not in pair:
            continue
        key,value=pair.split("=",1)
        results[key]=value
    return results

assert parse_cookies("a=1;b=2")=={"a":'1','b':'2'}#ASSERT checks if something is true.If true nothing happens,if false,it returns with AssertionError
assert parse_cookies("")=={}
assert parse_cookies('token=abc==;x=1')=={'token':'abc==',"x":'1'}

print("all passed")

def make_set_cookie(name,value,max_age=3600):#server->browser(Set-Cookie;session_id=abc123;HttpOnly;SameSite=Lax;Max-Age=3600)
    parts=[
        f"{name}={value}",#fixed text+a few variables
        "HttpOnly",
        "SameSite=Lax",
        f"Max-Age={max_age}",
    ]
    return "; ".join(parts)

assert make_set_cookie("sid", "abc") == "sid=abc; HttpOnly; SameSite=Lax; Max-Age=3600"#for assert value in first curly bracket put the values channging and in second curly brackets we are putting the result being printed
assert make_set_cookie("sid", "abc", 60) == "sid=abc; HttpOnly; SameSite=Lax; Max-Age=60"

print("cookie printed")


def create_session(username):#hex means hexadecimal
    session_id=secrets.token_hex(16)#16 random bytes as 32 character hex string
    SESSIONS[session_id]=username #SESSIONS is a dict with key:value
    return session_id

def get_session_user(session_id):
    return SESSIONS.get(session_id)

sid=create_session('jay')
assert get_session_user(sid) =='jay'
assert get_session_user('fake') is None
print('sessions ok')


def get_bearer_token(headers):#it will come as {'Authorization':'Bearer <token>'}
    value=headers.get('authorization')
    if value is None:
        return None
    parts=value.split(" ",1)
    if len(parts)!=2 or parts[0]!='Bearer':
        return None
    return parts[1].strip()
print(repr(get_bearer_token({'authorization': 'Bearer abc123'})))
assert get_bearer_token({'authorization':'Bearer abc123'})=='abc123'
assert get_bearer_token({}) is None
assert get_bearer_token({'authorization':'Basic abc123'}) is None

def get_current_user(headers):#used for looking up the session-id(from bearer or cookie) and returning the username
    token=get_bearer_token(headers)#first give preferance to bearer over cookie
    if token is None:
        cookies=parse_cookies(headers.get('cookie',""))
        token=cookies.get('session_id')
    if token is None:
        return None
    return get_session_user(token)