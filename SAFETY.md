# SAFETY.md

Small mills still cut flesh and throw stock. Stone dust is silica. This server exists because a language model is not an operator.

## Default

Observe and prepare only. Command is off until you set `ATELIER_MCP_ALLOW_COMMAND=1` after reading this file.

Live hardware additionally requires `ATELIER_MCP_LIVE=1` **and** `live_ack=true` on the same call.

## Lattice

A pass is the product of independent gates. One green light is never enough.

plane ∧ backend ∧ link ∧ mode ∧ job ∧ units ∧ extract ∧ envelope ∧ magnitude ∧ live ∧ token_binding ∧ forbid

- **job** — stock box, bit, and material must be bound first
- **extract** — soapstone and limestone fail closed unless `extract_on=true`
- **envelope** — target must sit inside the declared stock
- **magnitude** — rough ≤ 2 mm stepdown, finish ≤ 0.4 mm (configurable)
- **token_binding** — server-minted, payload-digest sealed, single use, 120 s
- **forbid** — no `send_gcode`, no `request_jog`, no `follow_mesh`

Changing job, target, stepdown, units, or mesh digest after preview invalidates the token.

## Hand-off

A finish pass ends in `handoff`. That means the spindle is considered stopped and a human takes the work. This software does not ship a sculpture.

## Materials in v0.1

foam, plaster, wood, soapstone, limestone.

Granite, marble blocks, 7-axis cells, and unattended night jobs are out of scope.

## Liability

Apache-2.0. No warranty. If you attach a spindle, you own the outcome.
