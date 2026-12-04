# Business rules

CRM Rive models the French *micro-entreprise* regime for a **mixed activity**: sale of goods (second-hand resale) and, optionally, services (*BNC*). Every rate and threshold below is a default stored in the `settings` table and editable in the app; the code reads them from the database. Defaults are the 2026 values and should be checked against the official URSSAF figures.

## 1. Net result of a sale

```
revenue        = sale_price + shipping_charged
levies         = revenue × (social rate + training rate [+ income-tax rate])
cost_price     = purchase_price + Σ expenses of the piece
net            = revenue − levies − cost_price − platform_fees − shipping_cost
net margin %   = net / revenue
return %       = net / cost_price
```

- Contributions are levied on **revenue, not on margin**: shipping charged to the buyer is part of revenue; shipping paid to the carrier and platform fees are costs.
- Each levy (social, training, income tax) is **rounded to the nearest cent**, then summed.
- **Income-tax withholding** (*versement libératoire*) is optional and **off by default**; the net is then shown "before income tax".
- **ACRE** (start-up relief): reduced social rates apply when the sale date is on or before `acre_end_date`. For businesses created after 1 July 2026, ACRE reduces contributions by 25 % (the reduced rate is 75 % of the normal rate).
- The rates applied are **frozen on the sale**, using the rates in force on the **sale date**. Changing the settings later never recalculates past sales. The cost price, however, is always read from the piece: an expense added after the sale lowers its net.

### Default rates (sale of goods)

| Levy | Normal | With ACRE |
| --- | --- | --- |
| Social contributions | 12.3 % | 9.3 % |
| Training levy | 0.1 % | 0.1 % |
| Income-tax withholding (optional) | 1 % | 1 % |

### Reference cases

Purchase €1,400, expenses €200, sale €2,400, no shipping or fees, withholding enabled:

| Case | Levy rate | Levies | Net |
| --- | --- | --- | --- |
| Without ACRE | 13.4 % | €321.60 | €478.40 |
| With ACRE | 10.4 % | €249.60 | €550.40 |

These cases are part of the test suite (`test_margin.py`, `test_sales.py`, `test_simulate.py`).

## 2. Stock

- **One piece = one unit sold in one go.** There is no quantity field.
- **Lots**: pieces bought together for one total price. The price is split in equal shares by default (remaining cents go to the first pieces) and can be adjusted by hand; the sum must equal the lot price to the cent.
- **Statuses**: bought → in preparation → at a craftsman → on sale → reserved → sold. "Sold" can only be set by recording a sale. `listed_at` is set automatically the first time a piece goes on sale.
- **Cancellation** of a piece keeps its row and register number with a note; a cancelled piece is frozen.

## 3. Sales

- A sale cannot be dated before the purchase of the piece, nor in the future.
- Channels are stored lower-case and trimmed, so per-channel totals add up ("Leboncoin" = "leboncoin").
- A sale is never edited: it is cancelled (kept, removed from revenue, piece back on sale) and entered again.
- **General expenses** (not attached to a piece) are excluded from the net of each sale but deducted from the net of the month and the year. A month with expenses and no sale appears with a negative net.

## 4. Pre-purchase simulator

- Input: either a purchase price and estimated expenses, or an existing piece.
- Output: detailed net, **maximum purchase price** that leaves exactly the target net (`min_net_target`, €300 by default; empty if the target is out of reach even with a free purchase), **break-even price** (smallest sale price whose net is ≥ 0) and market statistics for the model.
- **Market statistics**: a model is brand + model, ignoring case and spaces. Median (mean of the two middle values for an even count, rounded to the cent), min, max, number of records and of confirmed sales.

## 5. Thresholds

| Threshold | Default | Compared with |
| --- | --- | --- |
| VAT franchise, goods | €85,000 (upper €93,500) | Total revenue (goods + services) |
| VAT franchise, services | €37,500 (upper €41,250) | Service revenue |
| Micro ceiling, goods | €203,100 | Total revenue |
| Micro ceiling, services | €83,600 | Service revenue |

- Revenue = `sale_price + shipping_charged` of non-cancelled sales of the calendar year, plus service revenue.
- **Creation year**: micro ceilings (not VAT thresholds) are pro-rated: ceiling × remaining days (start day included) / days in the year, rounded down to the cent. Activity started on 1 October 2026 → 92/365 → €51,192.32 (goods) and €21,071.78 (services).
- A gauge raises an alert at the highest level reached among 70 %, 90 % and 100 %. Crossing the upper VAT threshold is reported separately (VAT due immediately).

## 6. DAC7

Online platforms report sellers to the tax authorities above 30 sales or €2,000 a year. The app tracks each channel over the calendar year and alerts as soon as either value is **reached**.

## 7. Stock alerts

For pieces on sale, counted in days since `listed_at`:

| Days | Suggestion |
| --- | --- |
| 45 | Lower the current listed price by 10 % |
| 75 | Lower it by another 10 % |
| 90 | Sell at the break-even price (net = 0 at today's rates, no fees or shipping) |

No price suggestion is made for a piece without a listed price.

## 8. URSSAF declaration reminder

- Monthly (default) or quarterly declarations; a period is declared before the end of the following month.
- The first declaration after creation covers the start month and the three following months (monthly) or the start quarter and the next one (quarterly).
- The reminder appears once the period is over and turns to "watch" seven days before the due date.
- Estimated contributions: frozen levies of the sales of the period, plus service revenue at the BNC rate (ACRE or normal by date). Default BNC rates: 25.6 %, 19.2 % with ACRE.

## 9. Stock projection

For unsold pieces, the dashboard shows revenue and estimated net at the listed price and at the target price, at today's rates, without fees or shipping. Each total only includes pieces that have that price; the others are counted separately.

## 10. Second-hand goods register

- One line per piece in order of entry, with a sequential number assigned at entry and never renumbered; a line in a lot refers to its lot.
- Recorded information: purchase date and price, payment method, place of purchase, seller name and phone when known, and screenshots of the conversation as supporting documents. All seller fields are optional.
- Description = title, brand and model (when not already in the title), condition.
- A cancelled line stays, greyed out, with "Cancelled on … : reason".
- A line is flagged **incomplete** when it has neither a seller name nor a place of purchase.
- PDF export: A4 landscape, header with the business name and SIRET from the settings; date filter on the purchase date.

The exact legal content of the register should be confirmed with an accountant or the local authorities.

## 11. Stock import

- Semicolon-separated CSV, one line per piece ([template](../import/modele_stock.csv)); French labels accepted for category, condition and status, ignoring accents and case.
- `date_achat` is required. A sold piece is imported "on sale", then its sale is recorded in the app.
- A lot = at least two lines sharing the same `lot` value, with either `prix_lot` (equal split) or the `prix_achat` of every piece.
- Dry run by default; applying writes through the regular services. Re-running never creates duplicates (a piece is matched by title, date and price, counting identical copies; a lot by name and date).
