MAX_AGE=10
#holds the current version of the resource

origin={
    '/profile':{
        'body':'Hello Jay!',#tuple looks up by position and dict looks up by key
        'etag':'v1',
    }
}

cache={}

def origin_request(path,if_none_match=None):#checks if the etag is still valid,if valid returns 304 otherwise returns the new body
    resource=origin[path]#original server, compares cache and server
    if if_none_match==resource['etag']:
        return {
            'status':304,
            'body':None,
            'etag':resource['etag']
        }
    return {
            'status':200,
            'body':resource['body'],
            'etag':resource['etag']
            }
        


def cached_request(path,now):
    if path in cache:#check if we have the resource
        entry=cache[path]#get the resource
        age=now-entry['stored_at']#how much time passed since we stored the resource

        if age < MAX_AGE:#check if the resource is fresh
                return {
                    "status": 200,
                    "body": entry["body"],
                    "source": "cache",
                }
        #for stale
        response=origin_request(#check with the current response
            path,
            if_none_match=entry['etag']
        )

    if response['status']==304:
        entry['stored_at']=now#if it returns 304,start the time from now and reuse it
        return entry['body']

    cache[path]={#if the resource changed,replace the body and the etag
         'body':response['body'],
         'etag':response['etag'],
         'stored_at':now
             }

    response = origin_request(path)

    # 7. Save the response for future requests
    cache[path] = {
        "body": response["body"],
        "etag": response["etag"],
        "stored_at": now,
    }

    return response["body"]


    