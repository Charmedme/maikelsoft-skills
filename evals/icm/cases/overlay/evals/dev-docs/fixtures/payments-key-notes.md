# payments API key rotation - notes

(copied from the #payments channel, cleaned up a bit)

- The key lives at PayFlow, our payment provider. Dashboard: https://dashboard.payflow.example/developers/keys
- You need the payments policy in Vault to write the secret. I can't remember the name of the policy, it's somewhere in the vault-config repo.
- Create the new key in the dashboard ("Create secret key"). Copy it right away, PayFlow shows it only once.
- Store it: `vault kv put secret/payments/payflow api_key=<new-key>`
- Restart: `kubectl rollout restart deployment/payments-api -n payments`
- Check: `kubectl rollout status deployment/payments-api -n payments`, then `curl -s https://payments.internal.example/healthz/psp` must print `{"psp":"ok"}`
- Then revoke the old key: `payflowctl keys revoke <old-key-id>`
- careful!! the revoke drops all webhook events that PayFlow still has queued for the old key. They are gone for good (we lost a day of refund confirmations in March). Run `payflowctl webhooks pending --key <old-key-id>` first and wait until it says 0.
- If the new key does not work: put the old key back in Vault (it stays valid until you revoke it) and restart again.
