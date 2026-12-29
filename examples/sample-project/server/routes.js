// Express routes — demonstrates JS route detection (restricted to router objects).
const express = require("express");

const router = express.Router();

router.get("/ping", (req, res) => res.json({ pong: true }));
router.post("/echo", (req, res) => res.json(req.body));
router.delete("/items/:id", (req, res) => res.sendStatus(204));

module.exports = router;
