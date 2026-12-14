# Migrate callers then delete legacy APIs

1. Establish who consumes the old contract. Check source callers, tests, configuration, docs, and any known external integrations or persisted data.
2. For an internal contract with callers you can update together, move those callers to the new path and check the affected behavior. Remove the old entry point and stale references once the migration is verified.
3. If a public contract, stored data, or rolling deployment needs compatibility, follow the project's migration policy. Give any temporary adapter a clear owner, retirement condition, and focused verification.

Finish by searching for the old name or entry point and checking any remaining references against the planned compatibility period.
