"""Exercise the actual offline reading page and write a report beside the job receipts."""
import argparse
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from doctor import launch
from reader import utf8_stdio


def inspect(browser, path):
    page = browser.new_page(offline=True, viewport={"width": 1360, "height": 900})
    page.set_default_timeout(4200)
    report = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), errors=[], warnings=[],
                  network=[], fail=[], stack=[])
    page.on("pageerror", lambda error: report["errors"].append(str(error)[:100]))
    page.on("console", lambda msg: report["warnings"].append(msg.text[:100])
            if msg.type in ("warning", "error") else None)
    page.on("request", lambda req: report["network"].append(req.url[:70])
            if req.url.startswith(("http:", "https:")) else None)

    def check(ok, label):
        if not ok:
            report["fail"].append(label)

    def fit(width):
        page.set_viewport_size({"width": width, "height": 900})
        page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")

    def size(mode, width):
        fit(width)
        layout = page.evaluate(r"""()=>{
  const overflow=document.documentElement.scrollWidth-innerWidth;
  const rect=x=>x.getBoundingClientRect();
  const boxes=[...document.querySelectorAll('h1,.cover p,.author,.imprint i,.modes,h2,.sub,aside,.en,.zh,figure,.toc-link,#bar .options,#guide a,#intro dd,.trans')].filter(x=>x.offsetWidth>0&&(rect(x).left< -1||rect(x).right>innerWidth+1)).map(x=>x.id||x.className||x.tagName);
  const guide=document.querySelector('#paper').hidden;
  const zh=document.documentElement.dataset.mode==='zh';
  const centered=guide||[...document.querySelectorAll(zh?'.unit .zh':'.unit .en')].every(x=>x.offsetWidth&&Math.abs(rect(x).left+rect(x).right-innerWidth)<=2);
  const stacked=innerWidth<1300||parseFloat(getComputedStyle(document.querySelector('.en')).fontSize)>21.5;
  const notesFit=guide||[...document.querySelectorAll('.side')].every((x,i)=>{
    if(zh)return !x.offsetWidth;
    const r=rect(x),body=rect(x.parentElement.querySelector('.copy'));
    if(!r.width||r.bottom>rect(x.parentElement).bottom+1)return false;
    if(stacked)return r.top>=body.bottom-1&&rect(x.querySelector('summary')).height>0;
    return x.open&&(i%2?r.left>=body.right:r.right<=rect(x.parentElement.querySelector('.trans')).left);
  });
  const mode=document.querySelector('.modes').getBoundingClientRect(),options=document.querySelector('.options').getBoundingClientRect();
  return {w:innerWidth,overflow,centered,notesFit,boxes:boxes.slice(0,4),toolsOverlap:Math.round(Math.max(0,mode.right-options.left,rect(document.querySelector('#toc')).right-mode.left)),tableScroll:[...document.querySelectorAll('.scrolltable')].map(x=>x.scrollWidth-x.clientWidth)};
}""")
        report["stack"].append(dict(label=mode, **layout))
        check(layout["centered"], f"{mode} {width} off-center text")
        check(layout["notesFit"], f"{mode} {width} misplaced notes")
        check(not (layout["overflow"] or layout["toolsOverlap"] or layout["boxes"]),
              f"{mode} {width} overflow {layout['overflow']} overlap {layout['toolsOverlap']}")

    find, click, visible = page.locator, page.click, page.is_visible
    escape = lambda: page.keyboard.press("Escape")

    def click_sticky(selector):
        # Playwright's locator click can scroll before it clicks a sticky button.
        hit = find(selector).bounding_box()
        page.mouse.click(hit["x"] + hit["width"]/2, hit["y"] + hit["height"]/2)

    try:
        page.goto(path.resolve().as_uri(), wait_until="load")
        page.evaluate("()=>document.fonts.ready")
        check(find(".modes button").all_text_contents() == ["导读", "精读", "纯中文"], "reading views")
        check(visible("#guide") and not visible("#paper") and visible("#route a"), "initial guide")
        for width in (1360, 390, 320):
            size("guide", width)
        fit(1360)
        check(page.evaluate("""()=>{
  const q=s=>[...document.querySelectorAll(s)],dest=a=>document.getElementById(a.hash.slice(1));
  const picks=q('#picks a'),marked=q('.unit:has(.en mark,.side)'),chapters=q('.toc-link.l1');
  return q('#route a').length===(chapters.length||q('.toc-link').length)
    && q('#route a').every(a=>dest(a)?.dataset.section===a.querySelector('span').textContent)
    && picks.length<=4 && !!picks.length===!!marked.length
    && picks.every(a=>dest(a)?.querySelector('.en')?.textContent===a.querySelector('span').textContent);
}"""), "guide targets")
        if page.evaluate("()=>!!JSON.parse(document.querySelector('#paper-data').textContent).intro"):
            check(visible("#intro dd"), "visible introduction")
        click("#begin")
        check(visible("#paper") and not visible("#guide"), "begin reading")
        click("#guideTab")
        for selector in ("#route a", "#picks a"):
            link = find(selector).first
            if link.count():
                target = link.get_attribute("href")
                link.click()
                check(visible("#paper") and not visible("#guide") and
                      page.evaluate("id=>document.activeElement.id===id", target[1:]), "guide jump "+target)
                click("#guideTab")
        click("#begin")
        check(visible("#paper") and not visible("#guide"), "continue reading")
        c = report["content"] = page.evaluate(r"""()=>{
  const d=JSON.parse(document.querySelector('#paper-data').textContent),q=s=>[...document.querySelectorAll(s)],us=d.blocks.flatMap(b=>b.units||[]),ids=q('[id]').map(x=>x.id);
  // The input determines whether a scan is required. A broken viewer can also have zero images.
  const imgs=q('figure img'),expectScans=d.pages?.length??0;
  const pageControls=q('#page,.imprint button[data-pg],.folio,.table-original[data-pg]');
  const visible=el=>el.getClientRects().length>0&&getComputedStyle(el).visibility!=='hidden';
  const scanControls=expectScans>0 ? q('#page').some(visible) : !pageControls.some(visible);
  const linked=q('[data-jump],[data-ref],a.toc-link').filter(x=>!document.getElementById(x.dataset.jump||x.dataset.ref||x.hash.slice(1))).map(x=>x.dataset.jump||x.dataset.ref||x.hash);
  const serial=q('.unit').every((x,i)=>x.querySelector('.en').textContent===us[i].en&&x.querySelector('.zh').textContent===us[i].zh);
  return {paragraphs:q('article').length,units:q('.unit').length,serial,expect:us.length,marks:q('.en mark').length,expectMarks:us.reduce((a,v)=>a+(v.marks||[]).length,0),
  notes:q('aside').length,expectNotes:us.filter(u=>u.note).length,linked,duplicates:ids.length-new Set(ids).size,scans:q('.viewer img').length,expectScans,scanControls,imgs:imgs.map(x=>x.naturalWidth),tableRows:q('table').map(t=>t.rows.length),refs:q('.end li').length,headings:q('.toc-link').length};
}""")
        check(c["units"] == c["expect"] and c["serial"], "text order")
        check(not c["duplicates"] and not c["linked"], "broken anchors")
        check(c["notes"] == c["expectNotes"], "note count")
        check(c["marks"] == c["expectMarks"], "mark count")
        check(all(n > 0 for n in c["imgs"]), "empty image")

        for width in (1360, 1300, 1299, 1024, 881, 840, 640, 520, 390, 375, 320):
            size("read", width)
            if width in (1360, 390):
                design = page.evaluate(r"""()=>{
  const style=s=>getComputedStyle(document.querySelector(s));
  const en=style('.unit .en'),zh=style('.unit .zh'),bar=style('#bar'),wide=innerWidth===1360;
  return {
   paper:style('body').backgroundColor==='rgb(250, 249, 245)'&&en.color==='rgb(34, 34, 34)',
   mast:style('.mast').backgroundColor==='rgb(29, 29, 31)',
   toolbar:bar.position==='sticky'&&bar.top==='0px'&&style('.tools').minHeight===(wide?'62px':'56px'),
   type:en.fontSize==='19.5px'&&Math.abs(parseFloat(en.lineHeight)-35.1)<.05,
   translation:zh.fontSize==='19.5px'&&Math.abs(parseFloat(zh.lineHeight)-19.5*(wide?1.92:1.87))<.05,
   marks:style('mark.thesis').backgroundColor==='rgb(255, 235, 153)'&&style('mark.term').color!==style('mark.risk').color&&
         style('mark.risk').textDecorationStyle==='dotted'&&style('mark.condition').textDecorationLine==='underline',
   column:Math.abs(parseFloat(en.width)-(wide?704:314))<1
  };
}""")
                for name, ok in design.items():
                    check(ok, f"design {width} {name}")

        fit(1360)
        find(".trans").first.click()
        translations = find(".unit .zh:visible")
        check(translations.count() == 1, "open")
        click("#layout")
        click("#allZh")
        escape()
        check(translations.count() == c["units"], "all translations")
        size("both", 1360)
        size("both", 390)
        click("#zhTab")
        check(translations.count() == c["units"] and not find(".unit .en:visible,.trans:visible,.side:visible").count(), "Chinese text only")
        check(page.evaluate("""()=>[...document.querySelectorAll('#paper .zh')].every(t=>t.textContent.trim()&&t.offsetWidth)
          &&[...document.querySelectorAll('#paper h2 small,.sub small')].every(t=>t.offsetWidth&&!t.previousElementSibling.offsetWidth)"""), "Chinese content and headings")
        for width in (1360, 390, 320):
            size("zh", width)
        click("#layout")
        check(not visible("#allZh") and not visible("#light") and not visible("#notes"), "Chinese settings")
        escape()
        page.reload()
        page.evaluate("()=>document.fonts.ready")
        check(visible("#zhTab[aria-pressed=true]") and translations.count() == c["units"], "resume Chinese")
        click("#readTab")
        check(translations.count() == c["units"] and find(".unit .en").first.is_visible(), "preserve bilingual setting")
        fit(1360)
        click("#layout")
        click("#allZh")
        check(translations.count() == 1, "restore individual translation")
        if c["notes"]:
            click("#notes")
            check(not find(".side:visible").count(), "hide notes")
            click("#notes")
            check(find("aside:visible").count() == c["notes"], "restore notes")
        click("#light")
        check(page.evaluate("()=>document.documentElement.classList.contains('plain')"), "highlights")
        click("#light")
        click('[data-lh="2.05"]')
        for _ in range(40):
            if not page.is_enabled("#more"):
                break
            click("#more")
        check(page.inner_text("#font") == "39px" and not page.is_enabled("#more"), "large")
        escape()
        for width in (1360, 840, 390, 320):
            size("large", width)
        click("#zhTab")
        size("zh-large", 320)
        click("#readTab")
        check(translations.count() == 1, "preserve individual translations")
        click("#layout")
        click("#allZh")
        if c["notes"]:
            click("#notes")
        click("#light")
        click("#reset")
        check(not page.is_checked("#allZh") and find(".trans").first.is_enabled(), "reset translation mode")
        check(page.is_checked("#notes"), "reset notes")
        check(page.is_checked("#light") and page.inner_text("#font") == "19.5px"
              and find('[data-lh="1.8"]').get_attribute("aria-pressed") == "true", "reset typography")
        escape()
        fit(1360)
        check(translations.count() == 1 and find(".unit .zh").first.is_visible(), "reset keeps individual translation")
        check(find("aside:visible").count() == c["notes"], "reset restores visible notes")
        click("#toc")
        link = find(".toc-link").nth(1 if c["headings"] > 1 else 0)
        dest = report["chapter"] = link.get_attribute("href")
        link.click()
        check(not visible("#contents") and find(dest).bounding_box()["y"] >= 50, "toc")
        check(c["scans"] == c["expectScans"], "scan image count")
        check(c["scanControls"], "scan controls")
        can_scan = c["expectScans"] and c["scans"] == c["expectScans"] and c["scanControls"]
        if can_scan:
            click("#page")
            report["sheet"] = find("#sheet").text_content()
            click("#zoom")
            check(visible(".viewer.zoom img:visible"), "scan zoom")
            escape()
        if c["imgs"]:
            find(".magnify").first.click()
            check(visible("#bigfig"), "zoom")
            if not visible("#figsize"):
                raise ValueError("Missing original-size control (#figsize). Check the reader template version.")
            click("#figsize")
            check(find("#bigfig img").evaluate("""async img=>{await img.decode();
              return img.offsetWidth===img.naturalWidth&&img.closest('.image-pan').scrollWidth>=img.naturalWidth}"""),
                  "original size")
            click("#figsize")
            check(find("#bigfig img.fit").count() == 1, "fit image")
            escape()
        if c["notes"]:
            find(".anchor").first.click()
        if find("a[data-ref]").count():
            find("a[data-ref]").first.click()
            check(visible("#ret"), "crosslink")
            click("#ret")

        coverage = report["coverage"] = page.evaluate(r"""async()=>{
  const q=s=>[...document.querySelectorAll(s)],d=JSON.parse(document.querySelector('#paper-data').textContent),refs=d.blocks.flatMap(b=>b.refs||[]);
  const art=d.blocks.filter(b=>b.src||b.rows),units=d.blocks.flatMap(b=>b.units||[]);
  const exact=(arr,exp)=>arr.length===exp.length&&arr.every((el,i)=>el.textContent===exp[i]);
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const blocks=q('figure');
  const tables=blocks.every((fig,i)=>{
    const t=fig.querySelector('table'),expected=art[i]?.rows;
    return !expected?!t:!!t&&eq([...t.rows].map(r=>[...r.cells].map(c=>c.textContent)),expected);
  });
  const positions=q('.unit .en').every((e,i)=>{
    let start=0;const marks=[];
    for(const n of e.childNodes){
      if(n.nodeName==='MARK')marks.push([n.className,n.textContent,start]);
      start+=n.textContent.length;
    }
    const u=units[i];
    return u&&eq(marks,(u.marks||[]).map(([kind,text,offset])=>[kind,text,offset??u.en.indexOf(text)]).sort((a,b)=>a[2]-b[2]));
  });
  const visual=blocks.length===art.length&&blocks.every((e,i)=>e.querySelector('figcaption').textContent===art[i].en&&!!e.querySelector('img')===!!art[i].src&&
  (e.querySelector('.caption')?.textContent||'')===art[i].zh&&exact([...e.querySelectorAll('.legend-zh p')],art[i].legend||[]));
  const pages=d.pages??[];
  const turns=q('.unit').every((e,i)=>{
    const u=units[i],pageOK=(!pages.length&&u.pg==null)||+e.dataset.pgnum===u.pg;
    return pageOK&&(e.dataset.break||'')===(u.breakAt||'');
  });
  const scans=q('.viewer img');let decoded=0;
  for (const el of scans){el.loading='eager';await el.decode();if(el.naturalWidth&&el.naturalHeight)decoded++}
  let copy=true;
  const parts=q('.en');
  if(parts.length>1){
   const s=getSelection(),r=document.createRange();r.setStart(parts[0],0);r.setEnd(parts[1],parts[1].childNodes.length);s.removeAllRanges();s.addRange(r);
   const e=new ClipboardEvent('copy',{clipboardData:new DataTransfer(),bubbles:true,cancelable:true});document.dispatchEvent(e);
   copy=e.clipboardData.getData('text/plain').trim().replace(/\s+/g,' ')===[parts[0].textContent,...q('#paper h2 [lang=en],#paper h3 [lang=en],#paper h4 [lang=en]').filter(t=>(parts[0].compareDocumentPosition(t)&4)&&(parts[1].compareDocumentPosition(t)&2)).map(t=>t.textContent),parts[1].textContent].join(' ').trim().replace(/\s+/g,' ');s.removeAllRanges()
  }
  const titles=q('.cover h1')[0].textContent===d.title&&q('.cover p')[0].textContent===d.zh;
  const introEl=document.querySelector('#intro');
  const intro=!pages.length&&d.intro==null ? introEl?.hidden===true :
    Array.isArray(d.intro)&&d.intro.length===3&&!introEl?.hidden&&exact(q('#intro dd'),d.intro);
  return {titles,intro,tables,positions,scans:Array.isArray(pages)&&decoded===pages.length,decoded,visual,turns,copy,
  refs:exact(q('.end li'),refs.map(r=>typeof r==='string'?r:r.text)),
  byline:!d.authors||document.querySelector('.author span').textContent===d.authors,
  legends:q('.legend-zh').length,footAnchors:q('a[data-ref^="fig-note-"]').length};
}""")
        for label, ok in coverage.items():
            if ok is False:
                check(False, label)
        if c["refs"] and can_scan:
            report["referencePages"] = page.evaluate(r"""()=>{
  const labels=JSON.parse(document.querySelector('#paper-data').textContent).blocks.flatMap(b=>b.refs||[]);
  const lis=[...document.querySelectorAll('#references li')];
  return lis.every((li,i)=>+li.closest('.ref-leaf').dataset.pgnum===labels[i].pg&&+li.dataset.refpage===labels[i].pg)
}""")
            check(report["referencePages"], "reference original page groups")
            end = find("#references li").last
            end.evaluate("e=>e.scrollIntoView({block:'start'})")
            end.locator("xpath=../..").locator(".folio").click()
            check(visible("#scan"), "reference original")
            escape()
            if page.evaluate("""()=>document.querySelector('#paper').lastElementChild.id==='references'
                                  && document.documentElement.scrollHeight>innerHeight"""):
                page.evaluate("()=>scrollTo(0,document.documentElement.scrollHeight)")
                page.wait_for_timeout(150)
                # Direct mouse input avoids auto-scrolling the sticky control.
                hit = find("#page").bounding_box()
                check(0 <= hit["y"] < 150, "sticky")
                y = page.evaluate("()=>scrollY")
                click_sticky("#page")
                check(abs(page.evaluate("()=>scrollY") - y) < 2, "scan displaced reading position")
                check(find(".viewer img:visible").evaluate(
                    "(el,i)=>el===document.querySelectorAll('.viewer img')[+i-1]", end.get_attribute("data-refpage")),
                    "last reference page")
                escape()
        if coverage["legends"]:
            legend = find(".legend-zh").first
            legend.locator("summary").click()
            check(legend.locator("p").first.is_visible(), "figure text")
            legend.locator("summary").click()
        if coverage["footAnchors"]:
            find('a[data-ref^="fig-note-"]').first.click()
            check(visible("#ret"), "footnote return")
            click("#ret")
        if can_scan and c["scans"] > 1:
            click("#page")
            orig = find("#sheet").inner_text()
            forward = page.is_enabled("#next")
            click("#next" if forward else "#prev")
            check(find("#sheet").inner_text() != orig, "page turn")
            click("#prev" if forward else "#next")
            check(find("#sheet").inner_text() == orig, "original page")
            escape()
        find(".unit").nth(c["units"]//2).evaluate("e=>e.scrollIntoView({block:'start'})")
        page.wait_for_timeout(390)
        old = page.evaluate("()=>scrollY")
        click_sticky("#guideTab")
        check(visible("#guide") and not visible("#paper"), "return to guide")
        click_sticky("#readTab")
        check(abs(page.evaluate("()=>scrollY") - old) < 15 and translations.count() == 1, "resume from guide")
        page.reload(wait_until="load")
        page.evaluate("()=>document.fonts.ready")
        page.wait_for_timeout(250)
        delta = report["resumeDelta"] = page.evaluate("()=>scrollY") - old
        check(abs(delta) < 15, f"resume drift {delta}")
        check(translations.count() == 1, "restore translation")
        if c["notes"]:
            fit(390)
            side = find(".side").first
            if not side.evaluate("el=>el.open"):
                side.locator("summary").click()
            check(side.locator("aside").first.is_visible(), "mobile note")
    except Exception as exc:
        check(False, "exception " + str(exc)[:300])
    finally:
        page.close()
    check(not (report["errors"] or report["network"] or report["warnings"]), "console/network")
    Path(path.stem+"-ui.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8")
    print(path.stem, json.dumps(report.get("content")), json.dumps(report["fail"]), json.dumps(report["warnings"][:2]))
    return not report["fail"]


if __name__ == "__main__":
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    ok = True
    with sync_playwright() as pw:
        browser, _ = launch(pw)
        try:
            for path in parser.parse_args().files:
                ok = inspect(browser, path) and ok
        finally:
            browser.close()
    raise SystemExit(0 if ok else 1)
