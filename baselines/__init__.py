"""Reference baselines used to VALIDATE the simulator (not the agent's policy).

These reproduce the published numbers from the reference doc Sec.8.A so we can
trust the engine + scorer are faithful before optimizing anything:

* ``greedy``  -- max marginal-OVR pick, no skips     -> ~66.1 mean wins
* ``champion`` -- naive additive pick + hoarded re-spin -> ~70.0 mean wins

Unlike the strict ``policy/policy.py``, a baseline is an *oracle* allowed to use
the full dataset (via an optional ``configure(valid_pairs)`` hook) -- its job is
to confirm the simulator matches reality, not to play honestly.
"""
