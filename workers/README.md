# Background workers

Future workers will compose application capabilities for durable asynchronous jobs. They must
propagate tenant and correlation context, use async persistence interfaces, and keep business
rules outside queue-provider handlers.

