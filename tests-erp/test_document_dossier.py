from erp_document_dossier import build_dossiers, folder_url, matching_saved_folders, search_dossiers

def row(po="PO-1", customer="A", entity="X", **kw):
    return {"po_no": po, "customer": customer, "entity": entity, "doc_date":"08/12/2026",
            "doc_type":"Ủy nhiệm chi (trả NCC)", "doc_no":"UNC-1", "sha256":"hash",
            "note":"PO NCC: SUP-1", "file_id":"file_1", "folder_id":"dir-1", **kw}

def test_same_po_other_customer_or_entity_never_inherits_documents():
    rows = [row(), row(customer="B"), row(entity="Y"), row(deleted=True)]
    entries = build_dossiers([], [], rows, ["X", "Y"])
    assert len(entries) == 3
    assert all(len(entry["docs"]) == 1 for entry in entries)

def test_po_without_documents_and_multi_po_and_no_po_are_searchable():
    orders = [{"po_number":"PO-3","customer":"Á Corp","quote_ref":"X-Q-1"}]
    pays = [{"po_no":"PO-3","partner":"Á Corp","invoice_no":"HD-9"}]
    docs = [row(po="PO-1; PO-2"), row(po="", customer="B")]
    entries = build_dossiers(orders, pays, docs, ["X"])
    assert {entry["po"] for entry in entries} == {"PO-1", "PO-2", "PO-3", ""}
    assert [entry["po"] for entry in search_dossiers(entries, "hd-9")] == ["PO-3"]
    assert [entry["po"] for entry in search_dossiers(entries, "a corp", entity="X")] == ["PO-3"]

def test_folder_requires_a_live_stored_file_and_a_drive_id():
    assert folder_url(row()) == "https://drive.google.com/drive/folders/dir-1"
    for bad in ({"deleted":True},{"purged":"true"},{"folder_id":"https://foo.example"}, {"file_id":""}):
        assert folder_url({**row(), **bad}) == ""

def test_post_save_link_requires_matching_every_file_and_correct_business_identity():
    expected = dict(po="PO-1", customer="A", entity="X", doc_no="UNC-1", doc_date="08/12/2026",
                    note="PO NCC: SUP-1", hashes={"hash"})
    assert matching_saved_folders([row(),row(customer="B")], **expected) == [folder_url(row())]
    for bad in ({"entity":"Y"},{"doc_no":"UNC-2"},{"deleted":True},{"doc_date":"07/12/2026"},
                {"note":"PO NCC: SUP-2"},{"po_no":"PO-11"},{"folder_id":""}):
        assert matching_saved_folders([{**row(), **bad}], **expected) == []
    assert matching_saved_folders([row()], **{**expected,"hashes":{"hash","missing"}}) == []
    assert matching_saved_folders([row(),{**row(),"folder_id":"other"}], **expected) == []

def test_filter_year_matches_document_or_order_and_keeps_no_po_files_discoverable():
    entries = build_dossiers([], [], [row(po=""), {**row(po="PO-9"), "doc_date":"08/12/2025"}], ["X"])
    assert [x["po"] for x in search_dossiers(entries, "unc-1", year="2026")] == [""]
