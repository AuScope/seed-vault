"""Event windows of nearby stations are widened slightly so they can share requests."""
import random
from unittest.mock import MagicMock

import numpy as np
import pytest
from obspy import Stream, Trace, UTCDateTime

import seed_vault.service.seismoloader as sl

T0 = UTCDateTime("2020-01-01T00:00:00")


def req(sta, start, length=1100.0, cha="BHZ", net="XX", loc=""):
    return (net, sta, loc, cha, (T0 + start).isoformat(), (T0 + start + length).isoformat())


def test_windows_only_grow_and_never_beyond_the_limit():
    rng = random.Random(1)
    reqs = [req(f"S{i:03d}", rng.uniform(0, 600), rng.choice([1100, 1100, 4, 300]), cha)
            for i in range(150) for cha in ("BHE", "BHN", "BHZ")]
    out = {}
    for r in sl.align_event_windows(reqs):
        out.setdefault(r[:4], []).append((UTCDateTime(r[4]), UTCDateTime(r[5])))
    for r in reqs:
        a, b = UTCDateTime(r[4]), UTCDateTime(r[5])
        assert any(s <= a + 1e-3 and e >= b - 1e-3 and (e - s) - (b - a) <= sl.MAX_WINDOW_EXTENSION + 1e-3
                   for s, e in out[r[:4]])


def test_nearby_stations_share_one_request_but_distant_or_different_ones_do_not():
    reqs = [req("AAA", 0), req("BBB", 12), req("CCC", 20), req("FAR", 60), req("DDD", 5, loc="10")]
    got = sl.combine_requests(sl.align_event_windows(reqs), max_stations_per_day=25)
    assert sorted((r[1], r[2]) for r in got) == [("AAA,BBB,CCC", ""), ("DDD", "10"), ("FAR", "")]


class FakeServer:
    services = {"dataselect": {}}

    def __init__(self, broken=()):
        self.calls, self.broken = [], set(broken)

    def get_waveforms(self, network, station, location, channel, starttime, endtime, **_):
        self.calls.append(station)
        stations = station.split(",")
        if self.broken & set(stations):
            raise RuntimeError("HTTP 500")
        npts = int(endtime - starttime) + 1
        return Stream([Trace(np.arange(npts, dtype=np.int32), dict(
            network=network, station=s, location=location, channel=c, starttime=starttime))
            for s in stations for c in channel.split(",")])


@pytest.mark.parametrize("broken, n_calls", [((), 1), (("S3",), 9)])
def test_group_is_one_request_and_survives_a_bad_station(tmp_path, broken, n_calls):
    db = sl.DatabaseManager(str(tmp_path / "db.sqlite"))
    server = FakeServer(broken)
    names = [f"S{i}" for i in range(8)]
    for r in sl.combine_requests(sl.align_event_windows([req(s, i * 2, 300) for i, s in enumerate(names)])):
        sl.archive_request(r, {"open": server}, str(tmp_path / "SDS"), db)
    assert len(server.calls) == n_calls
    archived = {p.name.split(".")[1] for p in (tmp_path / "SDS").rglob("XX.*")}
    assert archived == set(names) - set(broken)
    # a second run finds the originally requested windows in the archive
    again = [req(s, i * 2, 300) for i, s in enumerate(names) if s not in broken]
    assert sl.prune_requests(again, db, str(tmp_path / "SDS")) == []


def test_missing_report_covers_every_channel():
    db = MagicMock()
    db.check_data_existence.return_value = False
    st = Stream([Trace(np.zeros(5), dict(network="XX", station="AAA", channel="BHZ"))])
    got = sl.get_missing_from_request(db, "ev", [req("AAA", 0, cha=c) for c in ("BHE", "BHN", "BHZ")]
                                      + [req("BBB", 0)], st)
    assert got == {"ev": {"XX.AAA": ["XX.AAA..BHE", "XX.AAA..BHN"], "XX.BBB": "ALL"}}


@pytest.mark.parametrize("length, shift, n_left", [
    (1100, 4.8, 0),     # arrival moved a little since the first download: close enough
    (1100, 15, 1),      # a real piece is missing
    (120, 4.8, 1),      # 4.8 s matters in a short window
])
def test_small_leftovers_are_not_downloaded_again(tmp_path, length, shift, n_left):
    db, sds = sl.DatabaseManager(str(tmp_path / "db.sqlite")), str(tmp_path / "SDS")
    sl.archive_request(req("AAA", 0, length), {"open": FakeServer()}, sds, db)
    left = sl.prune_requests([req("AAA", shift, length)], db, sds)
    assert len(left) == n_left
    # data that isn't there at all is always requested
    assert len(sl.prune_requests([req("BBB", 0, 8)], db, sds)) == 1
