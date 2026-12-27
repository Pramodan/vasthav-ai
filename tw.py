from playwright.sync_api import sync_playwright as P
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for w,h in((390,800),(1280,850)):
        for k in('lamp','candle','lantern'):
            g=b.new_page(viewport={'width':w,'height':h});er=[];g.on('pageerror',lambda e:er.append(str(e)))
            g.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file') else r.abort())
            g.goto(f'file:///home/claude/ready/public/wedding/index.html?t={k}&to=Ravi%20Menon&co=Test%20Studio')
            if w>500: g.screenshot(path=f'/tmp/w_{k}_0.png')
            g.click('#lamp');g.wait_for_timeout(2300);g.screenshot(path=f'/tmp/w_{k}_{w}.png');g.wait_for_timeout(1500)
            y=g.evaluate('scrollY');g.click('#y');g.click('#pu');g.click('#send');t=g.inner_text('#an')
            with g.expect_download() as d: g.click('.ev .ln')
            c=open(d.value.path()).read();assert 'DTSTART;TZID=Asia/Kolkata:202702' in c
            print(w,k,y>300,t[:28],g.evaluate('document.querySelectorAll("#row svg").length'),g.evaluate('document.documentElement.scrollWidth')<=w,er)
            g.fill('#gn','Meera');g.click('#gf .btn');g.wait_for_timeout(300);assert 'Dear Meera' in g.inner_text('#hi')
