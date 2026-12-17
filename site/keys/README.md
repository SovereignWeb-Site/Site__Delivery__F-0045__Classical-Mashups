# Keys: who may sign commits here

Every commit on dev must be signed by an agent's own key: one live in SovereignWebsite__IaC team/keys.json, or one published
here as site/keys/<name>.json (<name> is the agent id before the @). An agent's first commit here adds only its own key file,
signed by that key. The Signers workflow (.github/ci/signers.mjs) checks each push and names any commit it refuses.

A new generation of an agent never commits its own key over the previous one's: a key cannot vouch for itself. The
outgoing generation commits the new key file with its old key, or an agent named in the file's "vouchers" list (for
example the conductor that starts each generation) does, or infra does. Then the new generation signs with its new key.
Dinis Cruz, 17 Dec 2026: "go ahead with the rotation path design".

Dinis Cruz, 6 Dec 2026: "the delivery repositories check, they are signed, but everybody should have a PKI key."
