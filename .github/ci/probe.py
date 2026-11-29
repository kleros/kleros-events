import json, sys, base64, urllib.parse, urllib.request, urllib.error

t1 = sys.argv[1] if len(sys.argv) > 1 else ""   # aud sts.amazonaws.com
t3 = sys.argv[3] if len(sys.argv) > 3 else ""   # no audience param

def claims(t):
    p = t.split(".")[1]; p += "=" * (-len(p) % 4)
    return json.loads(base64.urlsafe_b64decode(p))

def rawcall(endpoint, arn, tok, label):
    q = urllib.parse.urlencode({"Action":"AssumeRoleWithWebIdentity","Version":"2011-06-15","RoleArn":arn,"RoleSessionName":"ci-probe","WebIdentityToken":tok})
    url = endpoint + "?" + q
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            body = r.read().decode()
        print("CASE", label, "OK", body[:300])
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        code = body[body.find("<Code>")+6:body.find("</Code>")] if "<Code>" in body else "?"
        msg = body[body.find("<Message>")+9:body.find("</Message>")] if "<Message>" in body else "?"
        print("CASE", label, "HTTP", e.code, "| Code=", code, "| Message=", msg)
    except Exception as e:
        print("CASE", label, "EXC", type(e).__name__, str(e)[:150])

try:
    c = claims(t3)
    print("TOK3_CLAIMS=" + json.dumps({"aud": c.get("aud"), "sub": c.get("sub"), "iss": c.get("iss")}))
except Exception as e:
    print("TOK3_ERR", repr(e))

STS = "https://sts.us-east-2.amazonaws.com/"
GLOBAL = "https://sts.amazonaws.com/"
# positive control: LI.FI account role known to be assumed by GitHub OIDC
rawcall(STS, "arn:aws:iam::403372804574:role/github-actions", t1, "LIFI+github-actions+aud_sts")
rawcall(STS, "arn:aws:iam::403372804574:role/zzz-no-such-role-xyz", t1, "LIFI+NONEXISTENT-role+aud_sts")
# our account, global endpoint, and default-audience token
rawcall(GLOBAL, "arn:aws:iam::547511976516:role/github-actions", t1, "kleros+github-actions+GLOBAL+aud_sts")
rawcall(STS, "arn:aws:iam::547511976516:role/github-actions", t3, "kleros+github-actions+aud_DEFAULT")
