# Contracts

The frozen boundaries between parties: client and server, service and service, producer and consumer,
package and its consumers. `docs/Umbra/` owns the specification and its entities; this directory owns
the wire shape — methods, paths, auth, status codes, error payloads, and guarantees.

One interface, one file, named `C-###-<slug>.<ext>`. The format is the profile for that surface. This
directory carries only the surfaces this product ships; a surface the product does not declare has no
row, no folder, and no tooling here. `AGENTS.md` carries the profile rules, the lifecycle, and the
conformance commands for those surfaces.

| Surface | Profile | Files |
|---|---|---|
| Owner and Recipient API (`/v1`) | OpenAPI 3.1 | `api/openapi.yaml`, `api/paths/`, `api/components/` |
| Admin API (`/v1/admin`) | OpenAPI 3.1 | `api/openapi.yaml`, `api/paths/`, `api/components/` |
| Internal service boundaries | OpenAPI 3.1 | `api/C-003-*.yaml`, `api/C-004-*.yaml`, `api/C-005-*.yaml`, `api/C-006-*.yaml` |

`schemas/<Entity>.json` holds the entity schemas emitted from `docs/Umbra/schema.md`. They are
generated: regenerate with `scaffold.mjs entities --emit` and never edit one by hand.

## Contract index

| ID | Interface | Boundary | Entities | File |
|---|---|---|---|---|
| C-001 | Owner and Recipient API | Mobile and owner web clients to the API Gateway | User, PasskeyCredential, Shadow, ShadowMemory, Friendship, FriendshipVoice, Invite, FriendGroup, FriendGroupMember, PolicyRule, Thread, ThreadParticipant, ThreadProposal, Message, MessageHold, Action, Approval, Connection, Report, Block, NotificationPreference, Digest, DigestItem | [C-001-owner-recipient-api.yaml](api/C-001-owner-recipient-api.yaml) |
| C-002 | Admin API | Trust and Safety console to the API Gateway | User, Shadow, Thread, ThreadParticipant, Message, MessageHold, Action, Friendship, Report, AuditEvent | [C-002-admin-api.yaml](api/C-002-admin-api.yaml) |
| C-003 | Shadow Runtime turn | API Gateway and Conversation Service to the Shadow Runtime | Thread, ThreadProposal, Friendship, User, Message, Connection, ShadowMemory, Action, PolicyRule | [C-003-shadow-runtime-turn.yaml](api/C-003-shadow-runtime-turn.yaml) |
| C-004 | Model Gateway capability | Shadow Runtime to the Model Gateway | — | [C-004-model-gateway-capability.yaml](api/C-004-model-gateway-capability.yaml) |
| C-005 | Shadow Runtime domain context | Shadow Runtime to the Conversation Service, Memory Service, Policy Engine, and Safety Service | Thread, ThreadParticipant, Message, ShadowMemory, PolicyRule, Action, Shadow, Friendship, FriendGroup, FriendGroupMember, User | [C-005-shadow-runtime-domain-context.yaml](api/C-005-shadow-runtime-domain-context.yaml) |
| C-006 | Connector Service | API Gateway and Action Executor to the Connector Service | User, Connection, Action | [C-006-connector-service.yaml](api/C-006-connector-service.yaml) |
