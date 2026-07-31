# Domain package

`enterprise_knowledge_domain` contains the framework-independent business entities, value
objects, lifecycle states, and invariants for Enterprise Knowledge Operations. It uses only the
Python standard library and has no persistence, web-framework, orchestration, or provider SDK
dependencies.

The package is installed through the root uv workspace:

```python
from enterprise_knowledge_domain import Tenant, TenantStatus
```

Transport schemas, repositories, authorization evaluation, retrieval, and agent execution
belong outside this package.
