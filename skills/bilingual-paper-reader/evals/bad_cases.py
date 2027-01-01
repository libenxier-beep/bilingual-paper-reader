"""Cheap regressions. Run directly with Python, no PDF packages, browser or model."""
import hashlib,json,os,re,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import assemble,check_review,evidence,pipeline,reader,source_check,spotcheck

class Cases(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(tmp.name)

    def source(self,*texts):
        Path('primary.txt').write_text(''.join(f'[PAGE {i:02d}]\n{s}\n' for i,s in enumerate(texts,1)),encoding='utf8')
        return dict(pages=len(texts),manifest=[dict(text_hash=hashlib.sha256(s.encode()).hexdigest()) for s in texts])

    def test_review_directory_alias(self):
        # Windows may return a short TEMP path from getcwd and a long name from resolve.
        root=Path.cwd()
        report=root/'评审'/'one.json'
        report.parent.mkdir()
        report.write_text('{}',encoding='utf8')
        alias=root/root.name/'..'
        with patch.object(Path,'cwd',return_value=alias):
            self.assertEqual(check_review.report_hashes([report]),{'评审/one.json':reader.sha(report)})
            with self.assertRaises(ValueError):
                check_review.report_hashes([Path(__file__).resolve()])

    def test_setup_reuse_and_browser_fallback(self):
        import setup
        ready=dict(ok=True,missing=[],errors=[])
        absent=dict(ok=False,missing=[],errors=['browser'],needs_browser=True)
        with patch.dict(os.environ,{},clear=False),patch.object(setup,'run') as run:
            with patch.object(setup,'probe',return_value=ready):
                self.assertEqual(setup.prepare(),ready)
                run.assert_not_called()
            with patch.object(setup,'probe',side_effect=[absent,ready]):
                self.assertEqual(setup.prepare(),ready)
                self.assertEqual(run.call_count,1)
                self.assertEqual(run.call_args.args[1:],('-m','playwright','install','--only-shell','chromium'))
            run.reset_mock()
            with patch.object(setup,'probe',return_value=dict(absent,needs_browser=False)):
                self.assertFalse(setup.prepare()['ok'])
                run.assert_not_called()

    def test_doctor_rejects_browser_that_cannot_open_an_offline_page(self):
        import doctor
        browser=MagicMock()
        browser.new_page.side_effect=RuntimeError('Browser.new_page: target closed')
        with patch.dict(sys.modules,{'playwright.sync_api':MagicMock()}), \
             patch.object(doctor.importlib,'import_module'),patch.object(doctor,'version',return_value='99'), \
             patch.object(doctor,'launch',return_value=(browser,'chrome')):
            report=doctor.inspect()
        self.assertFalse(report['ok'])
        self.assertIsNone(report['browser'])
        self.assertFalse(report['needs_browser'])
        self.assertIn('Browser.new_page: target closed',report['errors'])
        browser.new_page.assert_called_once_with(offline=True)
        browser.close.assert_called_once_with()

    def test_setup_explicit_browser_and_windows_paths(self):
        import doctor
        with self.assertRaises(ValueError):
            list(doctor.browsers('win32',{'CHROME_BIN':'relative.exe'}))
        self.assertEqual(list(doctor.browsers('linux',{'CHROME_BIN':sys.executable})),[sys.executable])
        locations=list(doctor.browsers('win32',{'ProgramFiles':'root','ProgramFiles(x86)':'x86','LOCALAPPDATA':'local'}))
        self.assertIn(str(Path('root/Google/Chrome/Application/chrome.exe')),locations)
        self.assertIn(str(Path('x86/Microsoft/Edge/Application/msedge.exe')),locations)
        self.assertIn(str(Path('local/Microsoft/Edge/Application/msedge.exe')),locations)
        self.assertIsNone(locations[-1])

    def test_paper_focus_survives_resume_and_is_frozen(self):
        Path('source.pdf').write_bytes(b'fixture')
        self.source('One\nTwo')
        reader.put('inventory.json',dict(sha256=reader.sha('source.pdf'),pages=1))
        reader.put('bib.json',dict(refs=[]))
        reader.put('glossary.json',{})
        layout=dict(blocks=[dict(pg=1,en=x) for x in ('One','Two')])
        for bad in (' ',['wrong type']):
            reader.put('layout.json',dict(layout,translation_focus=bad))
            with self.assertRaisesRegex(ValueError,'translation_focus'):reader.plan(620,1,1)
        focus='核对条件只限定哪一项。'
        reader.put('layout.json',dict(layout,translation_focus=focus))
        reader.plan(620,1,1)
        first=reader.next_packet(reader.frozen(),1)
        reader.submit(reader.frozen(),1,dict(ticket=first['ticket'],answers={'b001':'第一项'}))
        self.assertEqual(reader.next_packet(reader.frozen(),1)['translation_focus'],focus)
        reader.put('layout.json',layout)
        with self.assertRaisesRegex(ValueError,'source or glossary changed'):reader.frozen()

    def test_concurrent_submit_and_resume(self):
        import subprocess
        from concurrent.futures import ThreadPoolExecutor
        Path('source.pdf').write_bytes(b'fixture')
        self.source('A\nB')
        reader.put('inventory.json',dict(sha256=reader.sha('source.pdf'),pages=1))
        reader.put('layout.json',dict(blocks=[dict(pg=1,en=x) for x in ('A','B')]))
        reader.put('bib.json',dict(refs=[]))
        reader.put('glossary.json',{})
        reader.plan(620,1,1)
        plan=reader.frozen()
        first,second=plan['jobs']
        self.assertNotIn('translation_focus',first)
        def send(zh):
            payload=dict(ticket=first['ticket'],answers={'b001':zh})
            p=subprocess.run([sys.executable,'-B',reader.__file__,'submit','1'],
                             env=dict(os.environ,PYTHONIOENCODING='ascii'),timeout=20,
                             input=reader.encode(payload),encoding='utf8',capture_output=True)
            if p.returncode:
                self.assertIn('conflicting replay',p.stderr)
                return 'conflict'
            reply=reader.dec(p.stdout)
            if reply.get('committed')==first['batch']:return 'committed'
            self.assertEqual(reply,{'already_committed':first['batch']})
            return 'replay'
        with ThreadPoolExecutor(4) as pool:
            outcomes=list(pool.map(send,['甲𝑥','乙𝑥']*2))
        self.assertCountEqual(outcomes,['committed','replay','conflict','conflict'])
        lane=Path('lane1.jsonl')
        saved=lane.read_bytes()
        self.assertEqual(saved.count(b'\n'),1)
        self.assertNotIn(b'\r',saved)
        self.assertIn(reader.dec(saved.decode())['answers']['b001'],('甲𝑥','乙𝑥'))
        saved=saved.replace(b'\n',b'\r\n')  # Preserve existing receipt bytes on resume.
        lane.write_bytes(saved)
        reader.submit(plan,1,dict(ticket=second['ticket'],answers={'b002':'后续'}))
        self.assertTrue(lane.read_bytes().startswith(saved))
        self.assertEqual(reader.result(reader.frozen())['b002'],'后续')

    def test_literal_page_marker(self):
        raw=['First\n[PAGE 02]\nStill first','Second']
        self.assertEqual(source_check.pages(self.source(*raw)),raw)

    def test_missing_or_duplicate_despite_valid_translation_ids(self):
        claim='The finding holds only when samples are independent.'
        a='First section has an example.';b='We finish with a short discussion.'
        inv=self.source('Title\n'+a+'\n'+claim+'\n'+b)
        def compare(s):
            return source_check.inspect(inv,dict(title='Title',blocks=[dict(pg=1,en=x) for x in s]),dict(refs=[]))
        self.assertFalse(compare([a,claim,b]))
        self.assertIn('missing',compare([a,b])['1'])
        self.assertIn('extra',compare([a,claim,claim,b])['1'])

    def test_crosspage_and_references(self):
        inv=self.source('Title\nThe result depends on the','initial conditions and the sampling method.\nA. Author. Test.')
        lay=dict(title='Title',blocks=[dict(pg=1,en='The result depends on the initial conditions and the sampling method.',breakAt='initial conditions')])
        self.assertFalse(source_check.inspect(inv,lay,dict(refs=[dict(pg=2,text='A. Author. Test.')])))

    def test_single_missing_qualifier(self):
        s='The precondition was not satisfied for any of the wet samples in our experiments.'
        self.assertIn('not',source_check.missing(source_check.words(s),source_check.words(s.replace(' not',''))))

    def test_break_at_identifies_block(self):
        inv=self.source('Title\nOne.\nTwo.', 'Two.')
        for anchor in ('absent','Two'):
            blocks=[dict(pg=1,en='One.'),dict(pg=1,en='Two. Two.',breakAt=anchor)]
            with self.assertRaisesRegex(ValueError,r'breakAt.*b002.*1'):
                source_check.inspect(inv,dict(title='Title',blocks=blocks),dict(refs=[]))

    def test_scan_needs_manual_review(self):
        x=source_check.inspect(self.source(''),dict(title='Title',blocks=[]),dict(refs=[]))
        self.assertIn('manual',x['1'])

    def test_document_routes(self):
        root=Path(__file__).resolve().parents[1]
        refs=root/'references'
        entry=(root/'SKILL.md').read_text(encoding='utf8')
        self.assertFalse((refs/'reading.txt').exists())
        for path in [root/'SKILL.md',root/'README.md',*refs.glob('*.md')]:
            body=path.read_text(encoding='utf8')
            self.assertNotIn('reading.txt',body,str(path))
            if path.parent==refs:
                self.assertIn('](references/'+path.name,entry)
            for link in re.findall(r'\]\(([^)\s]+)\)',body):
                if '://' in link:continue
                name,_,section=link.partition('#')
                target=(path.parent/name).resolve() if name else path
                if not target.is_relative_to(root):continue  # optional repo-level docs
                self.assertTrue(target.is_file(),f'{path.name}: {link}')
                if section:
                    headings=re.findall(r'^#+ (.+)$',target.read_text(encoding='utf8'),re.M)
                    self.assertIn(section,[h.lower().replace(' ','-') for h in headings],link)
        template=(root/'assets/reader.html').read_text(encoding='utf8')
        self.assertNotRegex(template,r"""(?i)<template\b[^>]*\bid\s*=\s*['"]?prompt\b|复制\s*Prompt|template#prompt""")

    def test_bilingual_public_docs(self):
        from html import unescape
        skill=Path(__file__).resolve().parents[1]
        repo=skill.parent.parent
        if skill.parent.name!='skills' or not (repo/'docs/demo-data.json').is_file():
            self.skipTest('standalone skill without the public site')
        zh=(repo/'README.md').read_text(encoding='utf8')
        en=(repo/'README.en.md').read_text(encoding='utf8')
        # Keep executable examples and screenshots aligned without prescribing the prose.
        for pattern in (r'```sh\n(.*?)```',r'!\[[^\]]*\]\(([^)]+)\)'):
            expected=re.findall(pattern,zh,re.S)
            self.assertTrue(expected)
            self.assertEqual(expected,re.findall(pattern,en,re.S))
        for lang,body,other in [('zh',zh,'README.en.md'),('en',en,'README.md')]:
            self.assertIn(f']({other})',body)
            page=(repo/'docs'/lang/'index.html').read_text(encoding='utf8')
            prompt=re.search(r'```text\n(.*?)\n```',body,re.S)
            self.assertIsNotNone(prompt)
            self.assertIn(prompt[1],unescape(page))

    def test_document_examples(self):
        refs=Path(__file__).resolve().parents[1]/'references'
        source=(refs/'source.md').read_text(encoding='utf8')
        translation=(refs/'translation.md').read_text(encoding='utf8')
        # Run the published inline examples through the same validators as real inputs.
        def example(text,key):
            values=(v for v in re.findall(r'`([^`\n]+)`',text) if '"'+key+'"' in v)
            return json.loads(next(values))
        front,table=example(source,'intro'),example(source,'rows')
        self.assertEqual(len(front['intro']),3)
        assemble.intro_evidence(front,dict(blocks=[dict(en='only when')] * 20))
        reader.validate_block(table,'tab1')
        mark=example(translation,'nth')
        self.assertEqual(reader.select_mark('memory and memory',mark)[2],11)

    def test_scope_and_certainty_pairs(self):
        # Identical source, one faithful rendition and one cue lost in translation.
        cases=[
            ('scope','The effect holds only if samples are independent.',
             '只有样本独立时，效应才成立。','当样本独立时，效应成立。'),
            ('scope','Only verified users can log in.',
             '通过验证的用户才能登录。','当前用户均能登录。'),
            ('scope','Only researchers attended.',
             '只有研究人员出席。','刚才有研究人员出席。'),
            ('scope','Only trained staff qualify.',
             '仅受训员工符合要求。','这些人才符合要求。'),
            ('scope','The rule applies only to new tasks.',
             '新任务才适用这条规则。','这条规则适用于当时的任务。'),
            ('scope','It succeeds only if the input is valid.',
             '输入有效才会成功。','只要输入有效就会成功。'),
            ('certainty','Treatment may improve reliability.',
             '治疗可能提高可靠性。','治疗会提高可靠性。'),
            ('certainty','The effect might be substantial.',
             '效果或许很可观。','效果一定很可观。'),
            ('certainty','The method could lower costs.',
             '这种方法可降低成本。','这种可行的方法会降低成本。'),
            ('certainty','Agents may use tools.',
             '智能体可以使用工具。','智能体使用的是可靠工具。'),
            ('certainty','A or B may fail.',
             '甲或乙也许会失败。','甲或乙一定会失败。'),
        ]
        for flag,en,good,bad in cases:
            for zh,expected in [(good,False),(bad,True)]:
                with self.subTest(flag=flag,zh=zh):
                    self.assertEqual(flag in spotcheck.flags(dict(en=en,zh=zh),{}),expected)

    def test_invalid_intro_basis(self):
        with self.assertRaisesRegex(ValueError,'intro_sources'):
            assemble.intro_evidence({},dict(blocks=[]))
        for group in ([],['b009'],[dict(id='b001',quote='invented')],[dict(id='b001',quote='we')]):
            with self.subTest(group=group),self.assertRaises(ValueError):
                assemble.intro_evidence(dict(intro_sources=[['b001'],['b001'],group]),dict(blocks=[dict(en='we think we can')]))

    def test_first_lane_owns_front_references_and_page_flags(self):
        plan=dict(lanes=2,jobs=[dict(lane=1,rows=[dict(id='b001')]),dict(lane=2,rows=[dict(id='b002')])])
        index=dict(b001={},b002={},front=dict(audit=dict(intro_sources=[['b002']]*3)),source={'1':{}},refs='digest')
        one,ctx,_=evidence.select(plan,index,'lane',lane=1)
        two,_,_=evidence.select(plan,index,'lane',lane=2)
        self.assertEqual(ctx,['b002'])
        self.assertEqual(one,['b001','front','source','refs'])
        self.assertEqual(two,['b002'])

    def test_revision_compares_actual_units_and_legacy_excerpts(self):
        row=dict(units=[dict(en='It may help.',zh='这可能有帮助。'),dict(en='It may not.',zh='也可能没用。')])
        old=dict(units=[dict(en='It may help. It may not.',zh='这一定有帮助。')])
        index={'b001':row,'b002':row,'front':{'zh':'导言'},'source':[]}
        issue=dict(id='b001',part='zh',old='一定',new='或许',why='第二句明确保留相反可能。')
        prev=dict(items={'b001':reader.fp(old),'b002':reader.fp(row)},findings={'first#1':issue})
        legacy=evidence.changes(index,prev)
        self.assertEqual(legacy,{'b001':dict(prior_issues=[dict(key='first#1',old='一定',why=issue['why'])])})
        prev['reviewed_zh']=check_review.translations({'b001':old,'b002':row})
        self.assertEqual(evidence.changes(index,prev)['b001']['previous_zh'],['这一定有帮助。'])
        prev['reviewed_zh']=check_review.translations(index)
        self.assertEqual(evidence.changes(index,prev),{})

    def test_delta_includes_dependencies_but_not_other_sections(self):
        old={f'b{i:03d}':i for i in range(1,9)}
        old['front']=dict(audit=dict(intro_sources=[['b002'],['b001'],['b008']]))
        plan={'jobs':[dict(brief=dict(at='b006',needs=[dict(id='b002')]))]}
        prev={'items':{k:reader.fp(v) for k,v in old.items()}}
        new=dict(old,b002='revised')
        self.assertEqual(check_review.pending(plan,new,prev),['b001','b002','b003','b006','front'])
        self.assertEqual(check_review.pending(plan,dict(old,front=old['front']|{'meta':'new'}),prev),['front'])

    def test_unlabelled_figures_on_both_sides_of_cut(self):
        keys=['b998','b999','b1000','b1001','b1002']
        index={k:dict(kind=kind,units=[] if kind=='figure' else [{}]) for k,kind in zip(keys,['p','figure','heading','figure','p'])}
        index['front']=dict(audit=dict(intro_sources=[['b998']]*3))
        jobs=[dict(lane=1,rows=[dict(id=keys[0])]),dict(lane=2,rows=[dict(id=keys[2]),dict(id=keys[-1])])]
        self.assertEqual(evidence.select({'jobs':jobs},index,'seams')[0],keys)

    def test_repeated_mark_in_later_unit(self):
        s='memory first. 𝑥 memory second; memory last.'
        r=dict(id='b001',kind='p',en=s)
        def mark(*marks):
            return reader.split(r,dict(zh='首句',cuts=[['𝑥 memory','次句']],marks=list(marks)))
        u=mark(['term','memory',{'nth':2}],['risk','memory',s.rindex('memory')])[1]
        self.assertEqual(u['marks'][0],['term','memory',3])
        self.assertEqual(list(reader.mark_ranges(u)),[(2,8),(17,23)])
        for bad in (['term','memory'],['term','memory',{'nth':4}],['term','memory',-1],
                    ['risk','first. 𝑥'],['term','memory',{'nth':True}]):
            with self.assertRaises(ValueError):mark(bad)
        with self.assertRaises(ValueError):mark(['term','memory',{'nth':2}],['risk','memory second'])
        r['en']='𝑥 Table 1 and x, then x again'
        u=reader.split(r,dict(zh='表格',marks=[['term','x',{'nth':2}]]))[0]
        assemble.link(u,{'tab1'})
        self.assertEqual(u['links'],[['Table 1','tab1']])
        with self.assertRaises(ValueError):assemble.footnote([u],'x again','b009','b001')

    def test_webp_fallback(self):
        # No Pillow needed for ordinary static tests. Simulate an unavailable encoder.
        from types import SimpleNamespace
        import render
        img=SimpleNamespace(convert=lambda mode:None)
        with patch.dict(sys.modules,{'PIL':SimpleNamespace(features=SimpleNamespace(check=lambda f:False))}), \
             patch.object(render,'jpg',return_value='jpeg'):
            self.assertEqual(render.scan_image(img),'jpeg')

    def test_native_table_shape(self):
        b=dict(kind='table',alt='Amounts',rows=[['Item','Value'],['A','0.020']])
        reader.validate_block(b,'tab1')
        for bad in (dict(kind='figure'), dict(rows=[['A']]),dict(rows=[['A'],['B','C']]),dict(rows=[['A'],[0]])):
            with self.assertRaises(ValueError):reader.validate_block(b|bad,'tab1')

    def test_reversed_prose_hint(self):
        a='The sample included participants from four different cities.'
        b='Each participant answered the questions in a different order.'
        inv=self.source(a+'\n'+b)
        def report(x,y):
            return source_check.inspect(inv,dict(title='',blocks=[dict(pg=1,en=t) for t in (x,y)]),dict(refs=[]))
        self.assertFalse(report(a,b))
        self.assertEqual(report(b,a)['1']['order_hint'],['b001','b002'])

    def test_footnote_intervals(self):
        for units,term in [([dict(en='two'),dict(en='words')],'two words'),
                           ([dict(en='abc def',marks=[['term','bc']])],'abc'),
                           ([dict(en='abc def',marks=[['term','abc']])],'bc d'),
                           ([dict(en='Table 1',links=[['Table 1','tab1']])],'1')]:
            with self.subTest(term=term),self.assertRaises(ValueError):
                assemble.footnote(units,term,'b009','b001')
        u=dict(en='alpha†',marks=[['term','alpha']])
        assemble.footnote([u],'†','b009','b001')
        self.assertEqual(u['links'],[['†','note-b009']])

    def test_bad_fields_fail_cleanly(self):
        for invalid in [dict(h=0),dict(h=4),dict(kind='typo'),dict(kind='table')]:
            with self.assertRaises(ValueError):reader.validate_block(invalid,'b001')
        with self.assertRaises(ValueError):
            reader.split(dict(id='b001',en='Example',kind='p'),dict(zh='示例',note=[1,42,'说明']))

    def test_semantic_triage(self):
        cases=[('30%','3%','number'),('−4','4','number'),('5 ms','5 秒','unit'),
               ('x ≤ 3','x > 3','inequality'),('not established','已证实','negation'),
               ('only if valid','成立','scope'),('may work','一定有效','certainty'),
               ('associated with','导致','causality'),('higher than','低于','direction')]
        for en,zh,flag in cases:
            with self.subTest(en=en):self.assertIn(flag,spotcheck.flags(dict(en=en,zh=zh),{}))
        self.assertFalse(spotcheck.flags(dict(en='30 percent, 5 ms, 1,000',zh='百分之30，5 毫秒，1000'),{}))
        self.assertIn('term memory',spotcheck.flags(dict(en='memory',zh='回忆'),{'memory':'记忆'}))
        self.assertFalse(spotcheck.flags(dict(en='memory',zh='工作记忆'),{'memory':'记忆（见定义）'}))

    def test_reference_pairs(self):
        def refs(en,zh):
            return [f for f in spotcheck.flags(dict(en=en,zh=zh),{}) if f.startswith('reference-')]
        for en,zh in [('Fig. 2','图2'),('Eq. (4)','式（4）'),('Figure 2(b)','图 2b'),
                      ('Table S2','表 S2'),('Figs. 2 and 3','见图2、图3'),('Tables 3–5','表3至5'),
                      ('Fig. 2 and Table 1','表1和图2'),('Two flows (3)','两条流线（3）')]:
            self.assertNotIn('reference-conflict',refs(en,zh),(en,zh))
        for en,zh in [('Fig. 2','表2'),('Equation (3)','图3'),('Figure 2(b)','图2(a)'),
                      ('Fig. 2 (b)','图 2（a）'),('Table 1 vs Fig. 2','图1和表2'),('Table S2','表 S3')]:
            self.assertEqual(refs(en,zh),['reference-conflict'],(en,zh))
        for en,zh in [('Figs. 2 and 3','图3和2'),('Table 3–5','表4至5'),('Eq. (2) and (3)','式（3）、（2）'),
                      ('Fig. 2b','图2'),('Figure 2','图二'),('Fig. 2','见图二和表3')]:
            self.assertEqual(refs(en,zh),['reference-check'],(en,zh))
        for zh in ['见下文','见表二','见表 2 和图 3']:
            self.assertEqual(refs('Table 2',zh),['reference-check'])

    def test_dependency_follows_heading_and_explicit_use(self):
        index={f'b{i:03d}':dict(kind='p',units=[{}]) for i in range(1,11)}
        index['b005']['kind']='heading'
        index['b006']=dict(kind='figure',units=[])
        index['front']=dict(audit=dict(intro_sources=[['b001']]))
        prev={'items':{k:reader.fp(v) for k,v in index.items()}}
        index['b002']['units']=[dict(zh='新口径')]
        need=dict(id='b002',uses=['b009'])
        card=dict(at='b005',needs=[need])
        m={'jobs':[dict(brief=card,rows=[dict(id=k) for k in ['b005','b007','b008','b009']]),
                   dict(brief=dict(at='b010',needs=[]),rows=[dict(id='b010')])]}
        self.assertEqual(check_review.pending(m,index,prev),['b001','b002','b003','b005','b007','b009'])
        self.assertEqual(evidence.select(m,index,'ids',['b007'])[1],['b002'])
        self.assertEqual(evidence.select(m,index,'ids',['b009'])[1],['b002'])
        self.assertEqual(evidence.select(m,index,'ids',['b008'])[1],[])
        cut={'jobs':[dict(lane=1,rows=[dict(id='b004')]),
                     dict(m['jobs'][0],lane=2,brief=dict(card,test='核分母')),dict(m['jobs'][1],lane=2)]}
        primary,ctx,_=evidence.select(cut,index,'seams')
        self.assertEqual(primary,['b004','b005','b006','b007','b009'])
        self.assertEqual(ctx,['b002'])
        del need['uses']
        index['b007']['kind']=index['b008']['kind']=index['b009']['kind']='heading'
        self.assertNotIn('b010',check_review.dependencies(m,index)['b002'])
        self.assertNotIn('b010',evidence.select(cut,index,'seams')[0])

    def test_dependency_target_must_be_in_its_section(self):
        import continuity
        rows=[dict(id=k) for k in ('b001','b002','b003','b004')]
        blocks={r['id']:dict(en='unit') for r in rows}
        need=dict(id='b001',quote='unit',meaning='单位',uses=['b003'])
        wf=dict(sections=[dict(at=k,goal='核对',test='分母',needs=[need] if k=='b002' else [])
                          for k in ('b001','b002','b004')])
        self.assertIn('b002',continuity.validate(wf,rows,blocks))
        for wrong in [['b001'],['b004'],['b999'],'b003',[1]]:
            need['uses']=wrong
            with self.assertRaises(ValueError):continuity.validate(wf,rows,blocks)

    def test_disposition_rechecks_exact_field(self):
        items={'first.json#1':dict(id='b002',part='zh',old='访客'),
               'ref:b003:1':None}
        index={'b002':dict(units=[dict(en='visit',zh='访客')])}
        a={'first.json#1':dict(action='fixed',why='按原文回改'),
           'ref:b003:1':dict(action='keep',why='已对照原表核实')}
        for bad in [{},dict(a,other={}),{**a,'first.json#1':dict(action='keep',why=' ')},
                    {**a,'ref:b003:1':dict(action='fixed',why='仍冲突')},a]:
            with self.assertRaises(ValueError):check_review.verify_resolutions(items,index,bad)
        index['b002']['units'][0]['zh']='到访'
        check_review.verify_resolutions(items,index,a)
        check_review.verify_resolutions(items,index,{**a,'first.json#1':dict(action='keep',why='作者确认')})
        check_review.verify_resolutions({},index,{})
        items['first.json#1'].update(old='显著',new='不显著')
        index['b002']['units'][0]['zh']='不显著'
        check_review.verify_resolutions(items,index,a)
        index['b002']['units'][0]['zh']='不显著，但差异显著'
        with self.assertRaises(ValueError):check_review.verify_resolutions(items,index,a)

    def test_alternative_revision_is_exact_and_scoped(self):
        items={'r':dict(id='b001',part='zh',old='显著',new='不显著')}
        alt='未达到显著性水平'
        def verify(text,**fields):
            index={'b001':dict(units=[dict(zh=v,en=alt) for v in text])}
            check_review.verify_resolutions(items,index,{'r':dict(why='已核原文',**fields)})
        verify(['差异并不显著'],action='fixed')
        with self.assertRaisesRegex(ValueError,'replace_with'):
            verify(['差异并不显著'],action='fixed',replace_with=alt)
        with self.assertRaises(ValueError):verify([alt],action='fixed')
        verify(['差异'+alt],action='fixed',replaced_with=alt)
        for bad in (None,42,'','  ','显著','缺少的片段'):
            with self.assertRaises(ValueError):verify([alt],action='fixed',replaced_with=bad)
        with self.assertRaises(ValueError):verify([alt+'，显著'],action='fixed',replaced_with=alt+'，显著')
        for values in (['差异很小'],[alt,alt],[alt,'显著'],[alt+'，显著']):
            with self.assertRaises(ValueError):verify(values,action='fixed',replaced_with=alt)
        with self.assertRaises(ValueError):verify([alt],action='keep',replaced_with=alt)

    def test_save_cleans_up_after_failure(self):
        path=Path('draft.json')
        reader.save(path,'before')
        for op in ('fsync','replace'):
            with patch.object(reader.os,op,side_effect=OSError('failed')):
                with self.assertRaises(OSError):reader.save(path,'after')
            self.assertEqual(path.read_text(encoding='utf8'),'before')
            self.assertEqual(list(Path('.').iterdir()),[path])

    def test_reserved_name_protects_build_report(self):
        Path('candidate.html').write_bytes(b'sample')
        Path('candidate-ui.json').write_bytes(b'original')
        out=Path('elsewhere')
        out.mkdir()
        with patch.object(pipeline,'verify',return_value={'html':reader.sha('candidate.html')}), \
             patch.object(pipeline,'browser') as browser:
            for name in ['candidate.html','Candidate.html','CANDIDATE.html']:
                with self.assertRaisesRegex(ValueError,'reserved'):pipeline.deliver(out/name)
            browser.assert_not_called()
        self.assertFalse(list(out.iterdir()))
        self.assertEqual(Path('candidate-ui.json').read_bytes(),b'original')

    def test_delivery_rollback_and_retry(self):
        f=Path('out.html')
        Path('candidate.html').write_bytes(b'sample')
        with patch.object(pipeline,'verify',return_value={'html':reader.sha('candidate.html')}):
            with patch.object(pipeline,'browser',side_effect=ValueError('failed')):
                with self.assertRaises(ValueError):pipeline.deliver(f)
                self.assertFalse(f.exists())
            with patch.object(pipeline,'browser'):pipeline.deliver(f)
            self.assertEqual(f.read_bytes(),b'sample')
            with self.assertRaises(ValueError):pipeline.deliver(f)
            self.assertEqual(f.read_bytes(),b'sample')

if __name__=='__main__':unittest.main()
