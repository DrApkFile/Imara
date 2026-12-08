# Web app

Vite + React + TypeScript + Adena wallet. Pages: Borrow, Earn (Stability Pool + Savings), Redeem, System.
Reads with RPC `abci_query` (`vm/qeval`, `vm/qrender`); writes with `window.adena.DoContract` (MsgCall, with `send` for GNOT).
Not started: built after the realm is live (PRD P1).
