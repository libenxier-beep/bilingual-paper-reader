$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = $OutputEncoding
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:UV_NO_PROGRESS = '1'
$env:UV_SYSTEM_CERTS = 'true'
$env:UV_NATIVE_TLS = 'true'
$env:PLAYWRIGHT_DOWNLOAD_CONNECTION_TIMEOUT = '90000'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
$root = 'C:\ReaderTrial'
Set-Location -LiteralPath $root
$pdf = Join-Path $root 'reading.pdf'
$sourceHash = '2f9056a6c182174d585160bd1864a76a82256f9124a70ca6e3475f40937e99f0'
if ((Get-FileHash -LiteralPath $pdf -Algorithm SHA256).Hash -ne $sourceHash) { throw 'Unexpected attachment' }
$job = Join-Path $root 'job'
$repo = Join-Path $root 'bilingual-paper-reader-main'
$sk = Join-Path $repo 'skills\bilingual-paper-reader'
function Get-ReaderArchive([string]$Url, [string]$Archive) {
    for ($i=0; $i -lt 3; $i++) {
        try {
            $client = New-Object Net.WebClient
            try {
                $client.Headers['User-Agent'] = 'ReaderTrial/1.0'
                $client.DownloadFile($Url,$Archive)
            } finally { $client.Dispose() }
            return
        } catch {
            if ($i -eq 2) { throw }
            Start-Sleep -Seconds 2
        }
    }
}
if (!(Test-Path -LiteralPath "$sk\SKILL.md")) {
    if (Test-Path -LiteralPath $repo) { throw 'Existing incomplete repository' }
    $repoZip = Join-Path $root 'paper-reader-main.zip'
    Get-ReaderArchive 'https://codeload.github.com/libenxier-beep/bilingual-paper-reader/zip/refs/heads/main' $repoZip
    Expand-Archive -LiteralPath $repoZip -DestinationPath $root
}
Set-Location -LiteralPath $sk
Write-Output "Skill root $sk"
Write-Output "SKILL.md SHA256 $((Get-FileHash -LiteralPath '.\SKILL.md').Hash)"
$hostPython = $null
function Find-ReaderPython([string]$program, [string[]]$opt) {
    if (!$program -or $program -like '*\Microsoft\WindowsApps\python*.exe') { return }
    $answer = & $program @opt -B -c 'import sys;print(sys.executable if sys.version_info >= (3,10) else str())'
    if ($LASTEXITCODE -eq 0 -and $answer -and (Test-Path -LiteralPath $answer -PathType Leaf)) { return $answer }
}
if (Test-Path -LiteralPath '.\.venv\Scripts\python.exe') {
    $hostPython = Find-ReaderPython (Resolve-Path '.\.venv\Scripts\python.exe').Path @()
}
foreach ($name in @('python.exe','python3.exe','py.exe')) {
    if ($hostPython) { break }
    $tool = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($null -ne $tool) {
        if ($name -eq 'py.exe') { $hostPython = Find-ReaderPython $tool.Source @('-3') }
        else { $hostPython = Find-ReaderPython $tool.Source @() }
    }
}
if ($hostPython) {
    Write-Output "Interpreter $hostPython"
    $out = & $hostPython -B scripts/setup.py
} else {
    $uv = (Get-Command 'uv.exe' -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
    if (!$uv) {
        $bin = Join-Path $root 'uv-bin'
        if (!(Test-Path -LiteralPath "$bin\uv.exe")) {
            $arch = 'x86_64'
            if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { $arch = 'aarch64' }
            $uvZip = Join-Path $root 'uv.zip'
            Write-Output "Installing portable uv for $arch"
            Get-ReaderArchive "https://github.com/astral-sh/uv/releases/latest/download/uv-$arch-pc-windows-msvc.zip" $uvZip
            Expand-Archive -LiteralPath $uvZip -DestinationPath $bin
        }
        $uv = (Get-ChildItem -Path $bin -Filter uv.exe -File -Recurse | Select-Object -First 1).FullName
        if (!$uv) { throw 'uv unavailable' }
        $env:PATH = (Split-Path $uv) + ';' + $env:PATH
    }
    & $uv --version
    $out = & $uv run --no-project --python 3.12 python -B scripts/setup.py
}
$setupCode = $LASTEXITCODE
Write-Output $out
if ($setupCode -ne 0) { throw "setup failed ($setupCode)" }
$setup = $out | ConvertFrom-Json
$py = $setup.python
if (!$setup.ok -or !(Test-Path -LiteralPath $py -PathType Leaf)) { throw 'Skill environment check failed' }

@'
import os, sys, subprocess, json, hashlib
from pathlib import Path
from collections import Counter
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(sys.argv[2])/"scripts"))
from doctor import launch

root,sk,job,pdf=map(Path,sys.argv[1:5])
source_hash=sys.argv[5]
def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,obj):
    with Path(path).open('x',encoding='utf-8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2)
def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def execute(name,*args,send=None,show=True):
    cmd=[sys.executable,'-B',str(sk/'scripts'/(name+'.py')),*map(str,args)]
    proc=subprocess.run(cmd,input=None if send is None else json.dumps(send,ensure_ascii=False),stdout=subprocess.PIPE,encoding='utf-8')
    if show or proc.returncode:
        print(name,*args,proc.stdout.strip(),flush=True)
    proc.check_returncode()
    return proc.stdout.strip()
def reader(*args,**kw):
    return json.loads(execute('reader',*args,**kw))
if job.exists():
    raise RuntimeError('Use a fresh working directory to protect receipts.')
start=reader('start',pdf,job)
assert start['pages']==1 and start['sha256']==source_hash
os.chdir(job)
execute('pipeline','route')
primary=Path('primary.txt').read_text('utf-8').split('\n',1)[1]
print(primary)
layout={
 'title':'Counting Visits at Two Reading Rooms','authors':'Reading Lab',
 'blocks':[
  {'pg':1,'h':1,'no':'','en':'Abstract'},
  {'pg':1,'kind':'p','en':'We counted visits, not individual readers, during a two-day simulation. The same reader could visit more than once.'},
  {'pg':1,'h':1,'no':'','en':'Results'},
  {'pg':1,'kind':'p','en':'Table 1 lists the counts. Figure 1 shows the totals for each room.'},
  {'pg':1,'kind':'table','id':'tab1','en':'Table 1. Visits by day and room.','alt':'Visits to the North and South reading rooms on Day 1 and Day 2.','rows':[['Room','Day 1','Day 2'],['North','12','8'],['South','9','6']],'crop':[49,298,560,390]},
  {'pg':1,'kind':'figure','id':'fig1','en':'Figure 1. Total visits over two days.','alt':'Horizontal bars for total visits over two days. North 20, South 15.','crop':[50,414,480,509]},
  {'pg':1,'h':1,'no':'','en':'Limitations'},
  {'pg':1,'kind':'p','en':'The north room recorded 20 visits and the south room recorded 15. These counts do not establish a preference for either room.'},
  {'pg':1,'kind':'info','en':'This is a synthetic example. No observations were collected from real readers.'}],
 'audit':{'p1':'PDF 612 × 792 pt，左上角为原点。题名和署名 y=50–90，摘要 128–186，结果 218–256，表 1 题注 282–293，表格 303–385，图 1 及标签 425–498，图题 535–545，局限 591–650，末行斜体说明 685–695。表格按原页还原行列，图中 North 20、South 15 保留在裁图。仅合并段内换行，末行独立保留，无文献、脚注或附录。'}}
blocks=layout['blocks']
rows=blocks[4]['rows']
assert [sum(map(int,r[1:])) for r in rows[1:]]==[20,15]
# Check every printed word, number and punctuation mark, including the bar labels.
loose=[layout['title'],layout['authors'],*(b['en'] for b in blocks),*(x for row in rows for x in row),'North 20','South 15']
assert Counter(' '.join(loose).split())==Counter(primary.split()), 'source tokens differ'
mapped=' '.join(primary.split())
indices=[mapped.index(t) for t in loose[:11]]
assert indices==sorted(indices)
dump('layout.json',layout)
dump('bib.json',{'pg':1,'refs':[]})
dump('glossary.json',{'visits':'到访人次','individual readers':'读者人数','simulation':'模拟','preference':'偏好','synthetic example':'虚构的示例'})
coverage=reader('coverage')
reader('plan')
terms=read('glossary.json')
print('Glossary',terms)
def submit_batch(keys,answers):
    packet=reader('next',1,show=False)
    assert not packet.get('over') and [r['id'] for r in packet['rows']]==keys
    for r in packet['rows']:
        assert r['en']==blocks[int(r['id'][1:])-1]['en']
    reader('submit',1,send={'ticket':packet['ticket'],'answers':answers})
submit_batch(['b001','b002'],{
 'b001':'摘要',
 'b002':{'zh':'在为期两天的模拟中，我们统计的是到访人次，而非读者人数。','cuts':[['The same reader could visit','同一位读者可以多次到访。']],'marks':[['term','visits, not individual readers'],['condition','a two-day simulation']],'note':[1,'人次怎么算','假设同一位读者来了两次，就记作两人次。仅凭总人次，无法倒推出有多少位不同的读者。']}})
submit_batch(['b003','b004','b005','b006'],{
 'b003':'结果',
 'b004':{'zh':'表 1 列出了各项计数。','cuts':[['Figure 1 shows the totals','图 1 显示了每间阅览室的总到访人次。']]},
 'b005':'表 1. 两间阅览室每天的到访人次。',
 'b006':'图 1. 两天内的总到访人次。'})
submit_batch(['b007','b008','b009'],{
 'b007':'局限性',
 'b008':{'zh':'北阅览室记录的到访人次为 20，南阅览室为 15。','cuts':[['These counts do not establish','这些数字不足以证明读者对哪间阅览室有所偏好。']],'marks':[['thesis','do not establish a preference']],'note':[2,'差额能说明什么','两间阅览室相差 5 人次。表中没有记录每次来的是谁，不能把这个差额理解为多了 5 位读者。']},
 'b009':{'zh':'这是一个虚构的示例。文中没有采集任何真实读者的观测数据。','marks':[['risk','No observations were collected from real readers']]}})
assert reader('next',1)['complete']
assert reader('check')['checked']==9
dump('front.json',{
 'zh':'两间阅览室的到访人次统计',
 'intro':[
  'Reading Lab 用一个为期两天的模拟示例，记录北、南两间阅览室每天有多少人次到访。表 1 按天列出记录，图 1 把每间阅览室两天的数字加在一起。',
  '同一位读者可以多次到访。看见一间阅览室的到访人次更多，能否由此判断来了多少位不同的读者，或读者更喜欢哪一间？',
  '北阅览室两天共计 20 人次，南阅览室共计 15 人次。这个差距不足以证明读者有何偏好，示例中的数据也没有来自真实读者的观测记录。'],
 'intro_sources':[['b002','b004','b005','b006'],['b002','b008'],['b008','b009']]})
dump('objects.json',{
 'tab1':['Room 指阅览室，Day 1 和 Day 2 分别为第 1 天和第 2 天。','North（北阅览室）两天依次为 12、8 人次，South（南阅览室）依次为 9、6 人次。'],
 'fig1':['横条长度表示两天的总到访人次。','上方 North（北阅览室）共 20 人次，下方 South（南阅览室）共 15 人次。']})
execute('assemble')
all_evidence=[json.loads(line) for line in execute('evidence','--all').splitlines()]
ev_header,*proof=all_evidence
by_id={row['id']:row for row in proof}
assert set(by_id)==set(ev_header['primary']) and set(by_id)-{'front','source'}=={f'b{i:03}' for i in range(1,10)}
for n,b in enumerate(blocks,1):
    row=by_id[f'b{n:03}']
    assert ' '.join(u['en'] for u in row['units'])==b['en']
assert by_id['b005']['rows']==rows
assert by_id['b008']['units'][1]['zh']=='这些数字不足以证明读者对哪间阅览室有所偏好。'
assert by_id['b009']['units'][0]['en'].endswith('No observations were collected from real readers.')
# This approval is limited to the actual evidence inspected on the first run.
reviewed_book='7bacb8d931cf4ca5e5818aeda569f47a634a7bd529c4af867223fd42dd973c40'
reviewed_html='e8e0c7e00749714826367675c3220b95136ea20bd8db9223e9bd49a520fce4ac'
checked=['b001','b002','b003','b004','b005','b006','b007','b008','b009','front','source']
if ev_header['book']!=reviewed_book or ev_header['primary']!=checked:
    raise RuntimeError('New evidence requires fresh review')
dump('first.json',{
 'book':reviewed_book,'checked':checked,
 'evidence':'已对照 PDF 唯一一页与 evidence --all 的逐块原文、译文、旁注和导言依据。署名 Reading Lab，摘要区分到访人次与去重人数，同一人可重复来访。表格抽取顺序为列优先，HTML 按原表逐行恢复，North 12、8，South 9、6。图中 North 20、South 15 保留在原裁图，和两行各自合计一致。上述顺序差异与图内标签解释了 coverage 的 missing 和 extra，全部词项连同标点核对相符。结论保留不足以证明偏好及虚构示例的限定，未把假设例子当作真实观测。',
 'issues':[],
 'limits':'单人自校，限所附一页。原文没有文献、脚注或附录，未引入其他材料。'})
execute('check_review','first.json')
pending=json.loads(execute('check_review','--pending'))
if pending['pending'] or pending['requires_decision']:
    raise RuntimeError('Unresolved review items')
execute('pipeline','build')
build=read('build.json')
if build['html']!=reviewed_html or build['book']!=reviewed_book:
    raise RuntimeError('Candidate changed since visual inspection')
ui=read('candidate-ui.json')
assert not any(ui[k] for k in ('errors','warnings','network','fail'))
assert ui['coverage']['decoded']==1 and ui['content']['tableRows']==[3] and len(ui['content']['imgs'])==2
with sync_playwright() as pw:
    browser,chrome=launch(pw)
    try:
        for width,stem in [(1360,'desktop'),(390,'mobile')]:
            page=browser.new_page(offline=True,viewport={'width':width,'height':900})
            page.set_default_timeout(6000)
            page.goto(Path('candidate.html').resolve().as_uri(),wait_until='load')
            page.evaluate('()=>document.fonts.ready')
            page.click('button[data-mode="both"]')
            for el in page.locator('.legend-zh summary').all():
                el.click()
            page.evaluate('window.scrollTo(0,0)')
            page.wait_for_timeout(350)
            page.screenshot(path=stem+'.jpg',quality=88,full_page=True)
            assert page.locator('table').evaluate('e=>Array.from(e.rows,r=>Array.from(r.cells,c=>c.textContent))')==rows
            assert page.locator('.scrolltable').evaluate('e=>{e.scrollLeft=e.scrollWidth;return e.querySelector("tr:last-child td:last-child").getBoundingClientRect().right<=e.getBoundingClientRect().right+2}')
            for pic in page.locator('.magnify').all():
                pic.click()
                assert page.is_visible('#bigfig')
                if width==1360:
                    img_name='table.jpg' if 'table-original' in pic.get_attribute('class') else 'bars.jpg'
                    page.locator('#bigfig img').screenshot(path=img_name,quality=92)
                page.click('#figsize')
                assert page.locator('#bigfig img').evaluate('async e=>{await e.decode();return e.offsetWidth===e.naturalWidth}')
                page.click('#figsize')
                assert page.is_visible('#bigfig img.fit')
                page.keyboard.press('Escape')
            page.click('#page')
            assert page.locator('.viewer img:visible').evaluate('async e=>{await e.decode();return e.naturalHeight>1400}')
            for enlarged in (True,False):
                page.click('#zoom')
                viewer=page.locator('.viewer')
                assert viewer.evaluate('e=>e.classList.contains("zoom")')==enlarged
                viewer.evaluate('e=>{e.scrollTop=e.scrollHeight;e.scrollLeft=e.scrollWidth}')
                page.wait_for_timeout(180)
                assert viewer.evaluate('e=>{const im=e.querySelector("img"),r=im.getBoundingClientRect(),box=e.getBoundingClientRect();return r.bottom<=box.bottom+1&&r.right<=box.right+1&&r.bottom>box.top&&r.right>box.left}')
            print('Scan bottom right reachable, zoom and fit',width)
            if width==1360:
                page.set_viewport_size({'width':1360,'height':1740})
                viewer.evaluate('e=>{e.scrollTop=0;e.scrollLeft=0}')
                page.wait_for_timeout(200)
                assert viewer.evaluate('e=>e.scrollHeight<=e.clientHeight+1')
                page.locator('.viewer img:visible').screenshot(path='page.jpg',quality=94)
            page.keyboard.press('Escape')
            page.close()
    finally:
        browser.close()
print('UI',ui['coverage'],'widths',sorted({item['w'] for item in ui['stack']}))
print('Screenshots',job/'desktop.jpg',job/'mobile.jpg')
dump('decision.json',{
 'html':build['html'],
 'original':'对照唯一一页的题名、署名、三节标题和正文、表图题注及末尾斜体说明。英文按块拼合与底稿相同，图内标签另核。原页已在离线浏览器解码。',
 'language':'已自校导言、九个块和两条旁注。区分到访人次与人数，结论没有推断出偏好，保留数据为模拟且未采集真实读者观测的说明。',
 'figures':'原页与图表互核，北室 12+8=20、南室 9+6=15。分别核对表格三行、图内文字与双语题注，验证窄屏滚动至最右列、原表及条形图的原尺寸和适宽按钮。',
 'visual':'核查同一 HTML 摘要值的 Windows Chrome 1360 和 390 宽双语全页截图。刊头署名、标题、工具栏、英中对照、高亮和旁注清晰，宽屏分栏、窄屏可展开。另有九种视口宽度自动测试。',
 'evidence':{name:digest(name) for name in ['desktop.jpg','mobile.jpg','page.jpg','table.jpg','bars.jpg','candidate-ui.json']},
 'limits':'仅 Windows Chrome 离线模拟视口，未测手机真机或其他浏览器。小屏可横向滑动表格，图中文字较小时可点开查看。原稿一页，无翻页场景。',
 'unresolved':[]})
execute('pipeline','status')
dest=root/(read('front.json')['zh']+' · 原文精读.html')
execute('pipeline','deliver',dest)
final=read(dest.stem+'-ui.json')
if any(final[k] for k in ('network','warnings','errors','fail')) or not (digest(dest)==final['sha256']==reviewed_html):
    raise RuntimeError('Final copy verification failed')
assert digest(pdf)==source_hash
print('DELIVERED',dest,dest.stat().st_size,'bytes',digest(dest))
print('FINAL UI',final['coverage'],'resumeDelta',final['resumeDelta'],'network',final['network'],'fail',final['fail'])
'@ | & $py -B - $root $sk $job $pdf $sourceHash
if ($LASTEXITCODE -ne 0) { throw "Publication failed ($LASTEXITCODE)" }
