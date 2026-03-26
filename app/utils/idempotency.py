processed_webhooks = set()

def is_duplicate(event_id: str):
    if event_id in processed_webhooks:
        return True
    processed_webhooks.add(event_id)
    return False
