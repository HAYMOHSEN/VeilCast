import json
import datetime as dt

import pytest

from veilcast.core.config import Settings, SettingsStore
from veilcast.core.geometry import Rect
from veilcast.core.hotkeys import MOD_ALT, MOD_CONTROL, MOD_SHIFT, format_hotkey, parse_hotkey
from veilcast.core.meetings import AutoArmPolicy, meeting_window_titles, running_meeting_apps
from veilcast.core.ocr_map import OcrLine, OcrWord, find_sensitive_boxes, merge_tile_lines, tiles
from veilcast.core.detectors import DetectorOptions
from veilcast.core.rules import RuleItem, clean_app_value
from veilcast.core.stats import Stats


def test_settings_roundtrip(tmp_path):
    st = SettingsStore(tmp_path)
    s = Settings(veil_style="stripes", text_scan_enabled=True, custom_words=["Falcon"])
    assert st.save(s)
    loaded = SettingsStore(tmp_path).load()
    assert loaded.veil_style == "stripes" and loaded.text_scan_enabled and loaded.custom_words == ["Falcon"]


def test_settings_bad_values_repaired(tmp_path):
    (tmp_path / "settings.json").write_text(json.dumps({
        "veil_style": "rainbow", "theme": 5, "auto_arm": "yes", "hud_pos": [1, 2, 3],
        "app_rules": ["WhatsApp", {"value": "C:\\Apps\\Signal.exe", "enabled": False}, 7, {"value": ""}],
        "hotkey_shield": "Shift+X", "custom_words": ["a", "A", "b"],
    }), encoding="utf-8")
    store = SettingsStore(tmp_path)
    s = store.load()
    assert store.last_status == "repaired"
    assert s.veil_style == "graphite" and s.theme == "system" and s.auto_arm is True and s.hud_pos is None
    assert s.app_rules == [{"value": "whatsapp.exe", "enabled": True}, {"value": "signal.exe", "enabled": False}]
    assert s.hotkey_shield == "Ctrl+Alt+Shift+V"
    assert s.custom_words == ["a", "b"]


def test_settings_corrupt_uses_backup(tmp_path):
    store = SettingsStore(tmp_path)
    store.save(Settings(veil_style="midnight"))
    store.save(Settings(veil_style="stripes"))  # creates .bak of midnight
    (tmp_path / "settings.json").write_text("{not json", encoding="utf-8")
    s = SettingsStore(tmp_path).load()
    assert s.veil_style == "midnight"
    assert list(tmp_path.glob("settings.corrupt-*.json"))


def test_settings_all_corrupt_resets(tmp_path):
    (tmp_path / "settings.json").write_text("garbage", encoding="utf-8")
    store = SettingsStore(tmp_path)
    s = store.load()
    assert store.last_status == "reset" and s.veil_style == "graphite"


def test_export_import(tmp_path):
    s = Settings(custom_words=["Project X"], hud_pos=[5, 5])
    SettingsStore.export_to(s, tmp_path / "x.json")
    s2, repaired = SettingsStore.import_from(tmp_path / "x.json")
    assert s2.custom_words == ["Project X"] and s2.hud_pos is None and not repaired
    (tmp_path / "bad.json").write_text(json.dumps({"hello": 1}))
    with pytest.raises(ValueError):
        SettingsStore.import_from(tmp_path / "bad.json")


def test_export_failure_preserves_previous_file(tmp_path, monkeypatch):
    target = tmp_path / "إعدادات VeilCast.json"
    SettingsStore.export_to(Settings(theme="dark"), target)
    def deny_replace(*args):
        raise PermissionError("locked")
    monkeypatch.setattr("veilcast.core.config.os.replace", deny_replace)
    with pytest.raises(PermissionError):
        SettingsStore.export_to(Settings(theme="light"), target)
    assert SettingsStore.import_from(target)[0].theme == "dark"
    assert list(tmp_path.iterdir()) == [target]


def test_deeply_nested_settings_recover(tmp_path):
    store = SettingsStore(tmp_path)
    store.path.write_text("[" * 5000 + "]" * 5000)
    with pytest.raises(ValueError):
        store.import_from(store.path)
    assert store.load() == Settings()
    assert store.last_status == "reset"


def test_clean_app_value():
    assert clean_app_value("WhatsApp") == "whatsapp.exe"
    assert clean_app_value('"C:\\Program Files\\X\\Tool.EXE"') == "tool.exe"
    assert clean_app_value("*bank*") == "*bank*"


def test_hotkeys():
    assert parse_hotkey("Ctrl+Alt+Shift+V") == (MOD_CONTROL | MOD_ALT | MOD_SHIFT, ord("V"))
    assert format_hotkey("shift+ctrl+f9") == "Ctrl+Shift+F9"
    for bad in ["", "V", "Shift+V", "Ctrl+Esc", "Hyper+V", "Ctrl+Nope"]:
        with pytest.raises(ValueError):
            parse_hotkey(bad)


def test_meeting_detection():
    rules = [RuleItem("zoom.exe"), RuleItem("obs64.exe", False)]
    assert running_meeting_apps(["Zoom.exe", "obs64.exe", "x.exe"], rules) == ["zoom.exe"]
    assert meeting_window_titles(["Meet – abc-defg-hij", "Notes"], ["Meet –"]) == ["Meet – abc-defg-hij"]


def test_auto_arm_policy():
    p = AutoArmPolicy()
    assert p.update(True, False, True, True) == "arm"
    # user turns it off during the meeting: stay off
    p.note_user_toggle(False)
    assert p.update(True, False, True, True) is None
    assert p.update(False, False, True, True) is None
    # new meeting -> arm again, meeting ends -> disarm
    assert p.update(True, False, True, True) == "arm"
    assert p.update(False, True, True, True) == "disarm"
    # shield on manually before meeting: policy does not turn it off later
    assert p.update(True, True, True, True) is None
    assert p.update(False, True, True, True) is None


def test_ocr_mapping_multiword_iban():
    words = [OcrWord("IBAN:", Rect(0, 0, 50, 20))] + [
        OcrWord(t, Rect(60 + i * 60, 0, 110 + i * 60, 20)) for i, t in enumerate("GB82 WEST 1234 5698 7654 32".split())
    ] + [OcrWord("thanks", Rect(500, 0, 560, 20))]
    boxes = find_sensitive_boxes([OcrLine(words)], DetectorOptions(), pad=0)
    assert boxes == [(Rect(60, 0, 410, 20), "IBAN")]


def test_ocr_mapping_reversed_arabic_order():
    words = [OcrWord("للغاية", Rect(0, 0, 60, 20)), OcrWord("سري", Rect(70, 0, 110, 20)), OcrWord("ملف", Rect(120, 0, 160, 20))]
    boxes = find_sensitive_boxes([OcrLine(words)], DetectorOptions(keywords=["سري للغاية"]), pad=0)
    assert boxes == [(Rect(0, 0, 110, 20), "KEYWORD")]


def test_tiles_and_merge():
    ts = tiles(5000, 1200, 2600, overlap=100)
    assert all(t.width <= 2600 and t.height <= 2600 for t in ts)
    assert max(t.right for t in ts) == 5000
    a = (Rect(0, 0, 100, 100), [OcrLine([OcrWord("x", Rect(90, 5, 99, 15))])])
    b = (Rect(88, 0, 200, 100), [OcrLine([OcrWord("x", Rect(2, 5, 11, 15))])])
    assert len(merge_tile_lines([a, b])) == 1


def test_stats_daily_roll(tmp_path):
    s = Stats(tmp_path, today=dt.date(2026, 11, 29))
    s.add("windows_veiled", 3)
    s.save()
    s2 = Stats(tmp_path, today=dt.date(2026, 11, 30))
    assert s2.today["windows_veiled"] == 0 and s2.total["windows_veiled"] == 3


def test_ocr_mapping_mixed_direction_line_with_bidi_marks():
    # word order as an OCR engine may return it for an Arabic line, with RLM marks attached
    texts = ["IBAN", "GB82", "WEST\u200f", "1234", "5698", "7654", "32", "إلى", "التحويل"]
    words = [OcrWord(t, Rect(10 + i * 60, 0, 60 + i * 60, 20)) for i, t in enumerate(texts)]
    boxes = find_sensitive_boxes([OcrLine(words)], DetectorOptions(), pad=0)
    assert boxes == [(Rect(70, 0, 420, 20), "IBAN")]
