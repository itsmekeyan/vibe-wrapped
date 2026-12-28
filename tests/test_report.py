"""Offline report browser checks. pip install playwright; playwright install chromium.
Optional: WRAPPED_CHROMIUM=/path/to/chrome; WRAPPED_ARTIFACT_DIR=/path/to/save.
Run with the built report path to verify the actual CLI output."""
import argparse, json, os, struct, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
def make_sample():
    return dict(year=2026,tokens=dict(input=3400000,output=1100000,cache_read=7800000,cache_write=545000,total=12845000,cache_hit_rate=66.41),
      sessions=289,turns=3172,active_days=118,longest_streak=19,priced_tokens=12300000,unpriced_tokens=545000,estimated_cost_usd=206.52,estimated_cache_savings_usd=120.31,cache_grade="A",spend_driver="Claude Code",
      harnesses=[dict(name=n,tokens=t) for n,t in [("Claude Code",4800000),("Codex CLI",3600000),("OpenCode",2100000),("Pi",1100000),("Oh My Pi",840000),("Cursor / Grok Build",295000),("Gemini CLI",110000)]],
      models=[dict(name=n,tokens=t) for n,t in [("Sonnet",4500000),("GPT",3500000),("Opus",2400000),("Gemini",1600000),("Other",845000)]],
      months=[270000,100000,385000,420000,920000,860000,960000,1300000,1750000,1200000,2410000,2270000],heatmap=[[(r*c*7+c)%70 if 7<c<23 else 0 for c in range(24)] for r in range(7)],
      peak_hour=18,night_owl_score=28,early_bird_score=9,busiest_day=dict(date="2026-11-03",tokens=244100,turns=44),
      heaviest_sessions=[dict(harness=n,session_id="private-id-never-on-card",tokens=200000-i*13000,turns=40-i,duration_seconds=9200-i*700) for i,n in enumerate(["Claude Code","Codex CLI","Pi","Codex CLI","Claude Code"])],
      story=dict(archetype_title="The after-hours architect",archetype_tagline="Building systems long after the lights go out.",year_story="You brought seven tools into rotation, then found the few that stuck. November was your loudest month. Your best streak went on for nineteen days.",fun_roasts=["Your cache has a better memory than most."],next_year_tips=["Keep shared instructions stable."]),
      scan_summary=[])
def save_report(template, path, d):
    data=json.dumps(d,ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    assert template.count("__WRAPPED_SUMMARY_JSON__")==1
    path.write_text(template.replace("__WRAPPED_SUMMARY_JSON__",data));return path
def verify(browser,path,out,mobile=False,artifacts=False):
    ctx=browser.new_context(viewport={"width":390 if mobile else 1280,"height":844 if mobile else 850},device_scale_factor=1,is_mobile=mobile,has_touch=mobile,accept_downloads=True,offline=True,reduced_motion="reduce")
    ctx.add_init_script("""window.__drawnLabels=[];const original=CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText=function(value,...rest){window.__drawnLabels.push(String(value));return original.call(this,value,...rest)};
Object.defineProperty(navigator,"canShare",{value:()=>true, configurable:true});
Object.defineProperty(navigator,"share",{value:async data=>{window.__shared={n:data.files.length,type:data.files[0].type,name:data.files[0].name}}});""")
    page=ctx.new_page();errors=[];http=[];page.on("pageerror", lambda e:errors.append(str(e)));page.on("request",lambda r: http.append(r.url) if r.url.startswith(("http:","https:")) else None)
    page.goto(path.resolve().as_uri());page.wait_for_selector("#track .step");assert page.locator("#load-error").is_hidden();assert page.locator(".step").count()==7
    for i in range(7):
        if i: page.locator("#next").click() if mobile else page.keyboard.press("ArrowRight")
        assert page.locator(".slide").nth(i).is_visible() and page.locator(".slide:visible").count()==1
        assert page.locator(".step").nth(i).get_attribute("aria-current")=="step"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),(i,page.evaluate("[document.documentElement.scrollWidth,innerWidth]"))
        if artifacts: page.screenshot(path=str(out/f"{'mobile' if mobile else 'desktop'}-{i+1}.png"),full_page=True)
    assert not page.locator("#card-cost").is_checked()
    labels=page.evaluate("window.__drawnLabels")
    assert all("private-id-never-on-card" not in v and "$" not in v for v in labels)
    assert "AI coding tokens" in labels
    page.locator("#native-share").click();page.wait_for_function("!!window.__shared")
    assert page.evaluate("window.__shared.n===1 && window.__shared.type==='image/png' && window.__shared.name.endsWith('.png')")

    for kind,size in [("wide",(1200,675)),("square",(1080,1080))]:
        page.locator("#card-format").select_option(kind)
        with page.expect_download() as dl: page.locator("#download").click()
        p=out/f"preview-{kind}.png" if artifacts and not mobile else out/f"temp-{kind}.png";dl.value.save_as(str(p))
        raw=p.read_bytes();assert raw[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",raw[16:24])==size and len(raw)>10000
        assert "private-id-never-on-card" not in page.locator("#share-canvas").get_attribute("aria-label")
    if page.locator("#card-cost").is_enabled():
        before=page.locator("#share-canvas").evaluate("c => c.toDataURL()")
        page.locator("#card-cost").check();assert "API-equivalent" in page.locator("#share-canvas").get_attribute("aria-label")
        assert before!=page.locator("#share-canvas").evaluate("c => c.toDataURL()")
    page.locator("#copy-caption").click(); assert page.locator("#export-msg").text_content() in ["Caption copied.","Select and copy the caption below."]
    page.keyboard.press("Home") if not mobile else page.locator("#next").click()
    # Home inside the fallback textarea is deliberately not consumed.
    page.locator(".step").first.click();assert page.locator("#title-cover").is_visible()
    assert not errors and not http,(errors,http);ctx.close()
def main():
    ap=argparse.ArgumentParser();ap.add_argument("report",nargs="?",type=Path);ap.add_argument("--template",type=Path,default=ROOT/"src/render/template.html");args=ap.parse_args()
    with tempfile.TemporaryDirectory(prefix="wrapped-browser-") as tmp:
        work=Path(tmp);out=Path(os.getenv("WRAPPED_ARTIFACT_DIR",tmp));out.mkdir(parents=True,exist_ok=True)
        tpl=args.template.read_text();sample=save_report(tpl,work/"sample.html",make_sample());target=args.report or sample
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.getenv("WRAPPED_CHROMIUM") or None,args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"])
            for mobile in [False,True]:verify(browser,target,out,mobile=mobile,artifacts=True)
            empty=save_report(tpl,work/"empty.html",{"year":2026});verify(browser,empty,out)
            unpriced=save_report(tpl,work/"unpriced.html",{"year":2026,"spend_driver":"private-model (most tokens; no price available)"});up=browser.new_page();up.goto(unpriced.as_uri());assert up.locator("#driver").text_content()=="private-model" and up.locator("#driver-label").text_content()=="Most-used model";assert "No price" in up.locator("#driver-detail").text_content();up.close()
            edge=make_sample();edge["estimated_cache_savings_usd"]=-2.5;edge["spend_driver"]="Claude Code (largest priced estimate)";edge["story"]["archetype_title"]="<b>Untrusted label</b>";edge["models"][0]["name"]="<em>Tagged model</em>";f=save_report(tpl,work/"edge.html",edge);pg=browser.new_page();pg.goto(f.as_uri());pg.locator(".step").nth(5).click();assert pg.locator("#story-title").text_content()=="<b>Untrusted label</b>" and not pg.locator("#story-title *").count();assert not pg.locator("#model-rank em").count();assert pg.locator("#value-savings").text_content()=="-$2.50";assert pg.locator("#driver").text_content()=="Claude Code";pg.close();browser.close()
        print("PASS 7 chapters: desktop + mobile, 2 PNG dimensions, opt-in cost, native-share payload, caption & replay, empty & literal markup handling, 0 HTTP requests/errors.")
if __name__=="__main__":main()
