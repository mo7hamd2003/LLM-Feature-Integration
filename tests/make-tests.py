import json
from pathlib import Path

diffs = {
    "test1_boring.json": """diff --git a/src/utils/format.js b/src/utils/format.js
index 8a3f21c..1e9b4a2 100644
--- a/src/utils/format.js
+++ b/src/utils/format.js
@@ -1,10 +1,10 @@
-function formatCurrency(amount) {
-    return '$' + amount.toFixed(2);
+function formatCurrency(amount) {
+  return '$' + amount.toFixed(2);
 }
 
-function formatDate(date) {
-    return date.toISOString().split('T')[0];
+function formatDate(date) {
+  return date.toISOString().split('T')[0];
 }
 
-module.exports = { formatCurrency, formatDate };
+module.exports = { formatCurrency, formatDate };""",

    "test2_highrisk.json": """diff --git a/src/middleware/verify-token.js b/src/middleware/verify-token.js
index 3f2a1c4..9b8e2d1 100644
--- a/src/middleware/verify-token.js
+++ b/src/middleware/verify-token.js
@@ -9,10 +9,10 @@ const jwt = require('jsonwebtoken');
 const SECRET = process.env.JWT_SECRET;
 
 function verifyToken(req, res, next) {
-  const token = req.headers['authorization'];
+  const token = req.headers['authorization']?.split(' ')[1];
   if (!token) return res.status(401).json({ error: 'No token provided' });
 
   const decoded = jwt.verify(token, SECRET);
-  if (decoded.exp >= Date.now()) {
+  if (decoded.exp > Date.now()) {
     return next();
   }
   return res.status(401).json({ error: 'Token expired' });""",

    "test3_lockfile.json": """diff --git a/package-lock.json b/package-lock.json
index 5c8e9a1..7d2f3b6 100644
--- a/package-lock.json
+++ b/package-lock.json
@@ -4,7 +4,7 @@
   "requires": true,
   "packages": {
     "": {
-      "version": "1.2.3",
+      "version": "1.2.4",
""" + "\n".join(f'-      "dep{i}": "1.0.{i}",\n+      "dep{i}": "1.0.{i+1}",' for i in range(500)),
}

out_dir = Path("test_payloads")
out_dir.mkdir(exist_ok=True)

for filename, diff in diffs.items():
    path = out_dir / filename
    with open(path, "w") as f:
        json.dump({"input": diff}, f)
    print(f"wrote {path}")