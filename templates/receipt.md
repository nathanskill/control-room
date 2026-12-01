<!-- Save as receipts/<id>.md. One screen. A form, not a story. -->
# Receipt <id>: <short title>

- **Order:** `orders/<id>.md`, from <session>
- **By:** <session>, <YYYY-MM-DD HH:MM>
- **Result:** <done / partly done / blocked>

## Asked
<One line.>

## Done
| What | Identifier | Level | How I know |
|---|---|---|---|
| <fix in checkout total> | <commit abc1234> | tested | <`make test` exit 0, 212 passed> |
| <release> | <deploy id d-0412> | deployed | <live `/version` shows abc1234> |
| <checkout works> | <test order T-88> | observed | <placed from a clean browser, appears in ledger> |

Levels: **changed** (edited) · **tested** (suite exited 0) · **deployed** (live version
matches) · **observed** (the real path, driven from outside).

## Not done
- <item, and why>

## Not verified
- <e.g. mobile layout; mail actually arriving; behaviour under load>
<Required. Write "nothing" only if that is true.>

## Needs the owner
- <"nothing", or one line per item with what happens if they do nothing>

## Rollback
<How to undo, with the identifier to go back to.>
