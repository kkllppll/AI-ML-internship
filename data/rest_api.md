# REST API

## Section 1: What REST Means

REST (Representational State Transfer) is an architectural style for designing networked applications, defined by Roy Fielding in his 2000 doctoral dissertation. A REST API is not a protocol or a standard — it's a set of constraints that, when followed, produce a specific style of web service: stateless, resource-oriented, and built around a uniform interface. The "representational state transfer" name refers to how a client interacts with a resource's representation (like JSON) rather than the resource itself, and each request carries all the state needed to process it.

## Section 2: Resources and URIs

In REST, everything is modeled as a resource, and every resource has a unique identifier — a URI. Good REST API design uses nouns, not verbs, in URIs: `/users/42` represents "user 42," and the HTTP method (GET, POST, PUT, DELETE) expresses the action, not the URL path itself. A common mistake is designing "RPC-style" endpoints like `/getUser?id=42` or `/deleteUser`, which technically work over HTTP but violate REST's resource-oriented philosophy and make the API harder to reason about consistently.

## Section 3: HTTP Methods and Idempotency

REST APIs map CRUD operations onto HTTP methods: GET retrieves a resource, POST creates one, PUT replaces one entirely, PATCH partially updates one, and DELETE removes one. Idempotency matters here — calling GET, PUT, or DELETE on the same resource multiple times should produce the same end state, which is why clients can safely retry these methods after a network failure. POST is not idempotent by convention, since calling it twice typically creates two resources, which is why retry logic around POST requests needs extra care (e.g. idempotency keys) to avoid duplicate side effects.

## Section 4: Status Codes

HTTP status codes communicate the outcome of a request in a standardized way that any HTTP client can interpret without parsing the response body. The 2xx range indicates success (200 OK, 201 Created, 204 No Content), 4xx indicates a client error (400 Bad Request, 401 Unauthorized, 404 Not Found, 429 Too Many Requests), and 5xx indicates a server error (500 Internal Server Error, 503 Service Unavailable). Returning the correct status code — rather than always returning 200 with an error message buried in the JSON body — lets clients, proxies, and monitoring tools react correctly without inspecting response content.

## Section 5: Statelessness

A core REST constraint is that the server must not store any client session state between requests — every request must contain all the information the server needs to process it, typically via headers like an `Authorization` token. Statelessness makes REST APIs easier to scale horizontally, since any server instance behind a load balancer can handle any request without needing access to session data stored on a different server. The tradeoff is that authentication information (tokens, API keys) must be sent with every single request rather than relying on server-side session memory.

## Section 6: Request and Response Bodies

Most modern REST APIs use JSON as the serialization format for request and response bodies, identified by the `Content-Type: application/json` header. A well-designed API keeps response shapes consistent — the same resource should look the same whether it's returned from a list endpoint or a single-item endpoint — and uses clear, consistent field naming conventions (typically `snake_case` or `camelCase`, but not mixed within the same API). Nesting related data (like embedding a user's address inside the user object) versus returning a separate link to fetch it is a real design tradeoff between fewer round trips and response payload size.

## Section 7: Pagination

Endpoints that return collections of resources (`/users`, `/orders`) need a pagination strategy once the collection grows large, both to limit response size and to reduce database load per request. Offset-based pagination (`?page=2&limit=20`) is simple but can produce inconsistent results if items are added or removed between page requests. Cursor-based pagination (`?after=<opaque_token>`) is more robust for frequently-changing datasets, since it anchors to a specific item rather than a numeric position that can shift.

## Section 8: Authentication and Authorization

Authentication answers "who is making this request," while authorization answers "what is this caller allowed to do." Common REST authentication mechanisms include API keys (a static secret sent in a header), OAuth 2.0 bearer tokens (short-lived tokens obtained through a login flow), and JWTs (self-contained tokens that encode claims about the caller, verifiable without a database lookup). API keys are simplest but offer the least granularity; OAuth 2.0 is the standard for delegated access, such as letting a third-party app act on a user's behalf without ever seeing their password.

## Section 9: Versioning

APIs change over time, but existing clients depend on the current behavior not breaking underneath them. Common versioning strategies include putting the version in the URL path (`/v1/users`, `/v2/users`), in a custom header (`X-API-Version: 2`), or in the `Accept` header via content negotiation. URL-based versioning is the most common in practice because it's visible, cacheable, and easy for developers to reason about, even though some REST purists argue it violates the idea that a URI should represent a stable resource identity independent of version.

## Section 10: Rate Limiting

Rate limiting protects an API from being overwhelmed by too many requests from a single client, whether due to a bug, abuse, or simply high legitimate traffic. A typical implementation returns a `429 Too Many Requests` status code along with headers indicating the limit, how many requests remain, and when the limit resets (`X-RateLimit-Remaining`, `X-RateLimit-Reset`). Well-designed clients respect these headers and implement exponential backoff on retries, rather than immediately retrying and making the rate-limiting problem worse.
