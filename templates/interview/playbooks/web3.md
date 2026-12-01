# Web3 / smart-contract interview playbook

**Use when:** Web3, blockchain, DeFi, Solidity, Wagmi, Viem, on-chain features, token flows.
**Skip when:** the role is conventional web work with no chain interaction.

## What this round usually probes

- Wallet UX and transaction lifecycle, including failure and pending states
- Smart-contract safety patterns
- On-chain vs off-chain data boundaries
- Gas, indexing and eventual consistency
- Whether you understand the money flow, not just the UI

## Core question bank

### Wallets and transactions
- "Walk me through a transaction from wallet connect to confirmed state."
- "What states do you show the user while a tx is pending?"
- "How do you handle a rejected signature or a reverted tx?"
- "How do you prevent double submission while a tx is in flight?"
- "What changes when the user switches chains?"

### Contracts
- "Explain reentrancy and the checks-effects-interactions pattern."
- "When would you use a pull-payment pattern?"
- "What is the difference between `transfer`, `send` and `call`?"
- "How do you make a contract upgradeable, and what does that cost in trust?"
- "Explain an oracle and what can go wrong with it."

### Data and indexing
- "How do you read historical on-chain events efficiently?"
- "Why would you index events off-chain?"
- "Your indexer is behind the chain - what does the UI show?"
- "How do you reconcile on-chain state with a database cache?"

### Token flows and product
- "Design a co-ownership flow with multiple signers."
- "How do you model token balances without float rounding errors?"
- "What approvals does a user need, and how do you request them safely?"
- "How do you explain gas fees to a non-technical user?"

## Design / system-design drills

- Design an on-chain voting system with a verifiable tally and a clear failure path.
- Design a marketplace escrow flow: list, buy, settle, dispute.
- Design a multi-chain feature with a shared UI and chain-specific contracts.
- Design an indexer that catches up after downtime without double-counting.

## Coding / DSA drills

- Convert between wei and human units without losing precision.
- Poll for transaction receipt with a timeout and clear cancellation.
- Deduplicate events by (block, log index) in a stream.
- Implement a state machine for tx states: idle → signing → pending → confirmed/failed.

## STAR mapping

- "Transaction failure" → a real revert or rejection you handled well.
- "Wallet UX" → a flow you simplified with a measurable result.
- "Architecture" → an on-chain/off-chain boundary you chose.
- "Sensitive domain" → money handling with explicit failure states.

## Honesty rules

- Never say "we handled security" if you did not review or audit the contract.
- Name which contracts were yours versus a library or another team's.
- Do not present testnet activity as production volume.

## Drills to queue

- Tx | State machine from signature to confirmation
- Safety | Reentrancy and checks-effects-interactions
- Data | Indexer lag and UI behaviour
- Precision | Wei conversion and rounding
- Coding | Deduplicate on-chain events
