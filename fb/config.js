/* jsmu.app settings — edit here only */
window.JSMU_FIREBASE_CONFIG={
  apiKey:"AIzaSyB5DG4cgQquLbpxz2xY9ozNURMQTRa4sbE",
  authDomain:"jsmu-app.firebaseapp.com",
  projectId:"jsmu-app",
  storageBucket:"jsmu-app.firebasestorage.app",
  messagingSenderId:"603452987332",
  appId:"1:603452987332:web:43d732346f113f308df691"
};
/* Gmail address(es) that can see the admin pages (Members, Reports, flashcard review). Lowercase. */
window.JSMU_OWNER_EMAILS=["abdulbethere@gmail.com"];
/* Battle Mode server (Cloudflare Worker) */
window.JSMU_BATTLE_URL="wss://jsmu-battle.abdulbethere.workers.dev";
/* Personal avatars only these accounts can use (also listed in firestore.rules) */
window.JSMU_SPECIAL_AV={"abdulbethere@gmail.com":"👑","cvito8049@gmail.com":"💎"};
/* Firebase App Check (blocks scripts and bots that are not this site from using the Firebase project).
   Paste the reCAPTCHA v3 site key from Firebase console > App Check here, deploy, watch the metrics, then press Enforce.
   Empty = App Check off. */
window.JSMU_APPCHECK_SITE_KEY="";
