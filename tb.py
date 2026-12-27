from playwright.sync_api import sync_playwright as P
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for w in(360,390,768,1024,1280,1600):
        g=b.new_page(viewport={'width':w,'height':850});er=[];g.on('pageerror',lambda e:er.append(str(e)))
        g.goto('file:///home/claude/ready/public/boat/index.html?co=Rajahamsam%20Luxury%20Houseboat',wait_until='domcontentloaded')
        assert g.evaluate('document.documentElement.scrollWidth')<=w,w
        t=lambda:g.inner_text('#tot')
        g.fill('#dt','2027-02-10');assert t()=='₹9,000',t()
        g.fill('#dt','2026-12-31');assert t()=='₹11,700',t()
        g.click('#gp');assert t()=='₹12,900',t();assert g.is_disabled('#gp')
        g.check('input[name=b][value="3"]',force=True);g.check('input[name=tr][value=d]',force=True);assert t()=='₹19,500',t()
        g.click('form .btn');assert 'nothing is sent' in g.inner_text('#sent');assert not er,er
    print('ok')
