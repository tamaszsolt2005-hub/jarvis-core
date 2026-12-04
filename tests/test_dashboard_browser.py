"""Real Chromium smoke tests for the responsive Streamlit UI.

The subprocess receives a test-only sitecustomize shim that supplies read-only
fake log records. Browser traffic is restricted to the local Streamlit server.
"""
from __future__ import annotations

import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.parse import urlparse

import pytest


ROOT = Path(__file__).resolve().parents[1]


def _write_test_sitecustomize(path: Path) -> None:
    path.write_text(
        """
from datetime import datetime, timedelta, timezone
import jarvis_common

# Keep browser authentication deterministic even when a developer's local
# Streamlit secrets.toml contains a real dashboard password. The subprocess
# is isolated to this test and never changes production authentication.
_original_get_secret = jarvis_common.get_secret
def _browser_test_get_secret(name, default=None):
    if name == "JARVIS_DASHBOARD_PASSWORD":
        return "browser-test-password"
    return _original_get_secret(name, default)
jarvis_common.get_secret = _browser_test_get_secret

_now = datetime.now(timezone.utc)
_ROWS = [
    {"module": "chat", "level": "info", "message": "chat_request", "created_at": (_now - timedelta(minutes=4)).isoformat()},
    {"module": "chat", "level": "info", "message": "chat_response", "created_at": (_now - timedelta(minutes=3)).isoformat()},
    {"module": "email_sender", "level": "error", "message": "delivery_failure", "created_at": (_now - timedelta(minutes=2)).isoformat()},
    {"module": "follow_up", "level": "warning", "message": "followup_pending", "created_at": (_now - timedelta(minutes=1)).isoformat()},
]
class _Query:
    def __init__(self, rows):
        self.rows = rows
    def select(self, *_args, **_kwargs): return self
    def gte(self, *_args, **_kwargs): return self
    def lte(self, *_args, **_kwargs): return self
    def order(self, *_args, **_kwargs): return self
    def limit(self, *_args, **_kwargs): return self
    def execute(self):
        from types import SimpleNamespace
        return SimpleNamespace(data=list(self.rows))
class _DB:
    def table(self, name):
        return _Query(_ROWS if name == "logs" else [])
jarvis_common.get_service_supabase = lambda: _DB()
jarvis_common.generate_text = lambda *_args, **_kwargs: "BROWSER_CHAT_RESPONSE"
jarvis_common.log_event = lambda *_args, **_kwargs: True
jarvis_common.audit_event = lambda *_args, **_kwargs: True
jarvis_common.get_model_name = lambda: "browser-test-model"
jarvis_common.estimate_response_tokens = lambda *_args, **_kwargs: 256
import global_lead_research
global_lead_research.get_research_market = lambda _db: "Hungary"
import jarvis_memory
jarvis_memory.memory_command = lambda _prompt: ("", None)
jarvis_memory.get_memories = lambda *_args, **_kwargs: []
""".lstrip(),
        encoding="utf-8",
    )


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.mark.parametrize("browser_name", ["chromium", "firefox", "webkit"])
@pytest.mark.browser_e2e
def test_cross_browser_responsive_dashboard_and_analytics_interactions(tmp_path, monkeypatch, browser_name):
    playwright = pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    from plotly.offline import get_plotlyjs

    shim_dir = tmp_path / "python-shim"
    shim_dir.mkdir()
    _write_test_sitecustomize(shim_dir / "sitecustomize.py")

    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env.update({
        "JARVIS_DASHBOARD_PASSWORD": "browser-test-password",
        "STREAMLIT_SERVER_HEADLESS": "true",
        "STREAMLIT_SERVER_FILE_WATCHER_TYPE": "none",
        "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false",
        "PYTHONPATH": os.pathsep.join([str(shim_dir), str(ROOT), env.get("PYTHONPATH", "")]),
    })
    server_log = tmp_path / "streamlit.log"
    with server_log.open("w", encoding="utf-8") as output:
        server = subprocess.Popen(
            [
                sys.executable, "-m", "streamlit", "run", str(ROOT / "dashboard.py"),
                "--server.address", "127.0.0.1",
                "--server.port", str(port),
                "--server.headless", "true",
                "--browser.gatherUsageStats", "false",
            ],
            cwd=ROOT,
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.monotonic() + 45
            ready = False
            while time.monotonic() < deadline and server.poll() is None:
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                        ready = True
                        break
                except OSError:
                    time.sleep(0.25)
            assert ready, f"Streamlit did not start. Log: {server_log.read_text(encoding='utf-8')}"

            screenshot_root = Path(os.getenv("JARVIS_BROWSER_ARTIFACT_DIR", str(tmp_path / "screenshots")))
            screenshot_dir = screenshot_root / browser_name
            screenshot_dir.mkdir(parents=True, exist_ok=True)
            with sync_playwright() as runtime:
                browser = getattr(runtime, browser_name).launch(headless=True)
                context = browser.new_context(
                    viewport={"width": 1440, "height": 960},
                    device_scale_factor=1,
                    service_workers="block",
                )
                page = context.new_page()
                local_plotly_js = get_plotlyjs()

                failed_requests = []
                page.on("requestfailed", lambda request: failed_requests.append(
                    (request.url, request.failure)
                ))

                def route_without_external_network(route):
                    request_url = route.request.url
                    parsed_url = urlparse(request_url)
                    is_local_server = (
                        parsed_url.scheme in {"http", "https"}
                        and parsed_url.hostname in {"127.0.0.1", "localhost", "::1"}
                        and parsed_url.port == port
                    )
                    if is_local_server:
                        route.continue_()
                    elif "plotly" in request_url.casefold() and ".js" in request_url.casefold():
                        # Streamlit's chart bundle may request Plotly.js from a CDN.
                        # Fulfil it from the already-installed local Python package.
                        route.fulfill(status=200, content_type="application/javascript", body=local_plotly_js)
                    else:
                        route.abort()

                page.route("**/*", route_without_external_network)
                page.goto(base_url, wait_until="domcontentloaded", timeout=60000)
                login_password = page.get_by_label("Dashboard jelszó")
                login_password.wait_for(state="visible", timeout=30000)
                login_heading = page.get_by_role("heading", name="JARVIS")
                login_heading.wait_for(state="visible", timeout=30000)
                login_button = page.get_by_role("button", name="Belépés")
                login_button.wait_for(state="visible", timeout=30000)
                assert login_password.is_visible() and login_button.is_visible()
                page.screenshot(path=str(screenshot_dir / "login-desktop.png"), full_page=True)
                page.evaluate("document.activeElement?.blur()")
                page.set_viewport_size({"width": 390, "height": 844})
                page.wait_for_timeout(250)
                login_tagline = page.locator(".jarvis-eyebrow")
                tagline_box = login_tagline.bounding_box()
                tagline_font_size = float(login_tagline.evaluate("(el) => getComputedStyle(el).fontSize.replace('px', '')"))
                heading_box = login_heading.bounding_box()
                header_box = page.locator('[data-testid="stHeader"]').bounding_box()
                assert tagline_box is not None and 0 <= tagline_box["x"] and tagline_box["x"] + tagline_box["width"] <= 390, ("mobile login tagline overflows viewport", tagline_box)
                assert tagline_font_size >= 12, ("mobile login tagline is too small", tagline_font_size)
                assert header_box is not None and tagline_box["y"] >= header_box["y"] + header_box["height"], ("mobile login tagline is covered by Streamlit toolbar", tagline_box, header_box)
                assert heading_box is not None and tagline_box["y"] + tagline_box["height"] <= heading_box["y"], ("mobile login tagline overlaps heading", tagline_box, heading_box)
                password_box = login_password.bounding_box()
                button_box = login_button.bounding_box()
                assert password_box is not None and 0 <= password_box["x"] and password_box["x"] + password_box["width"] <= 390, ("mobile login password field overflows viewport", password_box)
                assert button_box is not None and 0 <= button_box["x"] and button_box["x"] + button_box["width"] <= 390, ("mobile login button overflows viewport", button_box)
                page.screenshot(path=str(screenshot_dir / "login-mobile.png"), full_page=True)
                page.set_viewport_size({"width": 320, "height": 720})
                page.wait_for_timeout(250)
                small_tagline_box = login_tagline.bounding_box()
                small_tagline_font_size = float(login_tagline.evaluate("(el) => getComputedStyle(el).fontSize.replace('px', '')"))
                small_heading_box = login_heading.bounding_box()
                small_header_box = page.locator('[data-testid="stHeader"]').bounding_box()
                assert small_tagline_box is not None and 0 <= small_tagline_box["x"] and small_tagline_box["x"] + small_tagline_box["width"] <= 320, ("small-mobile login tagline overflows viewport", small_tagline_box)
                assert small_tagline_font_size >= 12, ("small-mobile login tagline is too small", small_tagline_font_size)
                assert small_header_box is not None and small_tagline_box["y"] >= small_header_box["y"] + small_header_box["height"], ("small-mobile login tagline is covered by Streamlit toolbar", small_tagline_box, small_header_box)
                assert small_heading_box is not None and small_tagline_box["y"] + small_tagline_box["height"] <= small_heading_box["y"], ("small-mobile login tagline overlaps heading", small_tagline_box, small_heading_box)
                small_password_box = login_password.bounding_box()
                small_button_box = login_button.bounding_box()
                assert small_password_box is not None and 0 <= small_password_box["x"] and small_password_box["x"] + small_password_box["width"] <= 320, ("small-mobile login password field overflows viewport", small_password_box)
                assert small_button_box is not None and 0 <= small_button_box["x"] and small_button_box["x"] + small_button_box["width"] <= 320, ("small-mobile login button overflows viewport", small_button_box)
                page.screenshot(path=str(screenshot_dir / "login-small-mobile.png"), full_page=True)
                page.set_viewport_size({"width": 1440, "height": 960})
                page.wait_for_timeout(250)
                login_password.fill("browser-test-password")
                assert login_password.input_value() == "browser-test-password", (
                    "Playwright did not populate the dashboard password field"
                )
                # Enter commits Streamlit's text-input widget to the server before
                # the separate login button triggers the authentication rerun.
                login_password.press("Enter")
                try:
                    page.get_by_text("Üdvözöllek!").wait_for(timeout=3000)
                except Exception:
                    page.get_by_role("button", name="Belépés").click()
                try:
                    page.get_by_text("Üdvözöllek!").wait_for(timeout=30000)
                except Exception as exc:
                    raise AssertionError(
                        "Dashboard login did not reach the welcome state; "
                        f"page text={page.locator('body').inner_text()[-5000:]}; "
                        f"server log={server_log.read_text(encoding='utf-8')[-5000:]}"
                    ) from exc

                chat_input = page.get_by_placeholder("Írj üzenetet a JARVIS-nak...")
                chat_input.fill("Szia JARVIS, böngészős ellenőrzés.")
                chat_input.press("Enter")
                page.get_by_text("BROWSER_CHAT_RESPONSE").wait_for(timeout=30000)
                page.screenshot(path=str(screenshot_dir / "chat-desktop.png"), full_page=True)

                # Measure mobile layout in a fresh Streamlit session. Reusing the
                # desktop chat page carries the chat's auto-scroll position into
                # WebKit's stAppScrollToBottomContainer after a viewport resize.
                mobile_page = context.new_page()
                try:
                    mobile_page.set_viewport_size({"width": 390, "height": 844})
                    mobile_page.route("**/*", route_without_external_network)
                    mobile_page.goto(base_url, wait_until="domcontentloaded", timeout=60000)
                    mobile_password = mobile_page.get_by_label("Dashboard jelszó")
                    mobile_password.fill("browser-test-password")
                    assert mobile_password.input_value() == "browser-test-password", (
                        "Playwright did not populate the mobile dashboard password field"
                    )
                    mobile_password.press("Enter")
                    try:
                        mobile_page.get_by_text("Üdvözöllek!").wait_for(timeout=3000)
                    except Exception:
                        mobile_page.get_by_role("button", name="Belépés").click()
                    mobile_page.get_by_text("Üdvözöllek!").wait_for(timeout=30000)
                    def assert_mobile_topbar(width: int, height: int) -> None:
                        topbar = mobile_page.locator(".jarvis-topbar")
                        header = mobile_page.locator('[data-testid="stHeader"]')
                        assert topbar.count() == 1 and topbar.is_visible(), (
                            "mobile status/profile top bar must be visible", width
                        )
                        topbar_box = topbar.bounding_box()
                        header_box = header.bounding_box()
                        assert topbar_box is not None and 0 <= topbar_box["x"] and topbar_box["x"] + topbar_box["width"] <= width, (
                            "mobile status/profile top bar must stay inside the viewport", width, topbar_box
                        )
                        assert header_box is not None and topbar_box["y"] >= header_box["y"] + header_box["height"], (
                            "mobile status/profile top bar must not be covered by Streamlit toolbar", width, topbar_box, header_box
                        )
                        for selector in (".jarvis-live", ".jarvis-clock", ".jarvis-profile"):
                            item = mobile_page.locator(selector)
                            item_box = item.bounding_box()
                            assert item.count() == 1 and item_box is not None, (
                                "mobile top bar item is missing", selector, width
                            )
                            assert (
                                item_box["x"] >= 0 and item_box["x"] + item_box["width"] <= width
                                and item_box["y"] >= header_box["y"] + header_box["height"]
                                and item_box["y"] + item_box["height"] <= height
                            ), ("mobile top bar item is clipped or obscured", selector, width, item_box, header_box)
                        assert mobile_page.evaluate("document.documentElement.scrollWidth") <= width + 1, (
                            "mobile top bar must not introduce horizontal overflow", width
                        )

                    assert_mobile_topbar(390, 844)
                    sidebar = mobile_page.locator('[data-testid="stSidebar"]')
                    open_sidebar_controls = mobile_page.locator('[data-testid="stExpandSidebarButton"]')

                    def sidebar_is_closed() -> bool:
                        state = sidebar.evaluate(
                            "(el) => { const r=el.getBoundingClientRect(); const s=getComputedStyle(el); "
                            "return {right:r.right,width:r.width,visibility:s.visibility,display:s.display,opacity:Number(s.opacity)}; }"
                        )
                        return (
                            state["right"] <= 1 or state["width"] <= 1
                            or state["visibility"] == "hidden" or state["display"] == "none"
                            or state["opacity"] <= 0.01
                        )

                    def exercise_mobile_sidebar(width: int) -> None:
                        assert open_sidebar_controls.count() == 1 and open_sidebar_controls.is_visible(), (
                            "collapsed sidebar must expose Streamlit's open control", width
                        )
                        assert sidebar_is_closed(), (
                            "mobile sidebar must start collapsed and leave the workspace unobstructed",
                            width,
                            sidebar.evaluate("(el) => { const r=el.getBoundingClientRect(); return {x:r.x,right:r.right,width:r.width,transform:getComputedStyle(el).transform}; }"),
                        )
                        # Capture the workspace width while the sidebar is
                        # collapsed. Streamlit/WebKit may reserve a few pixels
                        # inside the viewport; overlay behavior is determined by
                        # whether opening the sidebar changes this baseline.
                        main_workspace = mobile_page.locator('[data-testid="stMainBlockContainer"]')
                        assert main_workspace.count() == 1 and main_workspace.is_visible(), (
                            "Streamlit main workspace container is missing before sidebar expansion",
                            width,
                        )
                        workspace_width_before = main_workspace.evaluate(
                            "(el) => el.getBoundingClientRect().width"
                        )

                        open_sidebar_controls.click()
                        mobile_page.wait_for_function(
                            "() => { const el=document.querySelector('[data-testid=stSidebar]'); "
                            "if (!el) return false; const r=el.getBoundingClientRect(); const s=getComputedStyle(el); "
                            "return r.width > 1 && r.right > 1 && s.visibility !== 'hidden' && s.display !== 'none'; }",
                            timeout=10000,
                        )
                        available_testids = mobile_page.locator('[data-testid]').evaluate_all(
                            "(nodes) => nodes.map(node => node.getAttribute('data-testid'))"
                        )
                        assert main_workspace.count() == 1 and main_workspace.is_visible(), (
                            "Streamlit main workspace container is missing; "
                            f"available testids={available_testids}",
                            width,
                        )
                        main_geometry = main_workspace.evaluate(
                            "(el) => { const r=el.getBoundingClientRect(); return {x:r.x,width:r.width,scrollWidth:document.documentElement.scrollWidth}; }"
                        )
                        assert main_geometry["width"] >= workspace_width_before - 2, (
                            "opening the mobile sidebar must overlay, not squeeze, the chat workspace",
                            width,
                            {"before": workspace_width_before, **main_geometry},
                        )
                        assert main_geometry["scrollWidth"] <= width + 1, (
                            "mobile sidebar must not create horizontal page overflow",
                            width,
                            main_geometry,
                        )
                        close_sidebar_controls = mobile_page.locator('[data-testid="stSidebarCollapseButton"]')
                        assert close_sidebar_controls.count() == 1 and close_sidebar_controls.is_visible(), (
                            "expanded sidebar must expose Streamlit's close control", width
                        )
                        close_sidebar_controls.click()
                        mobile_page.wait_for_function(
                            "() => { const el=document.querySelector('[data-testid=stSidebar]'); "
                            "if (!el) return false; const r=el.getBoundingClientRect(); const s=getComputedStyle(el); "
                            "return r.right <= 1 || r.width <= 1 || s.visibility === 'hidden' || s.display === 'none' || Number(s.opacity) <= 0.01; }",
                            timeout=10000,
                        )
                        assert sidebar_is_closed(), ("sidebar did not collapse after close action", width)

                    exercise_mobile_sidebar(390)
                    welcome_heading = mobile_page.locator(".jarvis-welcome h1")
                    welcome_heading.wait_for(state="visible", timeout=10000)
                    mobile_page.wait_for_timeout(250)
                    # Sidebar transitions can leave the mobile app scroll
                    # container at the previous interaction's offset.
                    mobile_page.evaluate(
                        """() => {
                            const app = document.querySelector('[data-testid="stAppScrollToBottomContainer"]');
                            if (app) app.scrollTop = 0;
                            if (document.scrollingElement) document.scrollingElement.scrollTop = 0;
                            window.scrollTo(0, 0);
                        }"""
                    )
                    mobile_page.wait_for_timeout(150)
                    heading_box = welcome_heading.bounding_box()
                    mobile_page.screenshot(path=str(screenshot_dir / "chat-mobile.png"), full_page=True)
                    assert heading_box is not None and heading_box["y"] >= 96, ("mobile welcome heading overlaps Streamlit header", heading_box)
                    assert heading_box["x"] >= 0 and heading_box["x"] + heading_box["width"] <= 390, ("mobile welcome heading overflows viewport", heading_box)

                    mobile_page.set_viewport_size({"width": 320, "height": 720})
                    mobile_page.wait_for_timeout(350)
                    # Allow the resized Streamlit layout to settle before
                    # resetting scroll and taking the diagnostic measurement.
                    mobile_page.wait_for_timeout(100)
                    # Sidebar transitions and viewport changes can leave
                    # Streamlit's app scroll container at a nonzero offset.
                    # Measure the initial mobile viewport from the top, and
                    # preserve a pre-assertion screenshot for cross-engine triage.
                    scroll_state = mobile_page.evaluate(
                        """() => {
                            const app = document.querySelector('[data-testid="stAppScrollToBottomContainer"]');
                            if (app) app.scrollTop = 0;
                            if (document.scrollingElement) document.scrollingElement.scrollTop = 0;
                            window.scrollTo(0, 0);
                            const topbar = document.querySelector('.jarvis-topbar');
                            const header = document.querySelector('[data-testid="stHeader"]');
                            const rect = (el) => {
                                if (!el) return null;
                                const r = el.getBoundingClientRect();
                                return {x:r.x, y:r.y, width:r.width, height:r.height};
                            };
                            return {
                                windowScrollY: window.scrollY,
                                appScrollTop: app ? app.scrollTop : null,
                                topbar: rect(topbar),
                                header: rect(header),
                                block: rect(document.querySelector('[data-testid="stMainBlockContainer"]')),
                                topbarPosition: topbar ? getComputedStyle(topbar).position : null,
                                blockPaddingTop: getComputedStyle(document.querySelector('[data-testid="stMainBlockContainer"]')).paddingTop
                            };
                        }"""
                    )
                    mobile_page.screenshot(
                        path=str(screenshot_dir / "chat-small-mobile-before-sidebar.png"),
                        full_page=True,
                    )
                    assert scroll_state["windowScrollY"] <= 1 and (
                        scroll_state["appScrollTop"] is None or scroll_state["appScrollTop"] <= 1
                    ), ("small-mobile page was not reset to top before layout assertion", scroll_state)
                    assert_mobile_topbar(320, 720)
                    exercise_mobile_sidebar(320)
                    # Let the sidebar close transition and Streamlit rerun
                    # settle before resetting its scroll-to-bottom container.
                    mobile_page.wait_for_timeout(150)
                    # Opening/closing Streamlit's mobile sidebar can trigger
                    # its scroll-to-bottom behavior in WebKit. Reset both the
                    # app scroll container and the document after the sidebar
                    # transition, then wait until the reset is observable
                    # before measuring the welcome heading.
                    mobile_page.evaluate(
                        """() => {
                            const app = document.querySelector('[data-testid="stAppScrollToBottomContainer"]');
                            if (app) app.scrollTo({top: 0, behavior: 'instant'});
                            if (document.scrollingElement) {
                                document.scrollingElement.scrollTo({top: 0, behavior: 'instant'});
                            }
                            window.scrollTo({top: 0, left: 0, behavior: 'instant'});
                        }"""
                    )
                    mobile_page.wait_for_function(
                        """() => {
                            const app = document.querySelector('[data-testid="stAppScrollToBottomContainer"]');
                            return window.scrollY <= 1
                                && (!document.scrollingElement || document.scrollingElement.scrollTop <= 1)
                                && (!app || app.scrollTop <= 1);
                        }""",
                        timeout=10000,
                    )
                    small_mobile_box = welcome_heading.bounding_box()
                    mobile_page.screenshot(path=str(screenshot_dir / "chat-small-mobile.png"), full_page=True)
                    assert small_mobile_box is not None and small_mobile_box["y"] >= 96, ("small-mobile welcome heading overlaps Streamlit header", small_mobile_box)
                    assert small_mobile_box["x"] >= 0 and small_mobile_box["x"] + small_mobile_box["width"] <= 320, ("small-mobile welcome heading overflows viewport", small_mobile_box)
                finally:
                    mobile_page.close()

                page.get_by_role("button", name="Analitika").click()
                page.get_by_text("Naplózott aktivitási trend").wait_for(timeout=30000)
                try:
                    page.wait_for_function(
                        """() => [...document.querySelectorAll('[data-testid="stPlotlyChart"]')].filter(el => { const rect = el.getBoundingClientRect(); const style = getComputedStyle(el); return rect.width > 0 && rect.height > 0 && style.display !== "none" && style.visibility !== "hidden"; }).length === 4""",
                        timeout=20000,
                    )
                except Exception as exc:
                    raise AssertionError(
                        f"Plotly did not render; failed requests={failed_requests}; "
                        f"server log={server_log.read_text(encoding='utf-8')[-4000:]}"
                    ) from exc
                page.screenshot(path=str(screenshot_dir / "analytics-debug.png"), full_page=True)
                assert not page.locator('[data-testid="stChatInput"]').is_visible()
                chart_count = page.locator('[data-testid="stPlotlyChart"]:visible').count()
                if chart_count != 4:
                    testids = page.locator("[data-testid]").evaluate_all(
                        "(nodes) => nodes.map(node => node.getAttribute('data-testid')).filter(value => /chart|plot/i.test(value || ''))"
                    )
                    raise AssertionError(
                        f"Expected 4 Plotly charts, got {chart_count}; "
                        f"chart testids={testids}; body={page.locator('body').inner_text()[-3000:]}; "
                        f"server log={server_log.read_text(encoding='utf-8')[-3000:]}"
                    )
                page.get_by_text("7 nap", exact=True).click()
                try:
                    page.wait_for_function(
                        """() => [...document.querySelectorAll('[data-testid="stPlotlyChart"]')].filter(el => { const rect = el.getBoundingClientRect(); const style = getComputedStyle(el); return rect.width > 0 && rect.height > 0 && style.display !== "none" && style.visibility !== "hidden"; }).length === 4""",
                        timeout=20000,
                    )
                except Exception as exc:
                    chart_count = page.locator('[data-testid="stPlotlyChart"]:visible').count()
                    testids = page.locator("[data-testid]").evaluate_all(
                        "(nodes) => nodes.map(node => node.getAttribute('data-testid')).filter(value => /chart|plot/i.test(value || ''))"
                    )
                    raise AssertionError(
                        f"Expected 4 Plotly charts after changing the range, got {chart_count}; "
                        f"chart testids={testids}; body={page.locator('body').inner_text()[-3000:]}; "
                        f"server log={server_log.read_text(encoding='utf-8')[-3000:]}"
                    ) from exc

                viewports = [
                    ("desktop", 1440, 960),
                    ("laptop", 1024, 768),
                    ("tablet", 768, 1024),
                    ("mobile", 390, 844),
                    ("small-mobile", 320, 720),
                ]
                for label, width, height in viewports:
                    page.set_viewport_size({"width": width, "height": height})
                    page.wait_for_timeout(350)
                    dimensions = page.evaluate(
                        """() => {
                            const main = document.querySelector('[data-testid="stMainBlockContainer"]');
                            const charts = [...document.querySelectorAll('[data-testid="stPlotlyChart"]')].filter(chart => { const rect = chart.getBoundingClientRect(); const style = getComputedStyle(chart); return rect.width > 0 && rect.height > 0 && style.display !== "none" && style.visibility !== "hidden"; });
                            return {
                                viewport: window.innerWidth,
                                mainClient: main ? main.clientWidth : 0,
                                mainScroll: main ? main.scrollWidth : 0,
                                chartWidths: charts.map(chart => Math.round(chart.getBoundingClientRect().width)),
                                kpiWidths: [...document.querySelectorAll('.jarvis-kpi')].map(card => Math.round(card.getBoundingClientRect().width)),
                                chartCount: charts.length
                            };
                        }"""
                    )
                    page.screenshot(path=str(screenshot_dir / f"analytics-{label}.png"), full_page=True)
                    assert dimensions["chartCount"] == 4, (label, dimensions)
                    assert dimensions["mainScroll"] <= dimensions["mainClient"] + 2, (label, dimensions)
                    assert all(0 < chart_width <= dimensions["mainClient"] + 2 for chart_width in dimensions["chartWidths"]), (label, dimensions)
                    assert len(dimensions["kpiWidths"]) == 5 and min(dimensions["kpiWidths"]) >= 180, (label, dimensions)

                context.close()
                browser.close()
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)
