"""週次集計の広告の表示（affiliate_view）：本番ホストだけ・未取得と0の区別・人数の重複・公開側に出ないこと。GA4 には接続しない。"""
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from affteam import config, funnel, measure, metrics  # noqa: E402

A, B = "hotel-wifi-company-vpn-shucchou", "auhikari-price-up-telework-switch"
HOST = "zaitaku-toolbox.com"


def fake_ga(monkeypatch, tmp_path, fail=None):
    """GA4 の応答の偽物。1人が記事Aで3つの案件を見た例（案件ごとの人数を足すと3人になってしまう）"""
    def rows(dims, event, hosts):
        if fail and event == fail:
            raise RuntimeError("ひみつの理由")
        by_pid = {"affiliate_view": [(HOST, A, "amazon-lan", 1, 1), (HOST, A, "rakuten-lan", 1, 1), (HOST, A, "amazon-usb-lan", 1, 1),
                                     ("localhost", A, "amazon-lan", 50, 5)],
                  "affiliate_click": [(HOST, A, "amazon-lan", 1, 1), (HOST, A, "rakuten-lan", 1, 1), ("localhost", A, "amazon-lan", 7, 3)]}
        if dims == ["hostName", "customEvent:article", "customEvent:program_id"]:
            return [((h, a, p), (c, u)) for h, a, p, c, u in by_pid.get(event, [])]
        if dims == ["customEvent:article"]:  # ホストで絞っていなければ、確認用サーバーの分が混ざった数を返す
            ok = hosts and HOST in hosts and "localhost" not in hosts
            return [((A,), (1 if ok else 6,))]
        return []

    class Client:
        def run_report(self, r):
            f = getattr(r, "dimension_filter", None)
            parts = [x.filter for x in (f.and_group.expressions if hasattr(f, "and_group") else [f])] if f else []
            ev = next((x.string_filter.value for x in parts if x.field_name == "eventName"), None)
            hosts = next((x.in_list_filter.values for x in parts if x.field_name == "hostName"), None)
            one = [m.name for m in r.metrics] == ["eventCount"]
            V = lambda x: types.SimpleNamespace(value=str(x))  # noqa: E731
            return types.SimpleNamespace(rows=[types.SimpleNamespace(
                dimension_values=[V(x) for x in d], metric_values=[V(x) for x in (m[:1] if one else m)])
                for d, m in rows([x.name for x in r.dimensions], ev, hosts)])
    NS = lambda **k: types.SimpleNamespace(**k)  # noqa: E731
    F = type("Filter", (), {"__init__": lambda s, **k: s.__dict__.update(k), "StringFilter": staticmethod(NS), "InListFilter": staticmethod(NS)})
    beta = types.ModuleType("google.analytics.data_v1beta")
    beta.BetaAnalyticsDataClient = Client
    ty = types.ModuleType("google.analytics.data_v1beta.types")
    for n in ("DateRange", "Dimension", "FilterExpression", "FilterExpressionList", "Metric", "RunReportRequest"):
        setattr(ty, n, NS)
    ty.Filter = F
    for n, m in (("google", types.ModuleType("google")), ("google.analytics", types.ModuleType("google.analytics")),
                 ("google.analytics.data_v1beta", beta), ("google.analytics.data_v1beta.types", ty)):
        monkeypatch.setitem(sys.modules, n, m)
    monkeypatch.setenv("GA4_PROPERTY_ID", "1")
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(tmp_path / "x.json"))


def build(g, start="2026-12-21"):
    return funnel.build({"period": {"start": start, "end": "2026-12-27"}, "ga4": g,
                         "search_console": {"status": "未取得"}, "a8": {"status": "未取得"}})


def row(f, slug):
    return next(r for r in f["rows"] if r["slug"] == slug)


def test_people_are_not_added_across_programs(monkeypatch, tmp_path):
    fake_ga(monkeypatch, tmp_path)
    f = build(metrics.ga4("2026-12-21", "2026-12-27"))
    r = row(f, A)
    assert (r["ad_views"], r["ad_view_people"], r["ad_clicks"], r["ad_click_people"]) == (3, 1, 2, 1)  # localhost は入らない
    assert row(f, B)["ad_views"] == 0  # 取得できた週の0回は0
    md = funnel.markdown(f, [])
    assert "| 3 | 1 | 2 | 1 | 0 |" in md and "実人数にはならない" in md
    assert "%" not in md.split("## 改善候補")[0].split("### 広告の表示")[0]  # 対象の違う率は出さない


def test_before_tracking_started_is_unknown(monkeypatch, tmp_path):
    fake_ga(monkeypatch, tmp_path)
    f = build(metrics.ga4("2026-12-14", "2026-12-20"), "2026-12-14")
    r = row(f, A)
    assert r["ad_views"] is None and r["ad_view_people"] is None and r["ad_click_people"] == 1
    assert "未取得：表示" in funnel.markdown(f, [])


def test_view_failure_keeps_the_rest(monkeypatch, tmp_path, capsys):
    fake_ga(monkeypatch, tmp_path, fail="affiliate_view")
    g = metrics.ga4("2026-12-21", "2026-12-27")
    r = row(build(g), A)
    assert g["status"] == "取得" and r["ad_views"] is None and r["ad_clicks"] == 2
    assert "ひみつの理由" not in capsys.readouterr().out


@pytest.mark.parametrize("g", [{"status": "取得", "ad_events": []}, {"status": "未取得"}])
def test_old_snapshot_or_failed_ga_is_unknown(g):
    assert row(build(g), A)["ad_views"] is None


def test_public_report_has_no_ad_views(monkeypatch, tmp_path):
    fake_ga(monkeypatch, tmp_path)
    g = metrics.ga4("2026-12-21", "2026-12-27")
    g["ad_views"] = {A: {"amazon-lan": 98765}}
    f = build(g)
    pub = measure.public_report("2026-12-28", f, [], {"ga4": "取得", "search_console": "未取得", "a8": "未取得"})
    assert "98765" not in pub.replace(",", "") and "98,765" in funnel.markdown(f, [])
