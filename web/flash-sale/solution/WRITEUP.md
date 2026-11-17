# Northwind Rewards: Writeup (Web, Hard)

**Flag:** `flag{r4c3_c0nd1t10ns_sp3nd_1t_tw1c3}`
**Bug class:** Race condition / TOCTOU (time-of-check to time-of-use)
**Skills:** recognising a check-then-act flaw in a normal flow, scripting concurrent requests

## Recon

The site is an ordinary points store. A member starts with 2,000 points and can
redeem rewards: airtime (500), data (1,500), a gift card (5,000), and a
"Platinum Mystery Reward" (10,000). There's a normal **promo code** field. The
welcome promo `WELCOME2026` adds 1,000 points, once. Nothing is signposted as a
challenge - the vulnerability has to be found in the flow.

- Max legitimate balance = 2,000 + 1,000 = **3,000**, so the 10,000-point
  Platinum reward is unreachable by playing fairly. That gap is the hint that
  something in the points flow must be abused.

## The vulnerability

`/promo` checks whether the member already redeemed the code, then credits the
points in a **separate later step**, with no lock across the two:

```python
if m["promo_used"]:                 # time-of-CHECK
    return "already redeemed", 409
time.sleep(0.05)                    # DB round-trip window, unlocked
m["points"] += PROMO_VALUE          # time-of-USE
m["promo_used"] = True
```

Sequentially this is safe (second apply is rejected). But concurrent requests
all read `promo_used == False` before any writes `True`, so **each** one adds
1,000 points - the promo is double-spent.

## Exploitation

1. Load the store to get a member cookie (`GET /reset` for a clean 2,000).
2. Fire many `POST /promo` (`code=WELCOME2026`) **at the same instant** - threads,
   async, or Burp Turbo Intruder. A barrier that releases all requests together
   maximises overlap.
3. ~8+ overlapping applies push the balance past 10,000.
4. `POST /checkout` with `item=platinum`. Checkout issues the reward's redemption
   code, which is the flag, on the order-confirmation page.

Reference solver (30 threads behind a barrier): `python3 solve.py http://HOST:PORT`

Verified behaviour: six sequential applies leave you at 3,000 and checkout says
"You need 10000 points… you have 3000"; the concurrent run returns the flag.
