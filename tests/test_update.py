"""季檔更新流程的測試。不連網路，網頁與下載內容都是虛構的。"""

import io
import json
import re
from email.message import Message

import pytest

from pipeline import config
from pipeline.update import check, rebuild, report, sources


def make_response(content: bytes, headers: dict[str, str] | None = None):
    response = io.BytesIO(content)
    response.headers = Message()
    for name, value in (headers or {}).items():
        response.headers[name] = value
    return response


def test_list_seasons_crosses_years():
    assert config.list_seasons("109S3", "110S2") == ["109S3", "109S4", "110S1", "110S2"]
    assert config.list_seasons("115S3", "115S3") == ["115S3"]


def test_periods_follow_the_latest_season():
    """交易日期只取到最新季檔的前一季，新增一季時不用另外改。"""
    assert config.quarter_start("115S3").isoformat() == "2026-07-01"
    assert config.quarter_start("116S1").isoformat() == "2027-01-01"
    assert config.LVR_SEASONS[-1] == config.LVR_LATEST_SEASON
    assert config.LVR_LAST_DATE < config.quarter_start(config.LVR_LATEST_SEASON).isoformat()
    assert config.season_name(config.LVR_SEASONS[-2]) in config.LVR_SOURCE["period"]


def test_file_version_reads_both_calendars():
    assert config.file_version("門牌_20261202.CSV") == "115 年 12 月 2 日版"
    assert config.file_version("車站_1150804.csv") == "115 年 8 月 4 日版"


def test_parse_seasons_sorts_by_time():
    page = '<option value="100S1">x</option><option value="99S4">x</option>'
    page += '<option value="115S3">x</option><option value="115S10">x</option>'
    assert sources.parse_seasons(page) == ["100S1", "115S3"]
    with pytest.raises(ValueError, match="改版"):
        sources.parse_seasons("<html></html>")


def test_newer_season():
    assert check.newer_season(["115S2", "115S3"], "115S3") is None
    assert check.newer_season(["115S4", "116S1"], "115S3") == "116S1"


def test_file_name_must_match_the_expected_pattern():
    headers = Message()
    headers["Content-Disposition"] = (
        "attachment; filename*=UTF-8''"
        "%E8%87%BA%E5%8C%97%E6%8D%B7%E9%81%8B%E8%BB%8A%E7%AB%99"
        "%E5%87%BA%E5%85%A5%E5%8F%A3%E5%BA%A7%E6%A8%99_1150804.csv"
    )
    assert sources.file_name(headers, sources.MRT_PATTERN) == config.MRT_FILE
    with pytest.raises(ValueError, match="和預期不同"):
        sources.file_name(headers, sources.ADDRESS_PATTERN)
    assert re.fullmatch(sources.ADDRESS_PATTERN, config.ADDRESS_FILE)


def test_save_keeps_nothing_when_download_is_cut_off(tmp_path):
    path = tmp_path / "115S4" / "file.csv"
    with pytest.raises(ValueError, match="不完整"):
        sources.save(make_response(b"half", {"Content-Length": "10"}), path)
    assert not path.exists()
    sources.save(make_response(b"complete", {"Content-Length": "8"}), path)
    assert path.read_bytes() == b"complete"


def test_download_season_rejects_error_page_and_skips_existing(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RAW_DIR", tmp_path)
    monkeypatch.setattr(sources, "PAUSE", 0)
    pages = {"content": b"<html>error</html>"}
    calls = []

    def fake_open(url, timeout):
        calls.append(url)
        return make_response(pages["content"])

    monkeypatch.setattr(sources.urllib.request, "urlopen", fake_open)
    with pytest.raises(ValueError, match="不是季檔"):
        sources.download_season("115S4", "a")
    pages["content"] = "鄉鎮市區,交易標的\n".encode("utf-8-sig")
    path = sources.download_season("115S4", "a")
    assert path == tmp_path / "lvr" / "115S4" / "A_lvr_land_A.csv"
    sources.download_season("115S4", "a")
    assert len(calls) == 2
    assert calls[-1].endswith("season=115S4&fileName=A_lvr_land_A.csv")


def test_set_constant_changes_exactly_one_line():
    text = (config.PROJECT_ROOT / "pipeline" / "config.py").read_text(encoding="utf-8")
    for name in ["LVR_LATEST_SEASON", "ADDRESS_FILE", "MRT_FILE"]:
        changed = rebuild.set_constant(text, name, "測試值")
        assert f'{name} = "測試值"' in changed
        assert len(changed.splitlines()) == len(text.splitlines())
    with pytest.raises(ValueError, match="剛好有一行"):
        rebuild.set_constant(text, "NOT_A_SETTING", "x")


def test_report_lists_changes_and_failed_tests():
    before = report.snapshot()
    after = {**before, "清理後筆數": "99,999"}
    output = "....F\nFAILED tests/test_x.py::test_y - AssertionError: 不符\n1 failed"
    text = report.build("115S4", before, after, report.failed_tests(output))
    assert f"| 清理後筆數 | {before['清理後筆數']} | 99,999 |" in text
    assert text.count("沒有變 |") == len(before) - 1
    assert "`tests/test_x.py::test_y - AssertionError: 不符`" in text
    assert len(report.failed_tests(f"FAILED {'x' * 500}")[0]) == 161
    assert "測試全部通過" in report.build("115S4", before, before, [])
    for path, _ in report.TEXTS:
        assert (config.PROJECT_ROOT / path).exists(), path


def test_update_workflow_only_writes_on_schedule():
    """手動試跑不可以推分支或開 issue，排程也不可以動到 main。"""
    path = config.PROJECT_ROOT / ".github" / "workflows" / "update.yml"
    text = path.read_text(encoding="utf-8")
    steps = re.split(r"\n      - ", text)
    writing = [step for step in steps if "git push" in step or "gh issue create" in step]
    assert len(writing) == 2
    assert all("github.event_name == 'schedule'" in step for step in writing)
    assert not re.search(r"push origin.*main", text)


def test_published_sources_match_config():
    meta = json.loads((config.PROCESSED_DIR / "lvr" / "meta.json").read_text(encoding="utf-8"))
    assert meta["sources"] == [config.LVR_SOURCE]
