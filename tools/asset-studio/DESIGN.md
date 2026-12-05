# M1 architecture decision

**Status:** proposed for owner review in Issue #25.

Use a Python work queue behind a local HTTP v1 contract. Backend adapters declare exact media and role policies before accepting work. A content-addressed store handles immutable source, master and runtime blobs; only job status is changed in place. Revision records and review records remain separate. A worker can use any implementation of the small storage protocol. The M1 filesystem implementation needs no database service, cloud drive or credentials.

Considered a shared Windows/Ubuntu mutable database and a shared worker process. Both make each host depend on the other's state, and make offline review and simultaneous operation harder. Separate worker roots and explicit packages preserve immutable comparisons and independent implementation, at the cost of tracking duplicate metadata locally and transferring files explicitly.

Considered retaining arbitrary Comfy graphs from the API. The M1 worker builds one known local graph and treats the Comfy instance as an operator-controlled dependency. This keeps API requests declarative. Cancellation prevents a cancelled revision from committing. If a Comfy inference has already started, the worker avoids interrupting global engine state and the inference may finish in the dedicated instance.

Considered treating a voice reference as a general audio import. Voice reference bytes instead use a separate local partition, exact profile authorization and no download route. Current permissions are the local OS user's boundary. Human permissions and publication review remain owner decisions. Common media import rights, runtime codec/platform support, process supervision, revocation and cleanup policy, cross-host transport, and asset review UI need owner acceptance before a multi-user deployment.
