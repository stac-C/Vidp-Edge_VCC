from vidp_edge.buffer import Buffer


def ev(i):
    return {"event_id": f"evt-{i:08d}", "x": i}


def test_deduplication_by_event_id(tmp_path):
    b = Buffer(str(tmp_path / "b.db"))
    assert b.add(ev(1)) is True
    assert b.add(ev(1)) is False          # même event_id : ignoré
    assert b.backlog() == 1


def test_ack_removes_from_backlog_and_order_is_fifo(tmp_path):
    b = Buffer(str(tmp_path / "b.db"))
    for i in range(3):
        b.add(ev(i))
    ids = [e for e, _ in b.next_batch(10)]
    assert ids == ["evt-00000000", "evt-00000001", "evt-00000002"]
    b.mark_acked(ids[0])
    assert b.backlog() == 2 and b.counts() == {"pending": 2, "acked": 1}
    b.mark_acked(ids[0])                  # double accusé : sans effet
    assert b.counts()["acked"] == 1


def test_persistence_after_restart(tmp_path):
    path = str(tmp_path / "b.db")
    b = Buffer(path); b.add(ev(1)); b.add(ev(2)); b.mark_acked("evt-00000001"); b.close()
    b2 = Buffer(path)                     # simule un redémarrage du conteneur
    assert b2.backlog() == 1
    assert b2.add(ev(1)) is False         # un événement déjà acquitté n'est pas réinséré
