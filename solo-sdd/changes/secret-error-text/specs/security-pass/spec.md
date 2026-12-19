## MODIFIED Requirements

### Requirement: Trust boundary check in spec-analyze
`spec-analyze` SHALL report HIGH when a change adds a trust boundary (network input, authentication or authorization, secrets, a command or path built from user input, data of several users or tenants) and its spec has no requirement saying who may act and what is refused. It SHALL also report HIGH when a change adds a secret, or personal data read from input, and its spec does not say what its error texts and logs carry, or lets them carry the value.

#### Scenario: An endpoint without an authorization rule
- **WHEN** a change adds `DELETE /projects/{id}` and its spec names no rule on who may delete
- **THEN** `spec-analyze` reports HIGH with the boundary and adds the missing requirement to the spec

#### Scenario: A token in an error text
- **WHEN** a change reads an API token from `.env` and passes it to a client library, and its spec says nothing of error texts or logs
- **THEN** `spec-analyze` reports HIGH naming the token and adds a requirement that error texts and logs name the field, not the value, with a scenario of a broken value
