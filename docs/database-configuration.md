# Database configuration

Set these environment variables in the local shell or deployment environment before starting the application.

| Variable | Purpose |
| --- | --- |
| `PROTEOME_DB_HOST` | Database hostname. Defaults to localhost. |
| `PROTEOME_DB_PORT` | Database port. Defaults to 5432. |
| `PROTEOME_DB_USER` | Database username. |
| `PROTEOME_DB_PASSWORD` | Database password. |
| `PROTEOME_DB_NAME` | Database name. |

Use the hosting provider's environment settings for deployment. A working instance requires an existing database with the project schema and records.
