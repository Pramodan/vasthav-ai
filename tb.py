from playwright.sync_api import sync_playwright as P
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for w in(360,390,768,1024,1280,1600):
        g=b.new_page(viewport={'width':w,'height':850});er=[];g.on('pageerror',lambda e:er.append(str(e)))
        g.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file') else r.abort())
        g.goto('file:///home/claude/ready/public/boat/index.html?co=Rajahamsam%20Luxury%20Houseboat');g.add_style_tag(content='html{scroll-behavior:auto!important}')
        assert g.evaluate('document.documentElement.scrollWidth')<=w,w
        def c(q): g.eval_on_selector(q,"e=>e.scrollIntoView({block:'center'})");g.wait_for_timeout(300);g.click(q,timeout=3000);return g.inner_text('#tot')
        g.fill('#dt','2027-02-10');r=[g.inner_text('#tot')];g.fill('#dt','2026-12-31');r.append(g.inner_text('#tot'))
        for q in('#gp','input[name=b][value="3"]','input[name=tr][value=d]'): r.append(c(q))
        for i in range(7):
            if not g.is_disabled('#gp'): r.append(c('#gp'))
        r.append(c('form .btn'));print(w,r,g.inner_text('#gn'),g.inner_text('#sent')[-16:],er)
