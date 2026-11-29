import json, os, urllib.request, urllib.parse, urllib.error, base64, re

def main():
    tu = os.environ.get('ACTIONS_ID_TOKEN_REQUEST_URL', '')
    tt = os.environ.get('ACTIONS_ID_TOKEN_REQUEST_TOKEN', '')
    print('A1036_ENV', bool(tu), bool(tt), flush=True)
    if not tu:
        print('A1036_NO_OIDC_ENV', flush=True)
        return 0
    url = tu + ('&' if '?' in tu else '?') + 'audience=sts.amazonaws.com'
    r = urllib.request.Request(url, headers={'Authorization': 'bearer ' + tt})
    jwt = json.loads(urllib.request.urlopen(r, timeout=20).read())['value']
    p = jwt.split('.')[1]
    p += '=' * (-len(p) % 4)
    claims = json.loads(base64.urlsafe_b64decode(p))
    print('A1036_CLAIMS', json.dumps({k: claims.get(k) for k in ['iss','aud','sub','event_name','repository','repository_owner','ref','workflow']}, sort_keys=True), flush=True)
    form = urllib.parse.urlencode({
        'Action': 'AssumeRoleWithWebIdentity',
        'Version': '2011-06-15',
        'RoleArn': 'arn:aws:iam::541495491866:role/ClinicFlow-GitHub-Actions-Role',
        'RoleSessionName': 'campaign-a1036',
        'WebIdentityToken': jwt,
        'DurationSeconds': '900',
    }).encode()
    try:
        resp = urllib.request.urlopen(urllib.request.Request('https://sts.amazonaws.com/', data=form, headers={'Content-Type': 'application/x-www-form-urlencoded'}), timeout=30)
        code = resp.status
        body = resp.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        code = e.code
        body = e.read().decode('utf-8', 'replace')
    print('A1036_STS_HTTP', code, flush=True)
    for tag in ['Code', 'Message', 'Expiration']:
        m = re.search(r'<' + tag + r'>(.*?)</' + tag + r'>', body, re.S)
        print('A1036_' + tag.upper(), (m.group(1) if m else 'ABSENT'), flush=True)
    if code == 200:
        ak = re.search(r'<AccessKeyId>(.*?)</AccessKeyId>', body, re.S).group(1)
        sk = re.search(r'<SecretAccessKey>(.*?)</SecretAccessKey>', body, re.S).group(1)
        st = re.search(r'<SessionToken>(.*?)</SessionToken>', body, re.S).group(1)
        with open(os.environ['GITHUB_ENV'], 'a') as f:
            f.write('AWS_ACCESS_KEY_ID=' + ak + '\n')
            f.write('AWS_SECRET_ACCESS_KEY=' + sk + '\n')
            f.write('AWS_SESSION_TOKEN=' + st + '\n')
            f.write('AWS_DEFAULT_REGION=us-east-1\n')
        print('A1036_CREDS_WRITTEN_ENV', flush=True)
    print('A1036END', flush=True)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
