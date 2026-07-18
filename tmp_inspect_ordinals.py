from app.api.v1.routes.followup_utils import FOLLOWUP_ORDINALS, _select_followup_results
q = 'tell me about the third hotel'
print(FOLLOWUP_ORDINALS.search(q))
print(_select_followup_results(q, [{'vendorName': 'Hotel 1'}, {'vendorName': 'Hotel 2'}, {'vendorName': 'Hotel 3'}]))
