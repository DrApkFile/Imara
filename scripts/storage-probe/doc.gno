// Package imara_storage_probe validates registry integration in a local store.
package imara_storage_probe

// The Gno CLI prints transaction storage deltas, not the imported realm's
// initialized size. estimate.go reads Realm.Storage through the local SDK.
// generate.py reproduces the alternative bundled-filetest experiment, whose
// successful initialization deltas are not exposed by this CLI version.
