# d.py "생각" type key=val ...   |  press는: d.py "생각" press down a
import sys,json,subprocess
th,t,*r=sys.argv[1:]
if t=='press': a=dict(type=t,buttons=r)
else:
    a=dict(type=t)
    for kv in r:
        k,v=kv.split('=',1); a[k]=json.loads(v) if v[:1] in '[{0123456789' else v
o=dict(thought=th,action=a)
if 'then' in a: o['then']=a.pop('then')
if 'goal' in a: o['goal']=a.pop('goal')
if 'note' in a: o['note']=a.pop('note')
subprocess.run([sys.executable,'app/ctl.py',json.dumps(dict(t='decide',v=o))])
