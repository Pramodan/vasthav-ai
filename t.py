from playwright.sync_api import sync_playwright as P
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for w,hh in((390,800),(1280,800)):
        g=b.new_page(viewport={'width':w,'height':hh});er=[];g.on('pageerror',lambda e:er.append(str(e)))
        for k in('solar','clinic','stay','build'):
            for l in('en','ml','ta','te','kn','hi'):
                g.goto(f'file:///home/claude/ready/public/{k}/index.html?co=Malabar%20Example&lang={l}',wait_until='domcontentloaded');
                sw=g.evaluate('document.documentElement.scrollWidth')
                if sw>w or er:print(k,l,sw,er)
            g.goto(f'file:///home/claude/ready/public/{k}/index.html?lang='+('ml' if w<500 else 'en'),wait_until='domcontentloaded');g.wait_for_timeout(200);g.screenshot(path=f'/tmp/r_{k}_{w}.png',full_page=(k=='stay'))
