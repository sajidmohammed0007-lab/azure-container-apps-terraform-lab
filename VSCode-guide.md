# Windows workspace

Open Azure-Lab.code-workspace and choose Terminal → Run Task. Use the setup task once, then API tests, readiness simulation and Docker. Docker reuses a retained version tag. Verify provenance separately before publishing. Terraform formatting, backend-disabled init and validation use the pinned release. Start a clean shell without Terraform overrides.

The foundation guide task explains the private workflow. The review task reads the most recent private foundation plan using the Windows CLI context. It displays only expected addresses and action counts after validating key properties. Review unknowns, permissions, deadlines and spend separately. See the [lab guide](docs/lab-guide.md).

The older companion script copied the source and assumed fresh state. Keep it retired. Opening this workspace performs no cloud action.
