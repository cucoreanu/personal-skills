# Money Manager and MAIB details

## Parser output

`scripts/parse_maib.py` checks each PDF against its own summary: posted outflows equal `Total ieșiri`, posted inflows equal `Total intrări`, opening plus posted net equals `Sold final`, and pending outflows equal `Total în procesare`. Pending lines are not part of `Total ieșiri`. `Sold Disponibil` is the closing balance after pending charges.

`kind` is one of `merchant`, `a2a`, `p2p`, `mia`, `cash`, `fee`, `income`, `transfer` (an IBAN payment), `pending`.

`internal` is set only for an A2A between the statements given in this invocation. An A2A that names an account number outside that set stays external even when the amount matches another line. An A2A with no named account is internal only when the opposite amount exists on another statement within two days. An unpaired A2A, such as a rent payment that does not name the destination, stays external so it can match an existing app row.

## Reading and writing the app

Login through the page. Do not guess a login request body.

`GET /moneyBook/getInitData` returns a JavaScript object. From it, take:

- `payType` / `assetNames`: the Card account id (`ptid` / `assetId`) and its display name
- `category_1`: expense categories (`mcid`, `mcname`)
- `category_0`: income categories
- `multiBooks[].baseDate`: the day of the month on which the app's month starts

`GET /moneyBook/getDataByPeriod?startDate=YYYY-MM-DD&endDate=YYYY-MM-DD&mbid=1&assetId=` returns XML. Each `row` has `id`, `mbDate`, `inOutCode` (`1` expense, `0` income), `inOutType` (`Exp.` or `Income`), `payType`, `mcid`, `mbCategory`, `mbContent`, `mbDetailContent`, `mbCash`.

Create with `POST /moneyBook/create` and a form body. Build it with `encodeURIComponent` for every key and value. `URLSearchParams` encodes a space as `+`, and this server stores that plus sign in the name.

Fields:

| Field | Value |
|---|---|
| `mbDate` | `YYYY-MM-DD` |
| `mbCash` | exact statement amount, two decimals |
| `inOutCode` | `1` expense, `0` income |
| `inOutType` | `Exp.` or `Income` |
| `assetId` | Card id from init data |
| `payType` | `Card` |
| `mcid` | category id from init data |
| `mbCategory` | category name |
| `mcscid`, `subCategory` | empty |
| `mbContent` | short name, the way the user names a place |
| `mbDetailContent` | the card label; pending rows also end with ` · în procesare` |

A successful create returns `{success:true}`.

`POST /moneyBook/delete` takes `ids` set to `:` plus the id (`:UUID`). Use it only to undo a row created in the current run.
