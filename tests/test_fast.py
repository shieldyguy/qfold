"""What makes a build quick must not change what it finds: the worker pool,
the kept answers, distances asked only as exactly as they matter, the C
rasteriser, and the quick build."""

import json

import numpy as np
import pytest

from examples.pedal_box.__main__ import build
from qfold import kernel, project, render as qrender
from qfold.assembly import box


def _job(gap, enough=None):
    """Two 10 mm cubes `gap` apart along x, and a third far off."""
    bodies = [{"name": n, "plates": [], "sectors": [], "prims": [box(o, 10, 10, 10)]}
              for n, o in (("a", (0, 0, 0)), ("b", (10 + gap, 0, 0)), ("c", (200, 3, 0)))]
    pair = {"a": ["a"], "b": ["b", "c"], "distance": True}
    if enough is not None:
        pair["enough"] = enough
    return {"bodies": bodies, "instances": [], "outputs": {"pairs": [pair]}}


def _strip(res):
    """A result without what may differ between equal answers (which of two
    equally close points is named)."""
    res = json.loads(json.dumps(res))
    for p in res["pairs"]:
        p.pop("closest", None)
    return res


def test_a_distance_inside_the_margin_is_exact(tmp_path):
    p = kernel.run(_job(1.5, enough=5.0), tmp_path)["pairs"][0]
    assert p["min_distance"] == pytest.approx(1.5) and "at_least" not in p
    assert p["interference_volume"] == 0


def test_a_distance_past_the_margin_is_a_lower_bound(tmp_path):
    exact = kernel.run(_job(30.0), tmp_path, "exact")["pairs"][0]
    bound = kernel.run(_job(30.0, enough=5.0), tmp_path, "bound")["pairs"][0]
    assert exact["min_distance"] == pytest.approx(30.0) and "at_least" not in exact
    assert bound["at_least"] is True
    assert 5.0 <= bound["min_distance"] <= exact["min_distance"] + 1e-9


def test_overlap_is_found_whatever_is_asked_of_the_distance(tmp_path):
    for enough in (None, 5.0):
        p = kernel.run(_job(-2.0, enough=enough), tmp_path)["pairs"][0]
        assert p["interference_volume"] == pytest.approx(200.0)
        assert p["min_distance"] == pytest.approx(0.0, abs=1e-9)


def test_one_worker_and_many_answer_alike(tmp_path, monkeypatch):
    proj = build()
    monkeypatch.setenv("QFOLD_CACHE", "off")
    job = proj.design.job()
    pairs = proj._pairs(job)
    job["outputs"] = {"pairs": proj._pair_jobs(pairs),
                      "measure": [{"name": "all", "geom": [n for n, *_ in proj._real()]}]}
    many = kernel.run(dict(job), tmp_path, "many")
    monkeypatch.setenv("QFOLD_JOBS", "1")
    one = kernel.run(dict(job), tmp_path, "one")
    assert _strip(many) == _strip(one)


def test_kept_answers_are_the_answers(tmp_path, monkeypatch):
    proj = build()
    job = proj.design.job()
    job["outputs"] = {"pairs": proj._pair_jobs(proj._pairs(job)),
                      "measure": [{"name": "all", "geom": [n for n, *_ in proj._real()]}]}
    monkeypatch.setenv("QFOLD_CACHE", "off")
    plain = kernel.run(dict(job), tmp_path, "plain")
    monkeypatch.setenv("QFOLD_CACHE", str(tmp_path / "cache"))
    cold = kernel.run(dict(job), tmp_path, "cold")
    assert (tmp_path / "cache" / "answers.txt").stat().st_size > 0
    warm = kernel.run(dict(job), tmp_path, "warm")
    assert _strip(plain) == _strip(cold) == _strip(warm)


def test_a_moved_part_is_asked_again(tmp_path, monkeypatch):
    """The cache names an answer by the shapes and where they stand: the same
    two cubes, one moved, are a different question."""
    monkeypatch.setenv("QFOLD_CACHE", str(tmp_path / "cache"))
    near = kernel.run(_job(1.0, enough=5.0), tmp_path)["pairs"][0]
    far = kernel.run(_job(3.0, enough=5.0), tmp_path)["pairs"][0]
    again = kernel.run(_job(1.0, enough=5.0), tmp_path)["pairs"][0]
    assert near["min_distance"] == pytest.approx(1.0)
    assert far["min_distance"] == pytest.approx(3.0)
    assert again["min_distance"] == near["min_distance"]


def test_a_failing_task_fails_the_job(tmp_path):
    job = _job(1.0)
    job["outputs"] = {"flat_outline": [{"body": "a", "z": 99.0}], "pairs": job["outputs"]["pairs"]}
    with pytest.raises(RuntimeError, match="flat outline"):
        kernel.run(job, tmp_path)


def test_quick_build_checks_everything_and_leaves_the_rest(tmp_path):
    proj = build()
    rep = proj.build(tmp_path, quiet=True, quick=True)
    assert rep.ok, [c for c in rep.checks if c.status == "fail"]
    names = {c.name for c in rep.checks}
    assert {"no part overlaps another", "tray: flat pattern matches fold",
            "tray.step reads back", "tray_flat.dxf reads back"} <= names
    assert "assembly.step reads back" not in names
    for f in ("tray.step", "lid.step", "tray_flat.dxf", "report.json"):
        assert (tmp_path / f).stat().st_size > 0, f
    for f in ("assembly.step", "render_iso.png", "pedal_box_drawing.pdf"):
        assert not (tmp_path / f).exists(), f
    assert json.loads((tmp_path / "report.json").read_text())["quick"] is True


def test_exact_always_asks_for_no_margin(monkeypatch):
    proj = build()
    job = proj.design.job()
    pairs = proj._pairs(job)
    assert any("enough" in q for q in proj._pair_jobs(pairs))
    monkeypatch.setattr(project, "EXACT_ALWAYS", True)
    assert not any("enough" in q for q in proj._pair_jobs(pairs))


def test_the_c_rasteriser_draws_what_the_python_one_does(monkeypatch):
    if qrender._raster() is None:
        pytest.skip("kernel/build/libqraster.so is not built")
    rng = np.random.default_rng(7)
    tris = rng.uniform(-20, 20, (300, 3, 3))
    meshes = [(tris[:150], (200, 80, 60)), (tris[150:], (60, 120, 200))]
    fast = qrender.render(meshes, size=(240, 180))
    monkeypatch.setattr(qrender, "_lib", None)
    slow = qrender.render(meshes, size=(240, 180))
    assert np.array_equal(np.asarray(fast), np.asarray(slow))
