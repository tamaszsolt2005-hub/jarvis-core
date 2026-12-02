from lead_identity import upsert_company_lead


class Response:
    data = [{"lead_id": "4ec6f99b-1ef2-4c0b-9d65-f17a8e3d29c1", "outcome": "created", "selected_email": None}]

    def execute(self):
        return self


class FakeDB:
    def __init__(self):
        self.name = None
        self.payload = None

    def rpc(self, name, payload):
        self.name = name
        self.payload = payload
        return Response()


def test_upsert_company_lead_uses_shared_canonical_identity():
    db = FakeDB()
    result = upsert_company_lead(
        db,
        company_name="  ACME   GmbH ",
        website="HTTPS://WWW.Acme.example/about",
    )

    assert result["lead_id"] == "4ec6f99b-1ef2-4c0b-9d65-f17a8e3d29c1"
    assert result["company_id"] == result["lead_id"]
    assert result["canonical_name"] == "acme gmbh"
    assert result["canonical_domain"] == "acme.example"
    assert db.name == "upsert_company_lead"
    assert db.payload["p_company_name"] == "acme gmbh"
    assert db.payload["p_website"] == "acme.example"


def test_upsert_company_lead_rejects_invalid_website_before_rpc():
    db = FakeDB()
    try:
        upsert_company_lead(db, company_name="ACME GmbH", website="ftp://acme.example")
    except ValueError as exc:
        assert "website" in str(exc)
    else:
        raise AssertionError("Invalid company website must be rejected.")
    assert db.payload is None
