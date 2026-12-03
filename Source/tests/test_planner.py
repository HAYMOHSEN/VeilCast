from veilcast.core.geometry import Rect, subtract_many, total_area
from veilcast.core.planner import (
    PlanConfig, TextBoxes, WindowInfo, build_plan, compute_visibility, notification_corner, ocr_candidates,
)
from veilcast.core.rules import RuleItem, RuleSet


def W(hwnd, x, y, w, h, proc="app.exe", title="Doc", **kw):
    return WindowInfo(hwnd, title, proc, 100 + hwnd, Rect.from_xywh(x, y, w, h), **kw)


RULES = RuleSet([RuleItem("chat.exe")], [RuleItem("Inbox"), RuleItem("بنك")])


def cfg(**kw):
    return PlanConfig(rules=RULES, generic_label="Private", **kw)


def test_rect_subtract_cases():
    a = Rect(0, 0, 100, 100)
    assert a.subtract(Rect(200, 200, 300, 300)) == [a]
    assert a.subtract(Rect(-10, -10, 200, 200)) == []
    parts = a.subtract(Rect(25, 25, 75, 75))
    assert len(parts) == 4 and total_area(parts) == 100 * 100 - 50 * 50
    assert total_area(a.subtract(Rect(50, -10, 200, 200))) == 50 * 100


def test_subtract_many_gives_up_safely():
    holes = [Rect(i * 3, j * 3, i * 3 + 1, j * 3 + 1) for i in range(30) for j in range(30)]
    assert subtract_many(Rect(0, 0, 100, 100), holes, max_parts=50) is None


def test_protected_window_fully_visible():
    plan = build_plan([W(1, 0, 0, 800, 600, proc="chat.exe")], cfg())
    assert len(plan.masks) == 1
    assert plan.masks[0].parts == (Rect(0, 0, 800, 600),)
    assert plan.masks[0].label == "Private"


def test_window_in_front_is_not_covered():
    front = W(2, 100, 100, 300, 300, proc="editor.exe")
    chat = W(1, 0, 0, 800, 600, proc="chat.exe")
    plan = build_plan([front, chat], cfg())
    m = plan.masks[0]
    assert all(not p.intersects(front.rect) for p in m.parts)
    assert total_area(m.parts) == 800 * 600 - 300 * 300


def test_smart_occlusion_off_covers_everything():
    plan = build_plan([W(2, 100, 100, 300, 300), W(1, 0, 0, 800, 600, proc="chat.exe")], cfg(smart_occlusion=False))
    assert plan.masks[0].parts == (Rect(0, 0, 800, 600),)


def test_see_through_window_does_not_hide_protected_content():
    glass = W(2, 0, 0, 800, 600, occludes=False)
    plan = build_plan([glass, W(1, 0, 0, 800, 600, proc="chat.exe")], cfg())
    assert plan.masks[0].parts == (Rect(0, 0, 800, 600),)


def test_own_windows_never_occlude():
    own = W(9, 0, 0, 800, 600, own=True)
    plan = build_plan([own, W(1, 0, 0, 800, 600, proc="chat.exe")], cfg())
    assert plan.masks[0].parts == (Rect(0, 0, 800, 600),)


def test_fully_hidden_window_gets_no_mask_but_counts():
    plan = build_plan([W(2, 0, 0, 1000, 1000), W(1, 10, 10, 100, 100, proc="chat.exe")], cfg())
    assert plan.masks == []


def test_title_rules_arabic_and_case():
    plan = build_plan([W(1, 0, 0, 500, 400, proc="browser.exe", title="حساب البنك العربي"),
                       W(2, 600, 0, 500, 400, proc="browser.exe", title="INBOX (3) - Mail")], cfg())
    assert {m.hwnd for m in plan.masks} == {1, 2}


def test_unveiled_and_forced():
    wins = [W(1, 0, 0, 500, 400, proc="chat.exe"), W(5, 600, 0, 300, 300, own=True)]
    plan = build_plan(wins, cfg(unveiled=frozenset({1}), forced=frozenset({5})))
    assert [m.hwnd for m in plan.masks] == [5]
    assert [w.hwnd for w in plan.unveiled] == [1]


def test_label_modes():
    w = [W(1, 0, 0, 500, 400, proc="chat.exe")]
    assert build_plan(w, cfg(label_mode="app")).masks[0].label == "Chat"
    assert build_plan(w, cfg(label_mode="none")).masks[0].label == ""


def test_text_boxes_follow_window_and_clip():
    doc = W(3, 200, 100, 800, 600)
    front = W(2, 0, 0, 300, 200)
    tb = {3: TextBoxes(3, (800, 600), [(Rect(10, 10, 210, 40), "IBAN")])}
    plan = build_plan([front, doc], cfg(), tb)
    text = [m for m in plan.masks if m.kind == "text"]
    assert len(text) == 1
    for p in text[0].parts:
        assert not p.intersects(front.rect)
        assert Rect(210, 110, 410, 140).contains(p)
    moved = W(3, 260, 140, 800, 600)
    plan2 = build_plan([moved], cfg(), tb)
    assert [m.parts for m in plan2.masks] == [(Rect(270, 150, 470, 180),)]


def test_text_boxes_dropped_when_window_resized():
    tb = {3: TextBoxes(3, (800, 600), [(Rect(10, 10, 210, 40), "IBAN")])}
    plan = build_plan([W(3, 0, 0, 900, 600)], cfg(), tb)
    assert plan.masks == [] and plan.stale_text == [3]


def test_ocr_candidates_skip_veiled_and_small():
    wins = [W(1, 0, 0, 800, 600, proc="chat.exe"), W(2, 0, 0, 50, 50), W(3, 900, 0, 800, 600), W(4, 0, 700, 800, 300)]
    plan = build_plan(wins, cfg())
    assert [w.hwnd for w in ocr_candidates(wins, plan, max_windows=1)] == [3]


def test_notification_corner():
    r = notification_corner(Rect(0, 0, 1920, 1040), 1.0, "standard")
    assert r.right == 1916 and r.bottom == 1036 and r.width == 396 and r.height == 340
    r2 = notification_corner(Rect(0, 0, 2880, 1560), 1.5, "compact")
    assert r2.width == 594 and r2.height == 264


def test_visibility_skips_own():
    vis = compute_visibility([W(1, 0, 0, 10, 10, own=True), W(2, 0, 0, 10, 10)])
    assert 1 not in vis and vis[2] == [Rect(0, 0, 10, 10)]
