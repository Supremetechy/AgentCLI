import argparse, json, re, sys, urllib.request, urllib.parse
from pathlib import Path
from html.parser import HTMLParser

class UI(HTMLParser):
    def __init__(self):
        super().__init__(); self.items=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag in ('button','form','input','select') or a.get('role')=='button':
            self.items.append({'element':tag,'label':a.get('aria-label') or a.get('name') or a.get('id'),'status':'unmapped'})

def slug(s): return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-') or 'operation'
def compile_spec(spec):
    if not str(spec.get('openapi','')).startswith('3.'): raise ValueError('OpenAPI 3 JSON required')
    ops=[]; names=set()
    for path, item in spec.get('paths',{}).items():
        for method, op in item.items():
            if method not in ('get','post','put','patch','delete','head'): continue
            name=slug(op.get('operationId') or method+'-'+path)
            if name in names: raise ValueError('Duplicate command: '+name)
            names.add(name); params={}
            for p in item.get('parameters',[])+op.get('parameters',[]):
                if '$ref' in p or p.get('in') not in ('path','query'): raise ValueError('Unsupported parameter in '+name)
                params[(p['in'],p['name'])]=p
            ops.append({'name':name,'method':method.upper(),'path':path,'description':op.get('summary',''),'parameters':list(params.values()),'body': 'requestBody' in op,'body_required':op.get('requestBody',{}).get('required',False)})
    return {'name':slug(spec.get('info',{}).get('title','app')),'operations':ops}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def execute(manifest, argv=None):
    p=argparse.ArgumentParser(prog=manifest['name']); p.add_argument('--base-url',required=True); p.add_argument('--token-env',default='AGENTCLI_TOKEN'); p.add_argument('--apply',action='store_true'); sub=p.add_subparsers(dest='command',required=True)
    for op in manifest['operations']:
        s=sub.add_parser(op['name'],help=op['description']); s.add_argument('--param',action='append',default=[],metavar='NAME=VALUE'); s.add_argument('--body',help='JSON request body')
    a=p.parse_args(argv); op=next(o for o in manifest['operations'] if o['name']==a.command)
    base=urllib.parse.urlsplit(a.base_url)
    if base.scheme not in ('https','http') or not base.hostname or base.username or base.password or base.query or base.fragment: p.error('Invalid base URL')
    if base.scheme=='http' and base.hostname not in ('localhost','127.0.0.1','::1'): p.error('HTTPS required except loopback')
    vals=dict(v.split('=',1) for v in a.param); path=op['path']; query=[]
    if not path.startswith('/') or path.startswith('//') or '?' in path or '#' in path: p.error('Invalid operation path')
    if set(vals)-{v['name'] for v in op['parameters']}: p.error('Unknown parameter')
    for v in op['parameters']:
        n=v['name']; value=vals.get(n)
        if value is None:
            if v.get('required') or v['in']=='path': p.error('Missing '+n)
            continue
        if v['in']=='path':
            if value in ('.','..'): p.error('Invalid path value')
            path=path.replace('{'+n+'}',urllib.parse.quote(value,safe=''))
        else: query.append((n,value))
    if '{' in path or '}' in path: p.error('Unresolved path parameter')
    url=a.base_url.rstrip('/')+path+('?' + urllib.parse.urlencode(query) if query else '')
    if op['body_required'] and a.body is None: p.error('Body required')
    if a.body is not None and not op['body']: p.error('Unexpected body')
    data=json.dumps(json.loads(a.body)).encode() if a.body is not None else None
    if op['method'] not in ('GET','HEAD') and not a.apply:
        print(json.dumps({'dry_run':True,'method':op['method'],'url':url})); return
    import os
    token=os.environ.get(a.token_env); headers={'Accept':'application/json'}
    if token: headers['Authorization']='Bearer '+token
    if data is not None: headers['Content-Type']='application/json'
    with urllib.request.build_opener(NoRedirect).open(urllib.request.Request(url,data=data,headers=headers,method=op['method']),timeout=15) as r:
        out=r.read(2_000_001)
        if len(out)>2_000_000: raise ValueError('Response exceeds limit')
        print(out.decode('utf-8',errors='replace'))

def main():
    p=argparse.ArgumentParser(prog='agentcli'); s=p.add_subparsers(dest='action',required=True)
    c=s.add_parser('convert'); c.add_argument('spec'); c.add_argument('--output',required=True)
    i=s.add_parser('inspect'); i.add_argument('html')
    a=p.parse_args()
    try:
        if a.action=='inspect':
            h=UI(); h.feed(Path(a.html).read_text()); print(json.dumps(h.items,indent=2)); return
        m=compile_spec(json.loads(Path(a.spec).read_text())); out=Path(a.output)
        # Standalone generated script includes runtime and manifest; no dynamic execution of input.
        source=Path(__file__).read_text().split('\ndef main():')[0]
        with out.open('x') as f: f.write(source+'\nif __name__ == "__main__":\n    execute(json.loads('+repr(json.dumps(m))+'))\n')
        print('Generated '+str(out))
    except (ValueError,OSError,KeyError,TypeError) as e: p.exit(2,str(e)+'\n')
if __name__=='__main__': main()
