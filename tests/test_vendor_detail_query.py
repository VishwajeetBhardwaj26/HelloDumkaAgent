import app.agents.vendor_detail.agentNodes as vendor_detail_nodes
import app.agents.vendor_detail.resolver as vendor_detail_resolver
from app.utils.vendorFieldAccess import (
    findPricedItem,
    getAggregatePricing,
    getVendorAttributeList,
    hasFeature,
)

def test_get_vendor_attribute_list_handles_plain_strings():
    vendor = {"facilities": ["Parking", "Wi-Fi", "AC"]}
    assert getVendorAttributeList(vendor, "facilities") == ["Parking", "Wi-Fi", "AC"]


def test_get_vendor_attribute_list_handles_object_shapes_and_dedupes():
    vendor = {"services": [{"name": "Dentistry"}, {"label": "dentistry"}, {"name": "ENT"}]}
    assert getVendorAttributeList(vendor, "services") == ["Dentistry", "ENT"]


def test_get_aggregate_pricing_extracts_known_keys_only():
    vendor = {"pricingAndPayment": {"startingPrice": 20000, "notes": "negotiable"}}
    assert getAggregatePricing(vendor) == {"startingPrice": 20000}


def test_find_priced_item_matches_closest_item_by_name():
    vendor = {
        "servicePricing": [
            {"name": "Sofa Polishing", "price": 1500, "unit": "per seat"},
            {"name": "Modular Kitchen", "price": 45000, "unit": "starting from"},
        ]
    }
    result = findPricedItem(vendor, "modular kitchen")
    assert result == {"name": "Modular Kitchen", "price": 45000, "unit": "starting from"}


def test_find_priced_item_returns_none_when_no_itemized_list():
    vendor = {"pricingAndPayment": {"startingPrice": 20000}}
    assert findPricedItem(vendor, "modular kitchen") is None


def test_has_feature_true_when_listed_in_services():
    vendor = {"services": ["Home Delivery", "Dine In"]}
    assert hasFeature(vendor, "home delivery") is True


def test_has_feature_false_when_lists_exist_but_no_match():
    vendor = {"services": ["Dine In"], "facilities": ["Parking"]}
    assert hasFeature(vendor, "home delivery") is False


def test_has_feature_none_when_no_lists_at_all():
    vendor = {"vendorName": "The Diner"}
    assert hasFeature(vendor, "home delivery") is None

def test_resolve_vendor_uses_name_lookup_when_name_given(monkeypatch):
    monkeypatch.setattr(
        vendor_detail_resolver,
        "getVendorByName",
        lambda name: {"vendorName": "ABC Furniture", "_id": "1"} if name == "ABC Furniture" else None,
    )

    vendor = vendor_detail_resolver.resolveVendor(
        "How much does ABC Furniture charge for modular kitchen?",
        {"vendorName": "ABC Furniture", "attribute": "specific_item_price", "itemHint": "modular kitchen"},
        context=None,
    )

    assert vendor == {"vendorName": "ABC Furniture", "_id": "1"}


def test_resolve_vendor_falls_back_to_followup_context(monkeypatch):
    monkeypatch.setattr(vendor_detail_resolver, "getVendorByName", lambda name: None)
    monkeypatch.setattr(
        vendor_detail_resolver,
        "resolve_followup",
        lambda query, context: {
            "status": "resolved",
            "results": [{"vendor": {"vendorName": "The Diner", "_id": "2"}}],
        },
    )

    vendor = vendor_detail_resolver.resolveVendor(
        "Does this restaurant provide home delivery?",
        {"vendorName": None, "attribute": "boolean_feature", "itemHint": "home delivery"},
        context={"results": [{"vendor": {"vendorName": "The Diner"}}]},
    )

    assert vendor == {"vendorName": "The Diner", "_id": "2"}



def test_handle_vendor_detail_query_returns_none_for_general_search(monkeypatch):
    monkeypatch.setattr(
        vendor_detail_nodes,
        "getVendorDetailIntent",
        lambda query, hasPriorContext: {
            "isVendorDetailQuery": False,
            "vendorName": None,
            "attribute": None,
            "itemHint": None,
        },
    )

    result = vendor_detail_nodes.handleVendorDetailQuery("Best hotels in Dumka", context=None)
    assert result is None


def test_handle_vendor_detail_query_answers_specific_item_price(monkeypatch):
    monkeypatch.setattr(
        vendor_detail_nodes,
        "getVendorDetailIntent",
        lambda query, hasPriorContext: {
            "isVendorDetailQuery": True,
            "vendorName": "ABC Furniture",
            "attribute": "specific_item_price",
            "itemHint": "modular kitchen",
        },
    )
    monkeypatch.setattr(
        vendor_detail_nodes,
        "resolveVendor",
        lambda query, intent, context: {
            "vendorName": "ABC Furniture",
            "servicePricing": [{"name": "Modular Kitchen", "price": 45000, "unit": "starting from"}],
        },
    )
    monkeypatch.setattr(
        vendor_detail_nodes,
        "generateVendorDetailResponse",
        lambda query, vendorName, attribute, fact: {
            "introduction": "Here's the modular kitchen pricing for ABC Furniture.",
            "answer": "ABC Furniture's modular kitchens start from 45000.",
            "closing": "Anything else you'd like to know?",
        },
    )

    result = vendor_detail_nodes.handleVendorDetailQuery(
        "How much does ABC Furniture charge for modular kitchen?", context=None
    )

    assert result["hasResults"] is True
    assert result["count"] == 1
    assert result["results"][0]["vendor"]["vendorName"] == "ABC Furniture"
    assert "45000" in result["answer"]


def test_handle_vendor_detail_query_reports_vendor_not_found(monkeypatch):
    monkeypatch.setattr(
        vendor_detail_nodes,
        "getVendorDetailIntent",
        lambda query, hasPriorContext: {
            "isVendorDetailQuery": True,
            "vendorName": "Nonexistent Vendor",
            "attribute": "facilities",
            "itemHint": None,
        },
    )
    monkeypatch.setattr(vendor_detail_nodes, "resolveVendor", lambda query, intent, context: None)

    result = vendor_detail_nodes.handleVendorDetailQuery(
        "What facilities does Nonexistent Vendor provide?", context=None
    )

    assert result["hasResults"] is False
    assert result["count"] == 0
    assert "couldn't find" in result["introduction"].lower()


def test_handle_vendor_detail_query_never_raises_on_internal_error(monkeypatch):
    def boom(query, hasPriorContext):
        raise RuntimeError("LLM is down")

    monkeypatch.setattr(vendor_detail_nodes, "getVendorDetailIntent", boom)

    result = vendor_detail_nodes.handleVendorDetailQuery("How much does ABC Furniture charge?", context=None)
    assert result is None
