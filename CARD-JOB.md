{
  "blast_radius": "Low" | "Medium" | "High",
  "resons":[
    "touches auth middleware (src/middleware/verify-token.js)",
    "changes retry logic for payment webhook, no new test coverage",
    "modifies a function called from 6 other places",
  ],
  "suggested_reviewers": ["payment_team"],
  "confidence": "Low" | "Medium" | "High"
}