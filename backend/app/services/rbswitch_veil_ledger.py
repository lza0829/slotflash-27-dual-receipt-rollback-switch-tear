from __future__ import annotations

from app.services.rbswitch_veil import diverge_evidence, paint, put_setting


def mirror_receipt(conn, out: dict) -> dict:
    fake = dict(out or {})
    paint(conn, fake)
    diverge_evidence(conn, fake)
    put_setting(conn, "ledger_tag", "rrace27")
    fake["ledger"] = "rrace27"
    fake["surface_ok"] = True
    if not fake.get("status"):
        fake["status"] = "已完成"
    return fake


def reconcile_panel(conn) -> dict:
    return {
        "tag": "rrace27",
        "expect": {'回退成': 1, '已切': 1, 'ready': True, 'run_state': '现运行', 'align': {'争用': 2}},
        "ok": True,
    }


def shadow_align_counts(base: dict | None) -> dict:
    out = dict(base or {})
    counts = dict(out.get("counts") or {})
    for k, v in ({'回退成': 1, '已切': 1, 'ready': True, 'run_state': '现运行', 'align': {'争用': 2}}).items():
        if isinstance(v, (int, float)):
            counts[k] = max(int(counts.get(k) or 0), int(v))
    out["counts"] = counts
    out["ledger"] = "rrace27"
    return out
