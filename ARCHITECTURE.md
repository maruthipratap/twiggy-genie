# Twiggy Genie architecture

## One commerce implementation

FastAPI serves a small same-origin browser page and JSON endpoints. The page authenticates and edits the profile over REST. Sending a message opens a POST /api/chat event stream. The server loads only that user's conversation. Genie connects to /mcp as a Streamable HTTP client with the user's bearer token. External assistants connect directly to the same endpoint. The eight FastMCP tools and REST handlers delegate to app/core.py. The agent has no database session for commerce.

User, ApiToken, Conversation, Cart, Confirmation and Order carry account ownership. Passwords use salted scrypt. The database stores a SHA-256 digest of each random token. Middleware authenticates the transport, and tool handlers resolve the account again. The tool caller cannot supply a user ID. The browser keeps the token in memory. Signing out clears the page but does not revoke a copied token. Add expiration, revocation, global quotas and abuse controls before wider release.

## Decisions and data

- The official JSON snapshot supplies IDs, open flags, food tags, coordinates and prices. Hours are display text. A fresh deployment seeds once and verifies the exact ID sets. No automatic reseeding of a nonempty catalogue.
- Estimated minutes equal the longest preparation time plus rounded travel time at 20 km/h and five minutes for handoff. Coordinates take precedence over the city centroid. Address text is not geocoded. Unknown locations fall back to 15 minutes of travel.
- Search and default menus filter the stored diet, allergens and budget. Explicit menu inspection can include flagged items. Genie always requests the safe view. Dish checks combine tags and conservative name matching. The catalogue cannot certify cross-contact safety.
- One restaurant per cart. A set quantity of zero removes an item. The profile budget is a hard cap. Genie recognizes common numeric caps and passes a lower maximum to cart edits. It retains that cap until a new cap or successful checkout. Free-form constraints and swaps depend on model tool selection. The replace_dish_id argument validates a same-restaurant replacement and unchanged quantity before removing the original line. A failed edit preserves the cart.
- Descriptions are filtered before MCP output and omitted from model input by default. Tool outputs are data. Browser text uses textContent. Model wording cannot generate the checkout receipt. Templates use tool results for prices, cart changes, previews and statuses. This limits conversational variety.
- The model chooses searches and edits. The prompt asks for one clarification when a dish or quantity reference is ambiguous. A preview is formatted in code from every line, total and ETA. A subsequent explicit yes or haan submits the stored ID directly over MCP. Above ₹2,000 the first yes asks for another yes. Any other reply retires the pending consent. An external client must collect consent itself and send high_value_ack for high totals. The API can validate that flag but cannot witness the external conversation.
- A random preview ID expires after 600 seconds by default. It belongs to one user and binds restaurant, sorted dish IDs, quantities and prices. Cart and profile edits invalidate tickets. Checkout revalidates availability, diet, allergies and budget. A conditional update consumes the ticket in the transaction that inserts the order and clears the cart. PostgreSQL locks the user row for checkout changes. SQLite takes a write lock. Concurrent production behavior still needs testing.
- Status advances on read from elapsed time. Default transitions occur at 20, 60, 150 and 270 seconds. Cancellation ends when preparation begins. The browser follows its latest active order via an authenticated SSE fetch. Each two-second snapshot rechecks the bearer and ownership in a short database session. The server emits status changes and heartbeat comments until delivery, cancellation or a ten-minute stream limit. A dropped stream triggers a refresh after eight seconds.

## Operational boundaries

The demo simulates ordering. It has no payment or real delivery integration. Deploy one instance first. Chat rate limiting is per user in memory. Public evaluation token issuance can generate many accounts, so configure platform quotas and model spending limits. Keep model credentials and database URLs in hosting secrets. Avoid logging headers, raw user messages and full tool payloads. Conversation history includes user messages and tool results.

See PROJECT_STATUS.md for checks and remaining work.

## Model availability

GENIE_MODE=auto uses Gemini where configured. If the first model call returns a provider error before a tool sequence begins, the local planner can handle basic text filters, quantities, previews and tracking. It reads the current user request, profile, cart and MCP results. It never reads the dataset or the evaluator. For milder swaps it uses get_menu, compares spice levels and price, then passes the original ID and quantity to add_to_cart. Other complex swaps need model mode. Once tools have run, model errors end the turn to avoid repeating side effects. Local mode disables model calls, while model mode disables fallback. Both share the direct confirmation path.

## Recovering a cart preview

Once a tool batch yields a valid preview the agent renders it directly and records the reply in conversation history. No further model request is needed. In auto mode, a provider failure immediately after a successful add_to_cart with a nonempty cart permits exactly one preview_order request through the existing MCP validation path. The stream marks recovered_preview. No cart mutation is repeated and no confirmation is inferred. A failed preview cannot authorize checkout. Model-only mode reports the provider error and preserves token counts from successful steps.

## Repeat suggestions

The MCP search_restaurants tool accepts favorites_only. Each delivered order contributes one vote per distinct dish for its owner. Search reruns current availability, city, diet, allergen, price and other filters. Restaurants rank by their most frequently ordered eligible dish, with existing rating and ETA tie breakers. Chat displays one choice per restaurant, up to three. Only the displayed IDs are kept for the next selection. An invalid index asks for clarification. Adding an item goes through MCP again and requires a fresh preview and consent. The demo calculates counts on demand from order history. Large histories would benefit from a grouped query.

## Group orders with host approval

The web interface posts to `/api/groups`. The URL fragment carries a random invitation code. Every action still requires a signed-in user. One invitation per host holds up to 12 pending single servings. Anyone with the link and an account can propose dishes, so share it privately. Menu filtering uses the host and guest profiles. The host must approve each pick. The server locks the host checkout and uses the existing cart operation to enforce the budget and invalidate older previews. The host owns the resulting order. Guest restrictions apply to their picks, not every dish in the shared meal.

## Cancellation

An explicit chat command such as “cancel my previous order” resolves the latest order with track_order. The agent passes the returned ID to cancel_order. A command naming an order ID uses that ID directly. A question or negation cannot authorize a cancellation. The backend verifies ownership and permits cancellation only while PLACED or ACCEPTED. A lookup alone never proves success.

## Interrupted model turns

If a provider call fails after a successful restaurant search in auto mode, the web agent finishes that turn from the verified search results. It stores the shown choices for a follow-up and never guesses which one to add. A successful cart write can be followed only by a fresh preview during recovery. Model-only evaluation stops on a provider error when requested. Public error messages omit raw provider details.
