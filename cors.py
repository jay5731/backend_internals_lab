ALLOWED_ORIGINS=['http://localhost:5173','http://localhost:8000']
ALLOWED_METHODS=['GET','POST','PUT','DELETE']
ALLOWED_HEADERS=['Content-Type','Authorization','If-Match','If-None-Match']
MAX_AGE=600
OK='http://localhost:5173'
BAD='http://evil.com'
#LOGIC PIECES
#allowance piece
def cors_headers(origin,allowed_origins):
    if origin in allowed_origins:
        return {
            'Access-Control-Allow-Origin':origin,#server replies
            'Vary':'Origin',
            'Access-Control-Allow-Credentials':'true'
        }
    return {}


def handle_preflight(origin,method,allowed_origins):#happens before the request is sent to the server
    base=cors_headers(origin,allowed_origins)#checks if the origin is allowed
    if not base or method not in ALLOWED_METHODS:#if origin or method got rejected
            return 403,{}#403-Forbidden
    base["Access-Control-Allow-Methods"] = ", ".join(ALLOWED_METHODS)#add what request headers is sent to the base
    base["Access-Control-Allow-Headers"] = ", ".join(ALLOWED_HEADERS)
    base["Access-Control-Max-Age"] = str(MAX_AGE)
    return 204,base

#GLUE PIECES
def add_cors(req,headers):
    origin=req['headers'].get('origin')
    cors=cors_headers(origin,ALLOWED_ORIGINS)#calls piece 1 and checks against the allowed_origins
    return {**headers,**cors}#unpacking the dict

def handle_options(req):
    origin=req['headers'].get('origin')
    method=req['headers'].get('access-control-request-method')
    return handle_preflight(origin,method,ALLOWED_ORIGINS)#check origin and method in handle preflight

assert cors_headers(OK, ALLOWED_ORIGINS)["Access-Control-Allow-Origin"] == OK
assert cors_headers(BAD,ALLOWED_ORIGINS)=={}
assert cors_headers(None,ALLOWED_ORIGINS)=={}
assert cors_headers(OK, ALLOWED_ORIGINS)["Vary"] == "Origin"
#good preflight gives 204 + 6 headers
status,h=handle_preflight(OK,'PUT',ALLOWED_ORIGINS)
assert status==204 and len(h)==6
assert handle_preflight(BAD, "PUT", ALLOWED_ORIGINS) == (403, {})
assert handle_preflight(OK, "PATCH", ALLOWED_ORIGINS) == (403, {})
out=add_cors({'headers':{'origin':OK}},{'content-type':'text/plain'})
assert out['content-type']=='text/plain' and out['Access-Control-Allow-Origin']==OK
assert add_cors({"headers": {"origin": BAD}}, {"x": "1"}) == {"x": "1"}
assert handle_options({"headers": {"origin": OK, "access-control-request-method": "PUT"}})[0] == 204
print('all passed')



