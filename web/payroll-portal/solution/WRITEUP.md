# Payroll Portal: Writeup (Web, Easy)

**Flag:** `flag{h1dd3n_f13lds_ar3_n0t_0wn3rsh1p}`
**Bug class:** Broken access control / IDOR via a weak ownership check
**Skills:** reading an HTML form, tampering with a request (browser devtools, Burp, or curl)

## The vulnerability

`/payslip` decides whose payslip to return from the **client-supplied** hidden
form field `account_id`. It checks only that the requester is logged in, never
that the account belongs to them:

```python
@app.route("/payslip", methods=["POST"])
def payslip():
    if not current():                       # are you logged in?  (yes)
        return redirect(url_for("login"))
    account_id = request.form.get("account_id", "")   # <-- trusts the client
    record = ACCOUNTS.get(account_id)
    ...
```

The player's identity in the session is ignored for the lookup, so any
logged-in user can read anyone's payslip.

## Solution path

1. **Log in** with the demo account from the login page: `emp2041 / Payroll#2026`.
2. **Open your payslip.** The form on `/portal` contains:
   ```html
   <input type="hidden" name="account_id" value="EMP-2041">
   ```
   That hidden field is the whole game.
3. **Find a better target.** The **Staff Directory** (`/directory`) lists every
   account id, including `Grace Mwangi — Chief Executive Officer — EXEC-0001`.
4. **Tamper and resend.** Change `account_id` to `EXEC-0001` and POST to
   `/payslip`. Any of these work:
   - Browser devtools: edit the hidden input's value, then submit.
   - Burp/ZAP: intercept and change the field.
   - curl:
     ```bash
     # log in, keep the cookie
     curl -c jar -d 'username=emp2041&password=Payroll#2026' http://HOST:PORT/login
     # read the CEO's payslip
     curl -b jar -d 'account_id=EXEC-0001' http://HOST:PORT/payslip
     ```
5. The CEO's payslip note contains the flag.

Reference solver: `python3 solve.py http://HOST:PORT`
