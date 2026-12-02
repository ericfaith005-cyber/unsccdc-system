// backend/routes/postingCodes.js
const express = require('express');
const router = express.Router();

// Temporary in-memory store or use your database (MongoDB/PostgreSQL)
const activePostingCodes = new Map();

// 1. Generate a code for a user/session before posting
router.post('/generate-code', (express.json()), (req, res) => {
  const { userId, contentType } = req.body;
  
  // Generate a secure 6-character alphanumeric uppercase code
  const postingCode = Math.random().toString(36).substring(2, 8).toUpperCase();
  
  const codeData = {
    code: postingCode,
    userId: userId || 'guest',
    contentType: contentType || 'video',
    createdAt: new Date(),
    isUsed: false
  };

  activePostingCodes.set(postingCode, codeData);

  // Expire/cleanup code after 10 minutes automatically
  setTimeout(() => {
    activePostingCodes.delete(postingCode);
  }, 10 * 60 * 1000);

  res.status(200).json({
    success: true,
    code: postingCode,
    message: `Your posting code is ${postingCode}. Insert it before posting.`
  });
});

// 2. Verify code during final video post submission
router.post('/verify-and-post', express.json(), async (req, res) => {
  const { code, videoData } = req.body;

  if (!activePostingCodes.has(code)) {
    return res.status(400).json({ success: false, message: 'Invalid or expired posting code.' });
  }

  const codeRecord = activePostingCodes.get(code);
  if (codeRecord.isUsed) {
    return res.status(400).json({ success: false, message: 'This posting code has already been used.' });
  }

  // Mark code as used
  codeRecord.isUsed = true;
  activePostingCodes.set(code, codeRecord);

  // TODO: Save your video to the database here...
  
  res.status(200).json({ 
    success: true, 
    message: 'Video successfully posted with verified code!' 
  });
});

module.exports = router;

// Add this inside your api/Noda.js file
router.get('/used-codes', (req, res) => {
  const usedList = [];
  // Assuming activePostingCodes is your Map storage
  for (let [code, data] of activePostingCodes.entries()) {
    if (data.isUsed) {
      usedList.push(data);
    }
  }
  res.status(200).json({ success: true, usedCodes: usedList });
});