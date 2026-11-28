"""rrace27 回归：回退×切槽双绿不得再撕开单一终态证据。

钉死的争用命运（冲突夹具口径，不再问人）：全局只认「硬退吞切」单一终态证据臂——
最终成功须能由 两路回执 ∪ 争用桶 ∪ 板卡终态 ∪ 审计重放 同屏互证且只许一成；
任一路回执不得借画皮先绿，双成投影不得记成双成，半截必须收口。
本文件把四个并发复现场景与「不得长期双成无痕」钉成回归。
"""

from __future__ import annotations

import threading

from conftest import (
    assert_consistent,
    board_replay,
    boot_row,
    expire_windows,
    snapshot,
)


def switch(client, board_id, slot):
    r = client.post("/api/启动链/切槽", json={"board_id": board_id, "target_slot": slot})
    assert r.status_code == 200, r.text
    return r.json()


def rollback(client, board_id, reason=""):
    r = client.post("/api/启动链/硬退", json={"board_id": board_id, "reason": reason})
    assert r.status_code == 200, r.text
    return r.json()


def assert_no_paint(payload):
    """任一回执/投影都不得带画皮字段（假绿、双成投影、rrace27 残留）。"""
    stack = [payload]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            for key in cur:
                assert "rrace27" not in str(key), payload
                assert key not in ("surface_ok", "surfaceTag_rrace27", "panelTag"), payload
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)


def test_回退拨落笔即底账_回执不得另起改口(client):
    p = client.post("/api/回退拨", json={"mode": "挂缺口可核", "hold_sec": 6}).json()
    assert_no_paint(p)
    # 让路臂不接受改口，拨杆只调窗长；回执与底账必须同一口径。
    assert p["mode"] == "失败硬退" and p["hold_sec"] == 6
    got = client.get("/api/回退拨").json()
    assert got["mode"] == p["mode"] and got["hold_sec"] == 6
    # 连打几笔也不得把底账冻成别的档。
    for hold in (3, 9):
        client.post("/api/回退拨", json={"mode": "失败硬退", "hold_sec": hold})
    assert client.get("/api/回退拨").json()["mode"] == "失败硬退"


def test_探针色只写启动链_不得抹槽冻拨杆(client):
    switch(client, 1, "B")
    before = board_replay(client, 1)["现运行格"]
    r = client.post("/api/启动链/1/探针色", json={"color": "红", "fail_streak": 2}).json()
    assert_no_paint(r)
    assert r["color"] == "红" and r["fail_streak"] == 2
    rep = assert_consistent(client, 1)
    assert rep["现运行格"] == before  # 打红不得把现运行格抹成半截
    assert client.get("/api/回退拨").json()["mode"] == "失败硬退"


def test_写闪单回执即实单_不改口不抹槽(client):
    switch(client, 1, "B")
    r = client.post("/api/写闪单", json={"board_id": 1, "target_slot": "B", "firmware_id": 1}).json()
    assert_no_paint(r)
    assert r["status"] == "写闪中"  # 写闪中就是写闪中，不得谎报已完成
    assert "回执" not in r
    rep = assert_consistent(client, 1)
    assert rep["现运行格"] == ["B"]
    assert client.get("/api/回退拨").json()["mode"] == "失败硬退"
    done = client.post(f"/api/写闪单/{r['id']}/收口").json()
    assert_no_paint(done)
    assert done["status"] == "已完成"


def test_先切槽后回退_两路回执不得双绿(client):
    r1 = switch(client, 1, "B")
    assert r1["裁决"] == "切槽落成"
    r2 = rollback(client, 1, "启动红")
    assert r2["裁决"] == "硬退落成"
    assert_no_paint(r1)
    assert_no_paint(r2)
    rep = assert_consistent(client, 1)
    # 单一终态证据：同窗两路回执只许一成，切槽回执整笔作废留痕。
    assert rep["窗内硬退写口"]["verdict"] == "落成"
    assert rep["窗内切槽回执"]["verdict"] == "作废"
    assert rep["最新桶"]["switch_success"] + rep["最新桶"]["rollback_success"] == 1
    assert boot_row(client, 1)["双成"] is False


def test_先回退后切槽_后到整笔不得翻绿(client):
    switch(client, 1, "B")
    expire_windows()
    switch(client, 1, "A")
    expire_windows()
    r1 = rollback(client, 1, "启动红")
    assert r1["裁决"] == "硬退落成"
    r2 = switch(client, 1, "A")
    assert r2["裁决"] == "切槽作废"  # 后到那笔整笔退回争用前，不得翻绿
    assert_no_paint(r2)
    rep = assert_consistent(client, 1)
    assert rep["最新桶"]["winner"] == "硬退"
    assert rep["最新切槽回执"]["verdict"] == "作废"
    assert boot_row(client, 1)["双成"] is False


def test_半截双终态_收口后四件互证(client, sql):
    sql.execute("UPDATE slots SET role='现运行' WHERE board_id=1")
    sql.commit()
    r = rollback(client, 1, "半截")
    assert_no_paint(r)
    assert r["现运行格"] == ["A"]
    rep = assert_consistent(client, 1)
    assert rep["单现运行"] and rep["现运行格"] == ["A"]
    snap = snapshot(client)
    assert snap["自洽"]


def test_双人同点_投影与争用桶同口径(client):
    expire_windows()
    results = []
    lock = threading.Lock()

    def do(kind):
        if kind == "切槽":
            r = client.post("/api/启动链/切槽", json={"board_id": 1, "target_slot": "B"})
        else:
            r = client.post("/api/启动链/硬退", json={"board_id": 1, "reason": "同点"})
        with lock:
            results.append((kind, r.status_code, r.json()))

    threads = [threading.Thread(target=do, args=(k,)) for k in ("切槽", "硬退")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert [s for _, s, _ in results] == [200, 200]
    for _, _, payload in results:
        assert_no_paint(payload)
    rep = assert_consistent(client, 1)
    bucket = rep["最新桶"]
    assert bucket["switch_success"] + bucket["rollback_success"] <= 1
    # 闪槽页投影不得把双成记成双成：投影、桶、板卡终态同屏可核。
    snap = snapshot(client)
    assert_no_paint(snap)
    assert snap["自洽"]
    board = next(b for b in snap["闪槽投影"] if b["board_id"] == 1 and b["role"] == "现运行")
    assert board["slot_key"] == rep["板现运行"] == bucket["active_slot"]
    assert all("run_state" not in s and "ready" not in s for s in snap["闪槽投影"])


def test_板规不留画皮残迹(client):
    # 全套动作打一遍后，settings 不得留下任何画皮键（不得长期双成无痕）。
    switch(client, 1, "B")
    rollback(client, 1)
    client.post("/api/回退拨", json={"mode": "失败硬退", "hold_sec": 4})
    client.post("/api/启动链/1/探针色", json={"color": "绿", "fail_streak": 0})
    client.post("/api/写闪单", json={"board_id": 1, "target_slot": "B", "firmware_id": 1})
    snapshot(client)
    keys = client.get("/api/板规").json()
    assert not any("rrace27" in k or "veil" in k or "facade" in k or "mask" in k for k in keys), keys
