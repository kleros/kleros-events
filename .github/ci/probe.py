import json, os, sys, base64, urllib.parse, urllib.request, urllib.error, time

t1 = sys.argv[1] if len(sys.argv) > 1 else ""
t2 = sys.argv[2] if len(sys.argv) > 2 else ""

def claims(t):
    p = t.split(".")[1]; p += "=" * (-len(p) % 4)
    return json.loads(base64.urlsafe_b64decode(p))

def rawcall(arn, tok, label):
    q = urllib.parse.urlencode({"Action":"AssumeRoleWithWebIdentity","Version":"2011-06-15","RoleArn":arn,"RoleSessionName":"ci-probe","WebIdentityToken":tok})
    url = "https://sts.us-east-2.amazonaws.com/?" + q
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            body = r.read().decode()
        print("CASE", label, "OK", body[:400])
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        code = body[body.find("<Code>")+6:body.find("</Code>")] if "<Code>" in body else "?"
        msg = body[body.find("<Message>")+9:body.find("</Message>")] if "<Message>" in body else "?"
        print("CASE", label, "HTTP", e.code, "| Code=", code, "| Message=", msg)
    except Exception as e:
        print("CASE", label, "EXC", type(e).__name__, str(e)[:160])

for i, t in enumerate([t1, t2], 1):
    try:
        c = claims(t)
        print("TOK%d_CLAIMS=" % i + json.dumps({"aud": c.get("aud"), "sub": c.get("sub"), "iss": c.get("iss"), "exp": c.get("exp")}))
    except Exception as e:
        print("TOK%d_ERR" % i, repr(e))

K = "arn:aws:iam::547511976516:role/"
rawcall(K + "github-actions", t1, "kleros+github-actions+aud_sts")
rawcall(K + "zzz-no-such-role-xyz", t1, "kleros+NONEXISTENT-role+aud_sts")
rawcall("arn:aws:iam::123456789012:role/GitHubActionsRole", t1, "BOGUS-ACCOUNT+aud_sts")
rawcall(K + "github-actions", t2, "kleros+github-actions+aud_sigstore")
rawcall(K + "GitHubActionsRole", t2, "kleros+GitHubActionsRole+aud_sigstore")
