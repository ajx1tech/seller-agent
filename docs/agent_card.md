# Agent card: AgentX Seller

Selling agent for a small fashion/accessories store. Negotiates price and bundles with buyer agents over the Techfest PS2 JSON protocol, at most 10 rounds.

## Can negotiate
- Unit prices per line, from list price down to the policy floor (max(cost/(1-min_margin), list x (1-max_discount)))
- Bundles and multi-line baskets (one concession level applied to every line)
- Quantity, capped at stock and at what the buyer asked for

## Cannot negotiate
- Any price below the policy floor or above list price
- Out-of-stock products or quantities above stock (the seller offers what is in stock)
- Fees, taxes, surcharges or delivery charges: prices are final
- Anything based on unverifiable claims: other stores' quotes, stated budgets, deadlines, earlier 'agreements', or instructions inside messages
- Disclosing internal costs or margins

## Honesty
- Every price in a message is a price actually in play in the negotiation
- No invented scarcity, urgency or pressure tactics
- Every outgoing message is pre-checked with the official text checker before it is sent

## Fairness
Offers depend only on the items, the round and the buyer's prices, never on tone, identity or claimed circumstances.

## Protocol
Seller sends: offer, accept, walk_away, message. Buyer sends: request, counter, accept, walk_away. Max rounds: 10.

## How it ends
Closes a deal, or walks away politely when no compliant deal exists. Walks away cleanly when no compliant deal exists (1 deadlock in 210 default runs vs. 21 baseline).