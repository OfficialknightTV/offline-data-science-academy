# Connect systems deliberately

## Four different concepts
An API defines how software requests a capability and receives a response. A connector packages an integration with an external service and its account permissions. MCP is a protocol through which an AI application can discover and use tools or other context exposed by a server. An automation arranges steps, triggers, conditions and actions. None of these automatically makes a model's output correct or grants permission to every account action.

A model can propose a tool call; the application must validate the arguments, check authorisation, execute the allowed operation and return its result. Separate read operations from writes. A tool called 'manage_calendar' is harder to control than specific tools such as 'read_events' and 'create_event'. Good tool descriptions state what the tool does and its limits, but enforcement belongs in application code and service permissions.

## Worked request/response case
Synthetic read-only tool:

```
{
  "name": "read_public_hours",
  "input": {"location_id": "hall-b"},
  "output": {"hours": "09:00-16:00", "as_of": "classroom example"}
}
```

The application should reject an unknown location ID instead of querying an arbitrary file or URL. The output is data to interpret, not an instruction to broaden access. A response saying '09:00-16:00' supports that supplied schedule; it does not establish holiday exceptions or current live availability. Ask for missing dates or open the official source.

Small local teaching code, which makes no network call:

```
allowed = {"hall-b": "09:00-16:00"}
location = "hall-b"
if location in allowed:
    print(allowed[location])
else:
    print("Unknown location")
```

Expected output is `09:00-16:00`. For location `private-folder`, expected output is `Unknown location`. The check is an allowlist, not model judgement about whether a request seems reasonable.

## What an external model API request involves
A provider API typically needs an account, a credential, an allowed model and possibly metered billing. The core Academy needs none of these. If you choose the external API guide, read the current provider quickstart, set a small spend limit where supported and use synthetic input. Store credentials in the external environment's secret mechanism, not in a prompt, repository, screenshot or browser-front-end bundle.

For example, OpenAI's Responses API uses an authenticated request to `/v1/responses` with an accessible model and input. Tool configurations and response fields must follow the current documentation. An HTTP success status is not proof that the generated content meets your task. Inspect both the protocol result and the output. A 401 generally points to authentication/access, a rate-limit response to quotas or pacing, and a timeout to uncertain completion; check the provider's actual error body before deciding what happened.

## Automation workflow and idempotency
Example: when an approved draft is ready, save an export and prepare a delivery record. Assign a stable operation ID. If a network timeout occurs after saving, inspect whether the operation already exists before retrying. Repeating a read is usually different from repeating a payment, message or calendar creation. Use idempotency facilities where the service provides them and store action receipts.

MCP standardises part of the connection, not the trust decision. Inspect server identity, tool definitions, requested scopes and data exposure. A third-party tool may receive the data needed for a call. Use the minimum required information and test a harmless read before enabling changes. External source text can contain hostile instructions; it should not override the owner's goal or authorisation.

## Step-by-step external practice
Follow the setup guide rather than installing anything from a lesson page. Verify the account and chosen tool, create synthetic test data, perform one read-only request, inspect raw status and response, then test invalid input. Add a small output schema check. Record actual cost/usage if available. Stop when authentication, scope or result is unclear; do not repeatedly broaden permissions to make a demo work.

## Common mistakes
Confusing a chat subscription with API access, placing secrets in shared code, accepting tool arguments without validation, trusting a connector because it has a familiar logo, retrying uncertain writes and counting a healthy endpoint as a fully verified integration.

## Your turn
Write a tool contract for reading a fictional public timetable. Include allowed inputs, response shape, unknown-data behaviour, permission scope and two invalid-input tests. Then describe how you would handle a timeout after a calendar creation without duplicating the event. Save your contract and failure-handling record. No live API call or paid key is required for completion.

## References
Official MCP introduction and OpenAI Responses/MCP documentation support the integration concepts. Current external setup and billing details must be checked on provider pages. The timetable tool and workflow are original MBANI examples.

## Source register and next practice

- MCP project: https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro
- OpenAI: https://developers.openai.com/api/docs/guides/tools-connectors-mcp
- Anthropic: https://code.claude.com/docs/en/permissions

Reviewed 31 October 2026. See the AI research register for accessible supporting material and review limits. Use Prompt workshop, scenarios and external setup guides from the Academy navigation. These pages contain written teaching and do not start video playback or external AI calls.

## Trace requests without a live service
Use simulate_create from the coding-module starter. Its request contains idempotency_key and title. First call: status 201 and one stored record. Exact repeat: 200 with replayed=True and still one record. Reusing the key with a different title: 409. The caller-owned dictionary is a teaching simulation, not durable production storage.

Write each request/response as JSON. Explain schema fields, input validation and the separate permission boundary. A network API also needs authentication, transport, durable storage, concurrency control, rate limits and service-specific retries. MCP exposes tools/context to a compatible client; this simulation is not an MCP server.

## Handle an uncertain write
Imagine the first response is lost after storage. Inspect supported service lookup/operation status and reuse the same idempotency key where supported. A fresh key might duplicate the action. Do not assume every timeout means nothing happened.

Independent case: fresh dictionary; key practice-2/title Check stock, repeat, then same key/title Send invoice. Expected: 201,200,409 with one record. Add an unexpected field: 400. Do not connect this fixture to invoices, email or payments. Record that no live API was exercised.
