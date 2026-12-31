"""Exercise checkpoints in a throwaway copy of a real, partially or fully committed run.
This writes only to a private temporary directory. At least two receipts on one lane are required.
"""
from reader import utf8_stdio,frozen,check,sha,save,read,put,encode,dec,lane_history
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil,sys,subprocess,json
def exercise():
    src=Path(__file__).with_name('reader.py').resolve()
    m=frozen();tests=[]
    for i in range(1,m['lanes']+1):
        jobs,items,_,original=lane_history(m,i)
        if len(items)>=2:break
    else:raise ValueError('need two receipts on one lane')
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        for p in [*m['source'],'plan.json']:shutil.copyfile(p,d/p)
        lane=d/original
        def run(op,body=None,fail=None):
            p=subprocess.run([sys.executable,'-B',str(src),op]+([] if op in ['status','check'] else [str(i)]),input=encode(body),capture_output=True,cwd=d,encoding='utf8')
            if fail:
                check(p.returncode and fail in p.stderr,(op,p.stderr));tests.append(fail);return
            check(not p.returncode,p.stderr);return dec(p.stdout)
        a,b=items[:2]
        run('submit',dict(a,ticket='stale'),fail='wrong ticket')
        run('submit',dict(a,answers={}),fail='missing or foreign keys')
        check(not lane.exists(),'bad input persisted')
        run('submit',a);s=sha(lane)
        run('check',fail='unfinished lane')
        check(run('next')['ticket']==b['ticket'],'resume drift');tests.append('restart next')
        check(run('submit',a)['already_committed']==a['batch'],'no replay protection');tests.append('idempotent replay')
        run('submit',dict(a,answers={}),fail='conflicting replay')
        check(sha(lane)==s,'committed bytes changed')
        run('submit',b)
        check(run('status')['status'][i-1]['done']==2,'restart failed');tests.append('continued in new process')
        g=d/'glossary.json';save(g,g.read_text(encoding='utf8')+' ')
        run('status',fail='source or glossary changed')
        shutil.copyfile('glossary.json',g)
        p=d/'plan.json';plan=read(p);plan['cap']+=1;put(p,plan)
        run('status',fail='plan tampered')
        shutil.copyfile('plan.json',p)
        s=lane.read_text(encoding='utf8');v=dec(s.splitlines()[0]);v['answers']={}
        save(lane,encode(v)+'\n'+s.splitlines()[1]+'\n')
        run('status',fail='broken chain')
        save(lane,s[:-4]);run('status',fail='STOP:')
        tests[-1]='truncated receipt'
    return {'source':m['source']['source.pdf'],'run':m['run'],'batch_pair':[a['batch'],b['batch']],'passed':tests}
if __name__=='__main__':
    utf8_stdio()
    print(encode(exercise()))
