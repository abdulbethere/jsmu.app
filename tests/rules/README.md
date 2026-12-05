Firestore rules test. Needs Java and Node.

    cd tests/rules && npm i firebase-tools@13 @firebase/rules-unit-testing firebase
    npx firebase emulators:exec --only firestore --project demo-jsmu "node rules_test.mjs"
