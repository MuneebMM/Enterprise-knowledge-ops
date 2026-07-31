"""Create the initial tenant-safe persistence schema."""

from collections.abc import Sequence

from alembic import op

revision: str = "0001_postgres_foundation"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _execute(statements: tuple[str, ...]) -> None:
    for statement in statements:
        op.execute(statement)


def upgrade() -> None:
    _execute(
        (
            """CREATE TABLE tenants (
                id uuid PRIMARY KEY,
                name varchar(200) NOT NULL,
                normalized_name varchar(200) NOT NULL,
                status varchar(32) NOT NULL,
                created_at timestamptz NOT NULL,
                CONSTRAINT uq_tenants_normalized_name UNIQUE (normalized_name),
                CONSTRAINT ck_tenants_name_nonempty CHECK (btrim(name) <> ''),
                CONSTRAINT ck_tenants_status_valid
                    CHECK (status IN ('active', 'suspended', 'deactivated'))
            )""",
            """CREATE TABLE users (
                id uuid PRIMARY KEY,
                tenant_id uuid NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,
                external_subject varchar(512) NOT NULL,
                email varchar(320) NOT NULL,
                display_name varchar(200) NOT NULL,
                status varchar(32) NOT NULL,
                created_at timestamptz NOT NULL,
                CONSTRAINT uq_users_tenant_id_id UNIQUE (tenant_id, id),
                CONSTRAINT uq_users_tenant_subject UNIQUE (tenant_id, external_subject),
                CONSTRAINT ck_users_subject_nonempty CHECK (btrim(external_subject) <> ''),
                CONSTRAINT ck_users_email_nonempty CHECK (btrim(email) <> ''),
                CONSTRAINT ck_users_display_name_nonempty CHECK (btrim(display_name) <> ''),
                CONSTRAINT ck_users_status_valid CHECK (status IN ('active', 'disabled'))
            )""",
            "CREATE INDEX ix_users_tenant_id ON users (tenant_id)",
            """CREATE TABLE roles (
                id uuid PRIMARY KEY,
                tenant_id uuid NOT NULL REFERENCES tenants(id),
                name varchar(200) NOT NULL,
                normalized_name varchar(200) NOT NULL,
                created_at timestamptz NOT NULL,
                CONSTRAINT uq_roles_tenant_id_id UNIQUE (tenant_id, id),
                CONSTRAINT uq_roles_tenant_name UNIQUE (tenant_id, normalized_name),
                CONSTRAINT ck_roles_name_nonempty CHECK (btrim(name) <> '')
            )""",
            """CREATE TABLE role_permissions (
                tenant_id uuid NOT NULL,
                role_id uuid NOT NULL,
                permission varchar(64) NOT NULL,
                PRIMARY KEY (tenant_id, role_id, permission),
                CONSTRAINT fk_role_permissions_role FOREIGN KEY (tenant_id, role_id)
                    REFERENCES roles (tenant_id, id),
                CONSTRAINT ck_role_permissions_permission_valid CHECK (
                    permission IN (
                        'read_documents', 'upload_documents', 'delete_documents',
                        'read_contracts', 'read_customers', 'read_support_tickets',
                        'view_sensitive_data', 'request_approval',
                        'approve_sensitive_action', 'view_audit_logs', 'administer_tenant'
                    )
                )
            )""",
            """CREATE TABLE user_roles (
                tenant_id uuid NOT NULL,
                user_id uuid NOT NULL,
                role_id uuid NOT NULL,
                PRIMARY KEY (tenant_id, user_id, role_id),
                CONSTRAINT fk_user_roles_user FOREIGN KEY (tenant_id, user_id)
                    REFERENCES users (tenant_id, id),
                CONSTRAINT fk_user_roles_role FOREIGN KEY (tenant_id, role_id)
                    REFERENCES roles (tenant_id, id)
            )""",
            """CREATE TABLE source_registry (
                tenant_id uuid NOT NULL REFERENCES tenants(id),
                source_type varchar(32) NOT NULL,
                source_id uuid NOT NULL,
                PRIMARY KEY (tenant_id, source_type, source_id),
                CONSTRAINT ck_source_registry_type_valid CHECK (
                    source_type IN ('document', 'customer', 'contract', 'support_ticket')
                )
            )""",
            """CREATE TABLE documents (
                id uuid PRIMARY KEY,
                tenant_id uuid NOT NULL REFERENCES tenants(id),
                status varchar(32) NOT NULL,
                classification varchar(32) NOT NULL,
                active_version_id uuid NOT NULL,
                revision bigint NOT NULL DEFAULT 1,
                created_at timestamptz NOT NULL,
                CONSTRAINT uq_documents_tenant_id_id UNIQUE (tenant_id, id),
                CONSTRAINT ck_documents_status_valid CHECK (status IN ('active', 'deleted')),
                CONSTRAINT ck_documents_classification_valid CHECK (
                    classification IN ('public', 'internal', 'confidential', 'restricted')
                ),
                CONSTRAINT ck_documents_revision_positive CHECK (revision > 0)
            )""",
            "CREATE INDEX ix_documents_tenant_id ON documents (tenant_id)",
            """CREATE TABLE document_versions (
                id uuid PRIMARY KEY,
                tenant_id uuid NOT NULL,
                document_id uuid NOT NULL,
                version_number integer NOT NULL,
                content_hash varchar(128) NOT NULL,
                storage_key varchar(1024) NOT NULL,
                mime_type varchar(255) NOT NULL,
                creator_id uuid NOT NULL,
                created_at timestamptz NOT NULL,
                CONSTRAINT uq_document_versions_number
                    UNIQUE (tenant_id, document_id, version_number),
                CONSTRAINT uq_document_versions_identity
                    UNIQUE (tenant_id, document_id, id),
                CONSTRAINT fk_document_versions_document
                    FOREIGN KEY (tenant_id, document_id)
                    REFERENCES documents (tenant_id, id) DEFERRABLE INITIALLY DEFERRED,
                CONSTRAINT fk_document_versions_creator
                    FOREIGN KEY (tenant_id, creator_id) REFERENCES users (tenant_id, id),
                CONSTRAINT ck_document_versions_number_positive CHECK (version_number > 0),
                CONSTRAINT ck_document_versions_hash_nonempty CHECK (btrim(content_hash) <> ''),
                CONSTRAINT ck_document_versions_storage_nonempty CHECK (btrim(storage_key) <> ''),
                CONSTRAINT ck_document_versions_mime_nonempty CHECK (btrim(mime_type) <> '')
            )""",
            "CREATE INDEX ix_document_versions_tenant_document "
            "ON document_versions (tenant_id, document_id)",
            """ALTER TABLE documents ADD CONSTRAINT fk_documents_active_version
                FOREIGN KEY (tenant_id, id, active_version_id)
                REFERENCES document_versions (tenant_id, document_id, id)
                DEFERRABLE INITIALLY DEFERRED""",
            """CREATE TABLE customers (
                id uuid PRIMARY KEY,
                tenant_id uuid NOT NULL REFERENCES tenants(id),
                external_reference varchar(255) NOT NULL,
                name varchar(255) NOT NULL,
                status varchar(32) NOT NULL,
                segment varchar(100) NOT NULL,
                country_code varchar(2) NOT NULL,
                created_at timestamptz NOT NULL,
                CONSTRAINT uq_customers_tenant_id_id UNIQUE (tenant_id, id),
                CONSTRAINT uq_customers_tenant_reference
                    UNIQUE (tenant_id, external_reference),
                CONSTRAINT ck_customers_status_valid CHECK (status IN ('active', 'inactive')),
                CONSTRAINT ck_customers_country_valid CHECK (country_code ~ '^[A-Z]{2}$')
            )""",
            "CREATE INDEX ix_customers_tenant_id ON customers (tenant_id)",
            """CREATE TABLE contracts (
                id uuid PRIMARY KEY,
                tenant_id uuid NOT NULL,
                customer_id uuid NOT NULL,
                document_id uuid NOT NULL,
                reference varchar(255) NOT NULL,
                status varchar(32) NOT NULL,
                effective_date date NOT NULL,
                expiration_date date NOT NULL,
                created_at timestamptz NOT NULL,
                CONSTRAINT uq_contracts_tenant_id_id UNIQUE (tenant_id, id),
                CONSTRAINT uq_contracts_tenant_reference UNIQUE (tenant_id, reference),
                CONSTRAINT fk_contracts_customer FOREIGN KEY (tenant_id, customer_id)
                    REFERENCES customers (tenant_id, id),
                CONSTRAINT fk_contracts_document FOREIGN KEY (tenant_id, document_id)
                    REFERENCES documents (tenant_id, id),
                CONSTRAINT ck_contracts_status_valid CHECK (
                    status IN ('draft', 'active', 'expired', 'terminated')
                ),
                CONSTRAINT ck_contracts_dates_ordered CHECK (expiration_date >= effective_date)
            )""",
            "CREATE INDEX ix_contracts_tenant_customer ON contracts (tenant_id, customer_id)",
            """CREATE TABLE support_tickets (
                id uuid PRIMARY KEY,
                tenant_id uuid NOT NULL,
                customer_id uuid NOT NULL,
                external_reference varchar(255) NOT NULL,
                title varchar(500) NOT NULL,
                status varchar(32) NOT NULL,
                priority varchar(32) NOT NULL,
                created_at timestamptz NOT NULL,
                updated_at timestamptz NOT NULL,
                CONSTRAINT uq_support_tickets_tenant_id_id UNIQUE (tenant_id, id),
                CONSTRAINT uq_support_tickets_tenant_reference
                    UNIQUE (tenant_id, external_reference),
                CONSTRAINT fk_support_tickets_customer FOREIGN KEY (tenant_id, customer_id)
                    REFERENCES customers (tenant_id, id),
                CONSTRAINT ck_support_tickets_status_valid CHECK (
                    status IN ('open', 'in_progress', 'resolved', 'closed')
                ),
                CONSTRAINT ck_support_tickets_priority_valid CHECK (
                    priority IN ('low', 'medium', 'high', 'urgent')
                ),
                CONSTRAINT ck_support_tickets_times_ordered CHECK (updated_at >= created_at)
            )""",
            "CREATE INDEX ix_support_tickets_tenant_customer "
            "ON support_tickets (tenant_id, customer_id)",
            """CREATE TABLE source_acls (
                id uuid PRIMARY KEY,
                tenant_id uuid NOT NULL,
                source_id uuid NOT NULL,
                source_type varchar(32) NOT NULL,
                classification varchar(32) NOT NULL,
                public_within_tenant boolean NOT NULL,
                CONSTRAINT uq_source_acls_tenant_id_id UNIQUE (tenant_id, id),
                CONSTRAINT uq_source_acls_source UNIQUE (tenant_id, source_type, source_id),
                CONSTRAINT fk_source_acls_source
                    FOREIGN KEY (tenant_id, source_type, source_id)
                    REFERENCES source_registry (tenant_id, source_type, source_id),
                CONSTRAINT ck_source_acls_classification_valid CHECK (
                    classification IN ('public', 'internal', 'confidential', 'restricted')
                )
            )""",
            "CREATE INDEX ix_source_acls_tenant_id ON source_acls (tenant_id)",
            """CREATE TABLE source_acl_roles (
                tenant_id uuid NOT NULL,
                acl_id uuid NOT NULL,
                role_id uuid NOT NULL,
                PRIMARY KEY (tenant_id, acl_id, role_id),
                CONSTRAINT fk_source_acl_roles_acl FOREIGN KEY (tenant_id, acl_id)
                    REFERENCES source_acls (tenant_id, id),
                CONSTRAINT fk_source_acl_roles_role FOREIGN KEY (tenant_id, role_id)
                    REFERENCES roles (tenant_id, id)
            )""",
            """CREATE TABLE source_acl_users (
                tenant_id uuid NOT NULL,
                acl_id uuid NOT NULL,
                user_id uuid NOT NULL,
                PRIMARY KEY (tenant_id, acl_id, user_id),
                CONSTRAINT fk_source_acl_users_acl FOREIGN KEY (tenant_id, acl_id)
                    REFERENCES source_acls (tenant_id, id),
                CONSTRAINT fk_source_acl_users_user FOREIGN KEY (tenant_id, user_id)
                    REFERENCES users (tenant_id, id)
            )""",
        )
    )


def downgrade() -> None:
    _execute(
        (
            "DROP TABLE source_acl_users",
            "DROP TABLE source_acl_roles",
            "DROP TABLE source_acls",
            "DROP TABLE support_tickets",
            "DROP TABLE contracts",
            "DROP TABLE customers",
            "ALTER TABLE documents DROP CONSTRAINT fk_documents_active_version",
            "DROP TABLE document_versions",
            "DROP TABLE documents",
            "DROP TABLE source_registry",
            "DROP TABLE user_roles",
            "DROP TABLE role_permissions",
            "DROP TABLE roles",
            "DROP TABLE users",
            "DROP TABLE tenants",
        )
    )
