"""Optional integration check with a synthetic, non-research PDF. Requires reportlab in addition to build dependencies.
Runs in a private temporary folder. Exercises routing, source preservation, restart, a normal build and stale-release rejection.
"""
import sys,tempfile,json,subprocess
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
scripts=Path(__file__).resolve().parent.parent/'scripts'
def dump(v):return json.dumps(v,ensure_ascii=False)
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);w=root/'论文 job'
    def write(k,v):(w/k).write_text(dump(v),encoding='utf8')
    def invoke(file,*args,data=None,cwd=w,fail=None):
        proc=subprocess.run([sys.executable,'-B',str(scripts/file),*args],input=dump(data),encoding='utf8',cwd=cwd,capture_output=True)
        if fail:
            assert proc.returncode!=0 and fail in proc.stderr,proc.stderr
            return
        assert proc.returncode==0,(proc.stderr,proc.stdout)
        return json.loads(proc.stdout.strip().splitlines()[-1])
    def runner(*args,**kw):return invoke('reader.py',*args,**kw)
    def pipe(*args,**kw):return invoke('pipeline.py',*args,**kw)
    fixture=[
        ('An illustrative model','一个模型示例'),
        ('Theorem 1 is a label used in the proof (Fig. 2).','证明中用“定理 1”作标签（图2）。'),
        ('A design question','一个设计问题'),
        ('Are participants randomly assigned? Are standard errors reported?','参与者是否随机分配？是否报告标准误？'),
        ('Results are subject to further review.','结果尚待进一步审查。')]
    pdf=Canvas(str(root/'mini.pdf'));pdf.drawString(54,734,'A mock document for testing')
    for i,(s,z) in enumerate(fixture):pdf.drawString(54,693-i*26,s)
    pdf.drawString(54,540,'Case     Value')
    pdf.drawString(54,520,'A          0.020')
    pdf.showPage();pdf.save()
    runner('start','mini.pdf',w.name,cwd=root)
    route=pipe('route')
    assert 'one lane' in route['next'] and not (w/'layout-hints.json').exists()
    subprocess.run([sys.executable,'-B',str(scripts/'layout_hints.py'),'--pages','1'],cwd=w,check=True,capture_output=True)
    hints=json.loads((w/'layout-hints.json').read_text(encoding='utf8'))['pages']
    assert [p['pg'] for p in hints]==[1] and hints[0]['blocks'] and not (w/'layout.json').exists()
    # Preview is independent of text extraction and never promotes inferred crops.
    from PIL import Image
    preview_job=root/'preview job'
    preview_job.mkdir()
    pdf=Canvas(str(preview_job/'source.pdf'),pagesize=(180,120))
    pdf.showPage();pdf.rect(20,60,60,40);pdf.showPage();pdf.save()
    def preview_page():
        return invoke('layout_hints.py','--pages','2','--preview',cwd=preview_job)
    assert preview_page()['previews']==['previews/page-0002.png']
    image=preview_job/'previews/page-0002.png'
    assert not (image.parent/'page-0001.png').exists()
    with Image.open(image) as im:
        assert im.size==(360,240) and im.getpixel((40,90))!=(255,0,0)
    layout=preview_job/'layout.json'
    figure=dict(pg=2,id='fig1',crop=[20,20,80,60])
    raw=dump(dict(blocks=[figure]))
    layout.write_text(raw,encoding='utf8')
    preview_page()
    with Image.open(image) as im:
        assert im.getpixel((40,90))==im.getpixel((120,119))==(255,0,0)
        assert im.getpixel((100,90))==(255,255,255)
    assert layout.read_text(encoding='utf8')==raw and not (preview_job/'layout-hints.json').exists()
    figure['crop']=[20,20,800,60]
    layout.write_text(dump(dict(blocks=[figure])),encoding='utf8')
    invoke('layout_hints.py','--pages','2','--preview',cwd=preview_job,fail='fig1')
    signals=route['inspect']
    assert 'scan_or_text' in signals and not any(k in signals for k in ('proof','system','experiment','identification'))
    focus='本例列出待核问题，保留问句与不确定性。'
    write('layout.json',dict(title='A mock document for testing',translation_focus=focus,blocks=[
        dict(pg=1,en=s,**({'h':1} if i in [0,2] else {'kind':'p'})) for i,(s,z) in enumerate(fixture)]+[
        dict(pg=1,kind='table',id='tab1',alt='Case values',en='',rows=[['Case','Value'],['A','0.020']])]))
    write('bib.json',{'refs':[]});write('glossary.json',{'standard error':'标准误'})
    front=dict(intro_sources=[['b001'],['b003'],[{'id':'b005','quote':'further review'}]],zh='流程测试文档',intro=['这是一份程序生成的检查样本。','本例用来验证换一份文档时的布局与状态。','所有例句只用于测试。'])
    write('front.json',front)
    def preview():return runner('options','--max','1','--lanes','3')['choices']
    assert len(preview())==1 and not (w/'plan.json').exists()
    runner('plan','--lanes','2',fail='insufficient approved boundaries')
    def section(k):return dict(at=k,goal='保留原文语气',test='问句不能改成结论',needs=[])
    wf=dict(sections=[section('b001'),section('b003')])
    wf['sections'][1]['needs'].append(dict(id='b002',quote='bad sentence',meaning='需核实的上文'))
    write('workflow.json',wf);runner('options',fail='missing source quote')
    wf['sections'][1]['needs'][0]['quote']='Theorem 1 is a label'
    wf['budget']=dict(tokens=20000)
    write('workflow.json',wf)
    assert preview()[1]['within_estimate'] is False
    runner('plan','--lanes','2',fail='no calibration')
    wf['profile']=dict(seconds_per_weight=1,start_seconds=1,join_seconds=2,tokens_per_weight=5,tokens_per_worker=100,tokens_per_batch=10)
    write('workflow.json',wf);a,b=preview()
    assert a['estimate']['tokens']+100==b['estimate']['tokens'] and b['within_estimate']
    wf['budget']['tokens']=a['estimate']['tokens']
    write('workflow.json',wf)
    assert not preview()[1]['within_estimate']
    runner('plan','--lanes','2','--max','1',fail='forecast exceeds')
    wf['budget']['tokens']=20000
    write('workflow.json',wf)
    runner('plan','--lanes','2','--max','1')
    assert runner('next','2')['brief']['needs'][0]['id']=='b002'
    write('workflow.json',{});runner('status',fail='source or glossary changed');write('workflow.json',wf)
    seen=[]
    for lane in ['2','1','2','1','2']:
        packet=runner('next',lane)
        assert packet['translation_focus']==focus
        answers={r['id']:fixture[int(r['id'][1:])-1][1] for r in packet['rows']}
        if 'b002' in answers:
            answers['b002']=dict(zh=answers['b002'],note=[1,'标签','这里只用定理编号作为标签。'])
        if 'b005' in answers:
            answers['b005']=dict(zh=answers['b005'],note=[1,'结论的限制','这里仍需要进一步审查。'])
        if 'b004' in answers:
            answers['b004']=dict(zh=answers['b004'],marks=[['term','Are',{'nth':2}]])
        seen.extend(answers);runner('submit',lane,data=dict(ticket=packet['ticket'],answers=answers))
    assert seen==['b003','b001','b004','b002','b005']
    assert runner('check')['checked']==len(fixture)
    n=len(invoke('rehearse.py')['passed'])
    h=pipe('build')['html']
    def evidence(*args):
        t=subprocess.check_output([sys.executable,'-B',str(scripts/'evidence.py'),*args],cwd=w,encoding='utf8')
        return [json.loads(line) for line in t.splitlines()]
    assert len(evidence('--all'))==8
    zh=evidence('--all','--zh-only')
    assert zh==[dict(id='b%03d'%i,zh=[z]) for i,(_,z) in enumerate(fixture,1)],zh
    assert evidence('--zh-only','--ids','b002')==[zh[1]]
    assert focus not in (w/'book.json').read_text(encoding='utf8')
    assert evidence('--ids','b006')[-1]['rows'][1]==['A','0.020']
    html=(w/'candidate.html').read_text(encoding='utf8')
    assert '<template id="prompt">' not in html and '复制 Prompt' not in html
    ui=json.loads((w/'candidate-ui.json').read_text(encoding='utf8'))
    assert ui['content']['notes']==2  # Nonadjacent paragraphs still alternate.
    assert ui['coverage']['tables'] and ui['content']['tableRows']==[2] and ui['coverage']['positions']
    assert ui['content']['scanControls'] and ui['coverage']['intro'] and ui['coverage']['turns']
    assert ui['content']['expectScans']==ui['content']['scans']==ui['coverage']['decoded']==1
    assert evidence('--ids','front')[0]['context']==['b001','b003','b005']
    assert len(evidence('--ids','b001'))==2
    assert evidence('--seams')[0]['primary']==['b002','b003','b004']
    allids=sorted(seen)+['b006','front']
    assert set(evidence('--lane','1')[0]['primary']+evidence('--lane','2')[0]['primary'])==set(allids)
    d=dict(book=evidence('--all')[0]['book'],checked=allids,evidence='Fixture source',issues=[],limits='Synthetic test only')
    write('review-ok.json',d)
    release=dict(html=h,unresolved=[],original='fixture',language='fixture',visual='fixture',figures='one synthetic table, compared with the source and DOM',limits='mock')
    write('decision.json',release)
    pipe('deliver','TEST.html',fail='missing or stale review')
    write('no-version.json',{k:v for k,v in d.items() if k!='book'})
    invoke('check_review.py','no-version.json',fail='missing or different review draft')
    write('review-gap.json',dict(d,checked=sorted(seen)+['b006']))
    result=subprocess.run([sys.executable,'-B',str(scripts/'check_review.py'),'review-gap.json'],cwd=w,encoding='utf8',capture_output=True)
    assert result.returncode==2 and json.loads(result.stdout)['missing']==['front'],(result.returncode,result.stderr,result.stdout)
    assert invoke('check_review.py','review-ok.json')['reviewed']==7
    assert not evidence('--pending')[0]['primary']
    front['intro'][0]='修改后的首屏说明。';write('front.json',front)
    invoke('assemble.py')
    delta=evidence('--pending')[0]
    assert delta['primary']==['front']
    invoke('check_review.py','review-ok.json',fail='different review draft')
    write('review-front.json',dict(d,book=delta['book'],checked=['front']))
    assert invoke('check_review.py','review-front.json')['reviewed']==1
    h=pipe('build')['html']
    write('decision.json',dict(html='stale',unresolved=[]))
    pipe('deliver','TEST.html',fail='reviewed a different version')
    assert not (w/'TEST.html').exists()
    write('decision.json',dict(html=h,unresolved=['deliberately open']))
    pipe('deliver','TEST.html',fail='open defects')
    assert not (w/'TEST.html').exists()
    write('decision.json',dict(release,html=h))
    write('review-ok.json',dict(d,limits='changed'))
    pipe('deliver','TEST.html',fail='reports missing or changed')
    write('review-ok.json',d)
    receipt=(w/'candidate-ui.json').read_bytes()
    pipe('deliver',str(root/'Candidate.html'),fail='reserved')
    assert not (root/'Candidate.html').exists() and (w/'candidate-ui.json').read_bytes()==receipt
    delivered=pipe('deliver',str(root/'精读 TEST.html'))
    assert delivered['sha256']==h and (root/'精读 TEST.html').read_bytes()==(w/'candidate.html').read_bytes()
    assert json.loads((w/'精读 TEST-ui.json').read_text(encoding='utf8'))['coverage']['intro']
    # A clean follow-up review cannot erase a previously accepted finding.
    edit=dict(d,book=delta['book'],checked=['b002'],issues=[
        dict(id='b002',part='zh',old='作标签',new='作为标记',why='检查该处用词')])
    write('already.json',dict(edit,issues=[dict(edit['issues'][0],new='作标签（图2）')]))
    invoke('check_review.py','already.json',fail='suggested text already present')
    write('edit.json',edit)
    assert invoke('check_review.py','edit.json')['requires_decision']==['edit.json#1']
    pipe('deliver','blocked.html',fail='missing or stale resolutions')
    assert not (w/'blocked.html').exists()
    decisions={'edit.json#1':dict(action='fixed',why='已改词')}
    write('decision.json',dict(release,html=h,resolutions=decisions))
    pipe('status',fail='old text still present')
    decisions['edit.json#1']['replaced_with']='用“定理 1”作标签'
    write('decision.json',dict(release,html=h,resolutions=decisions))
    pipe('status',fail='already present in original')
    del decisions['edit.json#1']['replaced_with']
    write('decision.json',dict(release,html=h,resolutions={'edit.json#1':dict(action='keep',why='标签吻合原词 label')}))
    assert pipe('status')['next']=='eligible for delivery'

    before=next(r['before'] for r in map(json.loads,(w/'review.jsonl').read_text(encoding='utf8').splitlines()) if r['id']=='b002')
    def revise(zh,report,previous):
        write('corrections.json',dict(b002=dict(before=before,after=zh,why='核对标签和图号')))
        invoke('assemble.py')
        todo,*rows=evidence('--pending')
        assert todo['primary']==['b001','b002','b003','b004'],todo
        changed=next(r for r in rows if r['id']=='b002')
        assert changed['previous_zh']==[previous] and changed['units'][0]['zh']==zh
        assert all('previous_zh' not in r for r in rows if r is not changed)
        assert changed['prior_issues'][0]==dict(key='edit.json#1',old='作标签',why='检查该处用词')
        assert evidence('--pending','--zh-only')[1]==dict(id='b002',zh=[zh])
        write(report,dict(d,book=todo['book'],checked=todo['primary']))
        return invoke('check_review.py',report)['requires_decision']
    fixed=fixture[1][1].replace('作标签','作为标记')
    wrong=fixed.replace('图2','表2')
    assert revise(wrong,'delta1.json',fixture[1][1])==['edit.json#1','ref:b002:1']
    write('decision.json',dict(release,html=pipe('build')['html'],resolutions=decisions))
    pipe('deliver','blocked.html',fail='ref:b002:1')
    assert not (w/'blocked.html').exists()
    assert revise(fixed,'delta2.json',wrong)==['edit.json#1']
    write('decision.json',dict(release,html=pipe('build')['html'],resolutions=decisions))
    assert pipe('status')['next']=='eligible for delivery'
    alternate='证明中把“定理 1”用作标签（图2）。'
    assert revise(alternate,'delta3.json',fixed)==['edit.json#1']
    decisions['edit.json#1']['replaced_with']='用作标签'
    write('decision.json',dict(release,html=pipe('build')['html'],resolutions=decisions))
    assert pipe('status')['next']=='eligible for delivery'
    write('fresh.json',dict(d,book=evidence('--all')[0]['book']))
    receipt=json.loads((w/'review-pass.json').read_text(encoding='utf8'))
    del receipt['findings']  # Legacy receipts have only the original report hashes.
    write('review-pass.json',receipt)
    assert invoke('check_review.py','--full','fresh.json')['requires_decision']==['edit.json#1']
    assert invoke('check_review.py','--pending')['requires_decision']==['edit.json#1']
    print(dump(dict(delivery=True,resolutions=True,dependencies=True,references=True,delta=True,mock=True,signals=signals,recovery=n,offline=True,stale_blocked=True,defects_blocked=True)))
