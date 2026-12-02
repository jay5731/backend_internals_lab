SUPPORTED=['application/json','text/html']

def negotiate(accept_header,supported):
    if not accept_header:
        accept_header='*/*'

    wanted={}
    for part in accept_header.split(","):# splits [text/xml;q=0.5,application/json;q=1.0]
        mime,_,params=part.strip().partition(";")#becomes ['text/xml',';','q=0.5']
        q=1.0
        if params:
            q=float(params.split("=")[1])
        wanted[mime]=q#stores the value of q

    best,best_q=None,0 #best is the winner,best_q is the winner's score
    for mime in supported:#the loop is running over supported
        q=wanted.get(mime,wanted.get("*/*",0))#look up this mime,if it isnt there,then use */* or 0
        if q>best_q:
            best,best_q=mime,q
    return best

assert negotiate("text/html", SUPPORTED) == "text/html"    
assert negotiate("application/json;q=0.5, text/html",SUPPORTED)=='text/html'
assert negotiate("*/*",SUPPORTED)=='application/json'
assert negotiate("",SUPPORTED)=='application/json'
assert negotiate("image/png",SUPPORTED) is None
assert negotiate("application/json;q=0,text/html",SUPPORTED)=='text/html'
print("all passed")
