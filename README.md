Backend Engineering,From Ground Up
I used FastAPI daily, but I wanted to know what's happening underneath.
So I'm rebuilding the pieces by hand, one small file per concept.

HTTP + auth (raw sockets)
- HTTP server built on plain sockets (parsing, recv loops, routing)
- Cookies and sessions, bearer tokens
- ETag / conditional requests (304, 412)
- gzip, content negotiation, range requests (206/416)
- CORS, WebSocket handshake, proxy headers

Postgres coming up next!

One concept = one small file

#Status 
Still going. 

This is a learning repo. Code is written to understand things, not for production.


