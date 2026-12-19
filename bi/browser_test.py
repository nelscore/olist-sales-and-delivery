import os, threading, http.server, functools
from playwright.sync_api import sync_playwright

server = http.server.ThreadingHTTPServer(
    ("127.0.0.1", 0),
    functools.partial(http.server.SimpleHTTPRequestHandler, directory="web"),
)
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.getenv("CHROME"), args=["--no-sandbox"])
    p = b.new_page()
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto(os.getenv("SITE", f"http://127.0.0.1:{server.server_port}"))
    p.set_default_timeout(4500)
    p.wait_for_selector("article")
    for width in (1440, 390):
        p.set_viewport_size(dict(width=width, height=950))
        for i in range(10):
            el = p.locator("nav a").nth(i)
            el.click()
            p.wait_for_function(
                "i=>document.querySelectorAll('nav a')[i].classList.contains('active')",
                arg=i,
            )
            body = p.inner_text("#app")
            assert not any(x in body for x in ["NaN", "undefined", "Infinity"])
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width,
                i,
            )
            if width == 1440 and i in (0, 2, 3, 7, 8):
                p.screenshot(path=f"proof/page-{i}.png")
            if i == 0:
                assert "96,470" in body
                p.select_option("#state", "SP")
                assert "40,494" in p.inner_text("#app")
                p.select_option("#year", "2016")
                p.select_option("#metric", "Orders")
                p.click("#reset")
            if i == 4:
                p.fill("#search", "4a3ca9315b74")
                assert p.locator("tbody tr:visible").count() == 1
            if i == 5:
                p.select_option("#cat", index=2)
            if i == 6:
                p.click("button[data-s=SP]")
                p.wait_for_selector("#metric")
                p.click("#reset")
            if i == 7:
                assert "18,808" in body and "0.02851" in body and "0.02777" in body
                p.click("summary")
                assert "0.04386" in p.inner_text("#app")
            if i == 8:
                p.locator("input").first.press("End")
                assert "Within assumed" in p.inner_text("#calc")
                p.locator("input").first.press("Home")
                assert "Infeasible" in p.inner_text("#calc")
        print(width, "10 views OK")
    assert not errors, errors
    b.close()
server.shutdown()
