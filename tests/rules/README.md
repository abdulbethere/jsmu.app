Firestore rules test. Needs Java and Node.

    cd tests/rules && npm i firebase-tools@13 @firebase/rules-unit-testing firebase
    npx firebase emulators:exec --only firestore --project demo-jsmu "node rules_test.mjs"

The file can also check another copy of the rules: `RULES=/path/to/firestore.rules node rules_test.mjs` (inside emulators:exec).

Other security tests:
- `python3 fb/make_deploy.py && python3 tests/test_security.py` (hostile data in reports, flashcard suggestions, profiles and members; admin buttons; leaderboard hiding; pdf.js; runs with the CSP from fb/_headers enforced)
- `cd battle && npx wrangler dev --port 8799` with `.dev.vars` from `.dev.vars.example`, then `node test/t4_security.mjs` (room password lockout, special avatars, bad tokens)
