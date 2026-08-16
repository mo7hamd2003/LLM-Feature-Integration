# PR Risk Review

## Uses these two commands to test the validations of the endpoint and error handling

- Valid
curl -X POST http://localhost:8000/pr-risk \
  -H "Content-Type: application/json" \
  -d '{
    "input": "diff --git a/src/middleware/verify-token.js b/src/middleware/verify-token.js\n@@ -12,7 +12,7 @@\n-  if (decoded.exp >= Date.now()) {\n+  if (decoded.exp > Date.now()) {"
  }'

- Broken 
curl -X POST http://localhost:8000/pr-risk \
  -H "Content-Type: application/json" \
  -d '{"input": "   "}'

- I have run three consecutive tests on the model, to see if the system prompt will hold up under different conditions. The tests included valid and broken inputs, and the model performed consistently.

- No superises included in the model output, the model returned consistent result, but this was just a first run, second or third run might produce different results. 