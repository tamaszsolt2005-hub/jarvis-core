from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_versioned_memory_migration_is_additive_and_uses_guarded_invoker_rpc():
    migration = (
        ROOT / "supabase" / "migrations"
        / "20261202113000_versioned_jarvis_memory.sql"
    ).read_text(encoding="utf-8").lower()
    assert "add column if not exists supersedes_id uuid" in migration
    assert "references public.jarvis_memory(id)" in migration
    assert "security invoker" in migration
    assert "auth.jwt()" in migration
    assert "auth.uid() is null" in migration
    assert "app_metadata" in migration
    assert "for update" in migration
    assert "set active = false" in migration
    assert "supersedes_id" in migration
    assert "revoke all on function public.replace_jarvis_memory" in migration
    assert "grant execute on function public.replace_jarvis_memory" in migration
    roleless = (
        ROOT / "supabase" / "migrations"
        / "20261203140000_remove_jarvis_application_roles.sql"
    ).read_text(encoding="utf-8").lower()
    assert "private.assert_task_approval_principal" in roleless
    approval_function = roleless.split("CREATE OR REPLACE FUNCTION private.assert_task_approval_principal", 1)[1].split("$function$;", 1)[0]
    assert "trusted_role" not in approval_function
    assert "app_metadata" in roleless  # the migration detects and removes live claim predicates



def test_versioned_memory_migration_is_replayed_and_pgtap_tested_in_ci():
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "20261202113000_versioned_jarvis_memory.sql" in workflow
    assert "supabase/tests/jarvis_memory_versioning.test.sql" in workflow
    assert "grep -q '1..11' <<< \"$memory_version_output\"" in workflow


def test_consolidated_schema_contains_versioned_memory_contract():
    schema = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8").lower()
    assert "supersedes_id" in schema
    assert "replace_jarvis_memory(uuid, text)" in schema
