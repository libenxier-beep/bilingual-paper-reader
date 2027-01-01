"""Observe routes, run the offline build and bind release evidence to the exact build. Run inside work/."""
import re,sys,os,subprocess,argparse,contextlib,io
from pathlib import Path
from reader import read,check,put,sha,fp,encode,status,frozen,result
from render import fill
from assemble import main as assemble
BASE=Path(__file__).resolve().parent
TEMPLATE=BASE.parent/'assets'/'reader.html'
def route():
    inv=read('inventory.json');check(inv['sha256']==sha("source.pdf"),'wrong PDF')
    from source_check import pages as extract
    pages=extract(inv)
    check(len(pages)==inv['pages'],'text and page count differ')
    # Physical review cues only. Do not infer a research field or spawn workers.
    signals={}
    for key,regex in [('fig_table_mentions',r'\b(?:Table|Figure|Fig\.)\s*[A-Z]?\d+'),
                      ('symbol_or_number',r'[<>≥≤∧∨∀∃]|(?:\d+\s*%|\bp\s*=)')]:
        signals[key]=[n for n,t in enumerate(pages,1) if re.search(regex,t,re.I)]
    signals['scan_or_text']=[r['pdf'] for r in inv['manifest'] if set(r['flags'])&{'low_text','ambiguous_hyphen','replacement','glyph_check'}]
    return {'source':inv['sha256'],'pages':len(pages),'inspect':signals,'next':'Check flagged pages against the PDF. Default: one lane, no workflow.json. Optional: layout_hints.py --pages 2,5-8 for difficult pages. Declare safe handoffs only if splitting work.'}
def states():
    if not Path('plan.json').is_file():
        return dict(next='plan',needs=[s for s in ['layout.json','bib.json','glossary.json'] if not Path(s).is_file()])
    st=status()
    if any(t['next'] for t in st['status']):return dict(next='translate',**st)
    if not Path('build.json').is_file():return dict(next='assemble and review',**st)
    b=read('build.json')
    if b.get('inputs')!=sources():return dict(next='rebuild after changes')
    if not Path('decision.json').exists():return dict(next='inspect and record review',html=b['html'])
    verify()
    return dict(next='eligible for delivery',html=b['html'])
def sources():
    extra=['front.json','legend_fixes.json','byline.json','objects.json','anchors.json','corrections.json','plan.json','book.json','audit.json','review.jsonl']
    extra+=sorted(str(p) for p in Path().glob('lane*.jsonl'))
    record={s:sha(s) for s in extra if Path(s).is_file()}
    record['template']=sha(TEMPLATE)
    for path in sorted(BASE.iterdir()):
        if path.suffix=='.py':record['scripts/'+path.name]=sha(path)
    return record
def browser(path):
    subprocess.run([sys.executable,'-B',str(BASE/'browser.py'),str(path)],check=True)
    ui=read(path.stem+'-ui.json');a=read('audit.json')
    check(ui['sha256']==sha(path) and not ui['fail'],'wrong browser result')
    for key in ['paragraphs','units','marks','notes','refs','scans']:
        check(ui['content'][key]==a[{'refs':'references','scans':'pages'}.get(key,key)],'wrong '+key)
    check(all(not x['overflow'] and not x['boxes'] and not x['toolsOverlap'] for x in ui['stack']),'responsive view failed')
    return ui
def build(first):
    with contextlib.redirect_stdout(io.StringIO()):assemble()
    a=read('audit.json');path=Path('candidate.html')
    fill(TEMPLATE,'book.json',path,'source.pdf',first,True)
    ui=browser(path)
    receipt=dict(inputs=sources(),html=sha(path),ui=sha('candidate-ui.json'),source=a['source'],book=a['book'],first=first)
    put('build.json',receipt)
    return {'html':receipt['html'],'next':'review the current build and record scope in decision.json','flags':a['review_flags']}
def verify():
    from check_review import verify_pass
    m=frozen();result(m)
    b=read('build.json');d=read('decision.json');ui=read('candidate-ui.json')
    check(b['inputs']==sources() and b['html']==sha('candidate.html')==ui['sha256'] and b['ui']==sha('candidate-ui.json'),'stale build')
    check(d['html']==b['html'],'reviewed a different version')
    check(not ui['fail'] and d['unresolved']==[],'open defects')
    for k in ('original','language','figures','visual','limits'):
        check(isinstance(d[k],str) and d[k].strip(),'missing scope '+k)
    verify_pass(m,d.get('resolutions',{}))
    for rel,digest in d.get('evidence',{}).items():
        check(Path(rel).resolve().is_relative_to(Path.cwd().resolve()) and digest==sha(rel),'evidence changed '+rel)
    return b
def deliver(dest):
    b=verify();f=Path(dest)
    # Browser reports use the stem in the job directory, even for external copies.
    check(f.name.casefold()!='candidate.html','candidate.html is reserved for the build')
    check(f.suffix=='.html' and not f.exists(),'use a new HTML filename')
    owned=None
    try:
        with f.open('xb') as w:
            owned=os.fstat(w.fileno())
            w.write(Path('candidate.html').read_bytes())
        check(sha(f)==b['html'],'copied bytes differ')
        browser(f)
        check(sha(f)==b['html'],'delivery changed during verification')
    except BaseException:
        # Never remove a pre-existing or concurrently replaced file.
        if owned and f.exists() and os.path.samestat(owned,f.lstat()):f.unlink()
        raise
    return {'verified':f.name,'sha256':sha(f)}
if __name__=='__main__':
    from reader import utf8_stdio
    utf8_stdio()
    p=argparse.ArgumentParser(description=__doc__);cmd=p.add_subparsers(dest='op',required=True)
    cmd.add_parser('route');cmd.add_parser('status')
    cmd.add_parser('build').add_argument('--first',type=int,default=1)
    cmd.add_parser('deliver').add_argument('path')
    a=p.parse_args()
    try:
        print(encode({'route':route,'status':states,'build':lambda:build(a.first),'deliver':lambda:deliver(a.path)}[a.op]()))
    except ImportError as exc:sys.exit('STOP: check dependencies with doctor.py: '+str(exc))
    except (OSError,ValueError,KeyError,TypeError,IndexError,subprocess.CalledProcessError) as exc:sys.exit('STOP: '+str(exc))
