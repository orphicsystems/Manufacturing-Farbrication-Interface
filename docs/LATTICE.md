# Guard lattice

Authority is conjunctive and server-side. The model cannot skip, mint, or self-attest a gate.

```
observe   always open
prepare   bind_job, inspect_program, mark_handoff — no motion
recover   feed_hold, emergency_stop
command   request_rough, request_finish_pass
          ── plane ∧ job ∧ units ∧ extract ∧ envelope
             ∧ magnitude ∧ live ∧ token_binding ∧ forbid
```

`tests/test_atelier.py` is the specification. A gate that can be skipped is a bug.
