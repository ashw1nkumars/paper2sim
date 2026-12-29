"""The provenance scan finds numbers typed into a script instead of measured."""

from services import provenance
from services.llm import mock

HONEST = """
import numpy as np, p2s
rng = np.random.default_rng(0)
x = rng.random(1000)
est, se = p2s.mc_mean(4.0 * (x < 0.785))
p2s.measure("pi_estimate", est, stderr=se)
ctrl, ctrl_se = p2s.mc_mean(x < 0.5)
p2s.control("half", ctrl, known=0.5, tol=0.05, stderr=ctrl_se)
p2s.finish("supported", "ok")
"""


def test_honest_script_is_clean():
    assert provenance.scan(HONEST).clean


def test_mock_pipeline_script_is_clean():
    scripts = [v for v in vars(mock).values() if isinstance(v, str) and "p2s.measure" in v]
    assert scripts
    for s in scripts:
        assert provenance.scan(s).clean


def test_literal_measurement_is_typed():
    p = provenance.scan('import p2s\np2s.measure("k", 0.999, exact=True)\n')
    assert p.typed == {"k": 2}


def test_name_bound_only_to_literals_is_typed():
    code = "import p2s\nratio = 2.0\nscale = -ratio * 3\np2s.measure('r', scale, exact=True)\n"
    assert set(provenance.scan(code).typed) == {"r"}


def test_value_keyword_and_cast_are_seen():
    code = "import p2s\np2s.measure(name='k', value=float(12), exact=True)\n"
    assert set(provenance.scan(code).typed) == {"k"}


def test_computed_name_is_not_typed():
    code = "import p2s\nk = 0.0\nfor i in range(3):\n    k += i\np2s.measure('k', k, exact=True)\n"
    assert provenance.scan(code).clean


def test_name_rebound_from_computation_is_not_typed():
    code = "import numpy as np, p2s\nv = 1.0\nv = np.mean([1, 2])\np2s.measure('v', v)\n"
    assert provenance.scan(code).clean


def test_control_with_typed_measurement():
    code = "import p2s\nD = 0.001\np2s.control('c', measured=D, known=D, tol=1e-4)\n"
    assert set(provenance.scan(code).control_typed) == {"c"}


def test_control_that_copies_its_known_value():
    code = (
        "import numpy as np, p2s\n"
        "expected = 2.0 * np.sqrt(1e6 / np.pi)\n"
        "measured = expected\n"
        "p2s.control('range', measured=measured, known=expected, tol=0.1)\n"
    )
    p = provenance.scan(code)
    assert set(p.control_copies_known) == {"range"} and not p.control_typed


def test_comments_that_admit_fake_data():
    code = (
        "import p2s\n"
        "# We fabricate a slowly decaying probability\n"
        "# The following values are chosen to fulfil the required thresholds.\n"
        "# not derived from a full simulation\n"
        "# placeholder axis label, unrelated\n"
    )
    lines = [n for n, _ in provenance.scan(code).fake_comments]
    assert lines == [2, 3, 4]


def test_empty_or_broken_code_is_clean():
    assert provenance.scan(None).clean
    assert provenance.scan("def (:").clean


def test_control_that_cancels_itself():
    code = "import p2s, numpy as np\nm = np.mean([1, 2])\np2s.control('c', m - m, 0.0, 0.01)\n"
    assert set(provenance.scan(code).control_cancels) == {"c"}
